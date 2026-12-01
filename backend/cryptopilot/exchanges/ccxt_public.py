from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import ccxt.async_support as ccxt

from cryptopilot.exchanges.base import PublicMarketDataProvider
from cryptopilot.models import Candle, ExchangeSummary, Ticker

POPULAR_EXCHANGES = {
    "binance",
    "bitfinex",
    "bitget",
    "bitstamp",
    "bybit",
    "coinbase",
    "cryptocom",
    "gate",
    "kraken",
    "kucoin",
    "mexc",
    "okx",
}


class ExchangeNotSupportedError(ValueError):
    pass


class MarketDataUnavailableError(RuntimeError):
    pass


class CcxtPublicMarketData(PublicMarketDataProvider):
    """Unified read-only market data for CCXT-supported exchanges.

    No credentials are accepted and no private/order method is exposed.
    """

    def __init__(self, timeout_ms: int = 10_000) -> None:
        self.timeout_ms = timeout_ms

    def _exchange_class(self, exchange_id: str) -> type[Any]:
        normalized = exchange_id.lower().strip()
        if normalized not in ccxt.exchanges:
            raise ExchangeNotSupportedError(f"Unknown exchange: {normalized}")
        return getattr(ccxt, normalized)

    @asynccontextmanager
    async def _client(self, exchange_id: str) -> AsyncIterator[Any]:
        exchange_class = self._exchange_class(exchange_id)
        client = exchange_class(
            {
                "enableRateLimit": True,
                "timeout": self.timeout_ms,
            }
        )
        try:
            yield client
        finally:
            await client.close()

    def list_exchanges(self, popular_only: bool = True) -> list[ExchangeSummary]:
        ids = sorted(POPULAR_EXCHANGES if popular_only else set(ccxt.exchanges))
        summaries: list[ExchangeSummary] = []
        for exchange_id in ids:
            try:
                exchange_class = self._exchange_class(exchange_id)
                client = exchange_class()
                summaries.append(
                    ExchangeSummary(
                        id=client.id,
                        name=client.name,
                        countries=list(client.countries or []),
                        urls={
                            key: value
                            for key, value in (client.urls or {}).items()
                            if key in {"www", "doc", "api"}
                        },
                        capabilities={
                            "ticker": bool(client.has.get("fetchTicker")),
                            "ohlcv": bool(client.has.get("fetchOHLCV")),
                        },
                        popular=exchange_id in POPULAR_EXCHANGES,
                    )
                )
            except Exception:
                continue
        return summaries

    async def fetch_ticker(self, exchange_id: str, symbol: str) -> Ticker:
        async with self._client(exchange_id) as client:
            if not client.has.get("fetchTicker"):
                raise MarketDataUnavailableError(f"{exchange_id} does not expose ticker data")
            try:
                raw = await client.fetch_ticker(symbol.upper())
            except ccxt.BaseError as exc:
                raise MarketDataUnavailableError(str(exc)) from exc

        last = raw.get("last") or raw.get("close")
        if last is None:
            raise MarketDataUnavailableError("The exchange returned no last price")
        return Ticker(
            exchange=exchange_id.lower(),
            symbol=str(raw.get("symbol") or symbol.upper()),
            last=float(last),
            bid=_optional_float(raw.get("bid")),
            ask=_optional_float(raw.get("ask")),
            high=_optional_float(raw.get("high")),
            low=_optional_float(raw.get("low")),
            percentage=_optional_float(raw.get("percentage")),
            timestamp=raw.get("timestamp"),
            datetime=raw.get("datetime"),
        )

    async def fetch_ohlcv(
        self,
        exchange_id: str,
        symbol: str,
        timeframe: str = "1h",
        limit: int = 100,
    ) -> list[Candle]:
        async with self._client(exchange_id) as client:
            if not client.has.get("fetchOHLCV"):
                raise MarketDataUnavailableError(f"{exchange_id} does not expose OHLCV data")
            try:
                rows = await client.fetch_ohlcv(symbol.upper(), timeframe=timeframe, limit=limit)
            except ccxt.BaseError as exc:
                raise MarketDataUnavailableError(str(exc)) from exc

        return [
            Candle(
                timestamp=int(row[0]),
                open=float(row[1]),
                high=float(row[2]),
                low=float(row[3]),
                close=float(row[4]),
                volume=float(row[5]),
            )
            for row in rows
        ]


def _optional_float(value: Any) -> float | None:
    return None if value is None else float(value)
