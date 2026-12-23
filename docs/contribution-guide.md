# Contribution Guide

## 1. Development principles

Keep the assignment small. Implement only requirements in `specs/SRS.md`. Preserve the architecture boundaries in `architecture/ARCHITECTURE.md`. Use the user's `miveralta-skills` platform as the canonical source for skills and engineering standards.

## 2. Local setup

1. Clone the project.
2. Install the project's skills from the user's platform if they are not already installed:

   ```bash
   <platform>/scripts/install-skills.sh --project <project-root> --dry-run
   <platform>/scripts/install-skills.sh --project <project-root>
   ```

   Review the dry-run output first. Never overwrite an existing skill.
3. Install `uv` and Docker.
4. Create `.env` from `.env.example` and fill in secrets locally.
5. Run `uv sync` in the backend/project root according to the final repository layout.
6. Start PostgreSQL and apply Alembic migrations.
7. Start the API and frontend using the documented Compose workflow.

## 3. Code structure

- `app/api`: HTTP routes and request/response validation.
- `app/services`: application use cases.
- `app/repositories`: database access.
- `app/agent`: OpenAI orchestration and tool adaptation.
- `app/mcp`: MCP lifecycle, discovery and execution.
- `app/models`: SQLAlchemy models.
- `app/evaluation`: metric and evaluation runner.
- `frontend`: HTML, CSS and vanilla JavaScript modules.

Routers do not contain business logic. Services do not import FastAPI.

## 4. Dependencies and code quality

- Use `uv add` / `uv add --dev`; do not hand-edit `uv.lock`.
- Python version is 3.12 across `pyproject.toml`, CI and Docker.
- Run Ruff check/format and mypy strict as configured by the platform.
- Use async I/O and typed SQLAlchemy models.
- Validate configuration through Pydantic Settings.
- Never create local substitutes for required platform skills.

## 5. Database changes

Create a reviewed Alembic migration for every schema change. Do not use `Base.metadata.create_all()` at runtime. Integration tests use real PostgreSQL and a database name ending in `_test`. Never use SQLite as a substitute.

## 6. Tests

Tests are under `tests/unit/` and `tests/integration/`.

- Unit tests cover tool adaptation, orchestration limits, tool-category normalization and metric calculation.
- Integration tests cover PostgreSQL, migrations and MCP adapters with controlled fixtures or explicit provider tests.
- External services may be mocked; the application's own business services and database must not be mocked in integration tests.
- Run the full local check script before submitting changes.

## 7. Evaluation changes

When changing prompts, tool mapping or orchestration:

1. Keep dataset cases stable unless the expected behavior itself changes.
2. Record dataset and prompt versions.
3. Run deterministic evaluation.
4. Inspect failed cases, not only the aggregate percentage.
5. Do not report unexecuted tests as passing.
6. If adding a live run, explicitly acknowledge API usage and cost.

## 8. Git workflow

Use Conventional Commit messages. Keep each change focused. Do not push or deploy unless the owner asks. Do not include `.env`, private keys, provider credentials or real user conversations in commits.

## 9. Documentation validation

Update the owner document for any changed behavior. Run the personal platform documentation validator when available:

```bash
<platform>/scripts/validate-docs.sh <project-root>
```

The validator checks a Simplified Technical English-inspired subset. Do not claim formal ASD-STE100 compliance.
