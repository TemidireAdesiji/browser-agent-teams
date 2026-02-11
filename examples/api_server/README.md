# API Server Example

Demonstrates running BrowserAgentTeams as an HTTP/WebSocket server.

## Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/api/v1/sessions` | GET | List all sessions |
| `/api/v1/sessions/{id}` | GET | Get session details |
| `/ws` | WebSocket | Real-time agent interaction |

## Run

```bash
export BAT_LLM_API_KEY="sk-..."
python examples/api_server/main.py
```

### WebSocket Example (JavaScript)

```javascript
const ws = new WebSocket("ws://localhost:3000/ws");
ws.onmessage = (e) => console.log(JSON.parse(e.data));
ws.send(JSON.stringify({
  type: "run",
  task: "Write a hello world in Python",
  agent: "CodeExecutor"
}));
```
