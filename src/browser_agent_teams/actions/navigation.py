"""Browser navigation and web search actions."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from browser_agent_teams.actions.base import Action, ActionKind


class BrowseAction(Action):
    """Navigate a browser to a URL and retrieve page content.

    Attributes:
        url: Target URL.
        wait_for: CSS selector to wait for before returning content.
        screenshot: Capture a screenshot alongside the DOM content.
    """

    kind: Literal[ActionKind.BROWSE] = ActionKind.BROWSE
    url: str = Field(description="URL to navigate to")
    wait_for: str | None = Field(
        default=None,
        description="CSS selector to await before capture",
    )
    screenshot: bool = Field(
        default=True,
        description="Capture screenshot of the rendered page",
    )


class InteractAction(Action):
    """Perform a browser interaction using a BrowserGym action string.

    Supports high-level actions such as:
    - ``click("bid")``
    - ``fill("bid", "text")``
    - ``select_option("bid", "value")``
    - ``scroll(0, 300)``
    - ``send_msg_to_user("answer")``

    Attributes:
        browsergym_action: BrowserGym high-level action string.
    """

    kind: Literal[ActionKind.INTERACT] = ActionKind.INTERACT
    browsergym_action: str = Field(
        min_length=1,
        description="BrowserGym high-level action string",
    )


class SearchWebAction(Action):
    """Perform a semantic web search using the Tavily API.

    Attributes:
        query: Natural-language search query.
        max_results: Maximum number of results to return.
    """

    kind: Literal[ActionKind.SEARCH_WEB] = ActionKind.SEARCH_WEB
    query: str = Field(
        min_length=1,
        description="Search query string",
    )
    max_results: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Maximum results to return",
    )
