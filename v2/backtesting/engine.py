"""v2 backtesting engine.

Vectorized backtester with point-in-time constraints,
transaction costs, and comprehensive performance metrics.
"""

from __future__ import annotations

from typing import Any, Literal

import numpy as np
import pandas as pd


class BacktestResult:
    """Container for backtest results."""

    def __init__(
        self,
        returns: pd.Series,
        cumulative_returns: pd.Series,
        weights: pd.DataFrame,
        turnover: pd.Series | None = None,
        transactions: list[dict] | None = None,
    ):
        self.returns = returns
        self.cumulative_returns = cumulative_returns
        self.weights = weights
        self.turnover = turnover
        self.transactions = transactions or []

    @property
    def total_return(self) -> float:
        return float(self.cumulative_returns.iloc[-1] - 1.0)

    @property
    def annualized_return(self) -> float:
        n_years = len(self.returns) / 252
        return float((1 + self.total_return) ** (1 / max(n_years, 1e-6)) - 1) if n_years > 0 else 0.0

    @property
    def annualized_volatility(self) -> float:
        return float(self.returns.std() * np.sqrt(252))

    @property
    def sharpe_ratio(self) -> float:
        vol = self.annualized_volatility
        return self.annualized_return / vol if vol > 0 else 0.0

    @property
    def max_drawdown(self) -> float:
        peak = self.cumulative_returns.expanding().max()
        dd = (self.cumulative_returns - peak) / peak
        return float(dd.min())

    @property
    def calmar_ratio(self) -> float:
        mdd = abs(self.max_drawdown)
        return self.annualized_return / mdd if mdd > 0 else 0.0

    @property
    def win_rate(self) -> float:
        positive = (self.returns > 0).sum()
        total = len(self.returns)
        return positive / total if total > 0 else 0.0

    @property
    def avg_turnover(self) -> float:
        if self.turnover is None or len(self.turnover) == 0:
            return 0.0
        return float(self.turnover.mean())

    def summary(self) -> dict[str, Any]:
        return {
            "total_return": self.total_return,
            "annualized_return": self.annualized_return,
            "annualized_volatility": self.annualized_volatility,
            "sharpe_ratio": self.sharpe_ratio,
            "max_drawdown": self.max_drawdown,
            "calmar_ratio": self.calmar_ratio,
            "win_rate": self.win_rate,
            "avg_turnover": self.avg_turnover,
            "n_periods": len(self.returns),
        }


def compute_returns(prices: pd.DataFrame, method: Literal["simple", "log"] = "simple") -> pd.DataFrame:
    if method == "log":
        return np.log(prices / prices.shift(1)).dropna()
    return prices.pct_change().dropna()


def backtest(
    prices: pd.DataFrame,
    signals: pd.DataFrame,
    start_date: str | None = None,
    end_date: str | None = None,
    initial_capital: float = 1_000_000.0,
    transaction_cost: float = 0.001,
    position_limits: dict[str, float] | None = None,
    max_leverage: float = 1.0,
    rebalance_freq: str | None = None,
) -> BacktestResult:
    """Run a vectorized backtest.

    Args:
        prices: OHLC dataframe with ticker columns (close prices).
        signals: Signal values in [-1, +1] with same columns/index as prices.
        start_date: Filter to dates >= this.
        end_date: Filter to dates <= this.
        initial_capital: Starting portfolio value.
        transaction_cost: Cost per unit traded (e.g. 0.001 = 10bps).
        position_limits: Max absolute weight per ticker.
        max_leverage: Maximum gross leverage.
        rebalance_freq: If set, only rebalance on these dates (e.g. 'W' for weekly).

    Returns:
        BacktestResult with performance metrics.
    """
    prices = prices.copy()
    signals = signals.copy()

    if start_date:
        prices = prices[prices.index >= start_date]
        signals = signals[signals.index >= start_date]
    if end_date:
        prices = prices[prices.index <= end_date]
        signals = signals[signals.index <= end_date]

    common_idx = prices.index.intersection(signals.index)
    prices = prices.loc[common_idx]
    signals = signals.loc[common_idx]

    returns = compute_returns(prices)
    returns = returns.loc[common_idx[1]:]

    weights = _compute_weights(
        signals, position_limits, max_leverage, rebalance_freq, prices.index
    )
    weights = weights.loc[returns.index]

    portfolio_returns = (weights.shift(1) * returns).sum(axis=1)
    turnover = _compute_turnover(weights)
    cost = turnover * transaction_cost
    net_returns = portfolio_returns - cost

    cumulative = (1 + net_returns).cumprod()
    transactions = _build_transactions(weights, returns, prices)

    return BacktestResult(
        returns=net_returns,
        cumulative_returns=cumulative,
        weights=weights,
        turnover=turnover,
        transactions=transactions,
    )


def _compute_weights(
    signals: pd.DataFrame,
    position_limits: dict[str, float] | None,
    max_leverage: float,
    rebalance_freq: str | None,
    index: pd.Index,
) -> pd.DataFrame:
    weights = signals.copy()

    if rebalance_freq:
        rebalance_dates = signals.resample(rebalance_freq).first().index
        rebalance_dates = rebalance_dates.intersection(signals.index)
        mask = signals.index.isin(rebalance_dates)
        weights[~mask] = np.nan
        weights = weights.ffill()

    if position_limits:
        for ticker, limit in position_limits.items():
            if ticker in weights.columns:
                weights[ticker] = weights[ticker].clip(-limit, limit)

    gross = weights.abs().sum(axis=1)
    scale = gross.where(gross <= max_leverage, max_leverage / gross.replace(0, np.nan))
    weights = weights.multiply(scale, axis=0)

    return weights.fillna(0.0)


def _compute_turnover(weights: pd.DataFrame) -> pd.Series:
    return weights.diff().abs().sum(axis=1).fillna(0.0)


def _build_transactions(
    weights: pd.DataFrame,
    returns: pd.DataFrame,
    prices: pd.DataFrame,
) -> list[dict]:
    transactions = []
    prev_w = pd.Series(0.0, index=weights.columns)
    for date in weights.index:
        curr_w = weights.loc[date]
        diff = curr_w - prev_w
        for ticker in diff.index[diff.abs() > 1e-6]:
            price = prices.loc[date, ticker] if ticker in prices.columns else 0.0
            transactions.append({
                "date": str(date),
                "ticker": ticker,
                "weight_change": diff[ticker],
                "price": float(price) if not pd.isna(price) else 0.0,
            })
        prev_w = curr_w
    return transactions
