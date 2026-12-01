from abc import ABC, abstractmethod

from cryptopilot.models import Candle, ExchangeSummary, Ticker


class PublicMarketDataProvider(ABC):
    """The only exchange boundary available to the application."""

    @abstractmethod
    def list_exchanges(self, popular_only: bool = True) -> list[ExchangeSummary]: ...

    @abstractmethod
    async def fetch_ticker(self, exchange_id: str, symbol: str) -> Ticker: ...

    @abstractmethod
    async def fetch_ohlcv(
        self,
        exchange_id: str,
        symbol: str,
        timeframe: str,
        limit: int,
    ) -> list[Candle]: ...
