<p align="center"><img src="assets/banner.png" alt="BrowserAgentTeams"/></p>

<h1 align="center">BrowserAgentTeams</h1>
<p align="center">Multi-agent AI framework for browser automation, code execution, and orchestrated web research</p>

<p align="center">
  <a href="https://github.com/TemidireAdesiji/browser-agent-teams/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/TemidireAdesiji/browser-agent-teams/ci.yml?branch=main&label=CI" alt="CI" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT" /></a>
  <img src="https://img.shields.io/badge/python-%3E%3D3.12-blue" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/version-0.1.0--beta-orange" alt="Version 0.1.0 Beta" />
  <img src="https://img.shields.io/badge/LLM-litellm%20100%2B%20providers-purple" alt="litellm" />
</p>

---

**Navigation:**
[What it does](#what-it-does) |
[Architecture](#architecture) |
[Quick Start](#quick-start) |
[CLI Reference](#cli-reference) |
[API Reference](#api-reference) |
[Configuration](#configuration) |
[Design Decisions](#design-decisions) |
[Known Limitations](#known-limitations) |
[Contributing](#contributing)

---

## What it does

BrowserAgentTeams runs teams of specialized AI agents that autonomously complete multi-step tasks. Each agent can browse the web, execute shell commands and Python code, read and write files, and delegate subtasks to other agents.

**Built-in agents:**

| Agent | What it does |
|-------|-------------|
| `CodeExecutor` | Shell commands, Python execution, file read/write/edit |
| `WebNavigator` | URL browsing via Playwright, semantic web search via Tavily |
| `Coordinator` | Decomposes complex goals and delegates to other agents |

Any LLM provider supported by [litellm](https://github.com/BerriAI/litellm) works out of the box: OpenAI, Anthropic, Google, Mistral, local Ollama models, and 100+ others.

Sessions are persisted to disk (or S3), and every action and observation is logged in a structured event history. The framework exposes both a `bat` CLI and a FastAPI server with WebSocket support for programmatic access.

---

## Tech Stack

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Playwright-45ba4b?logo=playwright&logoColor=white" />
  <img src="https://img.shields.io/badge/Pydantic-E92063?logo=pydantic&logoColor=white" />
  <img src="https://img.shields.io/badge/litellm-8A2BE2" />
  <img src="https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/AWS%20S3-569A31?logo=amazons3&logoColor=white" />
  <img src="https://img.shields.io/badge/structlog-black" />
</p>

---

## Architecture

<p align="center"><img src="assets/architecture.png" alt="BrowserAgentTeams Architecture" /></p>

The system is organized into six layers:

```
Client (CLI / REST / WebSocket)
       |
  AgentSession  (loop.py — orchestrates iterations)
       |
  Agent  (CodeExecutor | WebNavigator | Coordinator)
    |        |
  LLMClient  |
  (litellm)  |
             |
         Runtime  (Local | Docker)
           |- Shell / Python execution
           |- File I/O
           |- BrowserDriver (Playwright)
           |- Web search (Tavily)
             |
         Storage  (Memory | Filesystem | S3)
```

**Data flow per iteration:**

1. `AgentSession` passes the task and event history to the agent
2. The agent calls the LLM and parses the response into a typed `Action`
3. The runtime executes the action and returns an `Observation`
4. The action/observation pair is appended to `EventHistory`
5. A `Condenser` trims or summarizes history when it grows too long
6. The loop repeats until the agent emits `FinishAction` or a limit is hit
7. The session is persisted to the configured storage backend

---

## Quick Start

### Prerequisites

- Python 3.12+
- An API key for your chosen LLM provider
- For web search: a [Tavily API key](https://tavily.com)
- For Docker sandbox: Docker Desktop or Docker Engine

### Install

```bash
pip install browser-agent-teams
playwright install chromium
```

### Configure

The minimum required config is an LLM model and API key. Set them as environment variables:

```bash
export BAT_LLM_MODEL=gpt-4o          # any litellm model string
export BAT_LLM_API_KEY=sk-...        # provider API key
export TAVILY_API_KEY=tvly-...       # web search (optional)
```

Or create a `bat.toml` in your working directory:

```toml
[llm]
model = "gpt-4o"
api_key = "sk-..."

[agent]
max_iterations = 50
```

### Run a task

```bash
# Run via CLI
bat run "Write a Python script that checks if a URL is reachable"

# Specify agent and model
bat run "Summarize the top HN stories today" \
  --agent WebNavigator \
  --model claude-3-5-sonnet-20241022

# Start the API server
python -m browser_agent_teams.server.app
# or
uvicorn browser_agent_teams.server.app:app --port 3000
```

### Use as a library

```python
import asyncio
from browser_agent_teams import AgentSession, Settings

async def main():
    settings = Settings()
    async with AgentSession(settings=settings) as session:
        result = await session.run(
            task="Find the latest Python release and summarize its changes",
            agent_name="WebNavigator",
        )
    print(result.final_response)
    print(f"Cost: ${result.cost_usd:.4f}")

asyncio.run(main())
```

---

## CLI Reference

The `bat` command is the primary interface for running tasks and inspecting sessions.

### `bat run`

```
bat run TASK [OPTIONS]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--agent NAME` | `CodeExecutor` | Agent to use: `CodeExecutor`, `WebNavigator`, `Coordinator` |
| `--model MODEL` | from config | LLM model string (litellm format) |
| `--config PATH` | `./bat.toml` | Path to config file |
| `--workspace DIR` | `./workspace` | Working directory for file operations |
| `--max-iterations N` | `100` | Maximum agent loop iterations |
| `--debug` | off | Enable debug logging to stderr |
| `--output-json` | off | Print full session JSON instead of formatted output |

**Examples:**

```bash
bat run "Create a REST API that stores todos in SQLite" --agent CodeExecutor
bat run "What is the current price of BTC?" --agent WebNavigator --debug
bat run "Research and write a blog post about Rust's ownership model" \
  --agent Coordinator --model claude-3-5-sonnet-20241022
```

### `bat sessions`

```bash
bat sessions list                    # list all persisted sessions
bat sessions show SESSION_ID         # print full session JSON
```

---

## API Reference

The server exposes REST endpoints for session management and a WebSocket for real-time interaction.

Default base URL: `http://localhost:3000`

### Health

```
GET /health
```

Response:
```json
{"status": "ok"}
```

### Sessions

```
GET /api/v1/sessions
```

Returns a paginated list of session summaries.

```json
[
  {
    "session_id": "abc123",
    "task": "Write a fibonacci function",
    "agent_name": "CodeExecutor",
    "status": "finished",
    "iterations": 4,
    "cost_usd": 0.0031
  }
]
```

---

```
GET /api/v1/sessions/{session_id}
```

Returns the full session state including all events.

---

```
DELETE /api/v1/sessions/{session_id}
```

Deletes the session. Returns `204 No Content`.

---

### WebSocket

```
WS /ws
```

Connect, then send a run request:

```json
{"type": "run", "task": "List files in /tmp", "agent": "CodeExecutor"}
```

The server responds in sequence:

```json
{"type": "ack", "session_id": "abc123", "task": "List files in /tmp"}
```

```json
{"type": "finished", "response": "...", "success": true, "iterations": 2, "cost_usd": 0.0008}
```

On error:

```json
{"type": "error", "message": "AgentMaxIterationsError: ..."}
```

### Interactive API docs

When the server is running, OpenAPI docs are available at `/docs` (Swagger UI) and `/redoc`.

---

## Configuration

Configuration is read in this order (later sources override earlier ones):

1. Built-in defaults
2. TOML file (`bat.toml` or path in `BAT_CONFIG_FILE`)
3. Environment variables (`BAT_*` prefix)

### Full `bat.toml` reference

```toml
[llm]
model = "gpt-4o"              # litellm model string
api_key = "sk-..."            # provider API key (or use env var)
base_url = ""                 # custom endpoint (optional)
temperature = 0.0             # 0.0–2.0
timeout = 120                 # LLM request timeout in seconds
disable_vision = false        # set true to strip images from prompts
prompt_caching = false        # enable Anthropic prompt caching

[agent]
default_agent = "CodeExecutor"          # CodeExecutor | WebNavigator | Coordinator
enable_browser = true                   # allow browser and web search actions
max_iterations = 100                    # hard stop after N steps
max_budget_usd = 0.0                    # 0 = unlimited
condensation_strategy = "window"        # noop | window | summarize
condensation_window = 40                # events to keep (window strategy)

[runtime]
backend = "local"                       # local | docker
workspace_path = "./workspace"

[runtime.sandbox]
container_image = "nikolaik/python-nodejs:python3.12-nodejs22"
execution_timeout = 120                 # per-command timeout in seconds
use_host_network = false

[storage]
backend = "filesystem"                  # memory | filesystem | s3
root_path = "~/.bat/sessions"           # filesystem backend directory
s3_bucket = ""                          # s3 backend bucket name
s3_prefix = "bat-sessions/"            # s3 backend key prefix
```

### Environment variable equivalents

Every setting has a `BAT_<SECTION>_<KEY>` env var. Examples:

```bash
BAT_LLM_MODEL=claude-3-5-sonnet-20241022
BAT_LLM_API_KEY=sk-ant-...
BAT_AGENT_MAX_ITERATIONS=50
BAT_RUNTIME_BACKEND=docker
BAT_STORAGE_BACKEND=s3
BAT_STORAGE_S3_BUCKET=my-sessions-bucket
TAVILY_API_KEY=tvly-...
BAT_DEBUG=true
```

---

## Design Decisions

### Immutable action and observation types

All actions and observations are frozen Pydantic models with a discriminator `kind` field. This makes every step type-safe, serializable, and straightforwardly loggable without any runtime introspection. New action types are added by subclassing `Action` and registering them.

### Condenser pattern for context management

Long-running agents overflow LLM context windows. Rather than silently truncating, the framework uses a `Condenser` abstraction with three strategies:

- **NoOp**: Keep everything. Suitable for short tasks.
- **Window**: Keep the last N action/observation pairs. Fast but loses older context.
- **Summarizing**: Use an LLM call to summarize older events into a compact block. Preserves semantic content at the cost of an extra LLM call.

The strategy is configurable per deployment.

### litellm for provider portability

Rather than coupling to a single LLM provider SDK, `LLMClient` wraps litellm. This means switching from OpenAI to Anthropic to a local Ollama model is a one-line config change. Rate limit retry with exponential backoff (4-60s, up to 5 attempts) is built into the client.

### Event sourcing for session state

Every agent run is an append-only log of `(Action, Observation)` pairs stored in `SessionState`. This gives a full audit trail and enables replaying or resuming sessions. The filesystem and S3 storage backends serialize this log to JSON.

### Pluggable agent registry

Agents register themselves via `AgentRegistry`. Custom agents can be added without modifying framework code -- subclass `Agent`, implement `step()`, and call `AgentRegistry.register()`. The same pattern applies to storage backends and condensers.

---

## Known Limitations

- **No WebSocket streaming**: Intermediate agent steps are not streamed over the WebSocket; the full result is sent only on completion.
- **Docker runtime is incomplete**: `docker_rt.py` has stub implementations. File I/O inside containers delegates to `LocalRuntime`. Do not rely on Docker sandboxing for production isolation yet.
- **S3 storage is stub-only**: The `S3Store` class exists but is not implemented. Use `filesystem` for persistence.
- **SummarizingCondenser is stubbed**: The LLM-powered condenser is not yet fully implemented.
- **No authentication on the API server**: The server is designed for trusted environments. Add an authentication middleware layer for any multi-user or internet-facing deployment.
- **Browser page content truncated at 8 KB**: Long pages are cut off in `PageContentObservation`. This may cause the agent to miss content on large pages.
- **No Jupyter kernel support**: The `enable_jupyter` config option and `PythonAction`'s `kernel_id` field exist but are not implemented.

---

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the full guide.

**Quick setup:**

```bash
git clone https://github.com/BrowserAgentTeams/BrowserAgentTeams
cd BrowserAgentTeams
pip install -e ".[dev,test]"
pre-commit install
playwright install chromium
```

**Run tests:**

```bash
pytest tests/unit -v
pytest tests/integration -m integration -v   # requires network
```

**Lint and type check:**

```bash
ruff check src/ tests/
ruff format src/ tests/
mypy src/browser_agent_teams
```

---

## License

[MIT](LICENSE) -- Copyright (c) 2024 BrowserAgentTeams Contributors
