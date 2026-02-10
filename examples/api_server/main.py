"""
API Server Example
==================

Starts the BrowserAgentTeams FastAPI server and demonstrates
calling it via HTTP REST and WebSocket.

Run:
    python examples/api_server/main.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, "src")


def main() -> None:
    import uvicorn

    from browser_agent_teams.config.settings import (
        LLMSettings,
        Settings,
    )
    from browser_agent_teams.server.app import create_app

    settings = Settings(
        llm=LLMSettings(
            model=os.environ.get("BAT_MODEL", "gpt-4o"),
        ),
        debug=True,
    )

    app = create_app(settings)

    print(
        "Starting BrowserAgentTeams server on "
        "http://localhost:3000"
    )
    print("REST API: http://localhost:3000/health")
    print("Sessions: http://localhost:3000/api/v1/sessions")
    print("WebSocket: ws://localhost:3000/ws")
    print("API docs: http://localhost:3000/docs\n")

    uvicorn.run(
        app, host="0.0.0.0", port=3000, log_level="info"
    )


if __name__ == "__main__":
    main()
