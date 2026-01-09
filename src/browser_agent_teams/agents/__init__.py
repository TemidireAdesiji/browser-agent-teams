"""Agent implementations for BrowserAgentTeams."""

from browser_agent_teams.agents.base import Agent, AgentRegistry
from browser_agent_teams.agents.code_executor import (
    CodeExecutorAgent,
)
from browser_agent_teams.agents.coordinator import CoordinatorAgent
from browser_agent_teams.agents.web_navigator import (
    WebNavigatorAgent,
)

# Register all built-in agents
AgentRegistry.register("CodeExecutor", CodeExecutorAgent)
AgentRegistry.register("WebNavigator", WebNavigatorAgent)
AgentRegistry.register("Coordinator", CoordinatorAgent)

__all__ = [
    "Agent",
    "AgentRegistry",
    "CodeExecutorAgent",
    "CoordinatorAgent",
    "WebNavigatorAgent",
]
