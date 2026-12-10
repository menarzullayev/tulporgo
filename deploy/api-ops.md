# API operations: deploy notes

## What changes on the server
- New variables (see `.env.example`): `API_HC_PING_KEY` (empty = no pings) and `API_OPS_PORT` (default 8092). Unprefixed on purpose: `ApiOpsSettings` reads these names (`apps/api/tulporgo_api/infrastructure/config.py`); `TULPORGO_API_*` is not read.
- The shared names `SENTRY_DSN` and `TULPORGO_ENVIRONMENT` are the bot's and the userbot's: one Sentry project, environment tagged.
- Keep the probe port on 127.0.0.1. `deploy/Caddyfile` routes `/api/*`, `/legal/*` and `/app/*` to the API container on port 8000; port 8092 is not routed and must stay that way.
- Healthchecks: create the check `tulporgo-api` with period 2 minutes and grace 3 minutes. Pings only when `API_HC_PING_KEY` is set.
- Container and watchdog checks use `/health`, not `/ready`.

## Why there is no get_me loop (decision, orchestrator, 2026-12-11)
- The API calls Telegram only on demand (documents upload, Login with Telegram). A periodic `get_me` would add traffic that no user asked for, and a failed Telegram call would mark the API not ready although it serves every other request.
- Ready = the process has started and the database answers `SELECT 1` within 3 s. That is the same rule as the userbot.

## Minimum version
- The API commit that first contains `src/tulporgo/observability/probes.py` and the lifespan in `apps/api/tulporgo_api/main.py`: the head of PR "feat(api): probes, Healthchecks heartbeat and Sentry for the API process" (not yet merged when this file was written).

## Not deployed by this change
- Nothing is deployed from this repository by this change. The deploy is a separate, approved step.

## Verify after deploy (on the server, or inside the container)
1. `curl -s http://127.0.0.1:8092/health` returns `{"status": "ok"}`.
2. `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8092/ready` returns 200 after startup, and 503 while the database is down.
3. From outside, `curl -s --max-time 5 https://<domain>:8092/health` fails (the port is not published).
4. Healthchecks shows `tulporgo-api` as up within one minute (only when `API_HC_PING_KEY` is set).
