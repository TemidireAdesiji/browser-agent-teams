"""Sliding-window condenser: keeps only the most recent N events."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from browser_agent_teams.context.condensers.base import Condenser
from browser_agent_teams.llm.client import Message, Role

if TYPE_CHECKING:
    from browser_agent_teams.context.history import HistoryEntry


class WindowCondenser(Condenser):
    """Keeps the *window_size* most recent history entries.

    Older entries are silently discarded, with a brief summary note
    prepended so the agent knows history was truncated.

    Args:
        window_size: Maximum number of action/observation pairs to
            keep.
    """

    def __init__(self, window_size: int = 40) -> None:
        if window_size < 1:
            raise ValueError(f"window_size must be >=1, got {window_size}")
        self._window = window_size

    def condense(self, entries: list[HistoryEntry]) -> list[Message]:
        messages: list[Message] = []
        dropped = max(0, len(entries) - self._window)
        visible = entries[-self._window :]

        if dropped:
            messages.append(
                Message(
                    role=Role.USER,
                    content=(
                        f"[{dropped} earlier events omitted to "
                        "fit the context window.]"
                    ),
                )
            )

        for entry in visible:
            action_text = f"Action ({entry.action.kind}):\n" + json.dumps(
                entry.action.model_dump(exclude={"kind"}),
                indent=2,
            )
            messages.append(Message(role=Role.ASSISTANT, content=action_text))
            if entry.observation:
                obs_text = (
                    f"Observation ({entry.observation.kind}):\n"
                    + json.dumps(
                        entry.observation.model_dump(exclude={"kind"}),
                        indent=2,
                    )
                )
                messages.append(Message(role=Role.USER, content=obs_text))
        return messages
