"""Unit tests for observation types."""

from __future__ import annotations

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
    SearchResultEntry,
    SearchResultObservation,
)
from browser_agent_teams.observations.shell import (
    ShellOutputObservation,
)
from browser_agent_teams.observations.status import (
    DelegateResultObservation,
)


class TestShellOutputObservation:
    def test_success_defaults(self) -> None:
        obs = ShellOutputObservation(stdout="hello\n")
        assert obs.success is True
        assert obs.exit_code == 0

    def test_failure_on_nonzero_exit(self) -> None:
        obs = ShellOutputObservation(
            stdout="",
            stderr="command not found",
            exit_code=127,
            success=False,
        )
        assert obs.success is False
        assert obs.exit_code == 127

    def test_serialization(self) -> None:
        obs = ShellOutputObservation(stdout="out", stderr="err", exit_code=0)
        data = obs.model_dump()
        assert data["stdout"] == "out"
        assert data["success"] is True


class TestErrorObservation:
    def test_success_is_false(self) -> None:
        obs = ErrorObservation(
            error_type="FileNotFoundError",
            details="/tmp/x not found",
        )
        assert obs.success is False
        assert obs.error_type == "FileNotFoundError"


class TestTimeoutObservation:
    def test_timeout_fields(self) -> None:
        obs = TimeoutObservation(
            command="sleep 100",
            timeout_seconds=60,
        )
        assert obs.success is False
        assert obs.timeout_seconds == 60


class TestPageContentObservation:
    def test_basic_fields(self) -> None:
        obs = PageContentObservation(
            url="https://example.com",
            title="Example",
            text_content="# Hello",
        )
        assert obs.url == "https://example.com"
        assert obs.screenshot_b64 is None


class TestSearchResultObservation:
    def test_empty_results(self) -> None:
        obs = SearchResultObservation(query="test")
        assert obs.results == []

    def test_with_results(self) -> None:
        obs = SearchResultObservation(
            query="Python",
            results=[
                SearchResultEntry(
                    title="Python.org",
                    url="https://python.org",
                    snippet="Python home",
                )
            ],
        )
        assert len(obs.results) == 1
        assert obs.results[0].title == "Python.org"


class TestFileObservations:
    def test_file_content(self) -> None:
        obs = FileContentObservation(
            path="test.py",
            content="x = 1\n",
            total_lines=1,
        )
        assert obs.path == "test.py"

    def test_file_written(self) -> None:
        obs = FileWrittenObservation(path="out.txt", bytes_written=100)
        assert obs.bytes_written == 100


class TestDelegateResultObservation:
    def test_delegate_result(self) -> None:
        obs = DelegateResultObservation(
            agent_name="WebNavigator",
            result="Found the answer",
            sub_session_id="abc",
        )
        assert obs.agent_name == "WebNavigator"
        assert obs.success is True
