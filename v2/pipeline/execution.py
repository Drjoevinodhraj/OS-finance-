"""v2 execution simulation.

Almgren-Chriss optimal execution, market impact modeling,
fill probability, and capacity analysis.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from v2.models import ExecutionResult, TradeOrder


def market_impact(
    shares: float,
    price: float,
    volume: float,
    volatility: float,
    permanent_coeff: float = 0.01,
    temporary_coeff: float = 0.1,
) -> dict[str, float]:
    """Compute Almgren-Chriss market impact estimates.

    Args:
        shares: Number of shares to trade (positive = buy, negative = sell).
        price: Current market price.
        volume: Expected daily volume (in shares).
        volatility: Daily volatility (decimal, e.g. 0.02 for 2%).
        permanent_coeff: Coefficient for permanent impact.
        temporary_coeff: Coefficient for temporary impact.

    Returns:
        Dict with 'permanent_impact', 'temporary_impact', 'total_impact_bps'.
    """
    trade_size_pct = abs(shares) / max(volume, 1)
    sign = 1.0 if shares > 0 else -1.0

    permanent_impact = sign * permanent_coeff * volatility * trade_size_pct
    temporary_impact = sign * temporary_coeff * volatility * trade_size_pct ** 0.5

    total_impact_bps = (abs(permanent_impact) + abs(temporary_impact)) * 10_000

    return {
        "permanent_impact": permanent_impact,
        "temporary_impact": temporary_impact,
        "total_impact_bps": total_impact_bps,
    }


def almgren_chriss(
    total_shares: float,
    price: float,
    daily_volume: float,
    daily_volatility: float,
    n_periods: int = 10,
    risk_aversion: float = 1e-6,
    temporary_coeff: float = 0.1,
    permanent_coeff: float = 0.01,
) -> dict[str, Any]:
    """Almgren-Chriss optimal execution schedule.

    Determines the optimal number of shares to trade each period
    to minimize the sum of market impact + risk (variance).

    Args:
        total_shares: Total shares to trade.
        price: Current price per share.
        daily_volume: Average daily volume.
        daily_volatility: Daily volatility (decimal).
        n_periods: Number of periods to split execution over.
        risk_aversion: Risk aversion parameter (higher = faster execution).
        temporary_coeff: Temporary impact coefficient.
        permanent_coeff: Permanent impact coefficient.

    Returns:
        Dict with 'schedule' (list of period trades), 'total_cost',
        'implementation_shortfall'.
    """
    if total_shares == 0 or n_periods <= 1:
        return {
            "schedule": [{"period": 0, "shares": total_shares, "price": price, "impact_bps": 0.0}],
            "total_cost": 0.0,
            "implementation_shortfall": 0.0,
        }

    eta = temporary_coeff * daily_volatility / (daily_volume ** 0.5)
    lam = risk_aversion * daily_volatility ** 2

    if lam == 0:
        x = np.ones(n_periods) * total_shares / n_periods
    else:
        alpha = math.acosh(1 + lam / (2 * eta))
        kappa = alpha / (n_periods + 1)
        t = np.arange(1, n_periods + 1)
        x = np.sinh(kappa * (n_periods + 1 - t)) / np.sinh(kappa * (n_periods + 1))
        x = x / x.sum() * total_shares

    schedule = []
    total_cost = 0.0
    cumulative = 0.0

    for i in range(n_periods):
        impact = market_impact(
            x[i], price, daily_volume, daily_volatility,
            permanent_coeff, temporary_coeff,
        )
        exec_price = price * (1 + impact["temporary_impact"])
        cost = abs(x[i]) * abs(price - exec_price)
        total_cost += cost
        cumulative += x[i]

        schedule.append({
            "period": i,
            "shares": x[i],
            "price": exec_price,
            "impact_bps": impact["total_impact_bps"],
            "cost": cost,
            "cumulative_shares": cumulative,
        })

    no_impact_cost = 0.0
    implementation_shortfall = total_cost - no_impact_cost

    return {
        "schedule": schedule,
        "total_cost": total_cost,
        "implementation_shortfall": implementation_shortfall,
        "avg_impact_bps": sum(s["impact_bps"] for s in schedule) / n_periods,
    }


def fill_probability(
    shares: float,
    daily_volume: float,
    spread_bps: float = 1.0,
    urgency: str = "medium",
) -> float:
    """Estimate probability of order being filled.

    Args:
        shares: Order size in shares.
        daily_volume: Average daily volume for the stock.
        spread_bps: Current bid-ask spread in bps.
        urgency: 'low', 'medium', or 'high'.

    Returns:
        Probability of fill (0.0 to 1.0).
    """
    participation_rate = abs(shares) / max(daily_volume, 1)

    urgency_mult = {
        "low": 0.5,
        "medium": 1.0,
        "high": 2.0,
    }.get(urgency, 1.0)

    if participation_rate <= 0.001:
        return min(1.0, 0.99 * urgency_mult)
    elif participation_rate <= 0.01:
        return min(1.0, 0.90 * urgency_mult)
    elif participation_rate <= 0.05:
        return min(1.0, 0.70 * urgency_mult)
    elif participation_rate <= 0.10:
        return min(1.0, 0.50 * urgency_mult)
    elif participation_rate <= 0.20:
        return min(1.0, 0.30 * urgency_mult)
    else:
        return min(1.0, 0.10 * urgency_mult)


def compute_execution_cost(
    order: TradeOrder,
    daily_volume: float,
    daily_volatility: float,
    spread_bps: float = 1.0,
) -> dict[str, float]:
    """Compute full execution cost estimate for a single order.

    Args:
        order: The trade order to evaluate.
        daily_volume: Average daily volume for the ticker.
        daily_volatility: Daily volatility (decimal).
        spread_bps: Bid-ask spread in bps.

    Returns:
        Dict with 'market_impact_bps', 'spread_cost_bps', 'total_cost_bps',
        'total_cost_dollars', and 'fill_prob'.
    """
    impact = market_impact(
        order.shares, order.price, daily_volume, daily_volatility,
    )
    prob = fill_probability(order.shares, daily_volume, spread_bps)

    spread_cost = spread_bps * 0.5
    total_bps = impact["total_impact_bps"] + spread_cost
    total_dollars = total_bps / 10_000 * abs(order.shares) * order.price

    return {
        "market_impact_bps": impact["total_impact_bps"],
        "spread_cost_bps": spread_cost,
        "total_cost_bps": total_bps,
        "total_cost_dollars": total_dollars,
        "fill_probability": prob,
    }


def execute_orders(
    orders: list[TradeOrder],
    market_data: pd.DataFrame,
    daily_volatility: float | None = None,
    n_periods: int = 5,
) -> ExecutionResult:
    """Execute a batch of orders with market impact costs.

    Args:
        orders: List of trade orders to execute.
        market_data: DataFrame with ticker columns for price/volume.
        daily_volatility: Override for daily volatility (if None, estimated).
        n_periods: Execution horizon in periods.

    Returns:
        ExecutionResult with filled orders and total costs.
    """
    filled_orders = []
    total_cost = 0.0

    for order in orders:
        ticker_data = market_data.get(order.ticker, pd.Series(dtype=float))
        volume = ticker_data.get("volume", 1_000_000) if isinstance(ticker_data, pd.Series) else 1_000_000
        price = order.price if order.price > 0 else (ticker_data.get("close", 100.0) if isinstance(ticker_data, pd.Series) else 100.0)
        vol = daily_volatility or 0.02

        schedule = almgren_chriss(
            order.shares, price, volume, vol, n_periods=n_periods,
        )

        fill_prob = fill_probability(order.shares, volume)
        filled_shares = int(order.shares * fill_prob)

        cost = order.shares * price * schedule["avg_impact_bps"] / 10_000 if "avg_impact_bps" in schedule else 0.0
        total_cost += cost

        filled_orders.append(TradeOrder(
            ticker=order.ticker,
            action=order.action,
            shares=filled_shares,
            price=price,
            estimated_cost=cost,
            reason=order.reason,
        ))

    return ExecutionResult(
        orders=filled_orders,
        total_cost=total_cost,
    )
