# Contributing to BrowserAgentTeams

Thank you for your interest in contributing! This guide covers
everything you need to get started.

---

## Table of Contents

- [Development Setup](#development-setup)
- [Project Structure](#project-structure)
- [Making Changes](#making-changes)
- [Testing](#testing)
- [Code Style](#code-style)
- [Submitting a Pull Request](#submitting-a-pull-request)
- [Reporting Issues](#reporting-issues)

---

## Development Setup

### Prerequisites

- Python 3.12+
- Git
- Docker (optional, for Docker runtime tests)

### Installation

```bash
# Fork and clone the repository
git clone https://github.com/yourusername/BrowserAgentTeams
cd BrowserAgentTeams

# Install in editable mode with all extras
pip install -e ".[dev,test]"

# Install Playwright browser for browser tests
playwright install chromium

# Install pre-commit hooks
pre-commit install
```

### Verify Setup

```bash
pytest tests/unit -v          # Should pass all tests
ruff check src/ tests/        # Should show no errors
mypy src/browser_agent_teams  # Should show no errors
```

---

## Project Structure

```
src/browser_agent_teams/
├── agents/         # Agent implementations (CodeExecutor, WebNavigator, Coordinator)
├── actions/        # Immutable action types (what agents emit)
├── observations/   # Immutable observation types (what runtime returns)
├── runtime/        # Execution backends (local subprocess, Docker, browser)
├── context/        # Session state, event history, condensers
├── llm/            # LLM client wrapping litellm
├── server/         # FastAPI REST + WebSocket server
├── storage/        # Session persistence (filesystem, S3)
├── config/         # Pydantic settings
├── loop.py         # Main AgentSession execution loop
├── cli.py          # Click CLI entry point
├── logging_setup.py
└── exceptions.py

tests/
├── unit/           # Tests that run without external services
├── integration/    # Tests that may use the local filesystem or network
└── e2e/            # End-to-end tests (require full stack)

examples/           # Runnable examples with READMEs
docs/               # Architecture and configuration docs
```

---

## Making Changes

### Adding a New Agent

1. Create `src/browser_agent_teams/agents/my_agent.py`
2. Subclass `Agent` and implement `step(task, history) -> Action`
3. Register in `src/browser_agent_teams/agents/__init__.py`:

   ```python
   AgentRegistry.register("MyAgent", MyAgent)
   ```

4. Add unit tests in `tests/unit/test_agents.py`

### Adding a New Action Type

1. Add a Pydantic model in the appropriate `actions/` submodule
2. Add a `Literal[ActionKind.MY_ACTION]` kind field
3. Add the new `ActionKind` value to `ActionKind` enum in `actions/base.py`
4. Export from `actions/__init__.py`
5. Handle in `Runtime.execute()` in `runtime/base.py`
6. Add a corresponding Observation type
7. Write tests

### Adding a New Runtime Backend

1. Subclass `Runtime` in `runtime/my_backend.py`
2. Implement all abstract methods
3. Add to `RuntimeBackend` enum in `config/settings.py`
4. Handle in `AgentSession.__aenter__()` in `loop.py`
5. Document in `docs/architecture.md`

---

## Testing

### Running Tests

```bash
# Fast: unit tests only
pytest tests/unit -v

# Unit + integration
pytest tests/unit tests/integration -v

# With coverage (must reach 80%+)
pytest tests/unit tests/integration \
  --cov=browser_agent_teams \
  --cov-report=term-missing

# Single test file
pytest tests/unit/test_actions.py -v -x
```

### Writing Tests

- **Unit tests** go in `tests/unit/` and must not require external services
- Use `pytest-mock` / `unittest.mock` for external dependencies
- Test names should read like documentation:
  `test_empty_command_rejected`, `test_path_traversal_blocked`
- Use fixtures from `tests/conftest.py` for common setup
- Mark tests with `@pytest.mark.integration` if they need network/Docker

### Test Coverage

- Target: **80%+ coverage** on `src/browser_agent_teams/`
- New features must include tests
- Bug fixes should include a regression test

---

## Code Style

This project uses **Ruff** for linting and formatting.

### Rules

- All lines **≤ 79 characters**
- Full **type annotations** on all public functions and methods
- **No `TODO` comments** in merged code — create an issue instead
- **No debug `print()`** statements — use `log = get_logger(__name__)`
- **No hardcoded secrets** — use environment variables
- Specific exception types — `ValueError` not `Exception`
- `from __future__ import annotations` at the top of every module

### Running Style Checks

```bash
ruff check src/ tests/        # Lint
ruff format src/ tests/       # Auto-format
mypy src/browser_agent_teams  # Type check
```

All three must pass with zero errors before submitting a PR.

---

## Submitting a Pull Request

1. **Create a branch** from `main`:

   ```bash
   git checkout -b feature/my-feature
   ```

2. **Make your changes** following the guidelines above

3. **Run the full check suite**:

   ```bash
   ruff check src/ tests/ && ruff format --check src/ tests/
   mypy src/browser_agent_teams --ignore-missing-imports
   pytest tests/unit tests/integration -v --cov=browser_agent_teams
   ```

4. **Commit** with a clear message:

   ```bash
   git commit -m "feat: add MyAgent for specialized task handling"
   ```

5. **Push and open a PR** against `main`

### PR Checklist

- [ ] Tests pass (`pytest tests/unit tests/integration`)
- [ ] Coverage ≥ 80%
- [ ] No ruff errors or warnings
- [ ] No mypy errors
- [ ] Documentation updated if adding features
- [ ] `bat.example.toml` updated if adding new config options
- [ ] New examples added if demonstrating new agent capabilities

---

## Reporting Issues

When reporting a bug, include:

1. **BrowserAgentTeams version**: `bat --version`
2. **Python version**: `python --version`
3. **OS and platform**
4. **Minimal reproduction steps**
5. **Expected vs actual behaviour**
6. **Full error traceback** (with `--debug` flag)

For feature requests, describe the use case and expected behaviour.

---

## Code of Conduct

Be respectful and constructive. We follow the
[Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
