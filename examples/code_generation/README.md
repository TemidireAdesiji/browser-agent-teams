# Code Generation Example

Demonstrates the **CodeExecutor** agent writing, running, and testing
Python code using shell commands and file operations.

## What It Shows

- File creation via `WriteFileAction`
- Shell command execution via `ShellAction`
- Multi-step workflow: write -> test -> verify
- Error handling and retry logic

## Run

```bash
export BAT_LLM_API_KEY="sk-..."
python examples/code_generation/main.py
```
