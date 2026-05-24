from __future__ import annotations
import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from src.orchestrator.core.trading.oms import OrderManager, OrderSide, OrderType, OrderStatus
from src.orchestrator.core.trading.portfolio import Portfolio, RiskManager, historical_var


@dataclass
class BacktestResult:
    total_return: float = 0.0
    total_return_pct: float = 0.0
    annualized_return: float = 0.0
    volatility: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    total_fees: float = 0.0
    var_95: float = 0.0
    initial_capital: float = 0.0
    final_equity: float = 0.0
    equity_curve: list[dict] = field(default_factory=list)
    trades: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "total_return": round(self.total_return, 2),
            "total_return_pct": round(self.total_return_pct, 2),
            "annualized_return": round(self.annualized_return, 4),
            "volatility": round(self.volatility, 4),
            "sharpe_ratio": round(self.sharpe_ratio, 4),
            "sortino_ratio": round(self.sortino_ratio, 4),
            "max_drawdown": round(self.max_drawdown, 2),
            "max_drawdown_pct": round(self.max_drawdown_pct, 4),
            "win_rate": round(self.win_rate, 4),
            "profit_factor": round(self.profit_factor, 4),
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "total_fees": round(self.total_fees, 2),
            "var_95": round(self.var_95, 4),
            "initial_capital": self.initial_capital,
            "final_equity": round(self.final_equity, 2),
            "equity_curve": self.equity_curve,
            "trades": self.trades,
        }


TradingStrategy = Callable[[int, dict[str, list[float]], Portfolio, RiskManager, OrderManager], list[dict]]


def compute_drawdowns(equity_values: list[float]) -> tuple[float, float]:
    if not equity_values:
        return 0.0, 0.0
    peak = equity_values[0]
    max_dd = 0.0
    max_dd_pct = 0.0
    for v in equity_values:
        if v > peak:
            peak = v
        dd = peak - v
        dd_pct = dd / peak if peak > 0 else 0
        if dd > max_dd:
            max_dd = dd
        if dd_pct > max_dd_pct:
            max_dd_pct = dd_pct
    return max_dd, max_dd_pct


def compute_sharpe(returns: list[float], risk_free: float = 0.0) -> float:
    if len(returns) < 2:
        return 0.0
    n = len(returns)
    mean = sum(returns) / n
    variance = sum((r - mean) ** 2 for r in returns) / (n - 1)
    std = math.sqrt(variance)
    if std == 0:
        return 0.0
    return (mean - risk_free / 252) / std * math.sqrt(252)


def compute_sortino(returns: list[float], risk_free: float = 0.0) -> float:
    if len(returns) < 2:
        return 0.0
    n = len(returns)
    mean = sum(returns) / n
    downside = [r for r in returns if r < 0]
    if not downside:
        return float("inf") if mean > 0 else 0.0
    downside_var = sum(d * d for d in downside) / n
    downside_std = math.sqrt(downside_var)
    if downside_std == 0:
        return 0.0
    return (mean - risk_free / 252) / downside_std * math.sqrt(252)


class BacktestEngine:
    def __init__(
        self,
        initial_capital: float = 100_000.0,
        commission_pct: float = 0.001,
        slippage_model: Callable | None = None,
    ):
        self.initial_capital = initial_capital
        self.commission_pct = commission_pct

    def run(
        self,
        strategy: TradingStrategy,
        data: dict[str, list[float]],
        tickers: list[str],
        risk_free_rate: float = 0.0,
    ) -> BacktestResult:
        n_days = min(len(data[t]) for t in tickers) if tickers and all(t in data for t in tickers) else 0
        if n_days < 2:
            return BacktestResult(initial_capital=self.initial_capital)

        portfolio = Portfolio(initial_cash=self.initial_capital)
        order_manager = OrderManager()
        risk_manager = RiskManager(portfolio)
        daily_returns: list[float] = []
        equity_values: list[float] = []
        trade_records: list[dict] = []
        peak_equity = self.initial_capital

        for day_idx in range(n_days):
            day_prices: dict[str, float] = {}
            for ticker in tickers:
                vals = data.get(ticker, [])
                if day_idx < len(vals):
                    day_prices[ticker] = vals[day_idx]
            if not day_prices:
                continue
            stop_triggers = risk_manager.check_stop_losses(day_prices)
            for ticker, price, stop_price in stop_triggers:
                pos = portfolio.positions.get(ticker)
                if pos and pos.quantity > 0:
                    try:
                        portfolio.execute_fill(ticker, OrderSide.SELL, pos.quantity, price, 0)
                        trade_records.append({"day": day_idx, "ticker": ticker, "side": "sell", "qty": pos.quantity, "price": price, "reason": "stop_loss"})
                    except ValueError:
                        pass
            signals = strategy(day_idx, data, portfolio, risk_manager, order_manager)
            for signal in signals:
                ticker = signal["ticker"]
                side = OrderSide[signal["side"].upper()]
                qty = signal["quantity"]
                price = day_prices.get(ticker, 0)
                if price <= 0 or qty <= 0:
                    continue
                fee = qty * price * self.commission_pct
                order = order_manager.submit(ticker, side, OrderType.MARKET, qty, price=price)
                fill_qty = qty if order_manager.fill(order.order_id, qty, price, fee=fee) else 0
                if fill_qty > 0:
                    try:
                        portfolio.execute_fill(ticker, side, fill_qty, price, fee)
                        trade_records.append({"day": day_idx, "ticker": ticker, "side": side.value, "qty": fill_qty, "price": price, "fee": fee})
                    except ValueError:
                        pass
            current_equity = portfolio.total_equity(day_prices)
            equity_values.append(current_equity)
            portfolio.record_equity(datetime.utcnow(), day_prices)
            if day_idx > 0:
                prev_equity = equity_values[-2] if len(equity_values) >= 2 else self.initial_capital
                if prev_equity > 0:
                    daily_returns.append((current_equity - prev_equity) / prev_equity)

        final_equity = equity_values[-1] if equity_values else self.initial_capital
        max_dd, max_dd_pct = compute_drawdowns(equity_values)
        winning = [t for t in trade_records if t.get("reason") == "stop_loss" or (t.get("pnl", 0) > 0)]
        losing = [t for t in trade_records if t not in winning and "pnl" not in t]
        winning_ct = sum(1 for t in portfolio.trades if t.pnl > 0)
        losing_ct = sum(1 for t in portfolio.trades if t.pnl <= 0)
        total_pnl = sum(t.pnl for t in portfolio.trades)
        total_loss = sum(abs(t.pnl) for t in portfolio.trades if t.pnl < 0)

        result = BacktestResult(
            total_return=final_equity - self.initial_capital,
            total_return_pct=(final_equity - self.initial_capital) / self.initial_capital * 100 if self.initial_capital > 0 else 0,
            annualized_return=compute_sharpe(daily_returns, risk_free_rate) * (daily_returns[-1] if daily_returns else 0) / (sum(r*r for r in daily_returns)/len(daily_returns) if daily_returns else 1) if False else 0,  # placeholder
            volatility=math.sqrt(sum(r*r for r in daily_returns)/len(daily_returns)) if daily_returns else 0,
            sharpe_ratio=compute_sharpe(daily_returns, risk_free_rate),
            sortino_ratio=compute_sortino(daily_returns, risk_free_rate),
            max_drawdown=max_dd,
            max_drawdown_pct=max_dd_pct,
            win_rate=winning_ct / (winning_ct + losing_ct) if (winning_ct + losing_ct) > 0 else 0,
            profit_factor=total_loss / abs(sum(t.pnl for t in portfolio.trades if t.pnl < 0)) if sum(t.pnl for t in portfolio.trades if t.pnl < 0) != 0 else float("inf"),
            total_trades=len(trade_records),
            winning_trades=winning_ct,
            losing_trades=losing_ct,
            total_fees=sum(t.get("fee", 0) for t in trade_records),
            var_95=historical_var(daily_returns, 0.95) if daily_returns else 0,
            initial_capital=self.initial_capital,
            final_equity=final_equity,
            equity_curve=[{"day": i, "equity": round(v, 2)} for i, v in enumerate(equity_values)],
            trades=trade_records,
        )
        return result

    def run_with_signals(
        self,
        signals: list[dict],
        data: dict[str, list[float]],
        tickers: list[str],
    ) -> BacktestResult:
        def strategy(day_idx, data, portfolio, risk_manager, order_manager):
            day_signals = [s for s in signals if s.get("day", day_idx) == day_idx]
            return day_signals
        return self.run(strategy, data, tickers)
