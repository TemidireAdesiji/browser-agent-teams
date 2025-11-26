"""Error and timeout observations."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.observations.base import (
    Observation,
    ObservationKind,
)


class ErrorObservation(Observation):
    """Signals that an action failed with an error.

    Attributes:
        error_type: Short error category (e.g. ``"PermissionError"``).
        details: Full error message or traceback.
    """

    kind: Literal[ObservationKind.ERROR] = ObservationKind.ERROR
    success: bool = False
    error_type: str = Field(default="Error", description="Error category")
    details: str = Field(default="", description="Full error details")


class TimeoutObservation(Observation):
    """Signals that an action exceeded its time limit.

    Attributes:
        command: The command or action that timed out.
        timeout_seconds: The limit that was exceeded.
    """

    kind: Literal[ObservationKind.TIMEOUT] = ObservationKind.TIMEOUT
    success: bool = False
    command: str = Field(default="", description="Timed-out command or action")
    timeout_seconds: int = Field(
        default=0, description="Time limit in seconds"
    )
