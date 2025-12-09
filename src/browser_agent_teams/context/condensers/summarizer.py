"""LLM-powered summarizing condenser."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from browser_agent_teams.context.condensers.base import Condenser
from browser_agent_teams.llm.client import LLMClient, Message, Role

if TYPE_CHECKING:
    from browser_agent_teams.context.history import HistoryEntry

_SUMMARY_SYSTEM = (
    "You are a concise note-taker. Summarise the provided agent "
    "action history into a compact paragraph that retains all "
    "essential facts, file paths, URLs, and outcomes. "
    "Omit redundant details."
)


class SummarizingCondenser(Condenser):
    """Summarises older history entries using an LLM call.

    Keeps the *keep_recent* most recent events verbatim and replaces
    all older events with an LLM-generated summary.

    Args:
        llm: LLM client instance for generating summaries.
        keep_recent: Number of recent events to preserve verbatim.
    """

    def __init__(
        self,
        llm: LLMClient,
        keep_recent: int = 20,
    ) -> None:
        if keep_recent < 1:
            raise ValueError(f"keep_recent must be >=1, got {keep_recent}")
        self._llm = llm
        self._keep_recent = keep_recent
        self._cached_summary: str = ""
        self._summarised_up_to: int = 0

    def condense(self, entries: list[HistoryEntry]) -> list[Message]:
        """Condense history, summarising all but the most recent.

        Note: The LLM call for summarisation is run synchronously
        (blocking) on first invocation. Subsequent calls reuse the
        cached summary unless new events have been added.
        """
        import asyncio

        messages: list[Message] = []
        cutoff = max(0, len(entries) - self._keep_recent)
        to_summarise = entries[:cutoff]
        recent = entries[cutoff:]

        if to_summarise and cutoff > self._summarised_up_to:
            history_text = "\n\n".join(
                f"Step {i}: {e.action.kind} -> "
                + (e.observation.kind if e.observation else "pending")
                + "\n"
                + json.dumps(
                    e.action.model_dump(exclude={"kind"}),
                    indent=2,
                )
                for i, e in enumerate(to_summarise)
            )
            prompt = [Message(role=Role.USER, content=history_text)]
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    import concurrent.futures

                    with concurrent.futures.ThreadPoolExecutor(
                        max_workers=1
                    ) as pool:
                        future = pool.submit(
                            asyncio.run,
                            self._llm.complete(
                                prompt,
                                system_prompt=_SUMMARY_SYSTEM,
                            ),
                        )
                        resp = future.result()
                else:
                    resp = loop.run_until_complete(
                        self._llm.complete(
                            prompt,
                            system_prompt=_SUMMARY_SYSTEM,
                        )
                    )
                self._cached_summary = resp.content
                self._summarised_up_to = cutoff
            except Exception:
                self._cached_summary = (
                    f"[{len(to_summarise)} earlier events summarised]"
                )

        if self._cached_summary:
            messages.append(
                Message(
                    role=Role.USER,
                    content=(
                        "Summary of earlier history:\n" + self._cached_summary
                    ),
                )
            )

        for entry in recent:
            action_text = f"Action ({entry.action.kind}):\n" + json.dumps(
                entry.action.model_dump(exclude={"kind"}),
                indent=2,
            )
            messages.append(Message(role=Role.ASSISTANT, content=action_text))
            if entry.observation:
                obs_text = (
                    f"Observation ({entry.observation.kind}):\n"
                    + json.dumps(
                        entry.observation.model_dump(exclude={"kind"}),
                        indent=2,
                    )
                )
                messages.append(Message(role=Role.USER, content=obs_text))
        return messages
