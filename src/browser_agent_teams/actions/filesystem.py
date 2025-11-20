"""File system read/write/edit actions."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.actions.base import Action, ActionKind


class ReadFileAction(Action):
    """Read the contents of a file.

    Attributes:
        path: Absolute or workspace-relative file path.
        start_line: First line to read (1-indexed, inclusive).
        end_line: Last line to read (inclusive). ``None`` reads to EOF.
    """

    kind: Literal[ActionKind.READ_FILE] = ActionKind.READ_FILE
    path: str = Field(
        min_length=1,
        description="File path to read",
    )
    start_line: int = Field(
        default=1,
        ge=1,
        description="First line number (1-indexed)",
    )
    end_line: int | None = Field(
        default=None,
        ge=1,
        description="Last line number (None = EOF)",
    )


class WriteFileAction(Action):
    """Create or overwrite a file with the given content.

    Attributes:
        path: Target file path.
        content: Full file content to write.
        create_dirs: Create parent directories if they don't exist.
    """

    kind: Literal[ActionKind.WRITE_FILE] = ActionKind.WRITE_FILE
    path: str = Field(min_length=1, description="Target file path")
    content: str = Field(description="Content to write")
    create_dirs: bool = Field(
        default=True,
        description="Auto-create parent directories",
    )


class EditFileAction(Action):
    """Replace an exact string occurrence within a file.

    Uses literal string matching (not regex) for precision. The edit will
    fail if ``old_content`` appears more or fewer than once.

    Attributes:
        path: File path to edit.
        old_content: Exact text to replace.
        new_content: Replacement text.
    """

    kind: Literal[ActionKind.EDIT_FILE] = ActionKind.EDIT_FILE
    path: str = Field(min_length=1, description="File path to edit")
    old_content: str = Field(
        min_length=1,
        description="Exact text to replace (must be unique)",
    )
    new_content: str = Field(description="Replacement text")
