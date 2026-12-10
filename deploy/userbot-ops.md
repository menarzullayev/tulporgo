# Userbot operations: deploy notes

## What changes on the server
- New variables (see `.env.example`): `USERBOT_HC_PING_KEY` (empty = no pings) and `USERBOT_OPS_PORT` (default 8091). They are unprefixed on purpose: the same names are read by `UserbotOpsSettings` (`apps/userbot/tulporgo_userbot/infrastructure/config.py`). `TULPORGO_USERBOT_*` is not read.
- The shared names `SENTRY_DSN` and `TULPORGO_ENVIRONMENT` are the bot's: one Sentry project, environment tagged.
- Keep the probe port on 127.0.0.1. Do not publish 8091 through the proxy or a tunnel. `deploy/Caddyfile` routes only `/api/*`, `/legal/*`, `/app/*` and the redirect, so 8091 is not reachable through it; keep it that way.
- If the userbot runs in a container, 127.0.0.1 inside the container is not the host's loopback: check the probe from inside the container, or from the host only with host networking.
- Healthchecks: create the check `tulporgo-userbot` in the Healthchecks UI with period 2 minutes and grace 3 minutes. The first ping creates it (`?create=1`). The userbot sends no Telegram pulse, so its ping means "started and database answers", nothing more.

## Minimum version
- The userbot commit that first contains `infrastructure/observability/` with the probes: the head of PR "feat(userbot): probes, Healthchecks heartbeat and Sentry for the userbot process" (not yet merged when this file was written).

## Not deployed by this change
- Nothing is deployed from this repository by this change. The deploy is a separate, approved step.

## Verify after deploy (on the server, or inside the container)
1. `curl -s http://127.0.0.1:8091/health` returns `{"status": "ok"}`.
2. `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8091/ready` returns 200 after startup, and 503 while the database is down.
3. From outside: `curl -s --max-time 5 https://<domain>:8091/health` fails (the port is not published).
4. Healthchecks shows the check `tulporgo-userbot` as up within one minute (only when `USERBOT_HC_PING_KEY` is set).

## Why there is no get_me loop (decision, orchestrator, 2026-12-11)
- The userbot makes no Bot API calls. A periodic `get_me` for each driver account would send extra traffic on the drivers' own Telegram accounts, which is a flood risk.
- Ready = the worker has started and the database answers `SELECT 1` within 3 s. The Healthchecks ping follows that rule and nothing else.
