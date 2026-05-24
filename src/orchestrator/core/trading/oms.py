from __future__ import annotations
import uuid
import math
import random
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Callable


class OrderSide(Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


class OrderStatus(Enum):
    PENDING = "pending"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class Fill:
    fill_id: str
    order_id: str
    ticker: str
    side: OrderSide
    quantity: float
    price: float
    timestamp: datetime
    fee: float = 0.0


@dataclass
class Order:
    order_id: str
    ticker: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: float | None = None
    stop_price: float | None = None
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    filled_cost: float = 0.0
    fills: list[Fill] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    tenant_id: str = "default"
    user_id: str | None = None
    tags: dict[str, str] = field(default_factory=dict)

    @property
    def remaining(self) -> float:
        return self.quantity - self.filled_quantity

    @property
    def avg_fill_price(self) -> float | None:
        if not self.fills:
            return None
        total_qty = sum(f.quantity for f in self.fills)
        return sum(f.quantity * f.price for f in self.fills) / total_qty if total_qty > 0 else None


SlippageFn = Callable[[Order, float, float], float]


def default_slippage(order: Order, price: float, volatility: float = 0.0) -> float:
    spread_pct = 0.0005 + volatility * 0.5
    if order.order_type == OrderType.MARKET:
        slippage = spread_pct * abs(math.log(random.random() + 0.5))
    elif order.order_type == OrderType.LIMIT:
        slippage = -spread_pct * 0.5 if order.side == OrderSide.BUY else spread_pct * 0.5
    else:
        slippage = spread_pct * 0.3
    direction = 1.0 if order.side == OrderSide.BUY else -1.0
    return price * (1.0 + direction * slippage)


class OrderManager:
    def __init__(self, slippage_fn: SlippageFn = default_slippage):
        self._orders: dict[str, Order] = {}
        self._fills: list[Fill] = []
        self._slippage_fn = slippage_fn

    def submit(
        self,
        ticker: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
        tenant_id: str = "default",
        user_id: str | None = None,
        tags: dict[str, str] | None = None,
    ) -> Order:
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if order_type in (OrderType.LIMIT,) and price is None:
            raise ValueError("Limit price required for LIMIT orders")
        if order_type == OrderType.STOP and stop_price is None:
            raise ValueError("Stop price required for STOP orders")

        order = Order(
            order_id=f"ord-{uuid.uuid4().hex[:12]}",
            ticker=ticker,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            status=OrderStatus.OPEN if order_type == OrderType.MARKET else OrderStatus.PENDING,
            tenant_id=tenant_id,
            user_id=user_id,
            tags=tags or {},
        )
        self._orders[order.order_id] = order
        return order

    def cancel(self, order_id: str) -> Order | None:
        order = self._orders.get(order_id)
        if order and order.status in (OrderStatus.PENDING, OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED):
            order.status = OrderStatus.CANCELLED
            order.updated_at = datetime.utcnow()
        return order

    def fill(
        self, order_id: str, quantity: float, price: float, timestamp: datetime | None = None, fee: float = 0.0
    ) -> Fill:
        order = self._orders.get(order_id)
        if not order:
            raise ValueError(f"Order {order_id} not found")
        if order.status in (OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED):
            raise ValueError(f"Cannot fill order in status {order.status.value}")

        fill_qty = min(quantity, order.remaining)
        effective_price = self._slippage_fn(order, price)
        fill = Fill(
            fill_id=f"fill-{uuid.uuid4().hex[:12]}",
            order_id=order_id,
            ticker=order.ticker,
            side=order.side,
            quantity=fill_qty,
            price=effective_price,
            timestamp=timestamp or datetime.utcnow(),
            fee=fee,
        )
        order.fills.append(fill)
        order.filled_quantity += fill_qty
        order.filled_cost += fill_qty * effective_price
        self._fills.append(fill)

        if order.filled_quantity >= order.quantity - 1e-9:
            order.status = OrderStatus.FILLED
        else:
            order.status = OrderStatus.PARTIALLY_FILLED
        order.updated_at = datetime.utcnow()
        return fill

    def get_order(self, order_id: str) -> Order | None:
        return self._orders.get(order_id)

    def get_orders(
        self,
        ticker: str | None = None,
        side: OrderSide | None = None,
        status: OrderStatus | None = None,
        tenant_id: str | None = None,
    ) -> list[Order]:
        results = list(self._orders.values())
        if ticker:
            results = [o for o in results if o.ticker == ticker]
        if side:
            results = [o for o in results if o.side == side]
        if status:
            results = [o for o in results if o.status == status]
        if tenant_id:
            results = [o for o in results if o.tenant_id == tenant_id]
        return results

    def market_price(self, ticker: str) -> float | None:
        ticker_orders = [o for o in self._orders.values() if o.ticker == ticker and o.status in (OrderStatus.FILLED, OrderStatus.PARTIALLY_FILLED)]
        if not ticker_orders:
            return None
        recent = sorted(ticker_orders, key=lambda o: o.updated_at, reverse=True)[:5]
        prices = []
        for o in recent:
            for f in o.fills:
                prices.append(f.price)
        return sum(prices) / len(prices) if prices else None

    def clear(self, tenant_id: str | None = None) -> int:
        if tenant_id:
            to_keep = {oid for oid, o in self._orders.items() if o.tenant_id != tenant_id}
            purged = len(self._orders) - len(to_keep)
            self._orders = {oid: o for oid, o in self._orders.items() if o.tenant_id == tenant_id or oid in to_keep}
            self._fills = [f for f in self._fills if f.order_id in to_keep or f.order_id not in self._orders]
            return purged
        count = len(self._orders)
        self._orders.clear()
        self._fills.clear()
        return count
