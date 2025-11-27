"""File system observations."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.observations.base import (
    Observation,
    ObservationKind,
)


class FileContentObservation(Observation):
    """Content returned by a :class:`~actions.filesystem.ReadFileAction`.

    Attributes:
        path: The file path that was read.
        content: File content text.
        total_lines: Total lines in the file.
        start_line: First line returned.
        end_line: Last line returned.
    """

    kind: Literal[ObservationKind.FILE_CONTENT] = ObservationKind.FILE_CONTENT
    path: str = Field(default="", description="File path")
    content: str = Field(default="", description="File content")
    total_lines: int = Field(default=0, description="Total line count")
    start_line: int = Field(default=1, description="First line returned")
    end_line: int = Field(default=0, description="Last line returned")


class FileWrittenObservation(Observation):
    """Confirmation from a write or edit file action.

    Attributes:
        path: File path that was written or edited.
        bytes_written: Number of bytes written.
    """

    kind: Literal[ObservationKind.FILE_WRITTEN] = ObservationKind.FILE_WRITTEN
    path: str = Field(default="", description="Written file path")
    bytes_written: int = Field(default=0, description="Bytes written")
