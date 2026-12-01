from cryptopilot.app import create_app
from cryptopilot.config import Settings
from cryptopilot.services.paper_broker import PaperBroker
from fastapi.testclient import TestClient

from tests.fakes import FakeMarketData


def make_client() -> TestClient:
    app = create_app(
        settings=Settings(paper_starting_balance=10_000, max_paper_order_value=2_500),
        market_data=FakeMarketData(),
        paper_broker=PaperBroker(10_000, 2_500),
    )
    return TestClient(app)


def test_safety_switches_are_off() -> None:
    with make_client() as client:
        response = client.get("/api/v1/safety")
        assert response.status_code == 200
        assert response.json()["live_trading_enabled"] is False
        assert response.json()["private_exchange_api_enabled"] is False
        assert response.json()["order_execution_available"] is False


def test_public_ticker_is_normalized() -> None:
    with make_client() as client:
        response = client.get(
            "/api/v1/markets/ticker", params={"exchange": "demo", "symbol": "BTC/USDT"}
        )
        assert response.status_code == 200
        assert response.json()["last"] == 50_000


def test_paper_buy_updates_portfolio_without_exchange_order() -> None:
    with make_client() as client:
        response = client.post(
            "/api/v1/paper/orders",
            json={"exchange": "demo", "symbol": "BTC/USDT", "side": "buy", "amount": 0.01},
        )
        assert response.status_code == 201
        assert response.json()["status"] == "filled-simulated"

        portfolio = client.get("/api/v1/paper/portfolio").json()
        assert portfolio["cash"] == 9_500
        assert portfolio["positions"][0]["asset"] == "BTC"
        assert portfolio["positions"][0]["amount"] == 0.01


def test_paper_order_limit_is_enforced() -> None:
    with make_client() as client:
        response = client.post(
            "/api/v1/paper/orders",
            json={"exchange": "demo", "symbol": "BTC/USDT", "side": "buy", "amount": 0.1},
        )
        assert response.status_code == 409
        assert "paper limit" in response.json()["detail"]


def test_only_usdt_paper_pairs_are_allowed() -> None:
    with make_client() as client:
        response = client.post(
            "/api/v1/paper/orders",
            json={"exchange": "demo", "symbol": "BTC/EUR", "side": "buy", "amount": 0.01},
        )
        assert response.status_code == 409


def test_openapi_exposes_no_live_order_route() -> None:
    app = create_app(settings=Settings(), market_data=FakeMarketData())
    paths = app.openapi()["paths"]
    order_paths = [path for path in paths if "order" in path]

    assert order_paths == ["/api/v1/paper/orders"]
    assert all("private" not in path and "live" not in path for path in paths)


def test_paper_history_is_available_without_persistence() -> None:
    with make_client() as client:
        response = client.get("/api/v1/paper/history")
        assert response.status_code == 200
        assert response.json()[0]["event"] == "in-memory"
