import asyncio
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from cryptopilot.models import (
    OrderSide,
    PaperOrder,
    PaperOrderRequest,
    PaperPortfolio,
    PaperSnapshot,
    Position,
)


class PaperOrderRejectedError(ValueError):
    pass


class PaperBroker:
    """Persistent simulated spot portfolio. It can never place a real order."""

    def __init__(
        self,
        starting_balance: float,
        max_order_value: float,
        database_path: str | Path | None = None,
    ) -> None:
        self.starting_balance = starting_balance
        self.max_order_value = max_order_value
        self._lock = asyncio.Lock()
        self._cash = starting_balance
        self._positions: dict[str, Position] = {}
        self._orders: list[PaperOrder] = []
        self._realized_pnl = 0.0
        self._database_path = Path(database_path) if database_path else None
        if self._database_path is not None:
            self._database_path.parent.mkdir(parents=True, exist_ok=True)
            self._initialize_database()
            self._load_state()

    def _connect(self) -> sqlite3.Connection:
        if self._database_path is None:
            raise RuntimeError("Paper persistence is not configured")
        connection = sqlite3.connect(self._database_path)
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize_database(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS paper_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS paper_history (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    recorded_at TEXT NOT NULL,
                    event TEXT NOT NULL,
                    cash REAL NOT NULL,
                    positions_json TEXT NOT NULL,
                    realized_pnl REAL NOT NULL
                );
                """
            )

    def _state_payload(self) -> str:
        return json.dumps(
            {
                "cash": self._cash,
                "positions": [item.model_dump(mode="json") for item in self._positions.values()],
                "orders": [item.model_dump(mode="json") for item in self._orders],
                "realized_pnl": self._realized_pnl,
            },
            separators=(",", ":"),
            sort_keys=True,
        )

    def _load_state(self) -> None:
        with self._connect() as connection:
            row = connection.execute("SELECT payload FROM paper_state WHERE id = 1").fetchone()
        if row is None:
            self._persist("initialized")
            return
        payload = json.loads(row[0])
        self._cash = float(payload["cash"])
        positions = [Position.model_validate(item) for item in payload.get("positions", [])]
        self._positions = {item.asset: item for item in positions}
        self._orders = [PaperOrder.model_validate(item) for item in payload.get("orders", [])]
        self._realized_pnl = float(payload.get("realized_pnl", 0.0))

    def _persist(self, event: str) -> None:
        if self._database_path is None:
            return
        now = datetime.now(UTC).isoformat()
        positions = json.dumps(
            [item.model_dump(mode="json") for item in self._positions.values()],
            separators=(",", ":"),
            sort_keys=True,
        )
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO paper_state (id, payload, updated_at) VALUES (1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    payload=excluded.payload,
                    updated_at=excluded.updated_at
                """,
                (self._state_payload(), now),
            )
            connection.execute(
                """
                INSERT INTO paper_history
                    (recorded_at, event, cash, positions_json, realized_pnl)
                VALUES (?, ?, ?, ?, ?)
                """,
                (now, event, self._cash, positions, self._realized_pnl),
            )

    async def execute(self, request: PaperOrderRequest, price: float) -> PaperOrder:
        if price <= 0:
            raise PaperOrderRejectedError("Price must be positive")

        base, quote = request.symbol.split("/", maxsplit=1)
        quote = quote.split(":", maxsplit=1)[0]
        if quote != "USDT":
            raise PaperOrderRejectedError("Paper portfolio currently uses USDT quote pairs only")

        notional = round(request.amount * price, 8)
        if notional > self.max_order_value:
            raise PaperOrderRejectedError(
                f"Order value exceeds the {self.max_order_value:.2f} USDT paper limit"
            )

        async with self._lock:
            if request.side is OrderSide.BUY:
                self._buy(base, request.amount, price, notional)
            else:
                self._sell(base, request.amount, price, notional)

            order = PaperOrder(
                id=f"paper_{uuid4().hex[:12]}",
                exchange=request.exchange,
                symbol=request.symbol,
                side=request.side,
                amount=request.amount,
                price=price,
                notional=notional,
                created_at=datetime.now(UTC),
            )
            self._orders.insert(0, order)
            self._persist(f"order:{order.id}")
            return order

    def _buy(self, asset: str, amount: float, price: float, notional: float) -> None:
        if notional > self._cash:
            raise PaperOrderRejectedError("Insufficient simulated cash")
        current = self._positions.get(asset, Position(asset=asset, amount=0, average_entry_price=0))
        total_cost = current.amount * current.average_entry_price + notional
        new_amount = current.amount + amount
        self._positions[asset] = Position(
            asset=asset,
            amount=new_amount,
            average_entry_price=total_cost / new_amount,
        )
        self._cash -= notional

    def _sell(self, asset: str, amount: float, price: float, notional: float) -> None:
        current = self._positions.get(asset)
        if current is None or amount > current.amount:
            raise PaperOrderRejectedError(f"Insufficient simulated {asset} balance")
        self._realized_pnl += amount * (price - current.average_entry_price)
        remaining = current.amount - amount
        if remaining <= 1e-12:
            self._positions.pop(asset, None)
        else:
            self._positions[asset] = Position(
                asset=asset,
                amount=remaining,
                average_entry_price=current.average_entry_price,
            )
        self._cash += notional

    async def portfolio(self) -> PaperPortfolio:
        async with self._lock:
            return PaperPortfolio(
                cash=round(self._cash, 8),
                positions=list(self._positions.values()),
                orders=list(self._orders[:50]),
                realized_pnl=round(self._realized_pnl, 8),
            )

    async def history(self, limit: int = 50) -> list[PaperSnapshot]:
        if self._database_path is None:
            portfolio = await self.portfolio()
            return [
                PaperSnapshot(
                    recorded_at=datetime.now(UTC),
                    event="in-memory",
                    cash=portfolio.cash,
                    positions=portfolio.positions,
                    realized_pnl=portfolio.realized_pnl,
                )
            ]
        async with self._lock:
            with self._connect() as connection:
                rows = connection.execute(
                    """
                    SELECT recorded_at, event, cash, positions_json, realized_pnl
                    FROM paper_history ORDER BY sequence DESC LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
        return [
            PaperSnapshot(
                recorded_at=datetime.fromisoformat(row[0]),
                event=row[1],
                cash=row[2],
                positions=[Position.model_validate(item) for item in json.loads(row[3])],
                realized_pnl=row[4],
            )
            for row in rows
        ]

    async def reset(self) -> PaperPortfolio:
        async with self._lock:
            self._cash = self.starting_balance
            self._positions.clear()
            self._orders.clear()
            self._realized_pnl = 0
            self._persist("reset")
        return await self.portfolio()
