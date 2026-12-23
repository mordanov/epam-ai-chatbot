# Decision Log

| ID | Decision | Status | Detail |
|---|---|---|---|
| D-001 | Assignment/demo scope | Accepted | Build the smallest complete demonstration of agent orchestration, MCP and evaluation. |
| D-002 | Frontend | Accepted | Vanilla JavaScript, HTML5 and CSS3; no frontend framework. |
| D-003 | Backend | Accepted | Python 3.12, FastAPI and `uv`, aligned with the user's platform. |
| D-004 | Database | Accepted | PostgreSQL with async SQLAlchemy 2, asyncpg and Alembic. |
| D-005 | Agent design | Accepted | One custom Python orchestrator using OpenAI Responses API function calling. See ADR-001. |
| D-006 | MCP ownership | Accepted | Backend owns MCP sessions, tool discovery and execution. See ADR-002. |
| D-007 | Weather provider | Provisional | Open-Meteo MCP; endpoint and tools must be verified before implementation. |
| D-008 | News provider | Provisional | No-key RSS/news MCP; endpoint and tools must be verified before implementation. |
| D-009 | Evaluation | Accepted | Exact-set Tool Selection Accuracy, minimum 20 cases. See ADR-003. |
| D-010 | Public DNS | Accepted | `agentic-ai-epam-chatbot.miveralta.ru`; DNS/TLS configuration not yet verified. |
| D-011 | Engineering skills | Accepted | Use the user's `miveralta-skills` repository; do not duplicate or modify its skills. |
| D-012 | Python minor version | Accepted | Python 3.12, following the platform default, supersedes the earlier draft's 3.13 proposal. |

## Open decisions

- Confirm exact OpenAI model ID supported by the user's API account.
- Verify exact MCP provider endpoints, transport and tool schemas.
- Confirm target VPS PostgreSQL major version and matching CI image.
- Confirm DNS record and shared Nginx site onboarding details.
