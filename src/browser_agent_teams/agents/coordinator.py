"""Coordinator agent — orchestrates multiple specialised agents."""

from __future__ import annotations

import re

from browser_agent_teams.actions.base import Action
from browser_agent_teams.actions.control import (
    DelegateAction,
    FinishAction,
    MessageAction,
)
from browser_agent_teams.agents.base import Agent
from browser_agent_teams.context.history import EventHistory
from browser_agent_teams.exceptions import (
    LLMMalformedResponseError,
)
from browser_agent_teams.llm.client import Message, Role
from browser_agent_teams.logging_setup import get_logger

log = get_logger(__name__)

_SYSTEM_PROMPT = """\
You are Coordinator, a meta-agent that decomposes complex tasks and
delegates them to specialised sub-agents.

## Available Sub-Agents
- **CodeExecutor** — shell commands, Python, file read/write/edit
- **WebNavigator** — web search, URL browsing, page interaction

## Available Actions

```action
{"kind": "delegate", "agent_name": "WebNavigator", \
"task": "Find the latest Python release notes", \
"context": {"focus": "version 3.12"}}
```
```action
{"kind": "delegate", "agent_name": "CodeExecutor", \
"task": "Write a Python script that parses JSON", \
"context": {}}
```
```action
{"kind": "finish", \
"response": "Here is the consolidated answer.", "success": true}
```
```action
{"kind": "message", "content": "Need clarification.", \
"expect_reply": true}
```

## Rules
- Break complex tasks into focused sub-tasks.
- Delegate one sub-task at a time.
- Consolidate results before finishing.
- If a sub-agent fails, try an alternative approach.
- Finish with a comprehensive response.
"""


class CoordinatorAgent(Agent):
    """Meta-agent that delegates sub-tasks to specialised agents.

    Emits :class:`DelegateAction` to hand off sub-tasks to
    :class:`CodeExecutorAgent` or :class:`WebNavigatorAgent`, then
    synthesises their results into a final response.
    """

    name = "Coordinator"
    version = "1.0"

    async def step(self, task: str, history: EventHistory) -> Action:
        """Decide the next delegation or finish action."""
        task_msg = Message(
            role=Role.USER,
            content=f"## Complex Task\n{task}",
        )
        messages = [task_msg, *history.to_messages()]

        log.debug(
            "agent.coordinator.step",
            history_len=len(history),
        )

        response = await self._llm.complete(
            messages, system_prompt=_SYSTEM_PROMPT
        )
        return _parse_coordinator_action(response.content)


def _parse_coordinator_action(text: str) -> Action:
    """Parse a coordinator action from LLM response."""
    import json

    pattern = r"```action\s*([\s\S]*?)```"
    match = re.search(pattern, text)
    if not match:
        return FinishAction(response=text.strip(), success=True)

    raw = match.group(1).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LLMMalformedResponseError(raw) from exc

    kind = data.pop("kind", None)
    match kind:
        case "delegate":
            return DelegateAction(**data)
        case "finish":
            return FinishAction(**data)
        case "message":
            return MessageAction(**data)
        case _:
            return FinishAction(response=text.strip(), success=True)
