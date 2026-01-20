"""Session management REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from browser_agent_teams.context.session import SessionState
from browser_agent_teams.exceptions import (
    SessionNotFoundError,
)
from browser_agent_teams.storage.filesystem import (
    FilesystemStore,
)

router = APIRouter(tags=["sessions"])


def _get_store(request: Request) -> FilesystemStore:
    settings = request.app.state.settings
    return FilesystemStore(settings.storage.root_path)


class SessionSummary(BaseModel):
    session_id: str
    task: str
    agent_name: str
    status: str
    iteration: int
    cost_usd: float


@router.get(
    "/sessions",
    response_model=list[SessionSummary],
    summary="List all sessions",
)
async def list_sessions(
    request: Request,
) -> list[SessionSummary]:
    """Return a summary of all persisted sessions."""
    store = _get_store(request)
    ids = await store.list_sessions()
    summaries: list[SessionSummary] = []
    for sid in ids:
        try:
            state = await store.load(sid)
            summaries.append(
                SessionSummary(
                    session_id=state.session_id,
                    task=state.task[:100],
                    agent_name=state.agent_name,
                    status=state.status,
                    iteration=state.iteration,
                    cost_usd=state.metrics.cost_usd,
                )
            )
        except Exception:
            pass
    return summaries


@router.get(
    "/sessions/{session_id}",
    response_model=SessionState,
    summary="Get session details",
)
async def get_session(
    session_id: str,
    request: Request,
) -> SessionState:
    """Return full state for *session_id*."""
    store = _get_store(request)
    try:
        return await store.load(session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Not found") from exc


@router.delete(
    "/sessions/{session_id}",
    status_code=204,
    summary="Delete a session",
)
async def delete_session(
    session_id: str,
    request: Request,
) -> None:
    """Delete the session with *session_id*."""
    store = _get_store(request)
    await store.delete(session_id)
