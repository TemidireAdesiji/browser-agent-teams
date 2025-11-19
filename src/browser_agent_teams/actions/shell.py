"""Shell and Python code execution actions."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.actions.base import Action, ActionKind


class ShellAction(Action):
    """Execute a shell command inside the sandboxed runtime.

    Attributes:
        command: The shell command string to run.
        timeout: Per-command timeout override in seconds.
            ``None`` inherits the sandbox default.
        workdir: Working directory for the command.
            ``None`` uses the current runtime directory.
    """

    kind: Literal[ActionKind.SHELL] = ActionKind.SHELL
    command: str = Field(
        min_length=1,
        description="Shell command to execute",
    )
    timeout: int | None = Field(
        default=None,
        gt=0,
        description="Timeout override in seconds",
    )
    workdir: str | None = Field(
        default=None,
        description="Working directory path",
    )


class PythonAction(Action):
    """Execute a Python code cell via an IPython kernel.

    Useful for data analysis, plotting, and interactive computation.

    Attributes:
        code: Python source code to execute.
        kernel_id: Target kernel ID; ``None`` uses the session default.
    """

    kind: Literal[ActionKind.PYTHON] = ActionKind.PYTHON
    code: str = Field(
        min_length=1,
        description="Python source code to execute",
    )
    kernel_id: str | None = Field(
        default=None,
        description="IPython kernel ID (None = session default)",
    )
