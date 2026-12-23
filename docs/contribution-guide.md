# Weather and news chatbot contribution guide

Purpose: This guide explains how a developer sets up, changes, tests and submits code for the chatbot.

Prerequisites:

- You have Git, Python 3.12 and uv installed.
- You have Docker for the database and the images.

## Development environment setup

Prerequisites:

- You cloned the repository.

1. Copy `.env.example` to `.env` and fill in the required values.
2. Install the dependencies: `uv sync`.
3. Install the Git hooks: `uv run pre-commit install`.
4. Start a test database: `docker run -d --name chatbot-test-pg -e POSTGRES_USER=chatbot -e POSTGRES_PASSWORD=<password> -e POSTGRES_DB=chatbot_test -p 127.0.0.1:55433:5432 postgres:18`.
5. Set `TEST_DATABASE_URL` to `postgresql+asyncpg://chatbot:<password>@127.0.0.1:55433/chatbot_test`.
6. Run all checks: `./scripts/check.sh`.

Use PostgreSQL 18. The same major version runs in production.

## Repository structure

| Path | Content |
|---|---|
| `app/` | Backend code. |
| `app/config.py` | The only module that reads environment variables. |
| `app/api/` | Routers and health endpoints. They hold no business logic. |
| `app/services/` | Business logic. It does not import FastAPI. |
| `app/agent/` | The orchestrator, the OpenAI client, prompts and tool adapters. |
| `app/mcp/` | MCP provider connections and the manager. |
| `app/models/`, `app/repositories/` | Database models and queries. |
| `app/evaluation/` | Evaluation runner, metric and command line. |
| `news_mcp/` | The in-repository news MCP server. |
| `frontend/` | Plain HTML, CSS and JavaScript modules. |
| `migrations/` | Alembic migrations. |
| `evaluation/` | Dataset, fixtures and rubric. |
| `tests/unit`, `tests/integration` | Tests with the markers `unit` and `integration`. |
| `docker/` | Frontend image and proxy configuration. |
| `.github/` | The CI/CD workflow, the deploy script and Dependabot settings. |
| `deploy/web-folders/` | Files for the shared server. They are not application code. |

## Architecture and module boundaries

- The entry module only builds and wires the application.
- Routers contain no business logic.
- Services contain the business logic. They do not import the web framework.
- Only `app/config.py` reads environment variables.
- The frontend talks only to the backend API.
- MCP connection handling stays apart from the agent orchestrator.
- Tool names have a prefix: `weather__` or `news__`.
- The application treats tool output as untrusted data. It never follows instructions found in it.
- The application returns stable error codes. It never returns exception text to users.

### System components

The browser sends requests to the backend only. The backend calls OpenAI, the MCP providers and PostgreSQL.

```mermaid
flowchart TD
  B[Browser: HTML, CSS, JS modules] -->|JSON over HTTPS| N[Nginx]
  N -->|static files| B
  N -->|/api and /health| API[FastAPI routers]
  API --> SVC[Services]
  SVC --> REPO[Repositories]
  REPO --> DB[(PostgreSQL)]
  SVC --> AG[Agent orchestrator]
  AG -->|Responses API| OA[OpenAI]
  AG --> REG[Tool registry]
  REG --> MCP[MCP manager]
  MCP -->|MCP| W[Open-Meteo MCP]
  MCP -->|MCP| NW[News MCP]
```

### Layers

Each layer calls only the layer below it.

| Layer | Folder | Rule |
|---|---|---|
| Routers | `app/api/` | Parse the request. Call one service. No business logic. |
| Services | `app/services/` | Business logic. No web framework import. |
| Agent | `app/agent/` | One orchestrator. It enforces the iteration limit. |
| MCP | `app/mcp/` | Connection, discovery and timeouts. No agent logic. |
| Repositories | `app/repositories/` | All database queries. |
| Evaluation | `app/evaluation/` | Dataset, metric and runner. |

### Chat request flow

The orchestrator repeats the model call until the model asks for no more tools. The limit is `AGENT_MAX_ITERATIONS`.

```mermaid
sequenceDiagram
  participant U as Browser
  participant A as FastAPI
  participant S as Chat service
  participant O as Orchestrator
  participant L as OpenAI
  participant M as MCP provider
  participant D as PostgreSQL
  U->>A: POST /api/v1/chat
  A->>S: message
  S->>O: run turn
  loop until no tool call
    O->>L: input and tool schemas
    L-->>O: text or function call
    O->>M: validated tool arguments
    M-->>O: bounded JSON result
  end
  O-->>S: text, sources, tool calls
  S->>D: save messages and tool calls
  S-->>A: answer with tool results
  A-->>U: JSON
  U->>U: draw cards and agent activity
```

### Evaluation flow

The dashboard reads stored runs. The run action uses recorded fixtures only. It makes no OpenAI call.

```mermaid
flowchart LR
  UI[Evaluation view] -->|POST /evaluations/run| R[Run service]
  R -->|one run at a time, 60 s cooldown| RUN[Evaluation runner]
  RUN --> FX[Recorded fixtures and mocked tools]
  RUN --> DB[(PostgreSQL)]
  UI -->|GET /evaluations| DB
  UI -->|GET /evaluations/groundedness| G[Review file]
```

### Deployment view

The shared Nginx routes `/api/` and `/health/` to the backend. It routes all other paths to the frontend container. The migration job runs once before the backend starts.

```mermaid
flowchart LR
  I[Internet] --> X[Shared Nginx]
  X -->|/| FE[Frontend container]
  X -->|/api, /health| BE[Backend container]
  BE --> PG[(Shared PostgreSQL)]
  BE --> NM[News MCP container]
  BE -->|HTTPS| EXT[OpenAI and Open-Meteo]
  MG[Migrate job] -->|once| PG
```

See `architecture/ARCHITECTURE.md` for the full design.

## Coding conventions

- Add type hints. mypy runs in strict mode.
- Do not block the event loop. Use async libraries or `asyncio.to_thread`.
- Secrets use `SecretStr` and have no default value.
- Log with the standard `logging` module. Never log a secret.
- Validate tool arguments against the discovered schema before a tool call.
- Write source code, identifiers and documents in English.
- Do not add a frontend framework or a bundler.

## Dependency management

- Dependencies are in `pyproject.toml`. Commit the file `uv.lock`.
- Add a dependency: `uv add <package>`. Add a development dependency: `uv add --dev <package>`.
- Never edit `uv.lock` by hand.
- Do not add a dependency for a few lines of code.
- Do not add LangChain or LangGraph. The project scope excludes them.
- Run `uv run pip-audit` after dependency changes.

## Git workflow

1. Update `main`: `git switch main && git pull`.
2. Create a branch: `git switch -c feat/<short-name>`.
3. Commit small, focused changes.
4. Push the branch and open a review request into `main`.
5. Merge after review and a passing check run.

## Branch conventions

- `feat/<name>` for features.
- `fix/<name>` for bug fixes.
- `docs/<name>` for documentation.
- `chore/<name>` for maintenance.

## Commit conventions

Use Conventional Commits: `<type>(<scope>): <summary>`. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`.

- Write the summary in the imperative mood, at most 72 characters.
- Explain the reason in the body when it is not obvious.
- Never put a secret in a commit.

## Pull request requirements

- The change has one purpose.
- All checks pass: lint, types, unit tests and integration tests.
- The description states what changed and why.
- Documentation changes are in the same change as the code.
- New behavior has tests.

## Testing requirements

- Run `uv run pytest -m unit` for fast checks.
- Run `uv run pytest` for all tests. Integration tests skip when `TEST_DATABASE_URL` is not set.
- Unit tests use no network and no real services. Mock the OpenAI client and the MCP calls.
- Database tests use real PostgreSQL. The database name must end with `_test`.
- Do not use SQLite in place of PostgreSQL.
- Unit tests never call the real OpenAI API.
- Frontend render tests: `cd tests/frontend && npm ci && npm test`. They use jsdom and real provider payloads in `tests/frontend/fixtures/`. Node 20 runs them in CI. The tests are not part of the frontend image.
- Run the deterministic evaluation: `uv run python -m app.evaluation.run`. It checks the harness against recorded decisions.
- The live evaluation uses the `--live` flag. It calls OpenAI and the providers and costs money. Run it only with approval.

The deterministic score does not measure a live model. Report it as a harness check.

## Ruff and linting

- Check: `uv run ruff check .`.
- Format: `uv run ruff format .`.
- Types: `uv run mypy app tests news_mcp`.
- The line length is 100. The rule set is in `pyproject.toml`.
- Fix findings. Add an ignore only with a comment that gives the reason.

## Database migration development

Prerequisites:

- A PostgreSQL database is running.
- The settings point to it.

WARNING: Never change a migration that is already on `main`. Add a new one.

1. Change the model in `app/models/`.
2. Create the migration: `uv run alembic revision --autogenerate --rev-id 0002 -m "short description"`.
3. Read the generated file and correct it.
4. Apply it: `uv run alembic upgrade head`.
5. Run `uv run alembic check`. It must report no changes.

One schema change goes in one migration. Never run migrations in the container start command.

## Adding features

1. Write the test that describes the behavior.
2. Add the smallest code that passes the test.
3. Update the requirements document and the architecture document when the design changes.
4. Update the user guide when behavior changes.
5. Run `./scripts/check.sh`.

To add or change interface text, edit `frontend/js/i18n.js`. Add the key to English, Russian and Spanish. Never write user-visible text in other modules. A test fails when a key is missing in one language or when the placeholders differ. Russian needs the plural forms `one`, `few`, `many` and `other`. The backend returns stable error codes. The frontend translates them with the keys `error.<CODE>`. Add the key when you add an error code.

To add an evaluation case, edit the dataset file in `evaluation/datasets/`. Add a matching recorded decision in `evaluation/fixtures/`. Raise the dataset version.

## Adding integrations

- Keep each external system behind one module with a small interface.
- Read keys and URLs from the settings module.
- Add the new variables to `.env.example` and to the administration guide.
- Discover tools from the provider. Do not hard-code tool schemas.
- Add the tool prefix and a tool category for evaluation.
- Mock the provider in unit tests. Test the real connection only in an integration test.

## Updating documentation

- Each topic has one owner document. Link to the owner instead of copying text.
- Use the terms of the glossary.
- Record decisions in `docs/decision-log.md`. Add an ADR for a large decision.
- Run the platform script `scripts/validate-docs.sh <project-root>`.

The script checks a subset of simplified language rules. It does not prove ASD-STE100 compliance.

## Code review requirements

- The reviewer reads the tests first.
- The reviewer checks error handling, secrets, tool-output handling and migrations.
- The author answers each comment before the merge.
- A decision to break a platform rule needs an entry in the decision log.

## Topics owned by other documents

- Using the application: see the [user guide](user-guide.md).
- Deployment, operation, backup and rollback: see the [deployment and administration guide](deployment-administration-guide.md).
- Terms: see the [glossary](glossary.md).
