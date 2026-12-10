# AGENTS.md — guide for coding agents and contributors

This repository is TulporGo: a Telegram bot, a Telegram userbot, a Mini App API and the shared core. Read `README.md` first; `CLAUDE.md` holds the owner's engineering rules.

## Layout
- `apps/bot` — aiogram bot (`tulporgo_bot`). Layers: `infrastructure`, `presentation`, `shared`, `main`.
- `apps/userbot` — Telethon userbot worker (`tulporgo_userbot`). Layers: `domain`, `application`, `infrastructure`, `presentation`, `composition`.
- `apps/api` — FastAPI Mini App API (`tulporgo_api`). Layers: `infrastructure`, `presentation` (routes), `deps.py`, `main.py` (app assembly; the deployment starts `tulporgo_api.main:app`).
- `packages/core` — shared domain and infrastructure (`tulporgo_core`); `packages/payments` — payments (`tulporgo_payments`).
- `src/tulporgo` — cross-process utilities: logging, Sentry scrubbing, heartbeat, probes, Telegram-context helpers.
- `apps/miniapp` — TypeScript Mini App (separate CI job, Node).
- `deploy/` — server and container notes (`bot-ops.md`, `userbot-ops.md`, `api-ops.md`, `Caddyfile`, compose files).

## Rules that CI enforces
- Layer contracts in `pyproject.toml` (`[tool.importlinter]`): application does not import infrastructure or presentation; domain imports no infrastructure; shared code imports no app package.
- The ratchet (`ci-python.yml` at the pinned version): the number of `type: ignore` and `noqa` comments may not grow. Fix the code instead of adding one.
- No module may be added to an `ignore_errors` list.
- Every new validation rule gets a negative test. Never weaken or delete a test to make a change pass.
- Secrets never appear in logs, URLs logged by clients, or Sentry events; the scrubber in `src/tulporgo/observability/errors.py` is the single place for that.

## Commands
- Install: `uv sync --locked` (Python 3.14).
- Tests: run each suite on its own, because they share module names: `uv run pytest -q apps/userbot/tests`, `uv run pytest -q apps/bot/tests`, `uv run pytest -q apps/api/tests`, `uv run pytest -q tests/contract tests/e2e`, `uv run pytest -q packages/core/tests packages/payments/tests`.
- Lint and types: `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`.
- Layer contracts: `uv run lint-imports` (the package directories must be on `PYTHONPATH`; see the CI workflow for the exact invocation).

## Conventions
- Commits and pull requests: Conventional Commits, English. No AI attribution in commits or pull requests.
- Public repository: titles, bodies, branch names and commit messages describe what is expected, not how something could be abused.
- Environment variables are named in `.env.example`; values never go in the repository.
