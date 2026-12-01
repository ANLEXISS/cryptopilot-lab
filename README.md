# CryptoPilot Lab

CryptoPilot Lab is a safe, exchange-agnostic crypto market dashboard. It reads public market data through a unified API and lets you test spot orders in a local paper portfolio.

> **Safety first:** live trading is not merely hidden in the interface. It is absent from the API, private exchange credentials are not accepted, and configuration rejects attempts to enable live trading.

## What it does

- Normalizes public ticker and OHLCV data across CCXT-supported exchanges.
- Shows a curated list of popular exchanges, with the full CCXT catalogue available through the API.
- Simulates buy and sell orders against live public prices.
- Enforces a per-order paper limit and an available-cash check.
- Persists the simulated portfolio and its mutation history in local SQLite.
- Exposes OpenAPI documentation through FastAPI.
- Includes a small responsive React dashboard.

## What it deliberately does not do

- Send real orders to Kraken or any other exchange.
- Read balances, trades or private account data.
- Accept exchange API keys.
- Claim that a strategy is profitable.
- Provide multi-user accounts or synchronize portfolios between machines.

## Architecture

```text
React dashboard
      |
      v
FastAPI /api/v1
      |----------------------|
      v                      v
public market adapter     paper broker
(CCXT, no credentials)    (local SQLite, paper only)
      |
      v
public exchange endpoints
```

The exchange boundary implements only `list_exchanges`, `fetch_ticker`, and `fetch_ohlcv`. There is no order method in that interface.

## Quick start

Requirements: Python 3.11+ and Node.js 20+.

### API

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cryptopilot-api
```

The API is available at `http://127.0.0.1:8000`; interactive documentation is at `http://127.0.0.1:8000/docs`.

### Dashboard

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

## Main endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/health` | Service status |
| `GET` | `/api/v1/safety` | Verifiable trading locks |
| `GET` | `/api/v1/exchanges` | Curated or full exchange catalogue |
| `GET` | `/api/v1/markets/ticker` | Normalized public ticker |
| `GET` | `/api/v1/markets/ohlcv` | Normalized candles |
| `GET` | `/api/v1/paper/portfolio` | Simulated cash, positions and orders |
| `GET` | `/api/v1/paper/history` | Local portfolio mutation history |
| `POST` | `/api/v1/paper/orders` | Simulated spot order |
| `POST` | `/api/v1/paper/reset` | Reset the simulated portfolio |

Example:

```bash
curl 'http://127.0.0.1:8000/api/v1/markets/ticker?exchange=kraken&symbol=BTC/USDT'
```

## Tests and checks

```bash
pytest
ruff check backend tests
cd frontend && npm run build
```

Tests use fake market providers and a simulated CCXT client. They exercise
normalization and persistence without contacting an exchange or placing an order.

## Security before publishing

The original prototype stored local credentials under `data/` and contained a Telegram token in legacy code. Those paths are ignored by Git and are not part of this application. **Revoke and regenerate the old Telegram token and all old exchange keys before publishing**, even though they are excluded.

See [SECURITY.md](SECURITY.md) for reporting and operational guidance.

## Roadmap

- Add deterministic backtesting with fees and slippage.
- Add WebSocket price streaming behind the same read-only boundary.
- Add strategy plug-ins that emit signals, never direct orders.
- Add optional authentication before any remote deployment.

## Disclaimer

This project is for education and software experimentation. It is not financial advice, and simulated performance does not predict real trading results.

## License

Original CryptoPilot Lab code is available under the [PolyForm Noncommercial License 1.0.0](LICENSE). Commercial use, including paid products or services built on the software, requires a separate license from the copyright holder.

Third-party packages remain governed by their own licenses. The initial public revision was released under MIT; that historical grant remains valid for that revision and cannot be revoked retroactively.
