from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from cryptopilot import __version__
from cryptopilot.api import router
from cryptopilot.config import Settings, get_settings
from cryptopilot.exchanges.base import PublicMarketDataProvider
from cryptopilot.exchanges.ccxt_public import CcxtPublicMarketData
from cryptopilot.services.paper_broker import PaperBroker


def create_app(
    settings: Settings | None = None,
    market_data: PublicMarketDataProvider | None = None,
    paper_broker: PaperBroker | None = None,
) -> FastAPI:
    config = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.market_data = market_data or CcxtPublicMarketData(config.request_timeout_ms)
        app.state.paper_broker = paper_broker or PaperBroker(
            config.paper_starting_balance,
            config.max_paper_order_value,
            database_path=config.paper_database_path,
        )
        yield

    app = FastAPI(
        title="CryptoPilot Lab API",
        description=(
            "Unified public crypto market data and paper trading. "
            "Live order execution is intentionally unavailable."
        ),
        version=__version__,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.include_router(router)
    return app


app = create_app()
