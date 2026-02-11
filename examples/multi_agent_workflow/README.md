# Multi-Agent Workflow Example

Demonstrates the **Coordinator** agent orchestrating **WebNavigator**
and **CodeExecutor** sub-agents to complete a complex task.

## What It Shows

- Multi-agent delegation via `DelegateAction`
- Coordinator decomposing a task into sub-tasks
- Result synthesis from multiple agents
- Cost and iteration tracking across sub-sessions

## Run

```bash
export BAT_LLM_API_KEY="sk-..."
export TAVILY_API_KEY="tvly-..."
python examples/multi_agent_workflow/main.py
```
