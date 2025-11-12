"""
Hierarchical configuration system for BrowserAgentTeams.

Settings are loaded from (lowest to highest priority):
1. Built-in defaults
2. TOML config file (``BAT_CONFIG_FILE`` env var, default ``./bat.toml``)
3. Environment variables (``BAT_*`` prefix)

Usage::

    from browser_agent_teams.config.settings import Settings, load_settings

    # Auto-detect from environment
    settings = load_settings()

    # Explicit config file
    settings = load_settings(config_path="/path/to/bat.toml")

    # Programmatic
    settings = Settings(
        llm=LLMSettings(model="claude-3-5-sonnet-20241022", api_key="sk-..."),
    )
"""

from __future__ import annotations

import os
from enum import StrEnum
from pathlib import Path
from typing import Any

import toml
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class CondensationStrategy(StrEnum):
    """History condensation strategies."""

    NOOP = "noop"
    WINDOW = "window"
    SUMMARIZE = "summarize"


class RuntimeBackend(StrEnum):
    """Available execution runtime backends."""

    LOCAL = "local"
    DOCKER = "docker"


class StorageBackend(StrEnum):
    """Available session storage backends."""

    MEMORY = "memory"
    FILESYSTEM = "filesystem"
    S3 = "s3"


class LLMSettings(BaseSettings):
    """Language model configuration."""

    model_config = SettingsConfigDict(
        env_prefix="BAT_LLM_", env_file=".env", extra="ignore"
    )

    model: str = Field(
        default="gpt-4o",
        description="LLM model identifier (litellm format)",
    )
    api_key: SecretStr | None = Field(
        default=None,
        description="API key for the LLM provider",
    )
    base_url: str | None = Field(
        default=None,
        description="Custom API endpoint URL",
    )
    temperature: float = Field(
        default=0.0,
        description="Sampling temperature (0=deterministic, max 2.0)",
    )
    max_output_tokens: int | None = Field(
        default=None,
        gt=0,
        description="Maximum tokens to generate per response",
    )
    max_input_tokens: int | None = Field(
        default=None,
        gt=0,
        description="Maximum context window size (0=use model default)",
    )
    timeout: int = Field(
        default=120,
        gt=0,
        description="Request timeout in seconds",
    )
    disable_vision: bool = Field(
        default=False,
        description="Disable image/screenshot inputs",
    )
    prompt_caching: bool = Field(
        default=False,
        description="Enable provider-level prompt caching (Anthropic)",
    )

    @field_validator("temperature")
    @classmethod
    def clamp_temperature(cls, v: float) -> float:
        return round(max(0.0, min(2.0, v)), 4)


class AgentSettings(BaseSettings):
    """Agent behaviour configuration."""

    model_config = SettingsConfigDict(
        env_prefix="BAT_AGENT_", env_file=".env", extra="ignore"
    )

    default_agent: str = Field(
        default="CodeExecutor",
        description="Default agent type (CodeExecutor, WebNavigator, Coordinator)",
    )
    enable_browser: bool = Field(
        default=True,
        description="Allow agents to use the browser tool",
    )
    enable_jupyter: bool = Field(
        default=True,
        description="Allow agents to execute Python via IPython kernel",
    )
    max_iterations: int = Field(
        default=100,
        gt=0,
        description="Maximum agent steps per task",
    )
    max_budget_usd: float = Field(
        default=0.0,
        ge=0.0,
        description="LLM cost budget per task in USD (0=unlimited)",
    )
    condensation_strategy: CondensationStrategy = Field(
        default=CondensationStrategy.WINDOW,
        description="History condensation strategy",
    )
    condensation_window: int = Field(
        default=40,
        gt=0,
        description="Number of recent events to keep (window strategy)",
    )


class SandboxSettings(BaseSettings):
    """Sandbox execution environment settings."""

    model_config = SettingsConfigDict(
        env_prefix="BAT_SANDBOX_", env_file=".env", extra="ignore"
    )

    container_image: str = Field(
        default="nikolaik/python-nodejs:python3.12-nodejs22",
        description="Docker base image for sandboxed execution",
    )
    execution_timeout: int = Field(
        default=120,
        gt=0,
        description="Max seconds per shell command",
    )
    use_host_network: bool = Field(
        default=False,
        description="Use host network inside the container",
    )
    extra_dependencies: str = Field(
        default="",
        description="Space-separated pip packages to install at runtime",
    )
    user_id: int = Field(
        default=1000,
        description="UID for commands inside the container",
    )


class RuntimeSettings(BaseSettings):
    """Execution runtime configuration."""

    model_config = SettingsConfigDict(
        env_prefix="BAT_RUNTIME_", env_file=".env", extra="ignore"
    )

    backend: RuntimeBackend = Field(
        default=RuntimeBackend.LOCAL,
        description="Execution backend",
    )
    workspace_path: Path = Field(
        default=Path("./workspace"),
        description="Host directory mounted as agent workspace",
    )
    sandbox: SandboxSettings = Field(default_factory=SandboxSettings)


class StorageSettings(BaseSettings):
    """Session persistence configuration."""

    model_config = SettingsConfigDict(
        env_prefix="BAT_STORAGE_", env_file=".env", extra="ignore"
    )

    backend: StorageBackend = Field(
        default=StorageBackend.FILESYSTEM,
        description="Storage backend for session data",
    )
    root_path: Path = Field(
        default=Path("~/.bat/sessions"),
        description="Root path for filesystem storage",
    )
    s3_bucket: str | None = Field(
        default=None,
        description="S3 bucket name (s3 backend only)",
    )
    s3_prefix: str = Field(
        default="bat-sessions/",
        description="Key prefix for S3 objects",
    )

    @model_validator(mode="after")
    def resolve_home(self) -> StorageSettings:
        self.root_path = self.root_path.expanduser().resolve()
        return self


class Settings(BaseSettings):
    """Root configuration object.

    All sub-settings can be overridden by environment variables using the
    ``BAT_<SECTION>_<KEY>`` pattern, e.g.::

        BAT_LLM_MODEL=claude-3-5-sonnet-20241022
        BAT_AGENT_MAX_ITERATIONS=50
        BAT_RUNTIME_BACKEND=docker
    """

    model_config = SettingsConfigDict(
        env_prefix="BAT_", env_file=".env", extra="ignore"
    )

    debug: bool = Field(
        default=False,
        description="Enable verbose debug logging",
    )
    workspace_path: Path = Field(
        default=Path("./workspace"),
        description="Working directory for agent tasks",
    )
    trajectory_path: Path | None = Field(
        default=None,
        description="Directory to save event trajectories as JSON",
    )
    llm: LLMSettings = Field(default_factory=LLMSettings)
    agent: AgentSettings = Field(default_factory=AgentSettings)
    runtime: RuntimeSettings = Field(default_factory=RuntimeSettings)
    storage: StorageSettings = Field(default_factory=StorageSettings)

    @model_validator(mode="after")
    def sync_workspace(self) -> Settings:
        """Ensure runtime workspace matches top-level workspace_path."""
        self.runtime.workspace_path = (
            self.workspace_path.expanduser().resolve()
        )
        return self


def load_settings(config_path: str | Path | None = None) -> Settings:
    """Load settings from TOML file merged with environment variables.

    The TOML file is found via (in order):
    1. ``config_path`` argument
    2. ``BAT_CONFIG_FILE`` environment variable
    3. ``./bat.toml`` in the current directory

    Args:
        config_path: Explicit path to a TOML configuration file.

    Returns:
        Merged :class:`Settings` instance.

    Raises:
        FileNotFoundError: If an explicit ``config_path`` is given but missing.
        ValueError: If the TOML file contains invalid keys or values.
    """
    resolved: Path | None = None
    if config_path is not None:
        resolved = Path(config_path)
        if not resolved.exists():
            raise FileNotFoundError(f"Config file not found: {resolved}")
    else:
        env_path = os.environ.get("BAT_CONFIG_FILE")
        if env_path:
            resolved = Path(env_path)
        elif Path("bat.toml").exists():
            resolved = Path("bat.toml")

    overrides: dict[str, Any] = {}
    if resolved is not None:
        raw = toml.load(resolved)
        # Flatten nested TOML sections into field overrides
        overrides = raw

    return Settings.model_validate(overrides)
