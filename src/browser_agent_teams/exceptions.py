"""
Domain-specific exception hierarchy for BrowserAgentTeams.

All public exceptions derive from :class:`BATError` so callers can catch
any framework error with a single ``except BATError`` clause.
"""

from __future__ import annotations


class BATError(Exception):
    """Base class for all BrowserAgentTeams exceptions."""


# ── LLM layer ────────────────────────────────────────────────────────────────


class LLMError(BATError):
    """Raised when the LLM client encounters an unrecoverable error."""


class ContextWindowExceededError(LLMError):
    """Token count exceeds the model's context window limit."""


class LLMRateLimitError(LLMError):
    """Provider returned a 429 / rate-limit response."""


class LLMMalformedResponseError(LLMError):
    """Model output could not be parsed into a valid Action."""

    def __init__(self, raw: str) -> None:
        super().__init__(f"Malformed LLM response: {raw!r}")
        self.raw = raw


class LLMNoActionError(LLMError):
    """Model returned a response with no recognisable action."""


# ── Agent layer ───────────────────────────────────────────────────────────────


class AgentError(BATError):
    """Raised by agent logic."""


class AgentStuckError(AgentError):
    """Agent has repeated the same action too many times."""


class AgentBudgetExceededError(AgentError):
    """Task cost exceeded the configured USD budget."""


class AgentMaxIterationsError(AgentError):
    """Agent reached its maximum iteration limit."""


class UnknownAgentError(AgentError):
    """Requested agent type is not registered."""

    def __init__(self, name: str) -> None:
        super().__init__(
            f"No agent registered under name {name!r}. "
            "Use AgentRegistry.register() first."
        )
        self.name = name


# ── Runtime layer ─────────────────────────────────────────────────────────────


class ExecutionError(BATError):
    """Raised by execution runtime."""


class RuntimeStartupError(ExecutionError):
    """Runtime failed to initialise (container start, port bind, etc.)."""


class CommandTimeoutError(ExecutionError):
    """A sandboxed command exceeded its time limit."""

    def __init__(self, command: str, timeout: int) -> None:
        super().__init__(f"Command timed out after {timeout}s: {command!r}")
        self.command = command
        self.timeout = timeout


class BrowserError(ExecutionError):
    """Browser automation encountered an unrecoverable error."""


# ── Storage layer ─────────────────────────────────────────────────────────────


class StorageError(BATError):
    """Raised by session storage backends."""


class SessionNotFoundError(StorageError):
    """Requested session ID does not exist in storage."""

    def __init__(self, session_id: str) -> None:
        super().__init__(f"Session not found: {session_id!r}")
        self.session_id = session_id


# ── Configuration ─────────────────────────────────────────────────────────────


class ConfigurationError(BATError):
    """Invalid or missing configuration."""
