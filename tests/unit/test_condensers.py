"""Unit tests for history condensers."""

from __future__ import annotations

import pytest

from browser_agent_teams.actions.shell import ShellAction
from browser_agent_teams.context.condensers.noop import NoOpCondenser
from browser_agent_teams.context.condensers.window import (
    WindowCondenser,
)
from browser_agent_teams.context.history import (
    EventHistory,
    HistoryEntry,
)
from browser_agent_teams.llm.client import Role
from browser_agent_teams.observations.shell import ShellOutputObservation


def _make_entry(
    cmd: str = "echo hi",
    stdout: str = "hi",
) -> HistoryEntry:
    return HistoryEntry(
        action=ShellAction(command=cmd),
        observation=ShellOutputObservation(stdout=stdout),
    )


class TestNoOpCondenser:
    def test_empty_history(self) -> None:
        c = NoOpCondenser()
        assert c.condense([]) == []

    def test_single_entry(self) -> None:
        c = NoOpCondenser()
        msgs = c.condense([_make_entry()])
        # Should produce action + observation messages
        assert len(msgs) == 2
        assert msgs[0].role == Role.ASSISTANT
        assert msgs[1].role == Role.USER

    def test_multiple_entries(self) -> None:
        c = NoOpCondenser()
        entries = [_make_entry(f"cmd {i}") for i in range(3)]
        msgs = c.condense(entries)
        assert len(msgs) == 6  # 2 per entry


class TestWindowCondenser:
    def test_invalid_window_size(self) -> None:
        with pytest.raises(ValueError, match="window_size"):
            WindowCondenser(window_size=0)

    def test_within_window(self) -> None:
        c = WindowCondenser(window_size=5)
        entries = [_make_entry() for _ in range(3)]
        msgs = c.condense(entries)
        # No truncation note, 2 msgs per entry
        assert len(msgs) == 6

    def test_exceeds_window_adds_note(self) -> None:
        c = WindowCondenser(window_size=2)
        entries = [_make_entry(f"cmd {i}") for i in range(5)]
        msgs = c.condense(entries)
        # First message should be truncation notice
        assert "omitted" in msgs[0].content.lower()

    def test_window_keeps_most_recent(self) -> None:
        c = WindowCondenser(window_size=2)
        entries = [
            _make_entry(cmd=f"cmd_{i}", stdout=f"out_{i}") for i in range(4)
        ]
        msgs = c.condense(entries)
        combined = " ".join(m.content for m in msgs)
        assert "cmd_2" in combined
        assert "cmd_3" in combined
        # Earlier entries should be absent
        assert "cmd_0" not in combined


class TestEventHistory:
    def test_append_and_len(self) -> None:
        h = EventHistory(condenser=NoOpCondenser())
        assert len(h) == 0
        h.append(ShellAction(command="ls"))
        assert len(h) == 1

    def test_to_messages(self) -> None:
        h = EventHistory(condenser=NoOpCondenser())
        h.append(
            ShellAction(command="ls"),
            ShellOutputObservation(stdout="file.txt"),
        )
        msgs = h.to_messages()
        assert len(msgs) == 2

    def test_update_last_observation(self) -> None:
        h = EventHistory(condenser=NoOpCondenser())
        h.append(ShellAction(command="ls"))
        new_obs = ShellOutputObservation(stdout="updated")
        h.update_last_observation(new_obs)
        assert h.all_entries[-1].observation is not None
        assert (
            h.all_entries[-1].observation.stdout  # type: ignore[attr-defined]
            == "updated"
        )
