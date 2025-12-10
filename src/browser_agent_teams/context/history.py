"""
Event history view used by agents during their step() call.

:class:`EventHistory` provides a read-only, condenser-processed view
of the session's events, formatted as LLM messages.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel

from browser_agent_teams.actions.base import Action
from browser_agent_teams.context.condensers.base import Condenser
from browser_agent_teams.observations.base import Observation

if TYPE_CHECKING:
    from browser_agent_teams.llm.client import Message


class HistoryEntry(BaseModel):
    """An action paired with its resulting observation."""

    action: Action
    observation: Observation | None = None

    model_config = {"arbitrary_types_allowed": True}


class EventHistory:
    """Manages the event log and produces condensed message sequences.

    Args:
        condenser: Strategy for trimming/summarising history.
    """

    def __init__(self, condenser: Condenser) -> None:
        self._entries: list[HistoryEntry] = []
        self._condenser = condenser

    def append(
        self,
        action: Action,
        observation: Observation | None = None,
    ) -> None:
        """Append an action/observation pair."""
        self._entries.append(
            HistoryEntry(action=action, observation=observation)
        )

    def update_last_observation(self, observation: Observation) -> None:
        """Set the observation on the most recent entry."""
        if self._entries:
            last = self._entries[-1]
            self._entries[-1] = HistoryEntry(
                action=last.action, observation=observation
            )

    @property
    def all_entries(self) -> list[HistoryEntry]:
        """All recorded entries in insertion order."""
        return list(self._entries)

    def to_messages(self) -> list[Message]:
        """Return the condensed history as LLM-ready messages."""
        return self._condenser.condense(self._entries)

    def __len__(self) -> int:
        return len(self._entries)
