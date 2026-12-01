import asyncio
from datetime import UTC, datetime
from uuid import uuid4

from cryptopilot.models import (
    OrderSide,
    PaperOrder,
    PaperOrderRequest,
    PaperPortfolio,
    Position,
)


class PaperOrderRejectedError(ValueError):
    pass


class PaperBroker:
    """Process-local simulated spot portfolio. It can never place a real order."""

    def __init__(self, starting_balance: float, max_order_value: float) -> None:
        self.starting_balance = starting_balance
        self.max_order_value = max_order_value
        self._lock = asyncio.Lock()
        self._cash = starting_balance
        self._positions: dict[str, Position] = {}
        self._orders: list[PaperOrder] = []
        self._realized_pnl = 0.0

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

    async def reset(self) -> PaperPortfolio:
        async with self._lock:
            self._cash = self.starting_balance
            self._positions.clear()
            self._orders.clear()
            self._realized_pnl = 0
        return await self.portfolio()
