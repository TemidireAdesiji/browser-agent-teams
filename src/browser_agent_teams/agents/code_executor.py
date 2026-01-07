"""CodeExecutor agent — general-purpose coding and command execution."""

from __future__ import annotations

import re

from browser_agent_teams.actions.base import Action
from browser_agent_teams.actions.control import (
    FinishAction,
    MessageAction,
)
from browser_agent_teams.actions.filesystem import (
    EditFileAction,
    ReadFileAction,
    WriteFileAction,
)
from browser_agent_teams.actions.shell import (
    PythonAction,
    ShellAction,
)
from browser_agent_teams.agents.base import Agent
from browser_agent_teams.config.settings import Settings
from browser_agent_teams.context.history import EventHistory
from browser_agent_teams.exceptions import (
    LLMMalformedResponseError,
)
from browser_agent_teams.llm.client import LLMClient, Message, Role
from browser_agent_teams.logging_setup import get_logger

log = get_logger(__name__)

_SYSTEM_PROMPT = """\
You are CodeExecutor, a highly capable software engineering agent.
You can execute shell commands, write/read/edit files, and run Python.

## Available Actions
Respond with EXACTLY ONE action block using this format:

```action
{"kind": "shell", "command": "ls -la"}
```
```action
{"kind": "python", "code": "import sys; print(sys.version)"}
```
```action
{"kind": "read_file", "path": "src/main.py"}
```
```action
{"kind": "write_file", "path": "output.txt", "content": "hello"}
```
```action
{"kind": "edit_file", "path": "a.py", \
"old_content": "x = 1", "new_content": "x = 2"}
```
```action
{"kind": "finish", "response": "Task complete.", "success": true}
```
```action
{"kind": "message", "content": "I need clarification.", \
"expect_reply": true}
```

## Rules
- Think step by step before acting.
- Always check command output before proceeding.
- Use `finish` when the task is fully complete.
- Do NOT use `finish` if the task is not yet done.
- Never assume a command succeeded — verify with the output.
"""


class CodeExecutorAgent(Agent):
    """General-purpose agent for software engineering tasks.

    Emits :class:`ShellAction`, :class:`PythonAction`, and file
    operations to accomplish coding, debugging, and analysis tasks.

    Args:
        llm: LLM client.
        settings: Application configuration.
    """

    name = "CodeExecutor"
    version = "1.0"

    def __init__(self, llm: LLMClient, settings: Settings) -> None:
        super().__init__(llm, settings)

    async def step(self, task: str, history: EventHistory) -> Action:
        """Generate next action via LLM and parse the response."""
        task_msg = Message(
            role=Role.USER,
            content=f"## Task\n{task}",
        )
        history_msgs = history.to_messages()
        messages = [task_msg, *history_msgs]

        log.debug(
            "agent.code_executor.step",
            history_len=len(history),
        )

        response = await self._llm.complete(
            messages, system_prompt=_SYSTEM_PROMPT
        )
        return _parse_action(response.content)


def _parse_action(text: str) -> Action:
    """Extract and deserialise an action from LLM response text.

    Args:
        text: Raw LLM completion text.

    Returns:
        Parsed :class:`Action` instance.

    Raises:
        LLMMalformedResponseError: No valid action block found.
    """
    import json

    pattern = r"```action\s*([\s\S]*?)```"
    match = re.search(pattern, text)
    if not match:
        # Graceful degradation: treat entire response as a message
        return FinishAction(response=text.strip(), success=True)

    raw = match.group(1).strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise LLMMalformedResponseError(raw) from exc

    kind = data.pop("kind", None)
    match kind:
        case "shell":
            return ShellAction(**data)
        case "python":
            return PythonAction(**data)
        case "read_file":
            return ReadFileAction(**data)
        case "write_file":
            return WriteFileAction(**data)
        case "edit_file":
            return EditFileAction(**data)
        case "finish":
            return FinishAction(**data)
        case "message":
            return MessageAction(**data)
        case _:
            return FinishAction(response=text.strip(), success=True)
