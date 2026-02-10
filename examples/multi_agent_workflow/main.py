"""
Multi-Agent Workflow Example
=============================

Demonstrates the Coordinator agent delegating tasks to CodeExecutor
and WebNavigator to complete a complex research-and-code task.

Run:
    python examples/multi_agent_workflow/main.py
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, "src")


async def main() -> None:
    import browser_agent_teams.agents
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
            default_agent="Coordinator",
            max_iterations=20,
        ),
    )

    task = (
        "Research the latest Python 3.12 features from the web, "
        "then write a Python script that demonstrates 3 of the most "
        "interesting new features with working examples. "
        "Run the script and confirm it works."
    )

    print(f"Task: {task}\n")
    print("Running Coordinator (multi-agent) workflow...\n")

    async with AgentSession(settings=settings) as session:
        result = await session.run(
            task, agent_name="Coordinator"
        )

    print(f"Success: {result.success}")
    print(f"Iterations: {result.iterations}")
    print(f"Cost: ${result.cost_usd:.4f}\n")
    print("=" * 60)
    print(result.final_response)


if __name__ == "__main__":
    asyncio.run(main())
