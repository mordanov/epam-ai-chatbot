# Deployment and Administration Guide

## 1. Overview

The app is `agentic-ai-epam-chatbot`. Its public hostname is `agentic-ai-epam-chatbot.miveralta.ru`. The deployment contains the FastAPI backend, a static frontend service and PostgreSQL. MCP providers are external.

## 2. Prerequisites

- Docker Engine and Docker Compose plugin.
- Git.
- A valid OpenAI API key.
- Reachable weather and news MCP endpoints that support a transport supported by the installed Python MCP SDK.
- PostgreSQL version matching the production target in integration tests.
- For public exposure: access to the existing shared Nginx/web-folders infrastructure and DNS management.

## 3. Configuration

1. Copy `.env.example` to `.env`.
2. Set `OPENAI_API_KEY`, `OPENAI_MODEL`, provider MCP URLs and PostgreSQL values.
3. Use a unique strong PostgreSQL password.
4. Set file permissions so only the deployment account can read `.env` (for example `chmod 600 .env`).
5. Never commit `.env` or paste secret values into issue trackers or logs.

The exact provider endpoint and tool schemas must be verified before release. The app must not assume a provider is reachable because a URL appears in this guide.

## 4. Local start

The implementation must provide a documented Compose workflow. Expected sequence:

```bash
docker compose config -q
docker compose build
docker compose up -d postgres
docker compose run --rm migrate
docker compose up -d
```

Use the exact service names from the final Compose file. Do not run these commands against a production environment without an approved deployment plan.

Check:

```bash
docker compose ps
curl -fsS http://localhost:<published-or-forwarded-port>/health/live
curl -fsS http://localhost:<published-or-forwarded-port>/health/ready
```

The application README must replace placeholders with the actual local port and exact service names.

## 5. Public hostname and HTTPS

Required hostname: `agentic-ai-epam-chatbot.miveralta.ru`.

Before enabling public traffic:

1. Confirm the VPS public address and the DNS record required by the existing hosting arrangement.
2. Create/update the DNS record through the domain's DNS provider. Do not assume an A record is correct if the shared infrastructure uses another target.
3. Add the site using the existing web-folders onboarding procedure and site manifest. Do not create a separate proxy if shared Nginx already handles ingress.
4. Configure the upstream to the app service and its internal port.
5. Obtain/renew TLS using the existing certificate workflow.
6. Run `nginx -t` before any reload.
7. Verify HTTPS, certificate chain, security headers and application health.

No DNS change, certificate issuance or production deployment is performed by this documentation pack. Record actual verification evidence after deployment.

## 6. Database operations

- Schema changes use Alembic.
- Migrations run as a one-shot service, not in application startup.
- Back up with `pg_dump -Fc` according to the host's backup policy.
- Restore into a separate database first and verify application reads before considering recovery complete.
- Do not publish PostgreSQL's port in production.
- Never run destructive migrations without a backup and explicit approval.

Example backup command (adapt the container/service and environment safely; do not echo the connection password):

```bash
docker compose exec -T postgres pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB" > backup.dump
```

Example restore to a separately created recovery database:

```bash
pg_restore --clean --if-exists --no-owner -d "$RECOVERY_DATABASE_URL" backup.dump
```

## 7. Monitoring and troubleshooting

- `GET /health/live`: process liveness.
- `GET /health/ready`: database readiness and dependency status.
- Inspect structured logs by request ID.
- A weather-only outage should not disable news requests, and vice versa.
- Check provider availability, transport compatibility, discovered tool names and tool schemas before changing orchestration code.
- Do not log prompts or raw tool content by default.

## 8. Safe restart and rollback

Restart only this application's services. Do not use global Docker prune/down commands. Record the currently deployed image tag before upgrading. Roll back to the last known working image if health checks fail. Do not remove persistent database volumes during rollback.

## 9. Evaluation

Run the deterministic evaluation command documented in `evaluation/README.md`. Store each run in PostgreSQL. Use the same dataset version when comparing prompt/model changes. Live provider integration checks are separate from deterministic tool-selection tests.
