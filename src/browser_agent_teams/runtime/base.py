"""Abstract runtime interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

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
from browser_agent_teams.observations.base import Observation


class Runtime(ABC):
    """Abstract execution backend.

    Subclasses implement the action execution methods. The
    :meth:`execute` dispatcher routes to the correct method based on
    the action kind.
    """

    @abstractmethod
    async def setup(self) -> None:
        """Initialise the runtime environment."""

    @abstractmethod
    async def teardown(self) -> None:
        """Release runtime resources."""

    @abstractmethod
    async def run_shell(self, action: ShellAction) -> Observation:
        """Execute a shell command."""

    @abstractmethod
    async def run_python(self, action: PythonAction) -> Observation:
        """Execute Python code in an IPython kernel."""

    @abstractmethod
    async def browse(self, action: BrowseAction) -> Observation:
        """Navigate to a URL and return page content."""

    @abstractmethod
    async def interact(self, action: InteractAction) -> Observation:
        """Perform a BrowserGym interaction."""

    @abstractmethod
    async def search_web(self, action: SearchWebAction) -> Observation:
        """Execute a Tavily web search."""

    @abstractmethod
    async def read_file(self, action: ReadFileAction) -> Observation:
        """Read file content from the workspace."""

    @abstractmethod
    async def write_file(self, action: WriteFileAction) -> Observation:
        """Write content to a workspace file."""

    @abstractmethod
    async def edit_file(self, action: EditFileAction) -> Observation:
        """Apply a string-replacement edit to a workspace file."""

    async def execute(
        self,
        action: (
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
        ),
    ) -> Observation:
        """Dispatch *action* to the appropriate handler method.

        Control-flow actions (Finish, Pause, Message, Delegate) are
        returned to the caller without execution.

        Args:
            action: Any action type.

        Returns:
            The resulting :class:`Observation`.
        """
        from browser_agent_teams.observations.status import (
            UserMessageObservation,
        )

        match action:
            case ShellAction():
                return await self.run_shell(action)
            case PythonAction():
                return await self.run_python(action)
            case BrowseAction():
                return await self.browse(action)
            case InteractAction():
                return await self.interact(action)
            case SearchWebAction():
                return await self.search_web(action)
            case ReadFileAction():
                return await self.read_file(action)
            case WriteFileAction():
                return await self.write_file(action)
            case EditFileAction():
                return await self.edit_file(action)
            case _:
                # Control-flow actions don't need runtime execution
                return UserMessageObservation(
                    content="Control action acknowledged."
                )
