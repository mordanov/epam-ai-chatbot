# Weather & News AI Chatbot — Documentation Pack

**Project:** `agentic-ai-epam-chatbot`  
**Public DNS name:** `agentic-ai-epam-chatbot.miveralta.ru`  
**Target:** Assignment / Demo  
**Primary implementation agent:** Claude Code with the user's selected Sonnet model (model identifier must be verified in the installed Claude Code account; do not assume that “Sonnet 5.5” is an available model name).

This directory is the implementation specification. Read `CLAUDE.md` first, then `specs/SRS.md`, `architecture/ARCHITECTURE.md`, the ADRs and the three documents under `docs/`.

## Contents

- `CLAUDE.md` — project instructions for Claude Code.
- `specs/SRS.md` — normative requirements and acceptance criteria.
- `architecture/ARCHITECTURE.md` — components, runtime flows and deployment model.
- `architecture/decisions/` — Architecture Decision Records.
- `docs/user-guide.md` — end-user guide.
- `docs/deployment-administration-guide.md` — deployment and operations guide.
- `docs/contribution-guide.md` — development and contribution guide.
- `docs/glossary.md` — approved terminology.
- `docs/decision-log.md` — project decisions and open items.
- `evaluation/` — metric definition, dataset and execution contract.
- `prompts/IMPLEMENTATION_PROMPT.md` — task prompt to start Claude Code.

## Important constraints

1. The application is a single deployable service plus PostgreSQL. MCP providers are external services.
2. Frontend is vanilla JavaScript, HTML and CSS. Do not introduce React, Vue, Angular or a frontend build system without approval.
3. Backend is Python 3.12, FastAPI, `uv`, async SQLAlchemy 2 and PostgreSQL.
4. OpenAI is accessed only from the backend using the Responses API and function calling. The backend owns MCP connections and tool execution.
5. The domain is `agentic-ai-epam-chatbot.miveralta.ru`. Public ingress is expected through the user's existing VPS/web-folders reverse proxy. Do not modify the infrastructure repository unless the user explicitly asks and provides its local path.
6. Use skills and standards from https://github.com/mordanov/miveralta-skills. Never copy or recreate those skills in this project. Install/link them using that repository's `scripts/install-skills.sh`.
7. Provider MCP endpoints and tool schemas are deployment-time dependencies. Verify them before implementation; do not invent tools or schemas.
8. The required evaluation metric is tool-selection exact-set accuracy on a fixed, versioned dataset. Do not fabricate evaluation scores.

## One-pass implementation

The implementation is intentionally specified as one continuous Claude Code task, not as milestone-based delivery. From the application repository root, open Claude Code with the requested Sonnet model and paste the complete instructions from `prompts/IMPLEMENTATION_PROMPT.md`.

Claude Code should inspect the repository and installed miveralta skills, make an internal checklist, then implement the complete application end-to-end without pausing for plan approval or intermediate user confirmation. It must run all feasible checks and report honestly what passed, what could not be verified, and any manual action still required.

Do not ask Claude Code to stop after a plan, skeleton or first vertical slice. External service outages must be handled through configurable integrations, mocked tests and graceful degraded behavior while the rest of the application is completed.

## Run locally

```bash
cp .env.example .env            # fill OPENAI_API_KEY, OPENAI_MODEL, POSTGRES_PASSWORD
docker compose build
docker compose up -d postgres
docker compose run --rm migrate
docker compose up -d            # frontend on http://127.0.0.1:8080 (override file)
```

Checks: `./scripts/check.sh` (ruff, mypy, pytest). Evaluation: `uv run python -m app.evaluation.run`. See `docs/` for details.

Status: DNS, TLS and public deployment are documented as planned only. The live OpenAI path and the manual groundedness review have not been run.
