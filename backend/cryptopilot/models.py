from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class TradingMode(StrEnum):
    PAPER = "paper"
    LIVE_DISABLED = "live-disabled"


class OrderSide(StrEnum):
    BUY = "buy"
    SELL = "sell"


class HealthResponse(BaseModel):
    status: str
    version: str
    mode: TradingMode


class SafetyStatus(BaseModel):
    live_trading_enabled: bool = False
    private_exchange_api_enabled: bool = False
    order_execution_available: bool = False
    mode: TradingMode = TradingMode.LIVE_DISABLED
    message: str


class ExchangeSummary(BaseModel):
    id: str
    name: str
    countries: list[str] = Field(default_factory=list)
    urls: dict[str, Any] = Field(default_factory=dict)
    capabilities: dict[str, bool] = Field(default_factory=dict)
    popular: bool = False


class Ticker(BaseModel):
    exchange: str
    symbol: str
    last: float
    bid: float | None = None
    ask: float | None = None
    high: float | None = None
    low: float | None = None
    percentage: float | None = None
    timestamp: int | None = None
    datetime: str | None = None


class Candle(BaseModel):
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float


class PaperOrderRequest(BaseModel):
    exchange: str = Field(min_length=2, max_length=40)
    symbol: str = Field(pattern=r"^[A-Z0-9._-]+/[A-Z0-9._-]+(?::[A-Z0-9._-]+)?$")
    side: OrderSide
    amount: float = Field(gt=0)

    @model_validator(mode="after")
    def normalize_fields(self) -> "PaperOrderRequest":
        self.exchange = self.exchange.lower().strip()
        self.symbol = self.symbol.upper().strip()
        return self


class PaperOrder(BaseModel):
    id: str
    exchange: str
    symbol: str
    side: OrderSide
    amount: float
    price: float
    notional: float
    status: str = "filled-simulated"
    created_at: datetime


class Position(BaseModel):
    asset: str
    amount: float
    average_entry_price: float


class PaperPortfolio(BaseModel):
    quote_currency: str = "USDT"
    cash: float
    positions: list[Position]
    orders: list[PaperOrder]
    realized_pnl: float = 0


class PaperSnapshot(BaseModel):
    recorded_at: datetime
    event: str
    cash: float
    positions: list[Position]
    realized_pnl: float = 0
