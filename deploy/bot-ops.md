# Bot operations: deploy notes

## What changes on the server
- New variables (see `.env.example`): `HC_PING_KEY`, `SENTRY_DSN`, `TULPORGO_ENVIRONMENT`, `TULPORGO_OPS_PORT` (default 8090).
- Keep the probe port on 127.0.0.1. Do not publish 8090 through the proxy or a tunnel (`deploy/Caddyfile` must not route it).
- Healthchecks: create the check `tulporgo-bot` in the Healthchecks UI with period 2 minutes and grace 3 minutes. The first ping creates it (`?create=1`).
- Container and watchdog checks use `/health`, not `/ready`.

## Minimum version
- Bot commit that first contains `observability/` with the heartbeat: the PR "feat(bot): readiness probes, Healthchecks heartbeat and Sentry error reporting" (not yet merged when this file was written).

## Not deployed by this change
- Nothing is deployed from this repository by this change. The deploy is a separate, approved step.

## Verify after deploy
1. `curl -s http://127.0.0.1:8090/health` returns `{"status": "ok"}` on the server.
2. `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8090/ready` returns 200 after startup.
3. Healthchecks shows the check as up within one minute.
