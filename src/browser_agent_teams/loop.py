"""
Main agent execution loop.

:class:`AgentSession` is the primary entry point for running agents
programmatically. It manages the full lifecycle: runtime setup,
condenser selection, agent dispatch, delegation, and session storage.

Usage::

    from browser_agent_teams import AgentSession, Settings

    settings = Settings(...)
    async with AgentSession(settings=settings) as session:
        result = await session.run("Summarise the Python docs homepage")
        print(result.final_response)
"""

from __future__ import annotations

import uuid
from typing import Any

from browser_agent_teams.actions.control import (
    DelegateAction,
    FinishAction,
    MessageAction,
    PauseAction,
)
from browser_agent_teams.config.settings import (
    CondensationStrategy,
    RuntimeBackend,
    Settings,
)
from browser_agent_teams.context.condensers import (
    NoOpCondenser,
    SummarizingCondenser,
    WindowCondenser,
)
from browser_agent_teams.context.condensers.base import Condenser
from browser_agent_teams.context.history import EventHistory
from browser_agent_teams.context.session import (
    SessionState,
    TaskStatus,
)
from browser_agent_teams.exceptions import (
    AgentBudgetExceededError,
    AgentMaxIterationsError,
    AgentStuckError,
)
from browser_agent_teams.llm.client import LLMClient
from browser_agent_teams.logging_setup import get_logger
from browser_agent_teams.runtime.base import Runtime

log = get_logger(__name__)

_STUCK_THRESHOLD = 5  # Repeated identical actions before abort


class RunResult:
    """Result returned by :meth:`AgentSession.run`.

    Attributes:
        session_id: Unique ID of the completed run.
        final_response: Agent's concluding answer.
        success: Whether the task completed successfully.
        iterations: Total agent steps taken.
        cost_usd: Total LLM cost in USD.
    """

    def __init__(self, state: SessionState) -> None:
        self._state = state

    @property
    def session_id(self) -> str:
        return self._state.session_id

    @property
    def final_response(self) -> str:
        return self._state.final_response

    @property
    def success(self) -> bool:
        return self._state.status == TaskStatus.FINISHED

    @property
    def iterations(self) -> int:
        return self._state.iteration

    @property
    def cost_usd(self) -> float:
        return self._state.metrics.cost_usd

    @property
    def session_state(self) -> SessionState:
        return self._state


class AgentSession:
    """Async context manager that orchestrates a complete agent run.

    Args:
        settings: Application configuration.
        session_id: Optional fixed session ID (generated if omitted).
    """

    def __init__(
        self,
        settings: Settings,
        session_id: str | None = None,
    ) -> None:
        self._settings = settings
        self._session_id = session_id or str(uuid.uuid4())
        self._runtime: Runtime | None = None
        self._llm: LLMClient | None = None

    async def __aenter__(self) -> AgentSession:
        from browser_agent_teams.llm.client import LLMClient
        from browser_agent_teams.runtime.docker_rt import (
            DockerRuntime,
        )
        from browser_agent_teams.runtime.local import LocalRuntime

        self._llm = LLMClient(self._settings.llm)
        if self._settings.runtime.backend == RuntimeBackend.DOCKER:
            self._runtime = DockerRuntime(self._settings)
        else:
            self._runtime = LocalRuntime(self._settings)

        await self._runtime.setup()
        return self

    async def __aexit__(
        self,
        exc_type: type | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        if self._runtime:
            await self._runtime.teardown()

    def _build_condenser(self) -> Condenser:
        strategy = self._settings.agent.condensation_strategy
        if strategy == CondensationStrategy.SUMMARIZE:
            assert self._llm is not None
            return SummarizingCondenser(
                llm=self._llm,
                keep_recent=(self._settings.agent.condensation_window),
            )
        if strategy == CondensationStrategy.WINDOW:
            return WindowCondenser(
                window_size=(self._settings.agent.condensation_window)
            )
        return NoOpCondenser()

    async def run(
        self,
        task: str,
        agent_name: str | None = None,
    ) -> RunResult:
        """Execute *task* using the configured agent.

        Args:
            task: Natural-language task description.
            agent_name: Override the default agent type.

        Returns:
            :class:`RunResult` with the agent's final response.
        """
        assert self._llm is not None
        assert self._runtime is not None

        name = agent_name or self._settings.agent.default_agent
        from browser_agent_teams.agents import AgentRegistry

        agent = AgentRegistry.create(
            name, llm=self._llm, settings=self._settings
        )

        state = SessionState(
            session_id=self._session_id,
            task=task,
            agent_name=name,
        )
        state.mark_running()
        history = EventHistory(condenser=self._build_condenser())

        log.info(
            "session.run.start",
            session_id=self._session_id,
            agent=name,
            task=task[:80],
        )

        last_action_repr: str = ""
        repeated_count: int = 0
        max_iter = self._settings.agent.max_iterations
        budget = self._settings.agent.max_budget_usd

        try:
            for iteration in range(max_iter):
                state.iteration = iteration + 1

                # Budget check
                if budget > 0 and self._llm.total_usage.cost_usd >= budget:
                    raise AgentBudgetExceededError(
                        f"Budget ${budget} exceeded at "
                        f"${self._llm.total_usage.cost_usd:.4f}"
                    )

                action = await agent.step(task, history)
                action_repr = repr(action)

                # Stuck detection
                if action_repr == last_action_repr:
                    repeated_count += 1
                    if repeated_count >= _STUCK_THRESHOLD:
                        raise AgentStuckError(
                            f"Agent repeated action {_STUCK_THRESHOLD}x"
                        )
                else:
                    repeated_count = 0
                last_action_repr = action_repr

                log.info(
                    "session.step",
                    iteration=iteration + 1,
                    action=action.kind,
                    session_id=self._session_id,
                )

                # Control-flow actions — no runtime execution
                if isinstance(action, FinishAction):
                    state.mark_finished(action.response)
                    history.append(action)
                    state.record(action)
                    self._save_trajectory(state)
                    log.info(
                        "session.finished",
                        session_id=self._session_id,
                        iterations=state.iteration,
                    )
                    return RunResult(state)

                if isinstance(action, PauseAction):
                    state.status = TaskStatus.PAUSED
                    history.append(action)
                    state.record(action)
                    log.info(
                        "session.paused",
                        reason=action.reason,
                    )
                    return RunResult(state)

                if isinstance(action, MessageAction):
                    if not action.expect_reply:
                        history.append(action)
                        state.record(action)
                        continue
                    state.status = TaskStatus.PAUSED
                    history.append(action)
                    state.record(action)
                    return RunResult(state)

                if isinstance(action, DelegateAction):
                    obs = await self._handle_delegation(action, state)
                    history.append(action, obs)
                    state.record(action, obs)
                    # Sync cost metrics after delegation
                    usage = self._llm.total_usage
                    state.metrics.cost_usd = usage.cost_usd
                    state.metrics.total_tokens = usage.total_tokens
                    continue

                # Regular action — execute via runtime
                obs = await self._runtime.execute(
                    action  # type: ignore[arg-type]
                )
                history.append(action, obs)
                state.record(action, obs)

                # Update metrics after each step
                usage = self._llm.total_usage
                state.metrics.cost_usd = usage.cost_usd
                state.metrics.total_tokens = usage.total_tokens

            # Exhausted iterations
            raise AgentMaxIterationsError(
                f"Max iterations ({max_iter}) reached."
            )

        except (
            AgentBudgetExceededError,
            AgentMaxIterationsError,
            AgentStuckError,
        ) as exc:
            state.mark_error(str(exc))
            log.warning(
                "session.terminated",
                reason=str(exc),
                session_id=self._session_id,
            )
        except Exception as exc:
            state.mark_error(str(exc))
            log.error(
                "session.error",
                exc_info=True,
                session_id=self._session_id,
            )

        self._save_trajectory(state)
        return RunResult(state)

    async def _handle_delegation(
        self,
        action: DelegateAction,
        parent_state: SessionState,
    ) -> Any:
        """Run a child AgentSession for a delegated sub-task."""
        from browser_agent_teams.observations.status import (
            DelegateResultObservation,
        )

        sub_session_id = str(uuid.uuid4())
        log.info(
            "session.delegate.start",
            agent=action.agent_name,
            task=action.task[:60],
            sub_session_id=sub_session_id,
        )

        child_settings = self._settings.model_copy(deep=True)
        child_settings.agent.default_agent = action.agent_name
        child_settings.agent.max_iterations = max(
            20,
            self._settings.agent.max_iterations // 4,
        )

        async with AgentSession(
            settings=child_settings,
            session_id=sub_session_id,
        ) as child:
            result = await child.run(
                task=action.task,
                agent_name=action.agent_name,
            )

        log.info(
            "session.delegate.done",
            sub_session_id=sub_session_id,
            success=result.success,
        )
        return DelegateResultObservation(
            agent_name=action.agent_name,
            result=result.final_response,
            sub_session_id=sub_session_id,
            success=result.success,
        )

    def _save_trajectory(self, state: SessionState) -> None:
        """Persist event trajectory to disk if configured."""
        if not self._settings.trajectory_path:
            return
        traj_dir = self._settings.trajectory_path
        traj_dir.mkdir(parents=True, exist_ok=True)
        path = traj_dir / f"{state.session_id}.json"
        path.write_text(state.model_dump_json(indent=2))
        log.debug("trajectory.saved", path=str(path))
