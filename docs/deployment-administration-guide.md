# Weather and news chatbot deployment and administration guide

Purpose: This guide explains how an administrator installs, deploys, operates, backs up and recovers the chatbot.

Prerequisites:

- You have shell access to a Docker host.
- You have an OpenAI API key from the password manager of the owner.

## Architecture overview

The application has five Compose services. They run from two images.

| Service | Role | Port |
|---|---|---|
| `app` | FastAPI backend. It runs the agent and owns the MCP clients. | 8000, internal |
| `migrate` | One-shot job that applies database migrations. | none |
| `news-mcp` | In-repository news MCP server. It reads public RSS feeds. | 8000, internal |
| `frontend` | Static files and a reverse proxy to `app`. | 8080 |
| `postgres` | PostgreSQL 18 database in a named volume. | none, not published |

The browser talks only to `frontend`. The `frontend` service proxies `/api/` and `/health/` to `app`. Only `app` reaches the database and the providers.

The weather provider is external. It is the hosted Open-Meteo MCP server at `https://open-meteo.caseyjhand.com/mcp`. A third party runs it. The owner of this project does not control its uptime.

The `backend` network is internal. The database and `news-mcp` have no route to the internet.

## System requirements

- Docker Engine 24 or later with the Compose plugin.
- 1 GB of free memory and 2 GB of free disk space.
- Outbound HTTPS access to the OpenAI API and to the weather provider.
- Outbound HTTPS access to the news feed for the `news-mcp` service only if you change its network.

## Dependencies

| Dependency | Version | Required |
|---|---|---|
| Python in the image | 3.12 | Yes, inside the image only |
| PostgreSQL | 18 | Yes |
| OpenAI Responses API | current | Yes |
| Open-Meteo MCP server | third party | Yes for weather answers |
| Google News RSS | public feed | Yes for news answers |

WARNING: The public Google News RSS feed allows personal and non-commercial use only. Check the terms before a public launch.

## Installation

Prerequisites:

- You installed Docker and the Compose plugin.
- You have the source code.

1. Copy `.env.example` to `.env`.
2. Fill in every required value. See the Environment configuration section.
3. Build the images: `docker compose build`.
4. Start the database: `docker compose up -d postgres`.
5. Apply the migrations: `docker compose run --rm migrate`.
6. Start all services: `docker compose up -d`.
7. Check the health with the commands in the Health checks section.

The override file `docker-compose.override.yml` loads on its own for local work. It publishes the frontend on `127.0.0.1:8080` and sets debug logging. Do not use it in production.

## Environment configuration

The file `.env.example` lists each variable with a comment. The application reads variables only through its settings module.

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | Required secret. Compose stops when it is missing. |
| `OPENAI_MODEL` | Required model identifier. Use a model that your account supports. |
| `POSTGRES_PASSWORD` | Required password of the database role. |
| `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER` | Database connection parts. |
| `WEATHER_MCP_URL` | Weather provider endpoint. An empty value disables weather. |
| `NEWS_MCP_URL` | News provider endpoint. The default is the `news-mcp` service. |
| `WEATHER_MCP_TOOL_ALLOWLIST`, `NEWS_MCP_TOOL_ALLOWLIST` | Comma-separated tool names the agent may use. |
| `APP_ENV` | `development`, `test` or `production`. |
| `LOG_LEVEL` | Log detail. The default is `INFO`. |
| `CORS_ORIGINS` | JSON list of allowed origins. The default is empty. |
| `AGENT_MAX_ITERATIONS` | Maximum model turns for one request. The default is 5. |
| `AGENT_TIMEOUT_SECONDS` | Time limit for one chat request. |
| `AGENT_CONTEXT_MESSAGES` | Number of earlier messages sent to the model. |
| `MCP_TOOL_TIMEOUT_SECONDS` | Time limit for one tool call. |
| `MCP_TOOL_RESULT_MAX_BYTES` | Size limit for one tool result. |
| `MCP_CONNECT_TIMEOUT_SECONDS`, `MCP_RECONNECT_SECONDS` | Provider connection timing. |
| `EVALUATION_DATASET` | Path of the evaluation dataset file. |
| `EVALUATION_FIXTURES`, `EVALUATION_DISCOVERY` | Recorded decisions and tool discovery used by the dashboard **Run evaluation** action. |
| `EVALUATION_GROUNDEDNESS_FILE` | Manual groundedness review JSON. Optional. |
| `EVALUATION_RUN_COOLDOWN_SECONDS` | Minimum gap between dashboard runs. Default 60. |

## Secrets management

WARNING: Never commit a secret. Rotate a leaked secret. Removing it from history is not enough.

- Keep production secrets in the `.env` file on the server. Set its mode to `0600`.
- Compose refuses to start when a required secret is missing.
- The OpenAI key stays in the backend. The browser never receives it.
- Generate a strong database password with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

## Database setup

Prerequisites:

- The `postgres` service runs and is healthy.

WARNING: The application role must not be a superuser. Never create tables by hand. Never use `create_all`.

1. Set the `POSTGRES_*` variables in `.env`. Compose creates the database and role on the first start.
2. Run the one-shot migration job: `docker compose run --rm migrate`.
3. Check that the job exits with code 0.

The application never runs migrations at start. The first migration is `0001`.

## Docker deployment

Prerequisites:

- The images exist locally or in a registry.

1. Build or pull the images: `docker compose build`.
2. Start the services: `docker compose up -d`.
3. List the services: `docker compose ps`.

WARNING: Never run `docker compose down -v` or `docker volume prune`. They delete the database.

The containers run as user ID 10001 with a read-only root file system. Docker rotates logs at 10 MB with 3 files.

## Nginx integration

Status: prepared here and applied to a local working copy of the infrastructure repository. The infrastructure change is not committed, not merged and not deployed.

The folder `deploy/web-folders/` holds the compose services, the site entry and three nginx templates. The shared nginx routes `/api/` and `/health/` to the `epam-chatbot` service. It routes all other paths to `epam-chatbot-frontend`.

Prerequisites:

- You can change the infrastructure repository.
- The owner approved the change.

1. Follow `deploy/web-folders/README.md` to add the services, the site entry and the templates.
2. Test the configuration with `nginx -t`.
3. Reload nginx only when the test passes.

WARNING: Never reload a shared nginx when `nginx -t` fails. Never edit the files of another application.

## SSL configuration

Status: planned, not done. DNS and certificates are not configured.

The owner must create a DNS record for `agentic-ai-epam-chatbot.miveralta.ru`. It must point to the server. Use an A record for an IPv4 address and an AAAA record for IPv6.

Prerequisites:

- The DNS record exists.
- Ports 80 and 443 are open.

1. Request a certificate with the script of the infrastructure repository.
2. Wait for nginx to detect the certificate.
3. Open the host in a browser and check the lock symbol.

## CI/CD

Status: the workflow `.github/workflows/ci-cd.yml` exists. It has not run yet. The first run happens after the first push to GitHub.

The workflow has four jobs: `quality`, `test`, `build` and `deploy`.

- Pull requests run `quality`, `test` and a build that does not push.
- A push to `main` builds two images and pushes them to GHCR. The tag is `sha-<full commit id>`.
- The `deploy` job runs only on `main` after the other jobs pass. It uses the `production` environment. It never cancels a running deployment.
- The deploy script `.github/scripts/deploy-web.sh` runs on the server. It starts only the four services of this application. It checks health and rolls back on failure.

Prerequisites for the first deployment:

- You merged the infrastructure change from `deploy/web-folders/README.md`.
- The server `.env` holds every `EPAM_CHATBOT_*` value.

WARNING: Until the infrastructure change exists, the `deploy` job fails with `no such service`. The images are still built and pushed.

Required GitHub secrets in the `production` environment: `VPS_HOST`, `VPS_USER`, `VPS_PORT`, `VPS_SSH_KEY`, `VPS_KNOWN_HOSTS`, `VPS_WEB_FOLDERS_DIR`.

1. Create `VPS_KNOWN_HOSTS` once from a trusted terminal with `ssh-keyscan -p <port> <host>`.
2. Compare the fingerprint with the server console.
3. Store the result as the secret.

The OpenAI key is not a GitHub secret. It stays in the server `.env` as `EPAM_CHATBOT_OPENAI_API_KEY`. The tests in CI use no real key.

## Updates

Prerequisites:

- You have the new source code or images.
- You have a recent backup.

WARNING: Back up the database before an update that includes a migration.

1. Pull the new source code.
2. Build the images: `docker compose build`.
3. Apply migrations: `docker compose run --rm migrate`.
4. Restart the services: `docker compose up -d`.
5. Check the health.

## Health checks

| Check | Meaning |
|---|---|
| `GET /health/live` | The process runs. It has no dependencies. |
| `GET /health/ready` | The database answers. It also reports the provider status. |

A provider that is down does not fail the ready check. The response shows `unavailable` for that provider.

1. Show the container state: `docker compose ps`.
2. Call the ready check: `curl -s http://127.0.0.1:8080/health/ready`.
3. Read the container health: `docker inspect --format '{{.State.Health.Status}}' <container>`.

A container with the status `unhealthy` needs attention. See the Troubleshooting section.

## Logs

The application writes JSON lines to standard output. Each request has a `request_id` field. The application hides secrets in logs.

1. Show recent logs: `docker compose logs --tail 100 app`.
2. Follow the logs: `docker compose logs -f app`.

Log lines for tool calls show the tool name, the status and the duration. They do not show the OpenAI key.

## Monitoring

- Watch the container health status.
- Watch the ready check for the provider status.
- Watch the disk usage of the database volume.
- Alert on repeated restarts: `docker inspect --format '{{.RestartCount}}' <container>`.

Assumption: the project has no central monitoring system.

## Backup and restore

Prerequisites:

- The `postgres` service is running.
- You have free disk space for the dump.

WARNING: A restore replaces data. Restore into a new database first and check it.

To create a backup:

1. Run `docker compose exec -T postgres pg_dump -U <role> -Fc <database> > backup.dump`.
2. Copy the file to a second location.

To restore a backup:

1. Create an empty database.
2. Run `docker compose exec -T postgres pg_restore -U <role> -d <database> < backup.dump`.
3. Start the application and check the health.

Test the restore at least once. A scheduled backup job is an open item.

## Recovery procedures

WARNING: Do not delete volumes while you look for the cause of a failure.

Prerequisites:

- You know the last good version of the source code.

1. Read the logs of the failed container.
2. Fix the cause, for example a missing secret.
3. Restart the service: `docker compose restart app`.
4. If the data has damage, restore the last backup.

## Rollback

Prerequisites:

- You know the previous version of the source code.

WARNING: A rollback does not reverse database migrations. Check that the old version works with the current schema.

1. Check out the previous version.
2. Build the images: `docker compose build`.
3. Restart the services: `docker compose up -d`.
4. Check the health.

## Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| Compose stops with `set ... in .env` | A required secret is missing. | Add it to `.env`. |
| Chat returns `OPENAI_UNAVAILABLE` | The key is wrong, the model is unknown, or the network is blocked. | Check `OPENAI_API_KEY` and `OPENAI_MODEL`. Read the app log. |
| Chat returns `MCP_PROVIDER_UNAVAILABLE` | The provider does not answer. | Check the ready check. Try again later. |
| The ready check shows a provider as `unavailable` | The endpoint is down or the URL is wrong. | Test the URL. Check the `*_MCP_URL` variable. |
| The `migrate` job fails | The database is not ready or the password is wrong. | Read the job logs. Check `POSTGRES_PASSWORD`. |
| The status is `unhealthy` | The application cannot reach the database. | Check the `postgres` service. |
| The port 8080 is busy | Another program uses the port. | Stop that program or change the published port. |

## Topics owned by other documents

- Using the application: see the [user guide](user-guide.md).
- Changing the code, tests and Git rules: see the [contribution guide](contribution-guide.md).
- Terms: see the [glossary](glossary.md).
