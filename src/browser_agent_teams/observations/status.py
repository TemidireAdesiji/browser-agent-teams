"""Session-level status and delegation observations."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.observations.base import (
    Observation,
    ObservationKind,
)


class UserMessageObservation(Observation):
    """A message or reply from the human user.

    Attributes:
        content: The user's message text.
        images: Base64-encoded image payloads attached by the user.
    """

    kind: Literal[ObservationKind.USER_MESSAGE] = ObservationKind.USER_MESSAGE
    content: str = Field(default="", description="User message text")
    images: list[str] = Field(
        default_factory=list,
        description="Base64 image payloads",
    )


class DelegateResultObservation(Observation):
    """Result returned from a delegated sub-agent.

    Attributes:
        agent_name: The agent type that handled the sub-task.
        result: The final response from the delegated agent.
        sub_session_id: Session ID of the child agent run.
    """

    kind: Literal[ObservationKind.DELEGATE_RESULT] = (
        ObservationKind.DELEGATE_RESULT
    )
    agent_name: str = Field(default="", description="Delegated agent name")
    result: str = Field(default="", description="Sub-agent final response")
    sub_session_id: str = Field(default="", description="Child session ID")
    success: bool = Field(
        default=True,
        description="Whether the delegated task succeeded",
    )
