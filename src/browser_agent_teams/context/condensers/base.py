"""Abstract condenser interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from browser_agent_teams.context.history import HistoryEntry
    from browser_agent_teams.llm.client import Message


class Condenser(ABC):
    """Strategy interface for history condensation.

    Implementors receive the full event list and return a (possibly
    shorter) list of :class:`~llm.client.Message` objects suitable
    for passing to the LLM.
    """

    @abstractmethod
    def condense(self, entries: list[HistoryEntry]) -> list[Message]:
        """Convert event history to LLM messages.

        Args:
            entries: All recorded history entries in order.

        Returns:
            A list of :class:`Message` objects to send to the LLM.
        """
