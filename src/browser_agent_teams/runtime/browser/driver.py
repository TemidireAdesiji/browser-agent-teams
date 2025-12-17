"""Playwright-based browser driver."""

from __future__ import annotations

import base64
import contextlib
from typing import Any

from browser_agent_teams.actions.navigation import (
    BrowseAction,
    InteractAction,
)
from browser_agent_teams.logging_setup import get_logger
from browser_agent_teams.observations.error import ErrorObservation
from browser_agent_teams.observations.navigation import (
    PageContentObservation,
)

log = get_logger(__name__)


class BrowserDriver:
    """Manages a Playwright browser for navigation and interaction.

    Wraps Playwright's async API to provide :meth:`navigate` and
    :meth:`interact` methods that return structured Observations.
    """

    def __init__(self) -> None:
        self._playwright: Any = None
        self._browser: Any = None
        self._page: Any = None

    async def start(self) -> None:
        """Launch the Playwright browser."""
        from playwright.async_api import async_playwright

        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)
        self._page = await self._browser.new_page()
        log.info("browser.started")

    async def stop(self) -> None:
        """Close the browser and Playwright instance."""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        log.info("browser.stopped")

    async def navigate(
        self, action: BrowseAction
    ) -> PageContentObservation | ErrorObservation:
        """Navigate to a URL and return page content."""
        if not self._page:
            return ErrorObservation(
                error_type="RuntimeError",
                details="Browser not started.",
            )
        try:
            await self._page.goto(action.url, wait_until="domcontentloaded")
            if action.wait_for:
                with contextlib.suppress(Exception):
                    await self._page.wait_for_selector(
                        action.wait_for, timeout=5000
                    )

            title = await self._page.title()
            url = self._page.url
            html = await self._page.content()

            import html2text

            h2t = html2text.HTML2Text()
            h2t.ignore_links = False
            h2t.ignore_images = True
            text = h2t.handle(html)

            screenshot_b64: str | None = None
            if action.screenshot:
                raw = await self._page.screenshot(type="png")
                screenshot_b64 = base64.b64encode(raw).decode()

            log.debug("browser.navigate.done", url=url)
            return PageContentObservation(
                url=url,
                title=title,
                text_content=text[:8000],
                screenshot_b64=screenshot_b64,
            )
        except Exception as exc:
            log.error(
                "browser.navigate.error",
                url=action.url,
                exc_info=True,
            )
            return ErrorObservation(
                error_type=type(exc).__name__, details=str(exc)
            )

    async def interact(
        self, action: InteractAction
    ) -> PageContentObservation | ErrorObservation:
        """Execute a BrowserGym-style action string."""
        if not self._page:
            return ErrorObservation(
                error_type="RuntimeError",
                details="Browser not started.",
            )
        try:
            cmd = action.browsergym_action.strip()
            await _dispatch_browsergym_action(self._page, cmd)
            title = await self._page.title()
            url = self._page.url
            html = await self._page.content()
            import html2text

            h2t = html2text.HTML2Text()
            h2t.ignore_links = False
            h2t.ignore_images = True
            text = h2t.handle(html)
            screenshot_raw = await self._page.screenshot(type="png")
            return PageContentObservation(
                url=url,
                title=title,
                text_content=text[:8000],
                screenshot_b64=base64.b64encode(screenshot_raw).decode(),
            )
        except Exception as exc:
            log.error("browser.interact.error", exc_info=True)
            return ErrorObservation(
                error_type=type(exc).__name__, details=str(exc)
            )


async def _dispatch_browsergym_action(
    page: Any,
    action: str,
) -> None:
    """Parse and execute a BrowserGym high-level action string.

    Supported actions: click, fill, select_option, scroll,
    hover, press, goto, send_msg_to_user.
    """
    import re

    m = re.match(r"^(\w+)\((.*)\)$", action, re.DOTALL)
    if not m:
        raise ValueError(f"Cannot parse action: {action!r}")
    name, raw_args = m.group(1), m.group(2).strip()

    # Parse string arguments respecting quotes
    args: list[str] = []
    if raw_args:
        args = [
            a.strip().strip("\"'")
            for a in re.split(r',\s*(?=(?:[^"]*"[^"]*")*[^"]*$)', raw_args)
        ]

    match name:
        case "click":
            await page.locator(f'[bid="{args[0]}"]').click()
        case "fill":
            await page.locator(f'[bid="{args[0]}"]').fill(
                args[1] if len(args) > 1 else ""
            )
        case "select_option":
            await page.locator(f'[bid="{args[0]}"]').select_option(
                args[1] if len(args) > 1 else ""
            )
        case "scroll":
            x = int(args[0]) if args else 0
            y = int(args[1]) if len(args) > 1 else 0
            await page.evaluate(f"window.scrollBy({x}, {y})")
        case "hover":
            await page.locator(f'[bid="{args[0]}"]').hover()
        case "press":
            await page.keyboard.press(args[0] if args else "Enter")
        case "goto":
            await page.goto(args[0])
        case "send_msg_to_user":
            # Task complete signal — no-op at browser level
            pass
        case _:
            raise ValueError(f"Unknown action: {name!r}")
