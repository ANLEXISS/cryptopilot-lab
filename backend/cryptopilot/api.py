from fastapi import APIRouter, HTTPException, Query, Request, status

from cryptopilot import __version__
from cryptopilot.exchanges.ccxt_public import (
    ExchangeNotSupportedError,
    MarketDataUnavailableError,
)
from cryptopilot.models import (
    Candle,
    ExchangeSummary,
    HealthResponse,
    PaperOrder,
    PaperOrderRequest,
    PaperPortfolio,
    PaperSnapshot,
    SafetyStatus,
    Ticker,
    TradingMode,
)
from cryptopilot.services.paper_broker import PaperOrderRejectedError

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    return HealthResponse(status="ok", version=__version__, mode=TradingMode.PAPER)


@router.get("/safety", response_model=SafetyStatus, tags=["system"])
async def safety() -> SafetyStatus:
    return SafetyStatus(
        message="Live and private exchange trading are disabled by design. Paper trading only."
    )


@router.get("/exchanges", response_model=list[ExchangeSummary], tags=["market data"])
async def exchanges(request: Request, popular_only: bool = True) -> list[ExchangeSummary]:
    return request.app.state.market_data.list_exchanges(popular_only=popular_only)


@router.get("/markets/ticker", response_model=Ticker, tags=["market data"])
async def ticker(
    request: Request,
    exchange: str = Query(min_length=2, max_length=40),
    symbol: str = Query(pattern=r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+(?::[A-Za-z0-9._-]+)?$"),
) -> Ticker:
    try:
        return await request.app.state.market_data.fetch_ticker(exchange, symbol)
    except ExchangeNotSupportedError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/markets/ohlcv", response_model=list[Candle], tags=["market data"])
async def ohlcv(
    request: Request,
    exchange: str = Query(min_length=2, max_length=40),
    symbol: str = Query(pattern=r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+(?::[A-Za-z0-9._-]+)?$"),
    timeframe: str = Query(default="1h", pattern=r"^[1-9][0-9]*[mhdwM]$"),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Candle]:
    try:
        return await request.app.state.market_data.fetch_ohlcv(exchange, symbol, timeframe, limit)
    except ExchangeNotSupportedError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/paper/portfolio", response_model=PaperPortfolio, tags=["paper trading"])
async def paper_portfolio(request: Request) -> PaperPortfolio:
    return await request.app.state.paper_broker.portfolio()


@router.get("/paper/history", response_model=list[PaperSnapshot], tags=["paper trading"])
async def paper_history(
    request: Request,
    limit: int = Query(default=50, ge=1, le=500),
) -> list[PaperSnapshot]:
    return await request.app.state.paper_broker.history(limit=limit)


@router.post(
    "/paper/orders",
    response_model=PaperOrder,
    status_code=status.HTTP_201_CREATED,
    tags=["paper trading"],
)
async def paper_order(request: Request, order: PaperOrderRequest) -> PaperOrder:
    try:
        ticker_data = await request.app.state.market_data.fetch_ticker(order.exchange, order.symbol)
        return await request.app.state.paper_broker.execute(order, ticker_data.last)
    except ExchangeNotSupportedError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except MarketDataUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except PaperOrderRejectedError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/paper/reset", response_model=PaperPortfolio, tags=["paper trading"])
async def reset_paper_portfolio(request: Request) -> PaperPortfolio:
    return await request.app.state.paper_broker.reset()
