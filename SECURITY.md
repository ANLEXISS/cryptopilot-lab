# Security policy

## Supported scope

The current release supports public market-data reads and local paper trading only. Live orders and private exchange APIs are out of scope and intentionally unavailable.

## Credential policy

- Never add exchange, Telegram or service credentials to this repository.
- Do not add a credential encryption key beside encrypted credentials.
- Use a local ignored `.env` only for non-secret runtime settings.
- Revoke a credential immediately if it appears in a commit, log, screenshot or issue.
- Run a secret scanner before every public release.

## Deployment warning

The default server binds to localhost. Before exposing it to a network, add authentication, request throttling, TLS at the edge, persistent audit logs, and a deployment-specific CORS allowlist.

## Reporting a vulnerability

Open a private security advisory in the GitHub repository. Do not include active credentials or account data in the report.
