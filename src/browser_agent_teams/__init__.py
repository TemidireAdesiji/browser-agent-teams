"""
BrowserAgentTeams — Multi-agent AI framework with browser automation
and sandboxed code execution capabilities.

Quickstart::

    from browser_agent_teams import AgentSession, Settings

    settings = Settings(llm_model="gpt-4o", llm_api_key="sk-...")
    async with AgentSession(settings=settings) as session:
        result = await session.run("Search for Python 3.12 release notes")
        print(result.final_response)
"""

from browser_agent_teams.config.settings import Settings
from browser_agent_teams.loop import AgentSession

__all__ = ["AgentSession", "Settings"]
__version__ = "0.1.0"
