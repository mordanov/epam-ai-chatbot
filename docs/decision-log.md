# Decision Log

| ID | Decision | Status | Detail |
|---|---|---|---|
| D-001 | Assignment/demo scope | Accepted | Build the smallest complete demonstration of agent orchestration, MCP and evaluation. |
| D-002 | Frontend | Accepted | Vanilla JavaScript, HTML5 and CSS3; no frontend framework. |
| D-003 | Backend | Accepted | Python 3.12, FastAPI and `uv`, aligned with the user's platform. |
| D-004 | Database | Accepted | PostgreSQL with async SQLAlchemy 2, asyncpg and Alembic. |
| D-005 | Agent design | Accepted | One custom Python orchestrator using OpenAI Responses API function calling. See ADR-001. |
| D-006 | MCP ownership | Accepted | Backend owns MCP sessions, tool discovery and execution. See ADR-002. |
| D-007 | Weather provider | Accepted | Third-party hosted Open-Meteo MCP at `https://open-meteo.caseyjhand.com/mcp` (Streamable HTTP, 12 tools). Verified live on 2026-12-23. Uptime is not guaranteed. `mcp.open-meteo.com` does not resolve. |
| D-008 | News provider | Accepted | In-repository `news_mcp` server over Google News RSS. See ADR-004. The tested third-party package was unusable. |
| D-009 | Evaluation | Accepted | Exact-set Tool Selection Accuracy, minimum 20 cases. See ADR-003. |
| D-010 | Public DNS | Accepted | `agentic-ai-epam-chatbot.miveralta.ru`; DNS/TLS configuration not yet verified. |
| D-011 | Engineering skills | Accepted | Use the user's `miveralta-skills` repository; do not duplicate or modify its skills. |
| D-013 | `uv` in Dockerfile | Accepted | The image installs `uv==0.12.3` from PyPI. The platform template copies it from `ghcr.io`, which returned 403 for the local credentials. Revert to the template when registry access works. |
| D-012 | Python minor version | Accepted | Python 3.12, following the platform default, supersedes the earlier draft's 3.13 proposal. |

| D-014 | Evaluation mode | Accepted | The default run uses hand-authored recorded decisions. It validates the harness, not a live model. Live mode needs `--live`. |
| D-015 | Deployment mode | Accepted | Shared VPS mode (web-folders). One workflow builds two images and deploys four services with the platform script. The shared `recipes-db` replaces the local `postgres` service. See `deploy/web-folders/`. Applied to the local `web-folders` working tree only (uncommitted, not deployed). |
| D-016 | UI redesign | Accepted | Same vanilla stack. Weather and news render as cards from tool results that the API now returns (`tool_calls[].result`, `duration_ms`). Greeting follows local time. Evaluation view is read from the stored runs; no UI data is hardcoded. Not deployed. |
| D-017 | Agent prompt `2026-12-23.2` | Accepted | The model gives a short summary and no URL lists because the UI shows the cards. Changes answer text, not tool selection. |
| D-018 | Public deterministic run endpoint | Accepted | `POST /api/v1/evaluations/run` has no auth. Risk limited by a lock, a 60-second cooldown and fixtures only (no cost). Add auth before exposing live runs. |
| D-019 | Groundedness file | Accepted | Manual scores live in `evaluation/groundedness-reviews.json`. No file means the UI says so. |
| D-020 | Interface language | Accepted | English, Russian, Spanish in `frontend/js/i18n.js`. Default from `navigator.languages`, then English. The choice is stored in `localStorage`. `POST /api/v1/chat` accepts `language`. The prompt (`2026-12-23.3`) then asks for a reply in that language. Stored messages are never translated. Error texts come from the error code, not from the server text. Articles and dataset questions stay in their source language. |

## Open decisions

- Confirm exact OpenAI model ID supported by the user's API account.
- Run the live evaluation and the manual groundedness review. Both need a real OpenAI key and were not done.
- Decide whether to keep the third-party weather endpoint or self-host a weather MCP server.
- Check the Google News RSS terms for public use.
- Confirm target VPS PostgreSQL major version and matching CI image.
- Confirm DNS record and shared Nginx site onboarding details.
- Apply the infrastructure change, set the six GitHub secrets and run the first deploy.
- Confirm that the infrastructure manifest accepts `health_path: /health/live`.
- Confirm `mordanov` as the GHCR image owner.
