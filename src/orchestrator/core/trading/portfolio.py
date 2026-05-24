from __future__ import annotations
import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from src.orchestrator.core.trading.oms import OrderSide, OrderType, Order, OrderManager


@dataclass
class Position:
    ticker: str
    quantity: float = 0.0
    avg_cost: float = 0.0
    total_invested: float = 0.0
    total_realized_pnl: float = 0.0

    def market_value(self, current_price: float) -> float:
        return self.quantity * current_price

    def unrealized_pnl(self, current_price: float) -> float:
        return self.quantity * (current_price - self.avg_cost)

    def unrealized_pnl_pct(self, current_price: float) -> float:
        if self.avg_cost == 0:
            return 0.0
        return (current_price - self.avg_cost) / self.avg_cost * 100.0


@dataclass
class TradeRecord:
    timestamp: datetime
    ticker: str
    side: OrderSide
    quantity: float
    price: float
    fee: float
    pnl: float = 0.0


class Portfolio:
    def __init__(self, initial_cash: float = 100_000.0):
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.positions: dict[str, Position] = {}
        self.trades: list[TradeRecord] = []
        self._equity_curve: list[tuple[datetime, float]] = []

    def total_equity(self, prices: dict[str, float] | None = None) -> float:
        pos_value = 0.0
        if prices:
            for ticker, pos in self.positions.items():
                price = prices.get(ticker)
                if price is not None:
                    pos_value += pos.market_value(price)
        return self.cash + pos_value

    def pnl(self, prices: dict[str, float] | None = None) -> float:
        return self.total_equity(prices) - self.initial_cash

    def pnl_pct(self, prices: dict[str, float] | None = None) -> float:
        if self.initial_cash == 0:
            return 0.0
        return (self.total_equity(prices) - self.initial_cash) / self.initial_cash * 100.0

    def execute_fill(self, ticker: str, side: OrderSide, quantity: float, price: float, fee: float = 0.0, timestamp: datetime | None = None):
        cost = quantity * price + fee
        ts = timestamp or datetime.utcnow()

        if side == OrderSide.BUY:
            if cost > self.cash:
                raise ValueError(f"Insufficient cash: need {cost:.2f}, have {self.cash:.2f}")
            self.cash -= cost
            pos = self.positions.setdefault(ticker, Position(ticker=ticker))
            pos.total_invested += cost
            pos.avg_cost = pos.total_invested / (pos.quantity + quantity) if (pos.quantity + quantity) > 0 else 0
            pos.quantity += quantity
            self.trades.append(TradeRecord(ts, ticker, side, quantity, price, fee))

        elif side == OrderSide.SELL:
            pos = self.positions.get(ticker)
            if not pos or pos.quantity < quantity - 1e-9:
                raise ValueError(f"Insufficient shares: have {pos.quantity if pos else 0}, need {quantity}")
            proceeds = quantity * price - fee
            realized_pnl = quantity * (price - pos.avg_cost)
            pos.total_realized_pnl += realized_pnl
            pos.total_invested *= (pos.quantity - quantity) / pos.quantity if pos.quantity > 0 else 0
            pos.quantity -= quantity
            self.cash += proceeds
            self.trades.append(TradeRecord(ts, ticker, side, quantity, price, fee, realized_pnl))

    def snapshot(self, prices: dict[str, float] | None = None) -> dict:
        positions_data = []
        pos_value = 0.0
        for ticker, pos in self.positions.items():
            price = prices.get(ticker, 0.0) if prices else 0.0
            mv = pos.market_value(price)
            pos_value += mv
            positions_data.append({
                "ticker": ticker, "quantity": pos.quantity, "avg_cost": round(pos.avg_cost, 4),
                "market_value": round(mv, 2), "unrealized_pnl": round(pos.unrealized_pnl(price), 2),
                "unrealized_pnl_pct": round(pos.unrealized_pnl_pct(price), 2),
                "realized_pnl": round(pos.total_realized_pnl, 2),
            })
        return {
            "initial_cash": self.initial_cash,
            "cash": round(self.cash, 2),
            "position_value": round(pos_value, 2),
            "total_equity": round(self.cash + pos_value, 2),
            "pnl": round(self.pnl(prices), 2),
            "pnl_pct": round(self.pnl_pct(prices), 2),
            "positions": positions_data,
            "trade_count": len(self.trades),
        }

    def equity_curve(self) -> list[tuple[datetime, float]]:
        return self._equity_curve

    def record_equity(self, timestamp: datetime, prices: dict[str, float]):
        self._equity_curve.append((timestamp, self.total_equity(prices)))


VaRMethod = Callable[[list[float], float], float]


def historical_var(returns: list[float], confidence: float = 0.95) -> float:
    if not returns:
        return 0.0
    sorted_rets = sorted(returns)
    idx = max(0, min(len(sorted_rets) - 1, int((1 - confidence) * len(sorted_rets))))
    return abs(sorted_rets[idx])


def parametric_var(returns: list[float], confidence: float = 0.95) -> float:
    if len(returns) < 2:
        return 0.0
    n = len(returns)
    mean = sum(returns) / n
    variance = sum((r - mean) ** 2 for r in returns) / (n - 1)
    std = math.sqrt(variance)
    z = {0.95: 1.645, 0.99: 2.326, 0.90: 1.282}.get(confidence, 1.645)
    return abs(mean - z * std)


class RiskManager:
    def __init__(
        self,
        portfolio: Portfolio,
        var_method: VaRMethod = historical_var,
        max_position_pct: float = 0.25,
        max_leverage: float = 1.0,
        stop_loss_pct: float = 0.10,
        trailing_stop_pct: float = 0.0,
    ):
        self.portfolio = portfolio
        self.var_method = var_method
        self.max_position_pct = max_position_pct
        self.max_leverage = max_leverage
        self.stop_loss_pct = stop_loss_pct
        self.trailing_stop_pct = trailing_stop_pct
        self._stop_prices: dict[str, float] = {}
        self._high_water_marks: dict[str, float] = {}

    def check_order_risk(self, ticker: str, side: OrderSide, quantity: float, price: float, prices: dict[str, float]) -> list[str]:
        warnings = []
        total_eq = self.portfolio.total_equity(prices)
        order_value = quantity * price
        new_pos_qty = quantity if side == OrderSide.BUY else -quantity
        current_qty = self.portfolio.positions.get(ticker, Position(ticker=ticker)).quantity
        new_position_value = (current_qty + new_pos_qty) * price
        position_pct = new_position_value / total_eq if total_eq > 0 else 0
        if position_pct > self.max_position_pct:
            warnings.append(f"Position {ticker} would be {position_pct*100:.1f}% of portfolio (max {self.max_position_pct*100:.0f}%)")
        leverage = sum(abs(p.quantity * prices.get(t, 0)) for t, p in self.portfolio.positions.items()) / total_eq if total_eq > 0 else 0
        if side == OrderSide.BUY and leverage > self.max_leverage:
            warnings.append(f"Leverage would exceed max ({leverage:.2f} > {self.max_leverage:.2f})")
        return warnings

    def check_stop_losses(self, prices: dict[str, float]) -> list[tuple[str, float, float]]:
        triggered: list[tuple[str, float, float]] = []
        for ticker, pos in self.portfolio.positions.items():
            if pos.quantity <= 0:
                continue
            current_price = prices.get(ticker)
            if current_price is None:
                continue
            stop_price = self._stop_prices.get(ticker)
            if stop_price and current_price <= stop_price:
                triggered.append((ticker, current_price, stop_price))
                continue
            if self.trailing_stop_pct > 0:
                hwm = self._high_water_marks.get(ticker, current_price)
                if current_price > hwm:
                    self._high_water_marks[ticker] = current_price
                    self._stop_prices[ticker] = current_price * (1 - self.trailing_stop_pct)
                elif current_price <= self._high_water_marks.get(ticker, 0) * (1 - self.trailing_stop_pct):
                    triggered.append((ticker, current_price, self._stop_prices.get(ticker, 0)))
        return triggered

    def set_stop_loss(self, ticker: str, price: float):
        self._stop_prices[ticker] = price

    def compute_var(self, returns: list[float], confidence: float = 0.95, portfolio_value: float | None = None) -> float:
        var_pct = self.var_method(returns, confidence)
        if portfolio_value is not None:
            return var_pct * portfolio_value
        return var_pct

    def rebalance(
        self, target_alloc: dict[str, float], prices: dict[str, float], order_manager: OrderManager, fee_pct: float = 0.001
    ) -> list[Order]:
        total_eq = self.portfolio.total_equity(prices)
        orders: list[Order] = []
        current_pct: dict[str, float] = {}
        for ticker, pos in self.portfolio.positions.items():
            price = prices.get(ticker, 0)
            current_pct[ticker] = pos.market_value(price) / total_eq if total_eq > 0 else 0
        for ticker, target in target_alloc.items():
            current = current_pct.get(ticker, 0.0)
            diff = target - current
            if abs(diff) < 0.005:
                continue
            value = abs(diff) * total_eq
            price = prices.get(ticker, 0)
            if price <= 0:
                continue
            quantity = value / price
            if diff > 0:
                order = order_manager.submit(ticker, OrderSide.BUY, OrderType.MARKET, quantity, price=price, tags={"reason": "rebalance"})
            else:
                order = order_manager.submit(ticker, OrderSide.SELL, OrderType.MARKET, quantity, price=price, tags={"reason": "rebalance"})
            orders.append(order)
        return orders
