# Software Requirements Specification — Weather & News AI Chatbot

**Version:** 1.0.0  
**Status:** Approved implementation baseline  
**Project ID:** `agentic-ai-epam-chatbot`  
**Public hostname:** `agentic-ai-epam-chatbot.miveralta.ru`  
**Target:** Assignment / Demo

## 1. Purpose

Build a small web chatbot that answers questions about current weather and latest news. The assignment must demonstrate an LLM agent orchestrator, MCP server integrations and at least one measured evaluation criterion with a small dataset.

## 2. Scope

### 2.1 In scope

- Vanilla JavaScript chat UI.
- Python FastAPI backend.
- OpenAI Responses API with function calling.
- One custom Python agent orchestrator.
- MCP client connections to a weather provider and a news provider.
- Weather lookups through Open-Meteo.
- News search through a no-API-key RSS/news MCP server.
- PostgreSQL persistence for conversations, messages, tool calls and evaluation runs.
- Evaluation dataset with at least 20 cases and quantitative tool-selection accuracy.
- Local Docker Compose deployment and documented public hostname configuration.

### 2.2 Out of scope

Authentication, multi-user access control, multiple agents, RAG/vector databases, voice/image inputs, file uploads, notifications, scheduled jobs, admin UI, Kubernetes, high availability and production SLA.

## 3. Users and primary use cases

The MVP has a single anonymous user profile in the browser. The app does not provide account management.

| ID | User request | Expected behavior |
|---|---|---|
| UC-01 | “What is the weather in Malaga?” | Invoke weather tool(s), explain conditions and identify source. |
| UC-02 | “Will it rain tomorrow in Madrid?” | Retrieve forecast and report precipitation probability if available. |
| UC-03 | “What are the latest technology news?” | Invoke news search and return articles with provider-supplied links and dates. |
| UC-04 | “Latest news about OpenAI” | Search the news provider for the topic. |
| UC-05 | “Weather in Malaga and latest technology news” | Invoke weather and news tools in the same agent turn. |
| UC-06 | “Explain what MCP is” | Answer without external tools. |
| UC-07 | Continue a previous question | Include persisted conversation context. |
| UC-08 | MCP provider unavailable | Explain that live data is unavailable; do not fabricate results. |

## 4. Functional requirements

### FR-01 Chat interaction

The frontend MUST allow the user to enter and submit text messages and display user and assistant messages. It MUST show a loading state and prevent duplicate submissions while a request is in flight.

### FR-02 Conversation management

The application MUST create a conversation when the first message is submitted, list existing conversations, load a conversation and its messages, start a new conversation and delete a conversation. A client-generated conversation ID MUST NOT be trusted as an authorization boundary; the MVP has no authentication.

### FR-03 Weather answers

The agent MUST use the configured Open-Meteo MCP server for weather questions. It SHOULD resolve a place name to coordinates through a discovered geocoding tool and retrieve current conditions or forecast data using discovered weather tools. It MUST state the relevant time zone/date where the provider supplies it. It MUST NOT invent missing values.

### FR-04 News answers

The agent MUST use the configured news MCP server for latest-news questions. The selected no-key provider is an RSS/Google News-style MCP implementation, subject to runtime verification. The answer SHOULD include title, publisher/source, publication date when provided, short summary and original URL. The application MUST NOT invent article titles, URLs, sources or dates.

### FR-05 General questions

The agent MUST answer general questions using the LLM without invoking weather or news tools unless external data is necessary to satisfy the request.

### FR-06 Combined requests

The agent MUST be able to invoke both weather and news tools for a single user message when both capabilities are needed. Independent tool calls MAY execute concurrently.

### FR-07 Agent orchestration

The backend MUST implement a single-agent orchestration loop using the OpenAI Responses API and function calling. The backend MUST:

1. Load conversation context.
2. Obtain current tool definitions from MCP discovery (cached only for a bounded lifetime or refreshed when reconnecting).
3. Namespace tool names by server, for example `weather__<tool>` and `news__<tool>`.
4. Convert MCP JSON schemas to OpenAI function tool definitions without silently dropping required constraints.
5. Send the user request, context and tools to OpenAI.
6. Detect function calls in the response.
7. Validate and execute each call through the correct MCP session.
8. Return tool results using the matching function-call output identifier.
9. Continue until the model produces a final response or the configured iteration limit is reached.
10. Persist tool execution metadata and final assistant content.

The default maximum orchestration iterations MUST be 5 and MUST be configurable. The backend MUST enforce an overall request timeout and per-tool timeout.

### FR-08 MCP lifecycle

The backend MUST use the official Python MCP SDK and a supported transport. Streamable HTTP is preferred for remote endpoints. At startup it MUST attempt to connect and discover tools. A provider failure MUST not prevent the entire chat application from starting; the provider MUST be marked unavailable and the agent MUST be told only about tools that are currently usable. The implementation MUST verify actual endpoint reachability, transport and tool schemas before coding against them.

### FR-09 Source attribution

Responses based on external data MUST include relevant source links in structured response metadata. Only URLs returned by trusted provider tool output may be rendered as article links. Weather data should cite Open-Meteo's service/source page where a direct data URL is unavailable.

### FR-10 Persistence

The backend MUST persist conversations, messages and tool-call records in PostgreSQL. All timestamps MUST be timezone-aware UTC timestamps. JSONB fields MUST contain JSON-serializable values only and MUST be bounded in size.

### FR-11 Error handling

The API MUST return stable error codes and human-readable messages. It MUST NOT return stack traces, provider credentials or raw internal exception details. OpenAI, MCP and database failures MUST be logged with a request ID. Partial tool failure MUST be represented honestly; successful independent results may still be used with a clear warning.

### FR-12 Evaluation

The project MUST include a versioned evaluation dataset with at least 20 cases: 5 weather, 5 news, 5 combined and 5 general. It MUST implement exact-set Tool Selection Accuracy, save per-case results and aggregate run results in PostgreSQL, and produce a command-line report. A target of at least 90% is a project acceptance target, not a pre-asserted result.

### FR-13 Groundedness review

The project SHOULD include a documented manual binary rubric for reviewing at least 10 representative answers against retrieved tool data. The report MUST label this criterion as manually evaluated and MUST not present it as an automated model score.

## 5. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Configuration is loaded through Pydantic Settings from environment variables / `.env`; secret values are never committed. |
| NFR-02 | Browser code contains no OpenAI or MCP credentials. |
| NFR-03 | Async FastAPI paths do not perform blocking network or database I/O. |
| NFR-04 | Logs are structured, written to stdout and include request/correlation IDs. Secret-like fields are redacted. |
| NFR-05 | Use modular layers: API → services → repositories; services do not depend on FastAPI. |
| NFR-06 | Local startup is supported through Docker Compose. |
| NFR-07 | PostgreSQL schema changes use Alembic migrations; no startup `create_all()`. |
| NFR-08 | The PostgreSQL service is not exposed publicly in production. |
| NFR-09 | Use a maintained Markdown renderer with HTML sanitization, or render plain text safely. Never inject raw model/provider HTML. |
| NFR-10 | The UI and API support UTF-8. User-facing response language follows the user's language where practical. |
| NFR-11 | Public hostname is `agentic-ai-epam-chatbot.miveralta.ru`; HTTPS is expected at the ingress. DNS and TLS status are not assumed to be configured. |
| NFR-12 | Typical response target is under 15 seconds, subject to model/provider latency; actual latency must be measured, not guaranteed. |

## 6. Technical constraints

- Python 3.12 (aligned with the user's `miveralta-skills` platform default), managed by `uv`.
- FastAPI, Pydantic Settings, SQLAlchemy 2 async, asyncpg, Alembic.
- Vanilla HTML, CSS and JavaScript ES modules. No React/Vue/Angular and no bundler.
- PostgreSQL; no SQLite substitute in tests.
- OpenAI Responses API. Do not mix Chat Completions and Responses API response formats in the same orchestration path.
- Official Python MCP SDK. Do not implement MCP protocol manually.
- Use only provider-discovered tool names and schemas. Provider endpoints are configurable.
- One repository and one application deployment. MCP providers are external services.

## 7. Data model requirements

### conversations

- `id UUID PRIMARY KEY`
- `title VARCHAR(255) NOT NULL`
- `created_at TIMESTAMPTZ NOT NULL`
- `updated_at TIMESTAMPTZ NOT NULL`

### messages

- `id UUID PRIMARY KEY`
- `conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE`
- `role VARCHAR(20) NOT NULL` (`user` or `assistant`)
- `content TEXT NOT NULL`
- `metadata JSONB NOT NULL DEFAULT '{}'`
- `created_at TIMESTAMPTZ NOT NULL`

System/developer instructions and raw provider payloads SHOULD NOT be stored as ordinary user-visible messages. Tool calls belong in their own table.

### tool_calls

- `id UUID PRIMARY KEY`
- `message_id UUID NOT NULL REFERENCES messages(id) ON DELETE CASCADE`
- `server_name VARCHAR(50) NOT NULL`
- `tool_name VARCHAR(150) NOT NULL`
- `arguments JSONB NOT NULL`
- `result JSONB NULL`
- `status VARCHAR(20) NOT NULL` (`success`, `error`, `timeout`)
- `duration_ms INTEGER NULL`
- `created_at TIMESTAMPTZ NOT NULL`

### evaluation_datasets

- `id UUID PRIMARY KEY`
- `name VARCHAR(100) NOT NULL`
- `version VARCHAR(30) NOT NULL`
- `created_at TIMESTAMPTZ NOT NULL`
- Unique constraint on `(name, version)`.

### evaluation_cases

- `id UUID PRIMARY KEY`
- `dataset_id UUID NOT NULL REFERENCES evaluation_datasets(id) ON DELETE CASCADE`
- `case_key VARCHAR(100) NOT NULL`
- `category VARCHAR(30) NOT NULL`
- `question TEXT NOT NULL`
- `expected_tool_categories JSONB NOT NULL`
- `notes TEXT NULL`
- Unique constraint on `(dataset_id, case_key)`.

### evaluation_runs

- `id UUID PRIMARY KEY`
- `dataset_id UUID NOT NULL REFERENCES evaluation_datasets(id)`
- `model_name VARCHAR(100) NOT NULL`
- `prompt_version VARCHAR(50) NOT NULL`
- `status VARCHAR(20) NOT NULL`
- `total_cases INTEGER NOT NULL`
- `passed_cases INTEGER NOT NULL`
- `tool_selection_accuracy NUMERIC(5,4) NULL`
- `started_at TIMESTAMPTZ NOT NULL`
- `completed_at TIMESTAMPTZ NULL`

### evaluation_results

- `id UUID PRIMARY KEY`
- `run_id UUID NOT NULL REFERENCES evaluation_runs(id) ON DELETE CASCADE`
- `case_id UUID NOT NULL REFERENCES evaluation_cases(id)`
- `expected_tools JSONB NOT NULL`
- `actual_tools JSONB NOT NULL`
- `passed BOOLEAN NOT NULL`
- `details JSONB NOT NULL DEFAULT '{}'`
- Unique constraint on `(run_id, case_id)`.

## 8. API contract

Base path: `/api/v1`.

### POST `/chat`

Request:

```json
{
  "conversation_id": null,
  "message": "What is the weather in Malaga?",
  "language": "en"
}
```

`language` is optional: `en`, `ru` or `es`. The reply is written in that language. Any other value returns `422 INVALID_REQUEST`.

Response:

```json
{
  "conversation_id": "00000000-0000-0000-0000-000000000001",
  "message": {
    "id": "00000000-0000-0000-0000-000000000002",
    "role": "assistant",
    "content": "...",
    "sources": [
      {"kind": "weather", "name": "Open-Meteo", "url": "https://open-meteo.com/"}
    ]
  },
  "tool_calls": [
    {"server": "weather", "tool": "<discovered-tool-name>", "status": "success"}
  ]
}
```

The IDs above are examples. The `tool` field MUST contain the actual discovered tool name.

### Conversation endpoints

- `GET /api/v1/conversations` — return most recently updated conversations.
- `POST /api/v1/conversations` — create an empty conversation.
- `GET /api/v1/conversations/{conversation_id}` — return conversation and ordered messages.
- `DELETE /api/v1/conversations/{conversation_id}` — delete conversation and dependent records.

### Health endpoints

- `GET /health/live` — process liveness only; no external dependency checks.
- `GET /health/ready` — readiness; verify database and report MCP provider availability as dependency status without exposing secrets.

### Evaluation endpoints

- `GET /api/v1/evaluations` — list recent evaluation runs.
- `GET /api/v1/evaluations/groundedness` — manual groundedness review summary from the review file; `available=false` when no file exists.
- `POST /api/v1/evaluations/run` — start one deterministic run (fixtures only); `409 EVALUATION_BUSY` during a run or the cooldown.
- `GET /api/v1/evaluations/{run_id}` — report aggregate and per-case results.

Evaluation execution is a CLI operation, not a public API endpoint in the MVP.

## 9. Evaluation specification

### Primary metric: Tool Selection Accuracy

For each test case, normalize the actual tool calls to categories `{weather, news}`. Compare this set with the expected set. The test case passes only on exact set equality. Duplicate calls to the same category do not change the category set, but may be recorded separately for diagnostics.

`accuracy = passed_cases / total_cases`

The dataset contains 20 or more test cases. Target: `accuracy >= 0.90` (at least 18/20 for exactly 20 cases).

Unit evaluation MUST mock the LLM decision/function-call response and MCP tool execution so the metric is deterministic and does not incur API cost. A separate live evaluation mode MAY call OpenAI and MCP and MUST require an explicit flag and clear cost warning.

### Secondary manual criterion: Answer Groundedness

Reviewer checks whether all material factual claims in the answer are supported by the corresponding retrieved tool output. Score `1` if supported, otherwise `0`. Evaluate at least 10 sampled answers and document the sample, reviewer date and evidence. This is a manual qualitative check.

## 10. Error codes

Minimum stable API error codes:

- `INVALID_REQUEST`
- `CONVERSATION_NOT_FOUND`
- `OPENAI_UNAVAILABLE`
- `MCP_PROVIDER_UNAVAILABLE`
- `MCP_TOOL_FAILED`
- `AGENT_ITERATION_LIMIT`
- `REQUEST_TIMEOUT`
- `INTERNAL_ERROR`

Error payload shape:

```json
{"error": {"code": "MCP_PROVIDER_UNAVAILABLE", "message": "Live news search is temporarily unavailable."}}
```

Do not return stack traces or raw exception messages.

## 11. Acceptance criteria

| ID | Acceptance criterion |
|---|---|
| AC-01 | Application starts locally with documented Docker Compose commands. |
| AC-02 | User can send a message and see an assistant answer. |
| AC-03 | Weather question invokes a discovered Open-Meteo MCP tool. |
| AC-04 | News question invokes a discovered no-key RSS/news MCP tool. |
| AC-05 | General question can be answered without MCP calls. |
| AC-06 | Combined question can invoke weather and news tools in one turn. |
| AC-07 | Responses include only grounded source links. |
| AC-08 | Conversation and messages persist in PostgreSQL. |
| AC-09 | MCP provider failure is handled without fabricated data. |
| AC-10 | Dataset contains at least 20 versioned evaluation cases. |
| AC-11 | Tool Selection Accuracy is computed and persisted. |
| AC-12 | Report shows measured values; target is >=90%, with failures visible. |
| AC-13 | At least 10 answers can be manually reviewed using the groundedness rubric. |
| AC-14 | Documentation explains local setup, architecture, tests, evaluation and deployment. |
| AC-15 | DNS hostname is documented as `agentic-ai-epam-chatbot.miveralta.ru`; deployment instructions distinguish planned configuration from verified live DNS/TLS. |

## 12. Implementation and delivery approach

The project shall be implemented as one continuous end-to-end task using Claude Code. The implementation agent may organize its internal work in a sensible dependency order, but delivery shall not be divided into milestones requiring separate user approvals or follow-up turns.

The single execution must cover repository/platform inspection, backend, frontend, PostgreSQL persistence, MCP integrations, agent orchestration, evaluation, tests, Docker Compose, documentation and final verification.

If a live external provider or credential is unavailable, the implementation shall still be completed using configurable endpoints, mocked deterministic tests and graceful runtime error handling. The implementation report must distinguish verified functionality from functionality that could not be live-tested. No test result or evaluation score may be fabricated.

## 13. Open items that require verification

- Exact current OpenAI model ID available to the user's API account.
- Exact MCP endpoints, transport support, authentication expectations, tool names and schemas for the selected providers.
- Whether the user's existing VPS/web-folders infrastructure has a free site slot and the exact onboarding procedure.
- DNS A/AAAA/CNAME record and TLS certificate status for the requested hostname.
- PostgreSQL major version used by the target VPS; CI/test PostgreSQL must match it.
