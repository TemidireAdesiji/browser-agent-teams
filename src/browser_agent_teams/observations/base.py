"""Base observation type and kind enumeration."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class ObservationKind(StrEnum):
    """Discriminator values for observation union deserialization."""

    SHELL_OUTPUT = "shell_output"
    PYTHON_OUTPUT = "python_output"
    PAGE_CONTENT = "page_content"
    SEARCH_RESULT = "search_result"
    FILE_CONTENT = "file_content"
    FILE_WRITTEN = "file_written"
    ERROR = "error"
    TIMEOUT = "timeout"
    USER_MESSAGE = "user_message"
    DELEGATE_RESULT = "delegate_result"


class Observation(BaseModel):
    """Immutable base class for all observations.

    Attributes:
        success: Whether the triggering action succeeded.
        error_message: Human-readable error description (on failure).
    """

    model_config = ConfigDict(frozen=True)

    kind: ObservationKind
    success: bool = True
    error_message: str = ""
