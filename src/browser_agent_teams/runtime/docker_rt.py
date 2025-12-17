"""Docker-based sandboxed runtime."""

from __future__ import annotations

import asyncio
import uuid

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
from browser_agent_teams.config.settings import Settings
from browser_agent_teams.exceptions import RuntimeStartupError
from browser_agent_teams.logging_setup import get_logger
from browser_agent_teams.observations.base import Observation
from browser_agent_teams.observations.error import ErrorObservation
from browser_agent_teams.runtime.base import Runtime
from browser_agent_teams.runtime.local import LocalRuntime

log = get_logger(__name__)

_CONTAINER_WORKSPACE = "/workspace"


class DockerRuntime(Runtime):
    """Executes shell/Python actions inside a Docker container.

    File and browser operations are delegated to a
    :class:`LocalRuntime` instance that uses the shared workspace
    volume.

    Args:
        settings: Application settings.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._workspace = settings.workspace_path.expanduser().resolve()
        self._container_id: str | None = None
        self._local = LocalRuntime(settings)

    async def setup(self) -> None:
        """Pull image and start sandbox container."""
        try:
            import docker

            client = docker.from_env()
            image = self._settings.runtime.sandbox.container_image
            log.info("docker.setup.starting", image=image)

            self._workspace.mkdir(parents=True, exist_ok=True)
            container = client.containers.run(
                image,
                command="sleep infinity",
                detach=True,
                remove=True,
                volumes={
                    str(self._workspace): {
                        "bind": _CONTAINER_WORKSPACE,
                        "mode": "rw",
                    }
                },
                working_dir=_CONTAINER_WORKSPACE,
                name=f"bat-{uuid.uuid4().hex[:8]}",
                network_mode=(
                    "host"
                    if self._settings.runtime.sandbox.use_host_network
                    else "bridge"
                ),
            )
            self._container_id = container.id
            log.info(
                "docker.setup.done",
                container_id=self._container_id[:12],
            )
            await self._local.setup()
        except Exception as exc:
            raise RuntimeStartupError(
                f"Docker runtime failed to start: {exc}"
            ) from exc

    async def teardown(self) -> None:
        """Stop and remove the sandbox container."""
        await self._local.teardown()
        if self._container_id:
            try:
                import docker

                client = docker.from_env()
                try:
                    c = client.containers.get(self._container_id)
                    c.stop(timeout=5)
                except Exception:
                    pass
                log.info(
                    "docker.teardown",
                    container_id=self._container_id[:12],
                )
            except Exception:
                pass
            self._container_id = None

    async def run_shell(self, action: ShellAction) -> Observation:
        if not self._container_id:
            return ErrorObservation(
                error_type="RuntimeError",
                details="Docker container not running.",
            )
        import docker

        client = docker.from_env()
        container = client.containers.get(self._container_id)
        timeout = action.timeout or (
            self._settings.runtime.sandbox.execution_timeout
        )

        loop = asyncio.get_event_loop()

        def _exec() -> tuple[int, bytes, bytes]:
            result = container.exec_run(
                cmd=["/bin/bash", "-c", action.command],
                workdir=(action.workdir or _CONTAINER_WORKSPACE),
                demux=True,
            )
            code = result.exit_code or 0
            stdout_b, stderr_b = result.output
            return code, (stdout_b or b""), (stderr_b or b"")

        try:
            code, stdout_b, stderr_b = await asyncio.wait_for(
                loop.run_in_executor(None, _exec),
                timeout=timeout,
            )
        except TimeoutError:
            return ErrorObservation(
                error_type="CommandTimeoutError",
                details=(f"Command timed out after {timeout}s"),
            )
        except Exception as exc:
            return ErrorObservation(
                error_type=type(exc).__name__, details=str(exc)
            )

        from browser_agent_teams.observations.shell import (
            ShellOutputObservation,
        )

        stdout = stdout_b.decode(errors="replace")
        stderr = stderr_b.decode(errors="replace")
        return ShellOutputObservation(
            stdout=stdout,
            stderr=stderr,
            exit_code=code,
            command=action.command,
            success=code == 0,
        )

    async def run_python(self, action: PythonAction) -> Observation:
        shell = ShellAction(command=f"python3 -c {action.code!r}")
        return await self.run_shell(shell)

    async def browse(self, action: BrowseAction) -> Observation:
        return await self._local.browse(action)

    async def interact(self, action: InteractAction) -> Observation:
        return await self._local.interact(action)

    async def search_web(self, action: SearchWebAction) -> Observation:
        return await self._local.search_web(action)

    async def read_file(self, action: ReadFileAction) -> Observation:
        return await self._local.read_file(action)

    async def write_file(self, action: WriteFileAction) -> Observation:
        return await self._local.write_file(action)

    async def edit_file(self, action: EditFileAction) -> Observation:
        return await self._local.edit_file(action)
