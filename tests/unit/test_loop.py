"""Unit tests for the AgentSession execution loop.

The loop uses deferred imports inside __aenter__, so we patch
at the source module level, not at browser_agent_teams.loop.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from browser_agent_teams.actions.control import FinishAction, PauseAction
from browser_agent_teams.config.settings import (
    AgentSettings,
    CondensationStrategy,
    LLMSettings,
    RuntimeBackend,
    RuntimeSettings,
    Settings,
    StorageSettings,
)
from browser_agent_teams.context.session import TaskStatus
from browser_agent_teams.loop import AgentSession, RunResult
from browser_agent_teams.observations.shell import ShellOutputObservation


def _settings(tmp_path: Path, max_iter: int = 10) -> Settings:
    return Settings(
        debug=True,
        workspace_path=tmp_path / "ws",
        llm=LLMSettings(model="gpt-4o-mini"),
        agent=AgentSettings(
            default_agent="CodeExecutor",
            max_iterations=max_iter,
            condensation_strategy=CondensationStrategy.NOOP,
        ),
        runtime=RuntimeSettings(backend=RuntimeBackend.LOCAL),
        storage=StorageSettings(root_path=tmp_path / "sessions"),
    )


def _mock_runtime() -> MagicMock:
    """Build an AsyncMock runtime that does nothing."""
    rt = MagicMock()
    rt.setup = AsyncMock()
    rt.teardown = AsyncMock()
    rt.execute = AsyncMock(return_value=ShellOutputObservation(stdout="ok"))
    return rt


@pytest.mark.asyncio
async def test_run_finishes_on_finish_action(
    tmp_path: Path,
) -> None:
    """Agent that immediately returns FinishAction completes."""
    settings = _settings(tmp_path)
    finish = FinishAction(response="Task done!", success=True)

    with (
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.setup",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.teardown",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.agents.code_executor.CodeExecutorAgent.step",
            new_callable=AsyncMock,
            return_value=finish,
        ),
    ):
        async with AgentSession(settings=settings) as session:
            result = await session.run("Write hello world")

    assert result.success is True
    assert result.final_response == "Task done!"
    assert result.iterations == 1


@pytest.mark.asyncio
async def test_run_returns_paused_on_pause_action(
    tmp_path: Path,
) -> None:
    """Agent that emits PauseAction leaves session in PAUSED state."""
    settings = _settings(tmp_path)
    pause = PauseAction(reason="Needs input")

    with (
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.setup",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.teardown",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.agents.code_executor.CodeExecutorAgent.step",
            new_callable=AsyncMock,
            return_value=pause,
        ),
    ):
        async with AgentSession(settings=settings) as session:
            result = await session.run("Do something")

    assert result.session_state.status == TaskStatus.PAUSED


@pytest.mark.asyncio
async def test_run_executes_shell_action_via_runtime(
    tmp_path: Path,
) -> None:
    """Shell action is dispatched to runtime.execute(), then finishes."""
    from browser_agent_teams.actions.shell import ShellAction

    settings = _settings(tmp_path)
    shell = ShellAction(command="echo hi")
    finish = FinishAction(response="done after shell")

    with (
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.setup",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.teardown",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.run_shell",
            new_callable=AsyncMock,
            return_value=ShellOutputObservation(stdout="hi\n"),
        ) as mock_shell,
        patch(
            "browser_agent_teams.agents.code_executor.CodeExecutorAgent.step",
            new_callable=AsyncMock,
            side_effect=[shell, finish],
        ),
    ):
        async with AgentSession(settings=settings) as session:
            result = await session.run("echo something")

    assert result.success is True
    mock_shell.assert_called_once()


@pytest.mark.asyncio
async def test_run_stops_at_max_iterations(
    tmp_path: Path,
) -> None:
    """Agent that never finishes terminates with ERROR at max_iterations."""
    from browser_agent_teams.actions.shell import ShellAction

    settings = _settings(tmp_path, max_iter=3)
    # Each call returns a different command to avoid stuck detection
    actions = [ShellAction(command=f"echo {i}") for i in range(20)]

    with (
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.setup",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.teardown",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.run_shell",
            new_callable=AsyncMock,
            return_value=ShellOutputObservation(stdout="ok"),
        ),
        patch(
            "browser_agent_teams.agents.code_executor.CodeExecutorAgent.step",
            new_callable=AsyncMock,
            side_effect=actions,
        ),
    ):
        async with AgentSession(settings=settings) as session:
            result = await session.run("loop forever")

    assert result.session_state.status == TaskStatus.ERROR
    assert result.session_state.iteration == 3


@pytest.mark.asyncio
async def test_run_stops_on_stuck_agent(tmp_path: Path) -> None:
    """Agent repeating the same action triggers stuck detection."""
    from browser_agent_teams.actions.shell import ShellAction

    settings = _settings(tmp_path, max_iter=20)
    # Always return the same action — triggers stuck detection after 5
    stuck = ShellAction(command="echo stuck")

    with (
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.setup",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.teardown",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.run_shell",
            new_callable=AsyncMock,
            return_value=ShellOutputObservation(stdout="stuck"),
        ),
        patch(
            "browser_agent_teams.agents.code_executor.CodeExecutorAgent.step",
            new_callable=AsyncMock,
            return_value=stuck,
        ),
    ):
        async with AgentSession(settings=settings) as session:
            result = await session.run("stuck task")

    assert result.session_state.status == TaskStatus.ERROR
    assert "repeated" in result.final_response.lower()


@pytest.mark.asyncio
async def test_run_message_no_reply_continues(
    tmp_path: Path,
) -> None:
    """MessageAction with expect_reply=False continues the loop."""
    from browser_agent_teams.actions.control import MessageAction

    settings = _settings(tmp_path)
    msg = MessageAction(content="Starting...", expect_reply=False)
    finish = FinishAction(response="all done")

    with (
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.setup",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.teardown",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.agents.code_executor.CodeExecutorAgent.step",
            new_callable=AsyncMock,
            side_effect=[msg, finish],
        ),
    ):
        async with AgentSession(settings=settings) as session:
            result = await session.run("task")

    assert result.success is True
    assert result.final_response == "all done"


@pytest.mark.asyncio
async def test_trajectory_saved_to_disk(tmp_path: Path) -> None:
    """Trajectory JSON is written when trajectory_path is configured."""
    traj_dir = tmp_path / "trajectories"
    settings = _settings(tmp_path)
    settings = settings.model_copy(update={"trajectory_path": traj_dir})
    finish = FinishAction(response="saved!")

    with (
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.setup",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.runtime.local.LocalRuntime.teardown",
            new_callable=AsyncMock,
        ),
        patch(
            "browser_agent_teams.agents.code_executor.CodeExecutorAgent.step",
            new_callable=AsyncMock,
            return_value=finish,
        ),
    ):
        async with AgentSession(settings=settings) as session:
            await session.run("save this")

    assert traj_dir.exists()
    files = list(traj_dir.glob("*.json"))
    assert len(files) == 1


class TestRunResult:
    def test_success_properties(self) -> None:
        from browser_agent_teams.context.session import SessionState

        state = SessionState(task="t", agent_name="A")
        state.mark_finished("The answer")
        result = RunResult(state)
        assert result.success is True
        assert result.final_response == "The answer"
        assert result.session_id == state.session_id

    def test_error_not_success(self) -> None:
        from browser_agent_teams.context.session import SessionState

        state = SessionState(task="t", agent_name="A")
        state.mark_error("Something failed")
        result = RunResult(state)
        assert result.success is False

    def test_cost_and_iterations(self) -> None:
        from browser_agent_teams.context.session import SessionState

        state = SessionState(task="t", agent_name="A")
        state.iteration = 5
        state.metrics.cost_usd = 0.042
        result = RunResult(state)
        assert result.iterations == 5
        assert abs(result.cost_usd - 0.042) < 1e-9
