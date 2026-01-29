"""Unit tests for session state management."""

from __future__ import annotations

from browser_agent_teams.actions.shell import ShellAction
from browser_agent_teams.context.session import (
    CostMetrics,
    SessionState,
    TaskStatus,
)
from browser_agent_teams.observations.shell import ShellOutputObservation


class TestCostMetrics:
    def test_add_accumulates(self) -> None:
        m = CostMetrics()
        m.add(prompt=100, completion=50, cost=0.01)
        m.add(prompt=200, completion=100, cost=0.02)
        assert m.prompt_tokens == 300
        assert m.completion_tokens == 150
        assert m.total_tokens == 450
        assert abs(m.cost_usd - 0.03) < 1e-9
        assert m.num_llm_calls == 2


class TestSessionState:
    def test_initial_status(self) -> None:
        s = SessionState(task="test", agent_name="CodeExecutor")
        assert s.status == TaskStatus.PENDING
        assert s.iteration == 0

    def test_mark_running(self) -> None:
        s = SessionState(task="t", agent_name="A")
        s.mark_running()
        assert s.status == TaskStatus.RUNNING

    def test_mark_finished(self) -> None:
        s = SessionState(task="t", agent_name="A")
        s.mark_finished("Done!")
        assert s.status == TaskStatus.FINISHED
        assert s.final_response == "Done!"

    def test_mark_error(self) -> None:
        s = SessionState(task="t", agent_name="A")
        s.mark_error("Something went wrong")
        assert s.status == TaskStatus.ERROR

    def test_record_action(self) -> None:
        s = SessionState(task="t", agent_name="A")
        action = ShellAction(command="ls")
        record = s.record(action)
        assert record.sequence == 0
        assert len(s.events) == 1

    def test_record_action_with_obs(self) -> None:
        s = SessionState(task="t", agent_name="A")
        action = ShellAction(command="ls")
        obs = ShellOutputObservation(stdout="file.txt\n")
        s.record(action, obs)
        assert s.events[0].observation is not None

    def test_session_id_unique(self) -> None:
        s1 = SessionState(task="t", agent_name="A")
        s2 = SessionState(task="t", agent_name="A")
        assert s1.session_id != s2.session_id

    def test_serialization_round_trip(self) -> None:
        s = SessionState(task="do stuff", agent_name="CodeExecutor")
        s.mark_running()
        json_str = s.model_dump_json()
        restored = SessionState.model_validate_json(json_str)
        assert restored.session_id == s.session_id
        assert restored.status == s.status
