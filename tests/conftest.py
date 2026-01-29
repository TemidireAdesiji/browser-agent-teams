"""Shared pytest fixtures for BrowserAgentTeams tests."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from browser_agent_teams.config.settings import (
    AgentSettings,
    CondensationStrategy,
    LLMSettings,
    RuntimeBackend,
    RuntimeSettings,
    Settings,
    StorageSettings,
)
from browser_agent_teams.context.condensers.noop import NoOpCondenser
from browser_agent_teams.context.history import EventHistory
from browser_agent_teams.context.session import SessionState
from browser_agent_teams.llm.client import LLMClient, LLMResponse, LLMUsage


@pytest.fixture
def tmp_workspace(tmp_path: Path) -> Path:
    ws = tmp_path / "workspace"
    ws.mkdir()
    return ws


@pytest.fixture
def base_settings(tmp_workspace: Path, tmp_path: Path) -> Settings:
    return Settings(
        debug=True,
        workspace_path=tmp_workspace,
        llm=LLMSettings(
            model="gpt-4o-mini",
            api_key=None,
            temperature=0.0,
        ),
        agent=AgentSettings(
            default_agent="CodeExecutor",
            max_iterations=5,
            condensation_strategy=CondensationStrategy.NOOP,
        ),
        runtime=RuntimeSettings(
            backend=RuntimeBackend.LOCAL,
        ),
        storage=StorageSettings(
            root_path=tmp_path / "sessions",
        ),
    )


@pytest.fixture
def mock_llm_response() -> LLMResponse:
    return LLMResponse(
        content=(
            "```action\n"
            '{"kind": "finish", "response": "done", "success": true}\n'
            "```"
        ),
        usage=LLMUsage(
            prompt_tokens=100,
            completion_tokens=20,
            total_tokens=120,
            cost_usd=0.001,
        ),
        model="gpt-4o-mini",
        finish_reason="stop",
    )


@pytest.fixture
def mock_llm(mock_llm_response: LLMResponse) -> LLMClient:
    llm = MagicMock(spec=LLMClient)
    llm.complete = AsyncMock(return_value=mock_llm_response)
    llm.model = "gpt-4o-mini"
    llm.total_usage = LLMUsage()
    return llm


@pytest.fixture
def event_history() -> EventHistory:
    return EventHistory(condenser=NoOpCondenser())


@pytest.fixture
def sample_session(base_settings: Settings) -> SessionState:
    return SessionState(
        task="Write a hello world script",
        agent_name="CodeExecutor",
    )
