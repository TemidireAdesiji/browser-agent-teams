# Web Research Example

Demonstrates the **WebNavigator** agent performing multi-step web
research using the Tavily search API and Playwright browser.

## What It Shows

- Semantic web search via `SearchWebAction`
- URL navigation and content extraction via `BrowseAction`
- Multi-step reasoning across search results
- Structured output formatting

## Prerequisites

```bash
pip install browser-agent-teams
playwright install chromium
```

Set environment variables:

```bash
# or OPENAI_API_KEY / ANTHROPIC_API_KEY
export BAT_LLM_API_KEY="sk-..."
export TAVILY_API_KEY="tvly-..."
export BAT_MODEL="gpt-4o"         # optional, defaults to gpt-4o
```

## Run

```bash
python examples/web_research/main.py
```

## Expected Output

The agent will:
1. Search for Python web frameworks
2. Browse the top results
3. Return a comparison table with framework strengths
