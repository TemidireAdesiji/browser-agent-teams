"""Unit tests for the LLM client."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from browser_agent_teams.config.settings import LLMSettings
from browser_agent_teams.exceptions import (
    ContextWindowExceededError,
    LLMMalformedResponseError,
)
from browser_agent_teams.llm.client import (
    LLMClient,
    LLMResponse,
    Message,
    Role,
)
from browser_agent_teams.llm.tokenizer import count_tokens


class TestMessage:
    def test_text_only_serialization(self) -> None:
        msg = Message(role=Role.USER, content="hello")
        payload = msg.to_litellm()
        assert payload["role"] == "user"
        assert payload["content"] == "hello"

    def test_with_name(self) -> None:
        msg = Message(role=Role.TOOL, content="result", name="fn")
        payload = msg.to_litellm()
        assert payload["name"] == "fn"

    def test_with_images(self) -> None:
        from browser_agent_teams.llm.client import ImageContent

        msg = Message(
            role=Role.USER,
            content="Look at this",
            images=[
                ImageContent(url="data:image/png;base64,abc", detail="high")
            ],
        )
        payload = msg.to_litellm()
        assert isinstance(payload["content"], list)
        assert payload["content"][0]["type"] == "text"
        assert payload["content"][1]["type"] == "image_url"

    def test_no_name_not_in_payload(self) -> None:
        msg = Message(role=Role.USER, content="hi")
        payload = msg.to_litellm()
        assert "name" not in payload


def _make_litellm_response(
    content: str,
    prompt_tokens: int = 100,
    completion_tokens: int = 20,
) -> MagicMock:
    """Build a mock litellm completion response."""
    choice = MagicMock()
    choice.message.content = content
    choice.finish_reason = "stop"

    usage = MagicMock()
    usage.prompt_tokens = prompt_tokens
    usage.completion_tokens = completion_tokens
    usage.total_tokens = prompt_tokens + completion_tokens

    resp = MagicMock()
    resp.choices = [choice]
    resp.usage = usage
    resp.model = "gpt-4o-mini"
    return resp


class TestLLMClient:
    @pytest.fixture
    def settings(self) -> LLMSettings:
        return LLMSettings(
            model="gpt-4o-mini",
            temperature=0.0,
            timeout=30,
        )

    @pytest.mark.asyncio
    async def test_complete_returns_response(
        self, settings: LLMSettings
    ) -> None:
        mock_resp = _make_litellm_response("Hello!")
        client = LLMClient(settings)

        with (
            patch(
                "browser_agent_teams.llm.client.litellm.acompletion",
                new_callable=AsyncMock,
                return_value=mock_resp,
            ),
            patch(
                "browser_agent_teams.llm.client.litellm.completion_cost",
                return_value=0.001,
            ),
        ):
            result = await client.complete(
                [Message(role=Role.USER, content="Hi")]
            )

        assert isinstance(result, LLMResponse)
        assert result.content == "Hello!"
        assert result.model == "gpt-4o-mini"
        assert result.finish_reason == "stop"

    @pytest.mark.asyncio
    async def test_complete_with_system_prompt(
        self, settings: LLMSettings
    ) -> None:
        mock_resp = _make_litellm_response("Sure!")
        client = LLMClient(settings)

        with (
            patch(
                "browser_agent_teams.llm.client.litellm.acompletion",
                new_callable=AsyncMock,
                return_value=mock_resp,
            ) as mock_call,
            patch(
                "browser_agent_teams.llm.client.litellm.completion_cost",
                return_value=0.0,
            ),
        ):
            await client.complete(
                [Message(role=Role.USER, content="do it")],
                system_prompt="You are a helper.",
            )

        call_args = mock_call.call_args
        messages = call_args.kwargs["messages"]
        assert messages[0]["role"] == "system"
        assert messages[0]["content"] == "You are a helper."

    @pytest.mark.asyncio
    async def test_usage_accumulates(self, settings: LLMSettings) -> None:
        mock_resp = _make_litellm_response(
            "Hi", prompt_tokens=50, completion_tokens=10
        )
        client = LLMClient(settings)

        with (
            patch(
                "browser_agent_teams.llm.client.litellm.acompletion",
                new_callable=AsyncMock,
                return_value=mock_resp,
            ),
            patch(
                "browser_agent_teams.llm.client.litellm.completion_cost",
                return_value=0.001,
            ),
        ):
            await client.complete([Message(role=Role.USER, content="one")])
            await client.complete([Message(role=Role.USER, content="two")])

        assert client.total_usage.prompt_tokens == 100
        assert client.total_usage.completion_tokens == 20

    @pytest.mark.asyncio
    async def test_context_window_error_raises_bat_error(
        self, settings: LLMSettings
    ) -> None:
        from litellm.exceptions import ContextWindowExceededError as LiteLLMCtx

        client = LLMClient(settings)

        with (
            patch(
                "browser_agent_teams.llm.client.litellm.acompletion",
                new_callable=AsyncMock,
                side_effect=LiteLLMCtx("ctx", "model", "body"),
            ),
            pytest.raises(ContextWindowExceededError),
        ):
            await client.complete([Message(role=Role.USER, content="big")])

    @pytest.mark.asyncio
    async def test_empty_response_raises_malformed_error(
        self, settings: LLMSettings
    ) -> None:
        mock_resp = _make_litellm_response("   ")
        client = LLMClient(settings)

        with (
            patch(
                "browser_agent_teams.llm.client.litellm.acompletion",
                new_callable=AsyncMock,
                return_value=mock_resp,
            ),
            patch(
                "browser_agent_teams.llm.client.litellm.completion_cost",
                return_value=0.0,
            ),
            pytest.raises(LLMMalformedResponseError),
        ):
            await client.complete([Message(role=Role.USER, content="hi")])

    def test_model_property(self, settings: LLMSettings) -> None:
        client = LLMClient(settings)
        assert client.model == "gpt-4o-mini"

    def test_total_usage_initial_zero(self, settings: LLMSettings) -> None:
        client = LLMClient(settings)
        assert client.total_usage.total_tokens == 0
        assert client.total_usage.cost_usd == 0.0


class TestCountTokens:
    def test_returns_positive_int(self) -> None:
        count = count_tokens("hello world", model="gpt-4o")
        assert count > 0

    def test_empty_string(self) -> None:
        count = count_tokens("")
        assert count >= 0

    def test_longer_text_has_more_tokens(self) -> None:
        short = count_tokens("hi", model="gpt-4o")
        long = count_tokens(
            "This is a much longer sentence with many words.",
            model="gpt-4o",
        )
        assert long > short

    def test_fallback_on_unknown_model(self) -> None:
        # Should not raise even with unknown model
        count = count_tokens("test text", model="totally-fake-model-xyz")
        assert count > 0
