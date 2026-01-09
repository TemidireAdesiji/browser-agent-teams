"""WebNavigator agent — browser-based web research and interaction."""

from __future__ import annotations

import re

from browser_agent_teams.actions.base import Action
from browser_agent_teams.actions.control import (
    FinishAction,
    MessageAction,
)
from browser_agent_teams.actions.navigation import (
    BrowseAction,
    InteractAction,
    SearchWebAction,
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
You are WebNavigator, an expert web research and browser automation agent.
You can search the web, navigate to URLs, and interact with page elements.

## Available Actions
Respond with EXACTLY ONE action block:

```action
{"kind": "search_web", "query": "Python 3.12 new features", \
"max_results": 5}
```
```action
{"kind": "browse", "url": "https://example.com", \
"screenshot": true}
```
```action
{"kind": "interact", \
"browsergym_action": "click(\\"submit-btn\\")"}
```
```action
{"kind": "finish", "response": "Here is the answer.", "success": true}
```
```action
{"kind": "message", "content": "Clarification needed.", \
"expect_reply": true}
```

## Interaction Action Strings (BrowserGym format)
- click("bid") — click element with bid attribute
- fill("bid", "text") — type text into input
- select_option("bid", "value") — select dropdown option
- scroll(x, y) — scroll page by pixels
- hover("bid") — hover over element
- goto("url") — navigate to URL
- send_msg_to_user("answer") — report final answer

## Rules
- Search first to understand context before navigating.
- Prefer search_web for factual queries.
- Use browse for specific URLs.
- Extract key information before finishing.
- Use finish when you have a complete answer.
"""


class WebNavigatorAgent(Agent):
    """Browser-first agent for web research and automation.

    Emits :class:`SearchWebAction`, :class:`BrowseAction`, and
    :class:`InteractAction` to accomplish web-based tasks.
    """

    name = "WebNavigator"
    version = "1.0"

    async def step(self, task: str, history: EventHistory) -> Action:
        """Generate the next navigation action via LLM."""
        task_msg = Message(
            role=Role.USER,
            content=f"## Research Task\n{task}",
        )
        messages = [task_msg, *history.to_messages()]

        log.debug(
            "agent.web_navigator.step",
            history_len=len(history),
        )

        response = await self._llm.complete(
            messages, system_prompt=_SYSTEM_PROMPT
        )
        return _parse_nav_action(response.content)


def _parse_nav_action(text: str) -> Action:
    """Parse a navigation action from LLM response text."""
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
        case "search_web":
            return SearchWebAction(**data)
        case "browse":
            return BrowseAction(**data)
        case "interact":
            return InteractAction(**data)
        case "finish":
            return FinishAction(**data)
        case "message":
            return MessageAction(**data)
        case _:
            return FinishAction(response=text.strip(), success=True)
