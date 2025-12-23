"""Abstract session storage interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from browser_agent_teams.context.session import SessionState


class SessionStore(ABC):
    """Persistence backend for
    :class:`~context.session.SessionState`.

    All methods are async to support both local and remote backends.
    """

    @abstractmethod
    async def save(self, state: SessionState) -> None:
        """Persist *state* to storage.

        Args:
            state: Session state to save.
        """

    @abstractmethod
    async def load(self, session_id: str) -> SessionState:
        """Retrieve a session by ID.

        Args:
            session_id: ID of the session to load.

        Returns:
            Persisted :class:`SessionState`.

        Raises:
            SessionNotFoundError: If the session does not exist.
        """

    @abstractmethod
    async def delete(self, session_id: str) -> None:
        """Remove a session from storage.

        Args:
            session_id: ID of the session to delete.
        """

    @abstractmethod
    async def list_sessions(self) -> list[str]:
        """Return all session IDs in this store."""
