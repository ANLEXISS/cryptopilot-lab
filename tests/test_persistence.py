import asyncio

from cryptopilot.models import PaperOrderRequest
from cryptopilot.services.paper_broker import PaperBroker


def test_paper_portfolio_survives_broker_restart(tmp_path) -> None:
    database = tmp_path / "paper.sqlite3"

    async def scenario() -> None:
        first = PaperBroker(10_000, 2_500, database_path=database)
        await first.execute(
            PaperOrderRequest(exchange="demo", symbol="BTC/USDT", side="buy", amount=0.01),
            50_000,
        )
        second = PaperBroker(10_000, 2_500, database_path=database)
        portfolio = await second.portfolio()
        history = await second.history()
        assert portfolio.cash == 9_500
        assert portfolio.positions[0].asset == "BTC"
        assert portfolio.orders[0].status == "filled-simulated"
        assert history[0].event.startswith("order:paper_")

    asyncio.run(scenario())


def test_reset_is_persisted(tmp_path) -> None:
    database = tmp_path / "paper.sqlite3"

    async def scenario() -> None:
        broker = PaperBroker(10_000, 2_500, database_path=database)
        await broker.execute(
            PaperOrderRequest(exchange="demo", symbol="ETH/USDT", side="buy", amount=0.1),
            2_000,
        )
        await broker.reset()
        reloaded = PaperBroker(10_000, 2_500, database_path=database)
        portfolio = await reloaded.portfolio()
        assert portfolio.cash == 10_000
        assert portfolio.positions == []
        assert portfolio.orders == []
        assert (await reloaded.history())[0].event == "reset"

    asyncio.run(scenario())
