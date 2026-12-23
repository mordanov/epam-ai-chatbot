# Claude Code Implementation Prompt

Use the Sonnet model available in the user's Claude Code installation. The user referred to “Sonnet 5.5”; verify the exact selectable model identifier rather than assuming it exists.

---

You are implementing `agentic-ai-epam-chatbot`, an assignment/demo project.

## Required first actions (inspection only; do not pause)

1. Read the root `CLAUDE.md` completely.
2. Read `specs/SRS.md`, `architecture/ARCHITECTURE.md`, all ADRs, all files under `docs/` and `evaluation/`.
3. Locate the user's engineering platform checkout at `https://github.com/mordanov/miveralta-skills` (discover its actual local path; do not assume). Read its root `CLAUDE.md`, `standards/README.md` and the relevant standards/skills.
4. Verify project skills are installed or linked. Use the platform installer in dry-run mode first. Never overwrite an existing file or skill.
5. Inspect current repository contents. Do not overwrite pre-existing files, `.specify/`, specs or `CLAUDE.md`; merge deliberately and report conflicts.
6. Make an internal checklist and proceed directly to implementation. Do not present a plan and wait for approval. Do not ask the user to confirm intermediate decisions when the specifications provide a reasonable default.
7. The user explicitly requires a single-pass implementation. Do not divide delivery into milestones, stop after a skeleton, or defer later parts to follow-up turns. Complete the end-to-end scope in this run.

## Implementation constraints

- Python 3.12, `uv`, FastAPI, Pydantic Settings, SQLAlchemy 2 async, asyncpg, Alembic, PostgreSQL.
- Vanilla HTML/CSS/JavaScript ES modules. No framework and no build step.
- OpenAI Responses API and function calling. Backend owns the agent loop.
- Official Python MCP SDK. Backend owns MCP sessions, tool discovery and execution.
- One custom agent. No LangChain/LangGraph, multi-agent setup, Redis, Kafka, Celery, RAG or vector DB.
- Weather via Open-Meteo MCP. News via a no-key RSS/news MCP server. Verify live endpoints and discovered tool schemas before coding. Do not invent tool names, transport behavior or schemas.
- Database is PostgreSQL; integration tests use real PostgreSQL and a database name ending in `_test`. Do not substitute SQLite.
- Evaluation dataset has at least 20 cases and exact-set Tool Selection Accuracy with a target >=90%. Do not fabricate results.
- Persist conversations, messages, tool calls, evaluation runs and per-case results.
- Hostname: `agentic-ai-epam-chatbot.miveralta.ru`. Document DNS/proxy/TLS steps; do not modify DNS or deploy unless explicitly asked.
- Secrets only through `.env` and secret manager/environment. Never read or print real secret values. `.env.example` contains variable names and safe placeholders only.

## Single-pass implementation scope

Implement all of the following in one continuous execution. These are work areas, not milestones; do not pause between them or wait for approval.

- Repository and platform integration: follow the installed miveralta skills and standards; preserve existing files and use the platform's approved templates and scripts.
- Backend foundation: Python 3.12, `uv`, FastAPI, Pydantic Settings, structured safe logging, async SQLAlchemy 2, asyncpg, PostgreSQL and Alembic migrations.
- Frontend: complete vanilla HTML/CSS/JavaScript ES-module chat UI, served in the deployment architecture; no frontend framework or build system.
- MCP: verify weather and news endpoint transport/reachability, connect via official MCP SDK, discover tools dynamically, implement lifecycle management, namespaced registry, schema adapter, validation, timeouts and provider health.
- Agent: implement OpenAI Responses API function calling, bounded orchestration, correct function-call ID/output correlation, concurrent independent calls where safe, MCP execution, partial provider failure handling and persistence.
- Chat: implement chat submission, conversation list/history, create/delete, source links, loading and error states.
- Database: implement all required models, constraints, indexes, repositories and Alembic migrations; use a one-shot Compose migration job.
- Evaluation: implement the versioned 20+ case dataset, exact-set Tool Selection Accuracy, deterministic fixture/mock execution, persistence of runs/results, CLI report and groundedness review rubric.
- Operations: complete Docker Compose, health checks, environment example, logs, README, user/deployment/contribution documentation and deployment runbook for `agentic-ai-epam-chatbot.miveralta.ru`.
- Quality: tests, lint, formatting, typing, migration checks, Docker validation, security review and final diff review.

If a live MCP endpoint cannot be reached or credentials are absent, do not fabricate success and do not abandon the project. Finish the integration code, make the endpoint configurable, add mocked tests and graceful degraded behavior, document the blocker, and continue implementing all remaining requirements.

## Required checks and reporting

Follow the exact commands in the installed platform standards and project scripts. At minimum run the available equivalents of:

- `uv run ruff check .`
- `uv run ruff format --check .`
- `uv run mypy .`
- `uv run pytest -m unit`
- `uv run pytest -m integration` (with real PostgreSQL test DB)
- `uv run alembic upgrade head` and `uv run alembic check`
- `docker compose config -q`
- Docker image build and non-root check
- `<platform>/scripts/validate.sh <project-root>`
- `<platform>/scripts/validate-docs.sh <project-root>`

Never claim a check passed if it was not run. If a tool or dependency is unavailable, state the limitation and continue with other checks.

Before finishing, inspect the diff for secrets, unrelated changes, unused dependencies and requirement coverage. Do not push, create a remote repository, deploy or change DNS without explicit user approval.

## Final report format

- Summary of the complete single-pass implementation (do not report milestone status).
- Files created/changed.
- MCP endpoints verified and exact discovered tool names.
- Test commands and real results.
- Evaluation dataset version, number of cases and measured accuracy.
- Groundedness manual review status.
- Docker/deployment status.
- DNS/TLS status (configured, verified, or not yet done).
- Open risks and next steps.
