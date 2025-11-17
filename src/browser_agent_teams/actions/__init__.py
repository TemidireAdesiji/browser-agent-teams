"""Action types for the BrowserAgentTeams event system."""

from browser_agent_teams.actions.base import Action, ActionKind
from browser_agent_teams.actions.control import (
    DelegateAction,
    FinishAction,
    MessageAction,
    PauseAction,
)
from browser_agent_teams.actions.filesystem import (
    EditFileAction,
    ReadFileAction,
    WriteFileAction,
)
from browser_agent_teams.actions.navigation import (
    BrowseAction,
    InteractAction,
    SearchWebAction,
)
from browser_agent_teams.actions.shell import (
    PythonAction,
    ShellAction,
)

AnyAction = (
    ShellAction
    | PythonAction
    | BrowseAction
    | InteractAction
    | SearchWebAction
    | ReadFileAction
    | WriteFileAction
    | EditFileAction
    | MessageAction
    | DelegateAction
    | FinishAction
    | PauseAction
)

__all__ = [
    "Action",
    "ActionKind",
    "AnyAction",
    "BrowseAction",
    "DelegateAction",
    "EditFileAction",
    "FinishAction",
    "InteractAction",
    "MessageAction",
    "PauseAction",
    "PythonAction",
    "ReadFileAction",
    "SearchWebAction",
    "ShellAction",
    "WriteFileAction",
]
