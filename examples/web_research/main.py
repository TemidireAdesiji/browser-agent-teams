"""
Web Research Example
====================

Demonstrates using the WebNavigator agent to research a topic
and return a structured summary.

Requirements:
    TAVILY_API_KEY and LLM API key must be set in environment.

Run:
    python examples/web_research/main.py
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, "src")


async def main() -> None:
    import browser_agent_teams.agents  # register agents
    from browser_agent_teams.config.settings import (
        AgentSettings,
        LLMSettings,
        Settings,
    )
    from browser_agent_teams.loop import AgentSession

    settings = Settings(
        llm=LLMSettings(
            model=os.environ.get("BAT_MODEL", "gpt-4o"),
        ),
        agent=AgentSettings(
            default_agent="WebNavigator",
            max_iterations=10,
        ),
    )

    task = (
        "Search for the top 3 Python web frameworks in 2024. "
        "For each one, note its key strengths. "
        "Provide a concise comparison table."
    )

    print(f"Task: {task}\n")
    print("Running WebNavigator agent...\n")

    async with AgentSession(settings=settings) as session:
        result = await session.run(
            task, agent_name="WebNavigator"
        )

    print(f"Success: {result.success}")
    print(f"Iterations: {result.iterations}")
    print(f"Cost: ${result.cost_usd:.4f}\n")
    print("=" * 60)
    print(result.final_response)


if __name__ == "__main__":
    asyncio.run(main())
