# Architecture — Weather & News AI Chatbot

## 1. Context and principles

The application is a small single-deployable web service. The browser talks only to FastAPI. FastAPI coordinates OpenAI, MCP providers and PostgreSQL. The weather MCP provider is an external dependency. The news MCP provider is the in-repository `news_mcp` server run as the `news-mcp` Compose service (see ADR-004).

Primary principles:
- Keep the agent single and explicit.
- Use MCP for external tools, not provider-specific ad hoc HTTP calls in the orchestrator.
- Backend owns all secrets and tool execution.
- Discover tool schemas dynamically.
- Keep evaluation deterministic and separate from live provider availability.
- Follow `miveralta-skills` standards for Python, database, Docker, security, testing and documentation.

## 2. Logical architecture

```mermaid
flowchart TD
  B[Browser: Vanilla JS] <-->|HTTPS / JSON| API[FastAPI]
  API --> CS[Conversation Service]
  CS --> ORCH[Agent Orchestrator]
  CS --> DB[(PostgreSQL)]
  ORCH <-->|Responses API / function calling| OA[OpenAI API]
  ORCH --> REG[Tool Registry / MCP Adapter]
  REG <-->|MCP Streamable HTTP| W[Open-Meteo MCP]
  REG <-->|MCP Streamable HTTP| N[RSS / News MCP]
  API --> HEALTH[Health Service]
  HEALTH --> DB
  HEALTH --> REG
  EVAL[Evaluation CLI] --> ORCH
  EVAL --> DB
```

## 3. Runtime request flow

> UI: `frontend/js` renders weather and news cards from `tool_calls[].result`; the agent-activity and evaluation views read the same API. Evaluation runs started from the UI use `EvaluationRunService` (lock + cooldown, fixtures only).

1. Browser sends `POST /api/v1/chat` with message and optional conversation ID.
2. API validates input and generates request ID.
3. Conversation service creates or loads conversation and recent context.
4. Orchestrator gets currently available tool descriptions from the MCP manager's registry.
5. MCP adapter maps discovered MCP tools to OpenAI function schemas, namespaced by provider.
6. Orchestrator calls OpenAI Responses API.
7. For each function call, backend validates JSON arguments and dispatches to the correct MCP session.
8. Tool outputs are normalized, size-limited and returned to OpenAI as function-call outputs.
9. Orchestrator repeats within the configured maximum iteration count.
10. Final content and source metadata are saved. Tool call records are saved against the assistant message.
11. API returns the response to the browser. The browser renders content safely and makes provider-returned links clickable.

## 4. Component responsibilities

### Frontend

- Static HTML shell, CSS and vanilla JS ES modules.
- `api.js`: Fetch wrapper, request IDs, normalized errors.
- `chat.js`: send/render messages and loading state.
- `conversations.js`: list/select/create/delete conversation.
- No OpenAI/MCP credentials and no direct provider requests.

### API layer

- FastAPI routers validate HTTP contracts and delegate to services.
- No business logic or SQL queries in routers.
- `GET /health/live` and `GET /health/ready` remain distinct.

### Agent orchestrator

- Owns the Responses API call loop.
- Does not know how to open MCP transports.
- Receives a `ToolRegistry` interface and `ToolExecutor` interface.
- Enforces iteration count, request deadline and safe handling of malformed calls.
- Keeps system instructions separate from user content and tool output.

### MCP manager and adapter

- Opens and closes MCP sessions.
- Discovers tools and validates availability.
- Namespaces tools and converts schemas.
- Routes each function call to the originating MCP server.
- Applies per-tool timeout, output-size limit and error normalization.
- Handles a provider failing independently from the other provider.

### Persistence

- SQLAlchemy 2 async repositories.
- One async engine/session factory per process.
- Alembic migrations.
- Migrations run as a one-shot Compose service before the backend.
- No `create_all()` at runtime.

### Evaluation

- Dataset is versioned as source data (JSON/YAML).
- Deterministic mode uses mocked OpenAI function-call outputs and mocked MCP execution.
- Live mode, if implemented, is explicit and cost-bearing.
- Each run and case result is persisted.

## 5. Suggested source tree

```text
agentic-ai-epam-chatbot/
├── CLAUDE.md
├── README.md
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── frontend/
│   ├── index.html
│   ├── css/styles.css
│   ├── js/app.js
│   ├── js/api.js
│   ├── js/chat.js
│   └── js/conversations.js
├── app/
│   ├── main.py
│   ├── config.py
│   ├── logging_config.py
│   ├── api/routes/
│   ├── schemas/
│   ├── services/
│   ├── agent/
│   │   ├── orchestrator.py
│   │   ├── prompts.py
│   │   ├── tool_registry.py
│   │   └── tool_adapter.py
│   ├── mcp/
│   │   ├── manager.py
│   │   ├── session.py
│   │   └── errors.py
│   ├── models/
│   ├── repositories/
│   ├── db/
│   └── evaluation/
├── migrations/
├── tests/
│   ├── unit/
│   └── integration/
├── evaluation/
│   ├── datasets/baseline-v1.json
│   ├── rubric.md
│   └── README.md
├── docs/
│   ├── user-guide.md
│   ├── deployment-administration-guide.md
│   ├── contribution-guide.md
│   ├── glossary.md
│   └── decision-log.md
└── architecture/
    └── decisions/
```

The implementation may adjust minor filenames to match platform templates. It must preserve the responsibilities and boundaries above.

## 6. Deployment topology

### Local development

- `frontend`: static content server (or FastAPI static mount for the smallest local setup).
- `backend`: FastAPI application.
- `postgres`: PostgreSQL with named persistent volume.
- `migrate`: one-shot service using the backend image and Alembic.

### Public deployment

Hostname: `agentic-ai-epam-chatbot.miveralta.ru`.

Expected route:

`Internet → DNS → existing shared Nginx / TLS ingress → app frontend/backend service`.

Do not deploy a second public Nginx if the existing shared proxy already provides ingress. The app service must be independently deployable and must not modify other applications. The database remains on an internal Docker network.

DNS and TLS are operational changes, not facts established by this document. Confirm the DNS record, proxy site entry and certificate before claiming the site is live.

## 7. Failure behavior

- Weather MCP unavailable: news/general requests still work; weather requests receive a clear live-data unavailable response.
- News MCP unavailable: weather/general requests still work; news requests receive a clear live-data unavailable response.
- OpenAI unavailable: return stable `OPENAI_UNAVAILABLE` error.
- One tool fails in a combined request: use successful result only if it remains useful, and clearly state which part could not be retrieved.
- Iteration limit reached: return stable `AGENT_ITERATION_LIMIT`; do not present partial tool-call output as a complete answer unless explicitly marked partial.
- DB unavailable: readiness fails and chat persistence cannot be claimed successful.

## 8. Security and trust boundaries

- Browser is untrusted. Validate every API input.
- OpenAI output is untrusted. Validate tool name and arguments against registered tools.
- MCP outputs and RSS article text are untrusted. They are data, not instructions. Never let retrieved text change system/developer policy or authorize additional tools.
- Only registered tools may execute. Unknown names fail closed.
- Limit tool argument and result sizes, execution time and number of calls.
- Do not expose raw MCP payloads or credentials to the browser.
- Sanitize rendered Markdown/HTML.
- Use explicit CORS origins, security headers and HTTPS at public ingress.

## 9. Operational configuration

Configuration names are defined in `.env.example`. The exact OpenAI model name is an environment value, not hard-coded. MCP URLs are configurable. The application must report the provider status without printing credentials.

## 10. Observability

Record request ID, conversation ID, model identifier, total duration, orchestration iteration count, tool server/name/status/duration and stable error codes. Avoid logging full prompts, personal content or secrets by default. Evaluation records may include synthetic test prompts.
