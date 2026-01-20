"""WebSocket endpoint for real-time agent interaction."""

from __future__ import annotations

import contextlib
import json
import uuid
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from browser_agent_teams.config.settings import Settings
from browser_agent_teams.logging_setup import get_logger
from browser_agent_teams.loop import AgentSession, RunResult

router = APIRouter(tags=["websocket"])
log = get_logger(__name__)

_SendFn = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
) -> None:
    """Real-time agent interaction via WebSocket.

    Protocol (JSON messages):

    Client -> Server::

        {"type": "run", "task": "...", "agent": "CodeExecutor"}

    Server -> Client (streaming)::

        {"type": "ack", "session_id": "...", "task": "..."}
        {"type": "finished", "response": "...",
         "success": true, "iterations": N, "cost_usd": 0.0}
        {"type": "error", "message": "..."}
    """
    await websocket.accept()
    settings: Settings = websocket.app.state.settings
    session_id = str(uuid.uuid4())

    log.info(
        "ws.connected",
        session_id=session_id,
        client=str(websocket.client),
    )

    async def send(data: dict[str, Any]) -> None:
        with contextlib.suppress(Exception):
            await websocket.send_text(json.dumps(data))

    try:
        while True:
            raw = await websocket.receive_text()
            msg: dict[str, Any] = json.loads(raw)

            if msg.get("type") != "run":
                await send(
                    {
                        "type": "error",
                        "message": ("Expected {type: 'run', task: '...'}"),
                    }
                )
                continue

            task: str = msg.get("task", "")
            agent_name: str | None = msg.get("agent")

            if not task.strip():
                await send(
                    {
                        "type": "error",
                        "message": "Empty task.",
                    }
                )
                continue

            await send(
                {
                    "type": "ack",
                    "session_id": session_id,
                    "task": task[:80],
                }
            )

            try:
                async with AgentSession(
                    settings=settings,
                    session_id=session_id,
                ) as session:
                    result = await _run_streaming(
                        session=session,
                        task=task,
                        agent_name=agent_name,
                        send=send,
                    )
                await send(
                    {
                        "type": "finished",
                        "response": result.final_response,
                        "success": result.success,
                        "iterations": result.iterations,
                        "cost_usd": result.cost_usd,
                    }
                )
            except Exception as exc:
                log.error(
                    "ws.run.error",
                    exc_info=True,
                    session_id=session_id,
                )
                await send(
                    {
                        "type": "error",
                        "message": str(exc),
                    }
                )

    except WebSocketDisconnect:
        log.info("ws.disconnected", session_id=session_id)
    except Exception:
        log.error("ws.error", exc_info=True)


async def _run_streaming(
    session: AgentSession,
    task: str,
    agent_name: str | None,
    send: _SendFn,
) -> RunResult:
    """Run agent and stream step events via WebSocket.

    Currently runs the agent to completion; real per-step streaming
    would require deeper integration with the agent loop.
    """
    result = await session.run(task, agent_name=agent_name)
    return result
