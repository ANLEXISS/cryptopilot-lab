# Contributing

CryptoPilot Lab is paper-only. Changes must not add private exchange credentials,
balance access or live order execution. New exchange behavior belongs behind the
read-only market-data interface and requires network-free tests with fakes.

Run `pytest`, Ruff, the React format check and the production frontend build.
Keep fixtures synthetic and never commit API keys, portfolio databases or legacy
runtime files.
