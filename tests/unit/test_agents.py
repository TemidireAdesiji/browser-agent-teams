"""Unit tests for agent implementations."""

from __future__ import annotations

import pytest

from browser_agent_teams.actions.control import (
    DelegateAction,
    FinishAction,
)
from browser_agent_teams.actions.navigation import (
    BrowseAction,
    SearchWebAction,
)
from browser_agent_teams.actions.shell import ShellAction
from browser_agent_teams.agents.base import AgentRegistry
from browser_agent_teams.agents.code_executor import (
    CodeExecutorAgent,
    _parse_action,
)
from browser_agent_teams.agents.coordinator import (
    _parse_coordinator_action,
)
from browser_agent_teams.agents.web_navigator import (
    _parse_nav_action,
)
from browser_agent_teams.config.settings import Settings
from browser_agent_teams.context.condensers.noop import NoOpCondenser
from browser_agent_teams.context.history import EventHistory
from browser_agent_teams.llm.client import (
    LLMClient,
)


class TestAgentRegistry:
    def test_registered_agents(self) -> None:
        available = AgentRegistry.available()
        assert "CodeExecutor" in available
        assert "WebNavigator" in available
        assert "Coordinator" in available

    def test_create_unknown_raises(
        self,
        mock_llm: LLMClient,
        base_settings: Settings,
    ) -> None:
        from browser_agent_teams.exceptions import UnknownAgentError

        with pytest.raises(UnknownAgentError):
            AgentRegistry.create(
                "NonExistent",
                llm=mock_llm,
                settings=base_settings,
            )

    def test_create_code_executor(
        self,
        mock_llm: LLMClient,
        base_settings: Settings,
    ) -> None:
        agent = AgentRegistry.create(
            "CodeExecutor",
            llm=mock_llm,
            settings=base_settings,
        )
        assert isinstance(agent, CodeExecutorAgent)


class TestParseAction:
    def test_parse_shell(self) -> None:
        text = '```action\n{"kind": "shell", "command": "ls"}\n```'
        action = _parse_action(text)
        assert isinstance(action, ShellAction)
        assert action.command == "ls"

    def test_parse_finish(self) -> None:
        text = '```action\n{"kind": "finish", "response": "done"}\n```'
        action = _parse_action(text)
        assert isinstance(action, FinishAction)
        assert action.response == "done"

    def test_no_action_block_returns_finish(self) -> None:
        action = _parse_action("I'm done with the task.")
        assert isinstance(action, FinishAction)

    def test_unknown_kind_returns_finish(self) -> None:
        text = '```action\n{"kind": "unknown_kind"}\n```'
        action = _parse_action(text)
        assert isinstance(action, FinishAction)


class TestParseNavAction:
    def test_parse_browse(self) -> None:
        text = (
            '```action\n{"kind": "browse", "url": "https://example.com"}\n```'
        )
        action = _parse_nav_action(text)
        assert isinstance(action, BrowseAction)

    def test_parse_search(self) -> None:
        text = '```action\n{"kind": "search_web", "query": "Python docs"}\n```'
        action = _parse_nav_action(text)
        assert isinstance(action, SearchWebAction)


class TestParseCoordinatorAction:
    def test_parse_delegate(self) -> None:
        text = (
            '```action\n{"kind": "delegate", '
            '"agent_name": "WebNavigator", '
            '"task": "Find docs"}\n```'
        )
        action = _parse_coordinator_action(text)
        assert isinstance(action, DelegateAction)
        assert action.agent_name == "WebNavigator"


class TestCodeExecutorAgent:
    @pytest.mark.asyncio
    async def test_step_calls_llm(
        self,
        mock_llm: LLMClient,
        base_settings: Settings,
    ) -> None:
        agent = CodeExecutorAgent(llm=mock_llm, settings=base_settings)
        history = EventHistory(condenser=NoOpCondenser())
        action = await agent.step("do something", history)
        assert isinstance(action, FinishAction)
        mock_llm.complete.assert_called_once()  # type: ignore[attr-defined]
