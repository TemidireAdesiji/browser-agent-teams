# Configuration Reference

Settings are loaded from (lowest to highest priority):

1. Built-in defaults
2. `bat.toml` in the current directory
3. `BAT_CONFIG_FILE` environment variable
4. `BAT_*` environment variables

## Full Reference

```toml
[llm]
model = "gpt-4o"          # LLM model (litellm format)
api_key = "sk-..."         # API key (use env var instead)
base_url = ""              # Custom endpoint
temperature = 0.0          # 0=deterministic
timeout = 120              # Request timeout (seconds)
disable_vision = false     # Disable image inputs
prompt_caching = false     # Anthropic prompt cache

[agent]
default_agent = "CodeExecutor"
enable_browser = true
max_iterations = 100
max_budget_usd = 0.0       # 0 = unlimited
# noop|window|summarize
condensation_strategy = "window"
condensation_window = 40

[runtime]
backend = "local"          # local|docker

[runtime.sandbox]
container_image = "nikolaik/python-nodejs:python3.12-nodejs22"
execution_timeout = 120
use_host_network = false

[storage]
backend = "filesystem"     # memory|filesystem|s3
root_path = "~/.bat/sessions"
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `BAT_LLM_MODEL` | LLM model override |
| `BAT_LLM_API_KEY` | API key |
| `BAT_AGENT_MAX_ITERATIONS` | Max steps |
| `BAT_RUNTIME_BACKEND` | local or docker |
| `TAVILY_API_KEY` | Web search key |
| `BAT_DEBUG` | Enable debug logging |
