# Security policy

## Reporting a vulnerability
Do not open a public issue or pull request for a security defect. Report it privately with GitHub's private vulnerability reporting: the **Security** tab of this repository, then **Report a vulnerability**. Include the affected component (`apps/bot`, `apps/userbot`, `apps/api`, `packages/core`, `packages/payments` or `src/tulporgo`), the steps to reproduce, and the impact you expect.

## What we answer
- Acknowledgement of a report, and a first assessment, as soon as the maintainers see it.
- Fixes land on `main`. Only `main` is supported.

## Secrets
- Never commit `.env` files, tokens, session strings, keys or database dumps. `tools/secret_scan.py` and gitleaks run in CI; a finding blocks the merge.
- Operational settings are documented by name in `.env.example` (names only, never values).

## Scope
- Telegram accounts: the userbot works only with accounts whose drivers accepted the consent screen; it stores session strings encrypted with a key that is not in the repository.
