"""Unit tests for the local runtime."""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest

from browser_agent_teams.actions.filesystem import (
    EditFileAction,
    ReadFileAction,
    WriteFileAction,
)
from browser_agent_teams.actions.shell import ShellAction
from browser_agent_teams.config.settings import Settings
from browser_agent_teams.observations.error import ErrorObservation
from browser_agent_teams.observations.filesystem import (
    FileContentObservation,
    FileWrittenObservation,
)
from browser_agent_teams.observations.shell import ShellOutputObservation
from browser_agent_teams.runtime.local import LocalRuntime


@pytest.fixture
def runtime(base_settings: Settings) -> LocalRuntime:
    return LocalRuntime(base_settings)


@pytest.fixture
async def started_runtime(
    runtime: LocalRuntime,
) -> AsyncGenerator[LocalRuntime, None]:
    runtime._settings.agent.enable_browser = False
    await runtime.setup()
    yield runtime
    await runtime.teardown()


class TestLocalRuntimeShell:
    @pytest.mark.asyncio
    async def test_echo_command(self, started_runtime: LocalRuntime) -> None:
        obs = await started_runtime.run_shell(
            ShellAction(command="echo hello")
        )
        assert isinstance(obs, ShellOutputObservation)
        assert "hello" in obs.stdout
        assert obs.exit_code == 0
        assert obs.success is True

    @pytest.mark.asyncio
    async def test_failing_command(
        self, started_runtime: LocalRuntime
    ) -> None:
        obs = await started_runtime.run_shell(ShellAction(command="exit 1"))
        assert isinstance(obs, ShellOutputObservation)
        assert obs.exit_code == 1
        assert obs.success is False


class TestLocalRuntimeFiles:
    @pytest.mark.asyncio
    async def test_write_and_read(self, started_runtime: LocalRuntime) -> None:
        write_obs = await started_runtime.write_file(
            WriteFileAction(path="test.txt", content="hello world")
        )
        assert isinstance(write_obs, FileWrittenObservation)
        assert write_obs.bytes_written > 0

        read_obs = await started_runtime.read_file(
            ReadFileAction(path="test.txt")
        )
        assert isinstance(read_obs, FileContentObservation)
        assert "hello world" in read_obs.content

    @pytest.mark.asyncio
    async def test_read_missing_file_returns_error(
        self, started_runtime: LocalRuntime
    ) -> None:
        obs = await started_runtime.read_file(
            ReadFileAction(path="does_not_exist.txt")
        )
        assert isinstance(obs, ErrorObservation)
        assert obs.success is False

    @pytest.mark.asyncio
    async def test_edit_file(self, started_runtime: LocalRuntime) -> None:
        await started_runtime.write_file(
            WriteFileAction(path="edit.py", content="x = 1\ny = 2\n")
        )
        obs = await started_runtime.edit_file(
            EditFileAction(
                path="edit.py",
                old_content="x = 1",
                new_content="x = 99",
            )
        )
        assert isinstance(obs, FileWrittenObservation)

        read = await started_runtime.read_file(ReadFileAction(path="edit.py"))
        assert isinstance(read, FileContentObservation)
        assert "x = 99" in read.content

    @pytest.mark.asyncio
    async def test_edit_file_missing_content_returns_error(
        self, started_runtime: LocalRuntime
    ) -> None:
        await started_runtime.write_file(
            WriteFileAction(path="f.py", content="a = 1")
        )
        obs = await started_runtime.edit_file(
            EditFileAction(
                path="f.py",
                old_content="b = 2",
                new_content="b = 3",
            )
        )
        assert isinstance(obs, ErrorObservation)

    @pytest.mark.asyncio
    async def test_path_traversal_blocked(
        self, started_runtime: LocalRuntime
    ) -> None:
        obs = await started_runtime.read_file(
            ReadFileAction(path="../../etc/passwd")
        )
        assert isinstance(obs, ErrorObservation)
