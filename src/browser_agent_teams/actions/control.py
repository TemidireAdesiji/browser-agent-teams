"""Control-flow actions: messaging, delegation, and termination."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.actions.base import Action, ActionKind


class MessageAction(Action):
    """Send a message to the user or receive user input.

    Attributes:
        content: Message text.
        expect_reply: If ``True``, pause execution until user replies.
        image_urls: Optional image URLs to include with the message.
    """

    kind: Literal[ActionKind.MESSAGE] = ActionKind.MESSAGE
    content: str = Field(min_length=1, description="Message text")
    expect_reply: bool = Field(
        default=False,
        description="Pause and await user response",
    )
    image_urls: list[str] = Field(
        default_factory=list,
        description="Image URLs to attach",
    )


class DelegateAction(Action):
    """Delegate a sub-task to another agent.

    The coordinator spawns a child agent and waits for its result.

    Attributes:
        agent_name: Target agent type (e.g. ``"WebNavigator"``).
        task: Natural-language task description for the sub-agent.
        context: Additional context to pass to the delegated agent.
    """

    kind: Literal[ActionKind.DELEGATE] = ActionKind.DELEGATE
    agent_name: str = Field(
        min_length=1,
        description="Target agent type name",
    )
    task: str = Field(
        min_length=1,
        description="Task description for the delegated agent",
    )
    context: dict[str, str] = Field(
        default_factory=dict,
        description="Extra context key-value pairs",
    )


class FinishAction(Action):
    """Signal that the agent has completed the task.

    Attributes:
        response: Final answer or summary to return to the user.
        success: Whether the task was completed successfully.
    """

    kind: Literal[ActionKind.FINISH] = ActionKind.FINISH
    response: str = Field(
        default="",
        description="Final answer or summary",
    )
    success: bool = Field(
        default=True,
        description="Task completion status",
    )


class PauseAction(Action):
    """Pause execution and optionally prompt the user for confirmation.

    Attributes:
        reason: Human-readable reason for pausing.
    """

    kind: Literal[ActionKind.PAUSE] = ActionKind.PAUSE
    reason: str = Field(
        default="",
        description="Reason for pausing",
    )
