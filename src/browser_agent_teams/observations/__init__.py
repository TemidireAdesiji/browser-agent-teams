"""Observation types for the BrowserAgentTeams event system."""

from browser_agent_teams.observations.base import (
    Observation,
    ObservationKind,
)
from browser_agent_teams.observations.error import (
    ErrorObservation,
    TimeoutObservation,
)
from browser_agent_teams.observations.filesystem import (
    FileContentObservation,
    FileWrittenObservation,
)
from browser_agent_teams.observations.navigation import (
    PageContentObservation,
    SearchResultObservation,
)
from browser_agent_teams.observations.shell import (
    PythonOutputObservation,
    ShellOutputObservation,
)
from browser_agent_teams.observations.status import (
    DelegateResultObservation,
    UserMessageObservation,
)

AnyObservation = (
    ShellOutputObservation
    | PythonOutputObservation
    | PageContentObservation
    | SearchResultObservation
    | FileContentObservation
    | FileWrittenObservation
    | ErrorObservation
    | TimeoutObservation
    | UserMessageObservation
    | DelegateResultObservation
)

__all__ = [
    "AnyObservation",
    "DelegateResultObservation",
    "ErrorObservation",
    "FileContentObservation",
    "FileWrittenObservation",
    "Observation",
    "ObservationKind",
    "PageContentObservation",
    "PythonOutputObservation",
    "SearchResultObservation",
    "ShellOutputObservation",
    "TimeoutObservation",
    "UserMessageObservation",
]
