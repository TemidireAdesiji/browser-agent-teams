"""
Structured logging configuration for BrowserAgentTeams.

Uses structlog with a shared processor pipeline that emits JSON in
production and colourful console output in development mode.

Usage::

    from browser_agent_teams.logging_setup import configure_logging, get_logger

    configure_logging(debug=True)
    log = get_logger(__name__)
    log.info("agent.started", session_id="abc123", agent="WebNavigator")
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog


def configure_logging(*, debug: bool = False) -> None:
    """Configure the shared structlog/stdlib logging pipeline.

    Must be called once at application startup before any log calls.

    Args:
        debug: When ``True`` emit DEBUG-level entries and use a human-
               readable console renderer; otherwise use JSON output.
    """
    level = logging.DEBUG if debug else logging.INFO

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    if debug:
        renderer: Any = structlog.dev.ConsoleRenderer(colors=True)
    else:
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    # Silence noisy third-party libraries
    for lib in ("urllib3", "httpx", "httpcore", "asyncio", "docker"):
        logging.getLogger(lib).setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound logger scoped to *name*.

    Args:
        name: Usually ``__name__`` of the calling module.

    Returns:
        A structlog :class:`BoundLogger` instance.
    """
    return structlog.get_logger(name)  # type: ignore[no-any-return]
