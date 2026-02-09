"""
Code Generation Example
=======================

Demonstrates the CodeExecutor agent writing, running, and testing
a Python module using shell commands and file operations.

Run:
    python examples/code_generation/main.py
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, "src")


async def main() -> None:
    import browser_agent_teams.agents
    from browser_agent_teams.config.settings import (
        AgentSettings,
        LLMSettings,
        Settings,
    )
    from browser_agent_teams.loop import AgentSession

    workspace = Path("./workspace/code_gen_example")
    workspace.mkdir(parents=True, exist_ok=True)

    settings = Settings(
        workspace_path=workspace,
        llm=LLMSettings(
            model=os.environ.get("BAT_MODEL", "gpt-4o"),
        ),
        agent=AgentSettings(
            default_agent="CodeExecutor",
            max_iterations=15,
        ),
    )

    task = (
        "Write a Python module called `stats.py` that implements: "
        "1) mean(numbers) - arithmetic mean "
        "2) median(numbers) - median value "
        "3) std_dev(numbers) - standard deviation "
        "Then write a test file `test_stats.py` using unittest. "
        "Run the tests and show the results."
    )

    print(f"Task: {task}\n")
    print("Running CodeExecutor agent...\n")

    async with AgentSession(settings=settings) as session:
        result = await session.run(
            task, agent_name="CodeExecutor"
        )

    print(f"Success: {result.success}")
    print(f"Iterations: {result.iterations}")
    print(f"Cost: ${result.cost_usd:.4f}\n")
    print("=" * 60)
    print(result.final_response)


if __name__ == "__main__":
    asyncio.run(main())
