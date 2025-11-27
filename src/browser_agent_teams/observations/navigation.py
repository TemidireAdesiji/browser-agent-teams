"""Browser navigation and search observations."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.observations.base import (
    Observation,
    ObservationKind,
)


class SearchResult:
    """A single web search result entry."""

    title: str
    url: str
    snippet: str
    score: float = 0.0


class PageContentObservation(Observation):
    """Result from a :class:`~actions.navigation.BrowseAction`.

    Attributes:
        url: Final URL after redirects.
        title: Page title.
        text_content: Markdown-converted page text.
        accessibility_tree: Serialised accessibility tree for interaction.
        screenshot_b64: Base64-encoded PNG screenshot (if requested).
    """

    kind: Literal[ObservationKind.PAGE_CONTENT] = ObservationKind.PAGE_CONTENT
    url: str = Field(default="", description="Final page URL")
    title: str = Field(default="", description="Page title")
    text_content: str = Field(default="", description="Markdown page text")
    accessibility_tree: str = Field(
        default="", description="Serialised accessibility tree"
    )
    screenshot_b64: str | None = Field(
        default=None, description="Base64 PNG screenshot"
    )


class SearchResultItem:
    """Single search result entry (not a Pydantic field descriptor)."""

    # This class is just a data container - using BaseModel is cleaner
    pass


from pydantic import BaseModel  # noqa: E402 — local import for clarity


class SearchResultEntry(BaseModel):
    """A single entry from a web search response."""

    title: str = ""
    url: str = ""
    snippet: str = ""
    score: float = 0.0


class SearchResultObservation(Observation):
    """Result from a :class:`~actions.navigation.SearchWebAction`.

    Attributes:
        query: The search query that was submitted.
        results: Ordered list of result entries.
    """

    kind: Literal[ObservationKind.SEARCH_RESULT] = (
        ObservationKind.SEARCH_RESULT
    )
    query: str = Field(default="", description="Search query")
    results: list[SearchResultEntry] = Field(
        default_factory=list, description="Search results"
    )
