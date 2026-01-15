"""
FastAPI application factory for the BrowserAgentTeams server.

Provides REST endpoints for session management and a WebSocket
endpoint for real-time agent interaction.

Usage::

    from browser_agent_teams.server.app import create_app
    from browser_agent_teams.config.settings import Settings

    settings = Settings(...)
    app = create_app(settings)
    # uvicorn browser_agent_teams.server.app:app --port 3000
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from browser_agent_teams.config.settings import Settings
from browser_agent_teams.logging_setup import (
    configure_logging,
    get_logger,
)
from browser_agent_teams.server.routes.health import (
    router as health_router,
)
from browser_agent_teams.server.routes.sessions import (
    router as sessions_router,
)
from browser_agent_teams.server.websocket import (
    router as ws_router,
)

log = get_logger(__name__)


@asynccontextmanager
async def _lifespan(
    app: FastAPI,
) -> AsyncGenerator[None, None]:
    configure_logging(debug=app.state.settings.debug)
    log.info(
        "server.startup",
        model=app.state.settings.llm.model,
        runtime=app.state.settings.runtime.backend,
    )
    yield
    log.info("server.shutdown")


def create_app(
    settings: Settings | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        settings: Configuration to inject. Defaults to
            auto-detected :class:`~config.settings.Settings`.

    Returns:
        Configured :class:`FastAPI` instance.
    """
    resolved = settings or Settings()

    app = FastAPI(
        title="BrowserAgentTeams",
        description=(
            "Multi-agent AI framework with browser automation"
            " and code execution"
        ),
        version="0.1.0",
        lifespan=_lifespan,
    )
    app.state.settings = resolved

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router)
    app.include_router(sessions_router, prefix="/api/v1")
    app.include_router(ws_router)

    return app


# Module-level app instance for uvicorn
app = create_app()
