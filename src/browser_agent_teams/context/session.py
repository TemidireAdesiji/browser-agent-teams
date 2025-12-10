"""
Session state management for agent runs.

Each agent run is associated with a :class:`SessionState` that tracks
progress, cost, and accumulated events across the entire lifecycle.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from browser_agent_teams.actions.base import Action
from browser_agent_teams.observations.base import Observation


class TaskStatus(StrEnum):
    """Lifecycle state of an agent session."""

    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    FINISHED = "finished"
    ERROR = "error"


class CostMetrics(BaseModel):
    """Running cost and token counters for a session."""

    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    num_llm_calls: int = 0

    def add(
        self,
        prompt: int,
        completion: int,
        cost: float,
    ) -> None:
        """Accumulate usage from one LLM call."""
        self.prompt_tokens += prompt
        self.completion_tokens += completion
        self.total_tokens += prompt + completion
        self.cost_usd += cost
        self.num_llm_calls += 1


class EventRecord(BaseModel):
    """Timestamped action/observation pair in session history."""

    sequence: int = Field(description="Zero-based event index")
    action: dict[str, Any] = Field(description="Serialised action")
    observation: dict[str, Any] | None = Field(
        default=None,
        description=("Serialised observation (None if pending)"),
    )
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SessionState(BaseModel):
    """Full state of a running or completed agent session.

    Persisted to storage so sessions can be resumed across restarts.

    Attributes:
        session_id: Unique session identifier.
        task: Original natural-language task description.
        agent_name: Agent type handling this session.
        status: Current lifecycle status.
        iteration: Number of completed agent steps.
        final_response: Agent's concluding answer (set on finish).
        metrics: Accumulated LLM cost and token metrics.
        events: Ordered action/observation history.
        extra: Free-form metadata (e.g. for sub-agent state).
    """

    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task: str = Field(description="Original task")
    agent_name: str = Field(description="Agent type name")
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    iteration: int = Field(default=0)
    final_response: str = Field(default="")
    metrics: CostMetrics = Field(default_factory=CostMetrics)
    events: list[EventRecord] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    extra: dict[str, Any] = Field(default_factory=dict)

    def record(
        self,
        action: Action,
        observation: Observation | None = None,
    ) -> EventRecord:
        """Append an action/observation pair to session history.

        Args:
            action: The action emitted by the agent.
            observation: The resulting observation (can be added
                later).

        Returns:
            The created :class:`EventRecord`.
        """
        event = EventRecord(
            sequence=len(self.events),
            action=action.model_dump(),
            observation=(observation.model_dump() if observation else None),
        )
        self.events.append(event)
        self.updated_at = datetime.now(UTC)
        return event

    def mark_running(self) -> None:
        self.status = TaskStatus.RUNNING
        self.updated_at = datetime.now(UTC)

    def mark_finished(self, response: str) -> None:
        self.status = TaskStatus.FINISHED
        self.final_response = response
        self.updated_at = datetime.now(UTC)

    def mark_error(self, message: str) -> None:
        self.status = TaskStatus.ERROR
        self.final_response = message
        self.updated_at = datetime.now(UTC)
