# Shared VPS integration (web-folders)

Purpose: add this application to the shared `web-folders` infra repository without editing other applications.

Prerequisites:

- Access to the infra repository.
- The CI workflow published both images to GHCR at least once.
- The DNS record of `agentic-ai-epam-chatbot.miveralta.ru` points to the VPS.

## Steps

1. Copy the services of `compose.snippet.yaml` into the infra `docker-compose.yaml`. Add new services only.
2. Add the three `EPAM_CHATBOT_POSTGRES_*` lines (listed at the end of the snippet) to the `environment:` of `recipes-db` and `db-password-sync`. The password has no default.
3. Add the two `EPAM_CHATBOT_*_DOMAIN`/`_SERVER_NAMES` lines to the `environment:` of the `nginx` service.
4. Add all `EPAM_CHATBOT_*` names to the infra `.env.example` (secrets empty) and the values to the VPS `.env`. Do this BEFORE the change reaches the VPS: a missing `${VAR:?}` value breaks `docker compose` for all applications.
5. In the infra `.github/workflows/deploy-vps.yml`, add one `VAR="${VAR:-placeholder-...}" \` line per `${VAR:?}` of the snippet to the step `Validate docker-compose`. Include `EPAM_CHATBOT_IMAGE_TAG`.
6. Add `sites.snippet.yaml` to the `sites:` list in the infra `sites.yaml`.
7. Copy the three nginx templates from `nginx/templates/` to the infra `nginx/templates/`.
8. Open a pull request in the infra repository.

The same change was applied to a local working copy of `web-folders` (compose services, `sites.yaml`, `.env.example`, CI placeholders, nginx templates and a note in `documentation/onboarding.md`). It is uncommitted.

## Differences from a one-image application

- Four compose services run from two images. The deploy script receives all four service names in start order: migrate, news-mcp, app, frontend.
- The shared nginx routes `/api/` and `/health/` to `epam-chatbot:8000` and everything else to `epam-chatbot-frontend:8080`. The proxy rules inside the frontend image are for local and standalone mode only.
- The `postgres` service of the repository compose file is not used. The shared `recipes-db` is.
- `epam-chatbot-news-mcp` has no authentication. On the shared network other applications can reach it.

## GitHub secrets (production environment, names only)

`VPS_HOST`, `VPS_USER`, `VPS_PORT`, `VPS_SSH_KEY`, `VPS_KNOWN_HOSTS`, `VPS_WEB_FOLDERS_DIR`.

The OpenAI key is NOT a GitHub secret. It lives in the VPS `.env` as `EPAM_CHATBOT_OPENAI_API_KEY`.

## Warnings

- Never edit the services, volumes or templates of another application.
- Run `nginx -t` before each reload. Never ignore its result.
- The first certificate is issued with the infra script `issue-certificates.sh`.
- Assumption: the infra manifest accepts `health_path: /health/live`. Check the infra `ADD_NEW_SITE.MD`.
