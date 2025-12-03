"""Token counting utilities."""

from __future__ import annotations

import litellm


def count_tokens(text: str, model: str = "gpt-4o") -> int:
    """Count tokens for *text* using the tokenizer for *model*.

    Falls back to a character-based approximation (÷4) if the model's
    tokenizer is unavailable.

    Args:
        text: Input text.
        model: Model identifier for selecting the tokenizer.

    Returns:
        Estimated token count.
    """
    try:
        token_counter = getattr(litellm, "token_counter")  # noqa: B009
        return int(token_counter(model=model, text=text))
    except Exception:
        return max(1, len(text) // 4)
