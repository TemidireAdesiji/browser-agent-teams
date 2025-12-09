"""No-op condenser: passes full history unchanged."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from browser_agent_teams.context.condensers.base import Condenser
from browser_agent_teams.llm.client import Message, Role

if TYPE_CHECKING:
    from browser_agent_teams.context.history import HistoryEntry


class NoOpCondenser(Condenser):
    """Returns the complete event history as messages.

    Suitable for short sessions where the full context fits within
    the model's context window.
    """

    def condense(self, entries: list[HistoryEntry]) -> list[Message]:
        messages: list[Message] = []
        for entry in entries:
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
