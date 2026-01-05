"""Abstract agent base class and registry."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, ClassVar

from browser_agent_teams.config.settings import Settings
from browser_agent_teams.exceptions import UnknownAgentError

if TYPE_CHECKING:
    from browser_agent_teams.actions.base import Action
    from browser_agent_teams.context.history import EventHistory
    from browser_agent_teams.llm.client import LLMClient


class Agent(ABC):
    """Abstract base for all agent implementations.

    Each agent exposes a single :meth:`step` method that receives the
    current event history and returns the next :class:`Action` to
    take.

    Args:
        llm: LLM client for generating completions.
        settings: Application configuration.
    """

    name: str = "Agent"
    version: str = "1.0"

    def __init__(
        self,
        llm: LLMClient,
        settings: Settings,
    ) -> None:
        self._llm = llm
        self._settings = settings

    @abstractmethod
    async def step(
        self,
        task: str,
        history: EventHistory,
    ) -> Action:
        """Decide the next action given task context and history.

        Args:
            task: The original task description.
            history: Event history up to (and including) the most
                recent observation.

        Returns:
            The next :class:`Action` to execute.
        """

    def reset(self) -> None:
        """Reset any per-task internal state (no-op by default)."""
        return  # Subclasses may override for stateful agents


class AgentRegistry:
    """Thread-safe registry mapping names to agent classes."""

    _registry: ClassVar[dict[str, type[Agent]]] = {}

    @classmethod
    def register(cls, name: str, agent_cls: type[Agent]) -> None:
        """Register *agent_cls* under *name*.

        Args:
            name: Unique identifier (e.g. ``"WebNavigator"``).
            agent_cls: Agent subclass to register.
        """
        cls._registry[name] = agent_cls

    @classmethod
    def create(
        cls,
        name: str,
        llm: LLMClient,
        settings: Settings,
    ) -> Agent:
        """Instantiate a registered agent by name.

        Args:
            name: Registered agent type name.
            llm: LLM client to inject.
            settings: Settings to inject.

        Returns:
            Configured :class:`Agent` instance.

        Raises:
            UnknownAgentError: If *name* is not registered.
        """
        if name not in cls._registry:
            raise UnknownAgentError(name)
        return cls._registry[name](llm=llm, settings=settings)

    @classmethod
    def available(cls) -> list[str]:
        """Return names of all registered agent types."""
        return list(cls._registry.keys())
