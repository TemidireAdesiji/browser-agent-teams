"""Filesystem-based session store."""

from __future__ import annotations

import json
from pathlib import Path

from browser_agent_teams.context.session import SessionState
from browser_agent_teams.exceptions import SessionNotFoundError
from browser_agent_teams.logging_setup import get_logger
from browser_agent_teams.storage.base import SessionStore

log = get_logger(__name__)


class FilesystemStore(SessionStore):
    """Persists sessions as JSON files under a root directory.

    Args:
        root: Directory where session JSON files are stored.
            Created automatically if it does not exist.
    """

    def __init__(self, root: Path | str) -> None:
        self._root = Path(root).expanduser().resolve()
        self._root.mkdir(parents=True, exist_ok=True)
        log.debug(
            "storage.filesystem.init",
            root=str(self._root),
        )

    def _path(self, session_id: str) -> Path:
        return self._root / f"{session_id}.json"

    async def save(self, state: SessionState) -> None:
        path = self._path(state.session_id)
        path.write_text(state.model_dump_json(indent=2), encoding="utf-8")
        log.debug(
            "storage.filesystem.saved",
            session_id=state.session_id,
        )

    async def load(self, session_id: str) -> SessionState:
        path = self._path(session_id)
        if not path.exists():
            raise SessionNotFoundError(session_id)
        data = json.loads(path.read_text(encoding="utf-8"))
        return SessionState.model_validate(data)

    async def delete(self, session_id: str) -> None:
        path = self._path(session_id)
        path.unlink(missing_ok=True)
        log.debug(
            "storage.filesystem.deleted",
            session_id=session_id,
        )

    async def list_sessions(self) -> list[str]:
        return [p.stem for p in sorted(self._root.glob("*.json"))]
