"""Unit tests for action types."""

from __future__ import annotations

import pytest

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
    SearchWebAction,
)
from browser_agent_teams.actions.shell import PythonAction, ShellAction


class TestShellAction:
    def test_basic_construction(self) -> None:
        action = ShellAction(command="ls -la")
        assert action.command == "ls -la"
        assert action.timeout is None
        assert action.workdir is None

    def test_with_timeout(self) -> None:
        action = ShellAction(command="sleep 1", timeout=30)
        assert action.timeout == 30

    def test_empty_command_rejected(self) -> None:
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            ShellAction(command="")

    def test_immutable(self) -> None:
        from pydantic import ValidationError

        action = ShellAction(command="echo hi")
        with pytest.raises((ValidationError, TypeError)):
            action.command = "echo bye"  # type: ignore[misc]

    def test_serialization_round_trip(self) -> None:
        action = ShellAction(command="ls", timeout=60)
        data = action.model_dump()
        restored = ShellAction.model_validate(data)
        assert restored.command == action.command
        assert restored.timeout == action.timeout

    def test_kind_is_shell(self) -> None:
        action = ShellAction(command="pwd")
        assert action.kind == "shell"


class TestPythonAction:
    def test_basic_construction(self) -> None:
        action = PythonAction(code="print('hello')")
        assert action.code == "print('hello')"
        assert action.kernel_id is None

    def test_with_kernel_id(self) -> None:
        action = PythonAction(code="x = 1", kernel_id="k1")
        assert action.kernel_id == "k1"


class TestBrowseAction:
    def test_url_stored(self) -> None:
        action = BrowseAction(url="https://example.com")
        assert action.url == "https://example.com"
        assert action.screenshot is True

    def test_no_screenshot(self) -> None:
        action = BrowseAction(url="https://example.com", screenshot=False)
        assert action.screenshot is False


class TestSearchWebAction:
    def test_default_max_results(self) -> None:
        action = SearchWebAction(query="Python")
        assert action.max_results == 5

    def test_custom_max_results(self) -> None:
        action = SearchWebAction(query="Python", max_results=10)
        assert action.max_results == 10

    def test_max_results_clamped(self) -> None:
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            SearchWebAction(query="q", max_results=25)


class TestFileActions:
    def test_read_file_defaults(self) -> None:
        action = ReadFileAction(path="file.txt")
        assert action.start_line == 1
        assert action.end_line is None

    def test_write_file(self) -> None:
        action = WriteFileAction(path="out.txt", content="hello")
        assert action.create_dirs is True

    def test_edit_file(self) -> None:
        action = EditFileAction(
            path="a.py",
            old_content="x = 1",
            new_content="x = 2",
        )
        assert action.path == "a.py"


class TestControlActions:
    def test_finish_action_defaults(self) -> None:
        action = FinishAction()
        assert action.success is True
        assert action.response == ""

    def test_finish_with_response(self) -> None:
        action = FinishAction(response="All done!", success=True)
        assert action.response == "All done!"

    def test_delegate_action(self) -> None:
        action = DelegateAction(
            agent_name="WebNavigator",
            task="Find the docs",
        )
        assert action.agent_name == "WebNavigator"
        assert action.context == {}

    def test_message_expect_reply(self) -> None:
        action = MessageAction(content="Are you sure?", expect_reply=True)
        assert action.expect_reply is True

    def test_pause_action(self) -> None:
        action = PauseAction(reason="User requested pause")
        assert action.reason == "User requested pause"
