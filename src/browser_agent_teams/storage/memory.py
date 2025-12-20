"""In-memory session store (non-persistent, for testing)."""

from __future__ import annotations

from browser_agent_teams.context.session import SessionState
from browser_agent_teams.exceptions import SessionNotFoundError
from browser_agent_teams.storage.base import SessionStore


class MemoryStore(SessionStore):
    """Stores sessions in a Python dict.

    Not thread-safe and not persistent across process restarts.
    Suitable for unit tests and ephemeral usage.
    """

    def __init__(self) -> None:
        self._sessions: dict[str, SessionState] = {}

    async def save(self, state: SessionState) -> None:
        self._sessions[state.session_id] = state

    async def load(self, session_id: str) -> SessionState:
        if session_id not in self._sessions:
            raise SessionNotFoundError(session_id)
        return self._sessions[session_id]

    async def delete(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    async def list_sessions(self) -> list[str]:
        return list(self._sessions.keys())
