# Architecture Overview

BrowserAgentTeams follows an **event-driven, multi-agent**
architecture where specialised agents collaborate through a
coordinator to complete complex tasks.

## Core Concepts

### Action-Observation Loop

Every agent run is a loop:

```
Task -> Agent.step() -> Action -> Runtime.execute()
     -> Observation -> Agent.step() -> ...
```

1. The **agent** receives the task and event history
2. It calls the LLM and parses the response into an **Action**
3. The **runtime** executes the Action and returns an
   **Observation**
4. The observation is appended to history
5. Repeat until `FinishAction` or limits reached

### Agent Types

| Agent | Purpose | Primary Actions |
|-------|---------|-----------------|
| `CodeExecutor` | Shell & Python execution, file ops | ShellAction, PythonAction, file actions |
| `WebNavigator` | Browser automation, web search | BrowseAction, InteractAction, SearchWebAction |
| `Coordinator` | Task decomposition & delegation | DelegateAction |

### Runtime Backends

| Backend | Description |
|---------|-------------|
| `local` | Direct subprocess execution on host |
| `docker` | Isolated Docker container |

### History Condensation

Long sessions are managed by condensers that trim history to fit
the model's context window:

| Strategy | Description |
|----------|-------------|
| `noop` | Keep complete history |
| `window` | Sliding window of recent events |
| `summarize` | LLM-powered summary of older events |

## Component Diagram

```
+----------------------------------------+
|              AgentSession              |
|  +----------+    +------------------+ |
|  |  Agent   |<-->|  EventHistory    | |
|  |(CodeExec |    |  (Condenser)     | |
|  | WebNav   |    +------------------+ |
|  | Coord)   |                         |
|  +------+---+    +------------------+ |
|         |        |   LLMClient      | |
|         |<------>|   (litellm)      | |
|         |        +------------------+ |
|         |                             |
|         v        +------------------+ |
|  +----------+    |    Runtime       | |
|  | Actions  |--->| (Local/Docker)   | |
|  +----------+    +------------------+ |
|  +----------+             |           |
|  | Observ.  |<------------+           |
|  +----------+                         |
+----------------------------------------+
```
