from cryptopilot.exchanges.base import PublicMarketDataProvider
from cryptopilot.models import Candle, ExchangeSummary, Ticker


class FakeMarketData(PublicMarketDataProvider):
    def list_exchanges(self, popular_only: bool = True) -> list[ExchangeSummary]:
        return [
            ExchangeSummary(
                id="demo",
                name="Demo Exchange",
                popular=True,
                capabilities={"ticker": True, "ohlcv": True},
            )
        ]

    async def fetch_ticker(self, exchange_id: str, symbol: str) -> Ticker:
        return Ticker(exchange=exchange_id, symbol=symbol, last=50_000, bid=49_990, ask=50_010)

    async def fetch_ohlcv(
        self, exchange_id: str, symbol: str, timeframe: str, limit: int
    ) -> list[Candle]:
        return [
            Candle(
                timestamp=1_700_000_000_000,
                open=49_000,
                high=51_000,
                low=48_500,
                close=50_000,
                volume=10,
            )
        ][:limit]
