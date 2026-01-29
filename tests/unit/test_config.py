"""Unit tests for configuration loading."""

from __future__ import annotations

from pathlib import Path

import pytest

from browser_agent_teams.config.settings import (
    LLMSettings,
    RuntimeBackend,
    Settings,
    load_settings,
)


class TestLLMSettings:
    def test_defaults(self) -> None:
        s = LLMSettings()
        assert s.model == "gpt-4o"
        assert s.temperature == 0.0
        assert s.api_key is None

    def test_temperature_clamped(self) -> None:
        s = LLMSettings(temperature=3.0)
        assert s.temperature == 2.0

    def test_temperature_clamped_low(self) -> None:
        s = LLMSettings(temperature=-1.0)
        assert s.temperature == 0.0


class TestSettings:
    def test_default_construction(self) -> None:
        s = Settings()
        assert s.debug is False
        assert s.llm.model == "gpt-4o"
        assert s.agent.default_agent == "CodeExecutor"
        assert s.runtime.backend == RuntimeBackend.LOCAL

    def test_workspace_resolved(self, tmp_path: Path) -> None:
        s = Settings(workspace_path=tmp_path / "ws")
        assert s.runtime.workspace_path == (tmp_path / "ws").resolve()

    def test_env_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("BAT_DEBUG", "true")
        s = Settings()
        assert s.debug is True


class TestLoadSettings:
    def test_missing_explicit_file_raises(self) -> None:
        with pytest.raises(FileNotFoundError):
            load_settings("/nonexistent/bat.toml")

    def test_no_config_returns_defaults(self) -> None:
        s = load_settings()
        assert isinstance(s, Settings)

    def test_toml_file_loaded(self, tmp_path: Path) -> None:
        toml = tmp_path / "bat.toml"
        toml.write_text('[llm]\nmodel = "claude-3-5-sonnet-20241022"\n')
        s = load_settings(config_path=toml)
        assert s.llm.model == "claude-3-5-sonnet-20241022"
