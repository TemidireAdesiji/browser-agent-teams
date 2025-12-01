"""
LLM client wrapping litellm for unified multi-provider access.

Supports every provider that litellm supports (OpenAI, Anthropic,
Google, Ollama, etc.) via a single interface with retry logic,
cost tracking, and structured logging.

Usage::

    from browser_agent_teams.llm.client import LLMClient, Message, Role

    client = LLMClient(settings=llm_settings)
    messages = [Message(role=Role.USER, content="Hello")]
    response = await client.complete(messages)
    print(response.content)
"""

from __future__ import annotations

import contextlib
import time
from enum import StrEnum
from typing import Any

import litellm
from litellm.exceptions import (
    BadRequestError,
    ContextWindowExceededError,
    RateLimitError,
)
from pydantic import BaseModel, Field
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from browser_agent_teams.config.settings import LLMSettings
from browser_agent_teams.exceptions import (
    ContextWindowExceededError as BATContextError,
)
from browser_agent_teams.exceptions import (
    LLMMalformedResponseError,
    LLMRateLimitError,
)
from browser_agent_teams.logging_setup import get_logger

log = get_logger(__name__)

# Disable litellm's own verbose output
litellm.suppress_debug_info = True


class Role(StrEnum):
    """Message role in a conversation."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ImageContent(BaseModel):
    """An image attachment within a message."""

    url: str = Field(description="URL or data URI of the image")
    detail: str = Field(
        default="auto",
        description="OpenAI vision detail level",
    )


class Message(BaseModel):
    """A single turn in a conversation with an LLM.

    Attributes:
        role: Speaker role.
        content: Text content of the message.
        images: Optional image attachments (vision models).
        name: Optional name label (for tool/function roles).
    """

    role: Role
    content: str
    images: list[ImageContent] = Field(default_factory=list)
    name: str | None = None

    def to_litellm(self) -> dict[str, Any]:
        """Serialise to litellm-compatible dict."""
        if self.images:
            parts: list[dict[str, Any]] = [
                {"type": "text", "text": self.content}
            ]
            for img in self.images:
                parts.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": img.url,
                            "detail": img.detail,
                        },
                    }
                )
            payload: dict[str, Any] = {
                "role": self.role.value,
                "content": parts,
            }
        else:
            payload = {
                "role": self.role.value,
                "content": self.content,
            }
        if self.name:
            payload["name"] = self.name
        return payload


class LLMUsage(BaseModel):
    """Token usage and cost from a single LLM call."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0


class LLMResponse(BaseModel):
    """Parsed response from a single LLM completion call.

    Attributes:
        content: The model's reply text.
        usage: Token and cost metrics.
        model: Actual model string returned by the provider.
        finish_reason: Reason the model stopped generating.
    """

    content: str
    usage: LLMUsage = Field(default_factory=LLMUsage)
    model: str = ""
    finish_reason: str = "stop"


class LLMClient:
    """Async LLM client with retry, cost tracking, structured logging.

    Wraps litellm to provide a consistent interface across providers.
    Automatically retries on rate limits with exponential back-off.

    Args:
        settings: LLM configuration.
    """

    def __init__(self, settings: LLMSettings) -> None:
        self._settings = settings
        self._total_usage = LLMUsage()

    @property
    def model(self) -> str:
        """Model identifier."""
        return self._settings.model

    @property
    def total_usage(self) -> LLMUsage:
        """Cumulative token usage since construction."""
        return self._total_usage

    async def complete(
        self,
        messages: list[Message],
        *,
        system_prompt: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Run a chat completion and return the response.

        Args:
            messages: Conversation history.
            system_prompt: Optional system message prepended to
                messages.
            temperature: Override the configured temperature.
            max_tokens: Override max output tokens.

        Returns:
            :class:`LLMResponse` with the model's reply.

        Raises:
            BATContextError: Context window exceeded.
            LLMRateLimitError: Rate limit hit after all retries.
            LLMMalformedResponseError: Empty or unparseable response.
        """
        all_messages: list[Message] = []
        if system_prompt:
            all_messages.append(
                Message(role=Role.SYSTEM, content=system_prompt)
            )
        all_messages.extend(messages)

        litellm_msgs = [m.to_litellm() for m in all_messages]

        params: dict[str, Any] = {
            "model": self._settings.model,
            "messages": litellm_msgs,
            "temperature": (
                temperature
                if temperature is not None
                else self._settings.temperature
            ),
            "timeout": self._settings.timeout,
        }
        if self._settings.api_key:
            params["api_key"] = self._settings.api_key.get_secret_value()
        if self._settings.base_url:
            params["base_url"] = self._settings.base_url
        if max_tokens or self._settings.max_output_tokens:
            params["max_tokens"] = (
                max_tokens or self._settings.max_output_tokens
            )

        return await self._call_with_retry(params)

    @retry(
        retry=retry_if_exception_type(LLMRateLimitError),
        wait=wait_exponential(multiplier=1, min=4, max=60),
        stop=stop_after_attempt(5),
        reraise=True,
    )
    async def _call_with_retry(self, params: dict[str, Any]) -> LLMResponse:
        start = time.monotonic()
        try:
            log.debug(
                "llm.call.start",
                model=params["model"],
                n_messages=len(params["messages"]),
            )
            resp = await litellm.acompletion(**params)
        except ContextWindowExceededError as exc:
            raise BATContextError(str(exc)) from exc
        except RateLimitError as exc:
            log.warning("llm.rate_limit", model=params["model"])
            raise LLMRateLimitError(str(exc)) from exc
        except BadRequestError as exc:
            raise LLMMalformedResponseError(str(exc)) from exc

        latency = (time.monotonic() - start) * 1000
        choice = resp.choices[0]
        content: str = choice.message.content or ""
        if not content.strip():
            raise LLMMalformedResponseError(repr(resp))

        usage_obj = resp.usage
        cost = 0.0
        with contextlib.suppress(Exception):
            completion_cost = getattr(litellm, "completion_cost")  # noqa: B009
            cost = float(completion_cost(completion_response=resp))

        usage = LLMUsage(
            prompt_tokens=getattr(usage_obj, "prompt_tokens", 0),
            completion_tokens=getattr(usage_obj, "completion_tokens", 0),
            total_tokens=getattr(usage_obj, "total_tokens", 0),
            cost_usd=cost,
            latency_ms=latency,
        )
        self._total_usage = LLMUsage(
            prompt_tokens=(
                self._total_usage.prompt_tokens + usage.prompt_tokens
            ),
            completion_tokens=(
                self._total_usage.completion_tokens + usage.completion_tokens
            ),
            total_tokens=(self._total_usage.total_tokens + usage.total_tokens),
            cost_usd=(self._total_usage.cost_usd + usage.cost_usd),
        )

        log.info(
            "llm.call.complete",
            model=params["model"],
            tokens=usage.total_tokens,
            cost_usd=round(usage.cost_usd, 6),
            latency_ms=round(latency, 1),
        )
        return LLMResponse(
            content=content,
            usage=usage,
            model=getattr(resp, "model", params["model"]),
            finish_reason=getattr(choice, "finish_reason", "stop") or "stop",
        )
