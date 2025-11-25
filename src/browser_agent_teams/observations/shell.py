"""Shell and Python execution observations."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.observations.base import (
    Observation,
    ObservationKind,
)


class ShellOutputObservation(Observation):
    """Result from executing a :class:`~actions.shell.ShellAction`.

    Attributes:
        stdout: Captured standard output.
        stderr: Captured standard error.
        exit_code: Process exit code.
        command: The command that was executed.
    """

    kind: Literal[ObservationKind.SHELL_OUTPUT] = ObservationKind.SHELL_OUTPUT
    stdout: str = Field(default="", description="Standard output")
    stderr: str = Field(default="", description="Standard error")
    exit_code: int = Field(default=0, description="Process exit code")
    command: str = Field(default="", description="Executed command string")


class PythonOutputObservation(Observation):
    """Result from executing a :class:`~actions.shell.PythonAction`.

    Attributes:
        output: Combined cell output (text, errors, rich output).
        traceback: Python traceback string on exception.
    """

    kind: Literal[ObservationKind.PYTHON_OUTPUT] = (
        ObservationKind.PYTHON_OUTPUT
    )
    output: str = Field(default="", description="Cell output")
    traceback: str = Field(
        default="", description="Exception traceback if any"
    )
