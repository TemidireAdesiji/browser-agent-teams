"""Local subprocess runtime — executes actions on the host system."""

from __future__ import annotations

import asyncio
import contextlib
import os
import sys
from pathlib import Path
from typing import Any

from browser_agent_teams.actions.filesystem import (
    EditFileAction,
    ReadFileAction,
    WriteFileAction,
)
from browser_agent_teams.actions.navigation import (
    BrowseAction,
    InteractAction,
    SearchWebAction,
)
from browser_agent_teams.actions.shell import (
    PythonAction,
    ShellAction,
)
from browser_agent_teams.config.settings import (
    Settings,
)
from browser_agent_teams.exceptions import CommandTimeoutError
from browser_agent_teams.logging_setup import get_logger
from browser_agent_teams.observations.error import ErrorObservation
from browser_agent_teams.observations.filesystem import (
    FileContentObservation,
    FileWrittenObservation,
)
from browser_agent_teams.observations.navigation import (
    PageContentObservation,
    SearchResultEntry,
    SearchResultObservation,
)
from browser_agent_teams.observations.shell import (
    PythonOutputObservation,
    ShellOutputObservation,
)
from browser_agent_teams.runtime.base import Runtime

log = get_logger(__name__)


class LocalRuntime(Runtime):
    """Runs actions directly on the host using asyncio subprocesses.

    File operations are sandboxed to the configured workspace directory.
    Browser operations require Playwright to be installed.

    Args:
        settings: Application settings.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._workspace = settings.workspace_path.expanduser().resolve()
        self._timeout = settings.runtime.sandbox.execution_timeout
        self._browser: Any = None  # BrowserDriver at runtime

    async def setup(self) -> None:
        """Create workspace directory and initialise browser."""
        self._workspace.mkdir(parents=True, exist_ok=True)
        log.info(
            "runtime.local.setup",
            workspace=str(self._workspace),
        )
        if self._settings.agent.enable_browser:
            from browser_agent_teams.runtime.browser.driver import (
                BrowserDriver,
            )

            self._browser = BrowserDriver()
            await self._browser.start()

    async def teardown(self) -> None:
        """Stop browser and clean up."""
        if self._browser:
            await self._browser.stop()
            self._browser = None
        log.info("runtime.local.teardown")

    async def run_shell(
        self, action: ShellAction
    ) -> ShellOutputObservation | ErrorObservation:
        timeout = action.timeout or self._timeout
        workdir = action.workdir or str(self._workspace)
        log.debug(
            "runtime.shell.run",
            command=action.command[:80],
            workdir=workdir,
        )
        try:
            proc = await asyncio.create_subprocess_shell(
                action.command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=workdir,
            )
            try:
                stdout_b, stderr_b = await asyncio.wait_for(
                    proc.communicate(), timeout=timeout
                )
            except TimeoutError as exc:
                proc.kill()
                raise CommandTimeoutError(action.command, timeout) from exc

            stdout = stdout_b.decode(errors="replace")
            stderr = stderr_b.decode(errors="replace")
            code = proc.returncode or 0
            log.debug(
                "runtime.shell.done",
                exit_code=code,
                stdout_len=len(stdout),
            )
            return ShellOutputObservation(
                stdout=stdout,
                stderr=stderr,
                exit_code=code,
                command=action.command,
                success=code == 0,
                error_message=stderr if code != 0 else "",
            )
        except CommandTimeoutError as exc:
            return ErrorObservation(
                error_type="CommandTimeoutError",
                details=str(exc),
            )
        except Exception as exc:
            log.error("runtime.shell.error", exc_info=True)
            return ErrorObservation(
                error_type=type(exc).__name__,
                details=str(exc),
            )

    async def run_python(
        self, action: PythonAction
    ) -> PythonOutputObservation | ErrorObservation:
        """Execute Python by writing a temp file and running it."""
        import tempfile

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False,
            dir=self._workspace,
        ) as f:
            f.write(action.code)
            tmp_path = f.name

        shell = ShellAction(
            command=f"{sys.executable} {tmp_path}",
            timeout=(action.timeout if hasattr(action, "timeout") else None),
        )
        result = await self.run_shell(shell)

        with contextlib.suppress(OSError):
            Path(tmp_path).unlink(missing_ok=True)

        if isinstance(result, ErrorObservation):
            return PythonOutputObservation(
                output=result.details,
                traceback=result.details,
                success=False,
                error_message=result.details,
            )
        return PythonOutputObservation(
            output=result.stdout + result.stderr,
            traceback=(result.stderr if result.exit_code != 0 else ""),
            success=result.exit_code == 0,
            error_message=(result.stderr if result.exit_code != 0 else ""),
        )

    async def browse(
        self, action: BrowseAction
    ) -> PageContentObservation | ErrorObservation:
        if not self._browser:
            return ErrorObservation(
                error_type="RuntimeError",
                details="Browser not enabled in settings.",
            )
        return await self._browser.navigate(action)  # type: ignore[no-any-return]

    async def interact(
        self, action: InteractAction
    ) -> PageContentObservation | ErrorObservation:
        if not self._browser:
            return ErrorObservation(
                error_type="RuntimeError",
                details="Browser not enabled in settings.",
            )
        return await self._browser.interact(action)  # type: ignore[no-any-return]

    async def search_web(
        self, action: SearchWebAction
    ) -> SearchResultObservation | ErrorObservation:
        try:
            from tavily import TavilyClient

            api_key = os.environ.get("TAVILY_API_KEY", "")
            if not api_key:
                return ErrorObservation(
                    error_type="ConfigurationError",
                    details=("TAVILY_API_KEY environment variable not set."),
                )
            client = TavilyClient(api_key=api_key)
            raw = client.search(
                query=action.query,
                max_results=action.max_results,
            )
            entries = [
                SearchResultEntry(
                    title=r.get("title", ""),
                    url=r.get("url", ""),
                    snippet=r.get("content", ""),
                    score=r.get("score", 0.0),
                )
                for r in raw.get("results", [])
            ]
            return SearchResultObservation(query=action.query, results=entries)
        except Exception as exc:
            log.error("runtime.search.error", exc_info=True)
            return ErrorObservation(
                error_type=type(exc).__name__,
                details=str(exc),
            )

    def _resolve_path(self, path: str) -> Path:
        """Resolve *path* relative to workspace; block traversal."""
        p = Path(path)
        if not p.is_absolute():
            p = self._workspace / p
        resolved = p.resolve()
        if not str(resolved).startswith(str(self._workspace)):
            raise PermissionError(f"Path {path!r} escapes workspace.")
        return resolved

    async def read_file(
        self, action: ReadFileAction
    ) -> FileContentObservation | ErrorObservation:
        try:
            path = self._resolve_path(action.path)
            lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
            total = len(lines)
            start = action.start_line - 1
            end = action.end_line if action.end_line else total
            content = "".join(lines[start:end])
            return FileContentObservation(
                path=str(path),
                content=content,
                total_lines=total,
                start_line=action.start_line,
                end_line=min(end, total),
            )
        except PermissionError as exc:
            return ErrorObservation(
                error_type="PermissionError", details=str(exc)
            )
        except FileNotFoundError as exc:
            return ErrorObservation(
                error_type="FileNotFoundError", details=str(exc)
            )
        except Exception as exc:
            return ErrorObservation(
                error_type=type(exc).__name__, details=str(exc)
            )

    async def write_file(
        self, action: WriteFileAction
    ) -> FileWrittenObservation | ErrorObservation:
        try:
            path = self._resolve_path(action.path)
            if action.create_dirs:
                path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(action.content, encoding="utf-8")
            return FileWrittenObservation(
                path=str(path),
                bytes_written=len(action.content.encode()),
            )
        except PermissionError as exc:
            return ErrorObservation(
                error_type="PermissionError", details=str(exc)
            )
        except Exception as exc:
            return ErrorObservation(
                error_type=type(exc).__name__, details=str(exc)
            )

    async def edit_file(
        self, action: EditFileAction
    ) -> FileWrittenObservation | ErrorObservation:
        try:
            path = self._resolve_path(action.path)
            original = path.read_text(encoding="utf-8")
            count = original.count(action.old_content)
            if count == 0:
                return ErrorObservation(
                    error_type="ValueError",
                    details=(f"old_content not found in {action.path}"),
                )
            if count > 1:
                return ErrorObservation(
                    error_type="ValueError",
                    details=(
                        f"old_content appears {count} times; must be unique."
                    ),
                )
            updated = original.replace(
                action.old_content, action.new_content, 1
            )
            path.write_text(updated, encoding="utf-8")
            return FileWrittenObservation(
                path=str(path),
                bytes_written=len(updated.encode()),
            )
        except PermissionError as exc:
            return ErrorObservation(
                error_type="PermissionError", details=str(exc)
            )
        except Exception as exc:
            return ErrorObservation(
                error_type=type(exc).__name__, details=str(exc)
            )
