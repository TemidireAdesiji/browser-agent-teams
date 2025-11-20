"""Base action type and kind enumeration."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class ActionKind(StrEnum):
    """Discriminator values used to identify action subtypes."""

    SHELL = "shell"
    PYTHON = "python"
    BROWSE = "browse"
    INTERACT = "interact"
    SEARCH_WEB = "search_web"
    READ_FILE = "read_file"
    WRITE_FILE = "write_file"
    EDIT_FILE = "edit_file"
    MESSAGE = "message"
    DELEGATE = "delegate"
    FINISH = "finish"
    PAUSE = "pause"


class Action(BaseModel):
    """Immutable base class for all agent actions.

    Subclasses must declare a ``kind`` field with a literal
    :class:`ActionKind` value so that union deserialization works::

        class ShellAction(Action):
            kind: Literal[ActionKind.SHELL] = ActionKind.SHELL
            command: str
    """

    model_config = ConfigDict(frozen=True)

    kind: ActionKind
