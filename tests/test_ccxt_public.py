from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
from cryptopilot.exchanges.ccxt_public import CcxtPublicMarketData


class FakeCcxtClient:
    has = {"fetchTicker": True, "fetchOHLCV": True}

    async def fetch_ticker(self, symbol: str) -> dict[str, object]:
        return {"symbol": symbol, "last": 42_000, "bid": 41_999, "ask": 42_001}

    async def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> list[list[float]]:
        assert (symbol, timeframe, limit) == ("BTC/USDT", "1h", 1)
        return [[1_700_000_000_000, 41_000, 43_000, 40_500, 42_000, 12.5]]


class SimulatedCcxtProvider(CcxtPublicMarketData):
    @asynccontextmanager
    async def _client(self, exchange_id: str) -> AsyncIterator[FakeCcxtClient]:
        assert exchange_id == "simulated"
        yield FakeCcxtClient()


@pytest.mark.asyncio
async def test_ccxt_ticker_normalization_without_network() -> None:
    ticker = await SimulatedCcxtProvider().fetch_ticker("simulated", "btc/usdt")
    assert ticker.symbol == "BTC/USDT"
    assert ticker.last == 42_000
    assert ticker.bid == 41_999


@pytest.mark.asyncio
async def test_ccxt_ohlcv_normalization_without_network() -> None:
    candles = await SimulatedCcxtProvider().fetch_ohlcv("simulated", "btc/usdt", "1h", 1)
    assert len(candles) == 1
    assert candles[0].close == 42_000
    assert candles[0].volume == 12.5
