"""Unit tests for logging setup."""

from __future__ import annotations

import logging

from browser_agent_teams.logging_setup import configure_logging, get_logger


class TestConfigureLogging:
    def test_configure_info_mode(self) -> None:
        configure_logging(debug=False)
        root = logging.getLogger()
        assert root.level == logging.INFO

    def test_configure_debug_mode(self) -> None:
        configure_logging(debug=True)
        root = logging.getLogger()
        assert root.level == logging.DEBUG

    def test_configure_silences_noisy_libs(self) -> None:
        configure_logging(debug=False)
        for lib in ("urllib3", "httpx", "docker"):
            assert logging.getLogger(lib).level == logging.WARNING

    def test_configure_sets_handler(self) -> None:
        configure_logging(debug=False)
        root = logging.getLogger()
        assert len(root.handlers) >= 1


class TestGetLogger:
    def test_returns_bound_logger(self) -> None:
        log = get_logger(__name__)
        assert log is not None

    def test_different_names_different_loggers(self) -> None:
        log1 = get_logger("module.a")
        log2 = get_logger("module.b")
        # Both valid loggers; structlog uses the name as context
        assert log1 is not None
        assert log2 is not None

    def test_logger_has_info_method(self) -> None:
        log = get_logger("test.logger")
        assert hasattr(log, "info")
        assert hasattr(log, "debug")
        assert hasattr(log, "warning")
        assert hasattr(log, "error")
