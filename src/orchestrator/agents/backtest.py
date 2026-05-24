from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def _try_import_backtesting() -> bool:
    try:
        import src.backtesting  # noqa: F401
        return True
    except ImportError:
        return False


_HAVE_BACKTESTING = _try_import_backtesting()


def run_backtest_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    if not _HAVE_BACKTESTING:
        return {"status": "error", "error": "src/backtesting/ module not available"}

    import numpy as np
    from src.backtesting.portfolio import Portfolio
    from src.backtesting.trader import TradeExecutor
    from src.backtesting.metrics import PerformanceMetricsCalculator
    from src.backtesting.valuation import calculate_portfolio_value, compute_exposures

    prices = input_data.get("prices", [])
    tickers = input_data.get("tickers", [])
    strategy = input_data.get("strategy", "equal_weight").lower()
    initial_capital = float(input_data.get("initial_capital", 1_000_000))
    rebalance_freq = input_data.get("rebalance_freq", "M")
    commission = float(input_data.get("commission", 0.001))
    weights = input_data.get("weights", None)

    if not prices:
        return {"status": "error", "error": "prices data is required"}
    if not tickers:
        return {"status": "error", "error": "tickers list is required"}

    import pandas as pd

    df = pd.DataFrame(prices)
    if "date" in df.columns:
        df = df.set_index("date")
    df.index = pd.to_datetime(df.index)

    portfolio = Portfolio(
        tickers=tickers,
        initial_cash=initial_capital,
        margin_requirement=float(input_data.get("margin_requirement", 0.0)),
    )
    executor = TradeExecutor()
    perf = PerformanceMetricsCalculator()

    equity_curve = [initial_capital]
    dates = []
    trades_log = []
    rebalance_dates = pd.date_range(df.index[0], df.index[-1], freq=rebalance_freq)

    for date in rebalance_dates:
        if date not in df.index or date == df.index[0]:
            continue

        current_prices: dict[str, float] = {}
        for t in tickers:
            try:
                current_prices[t] = float(df.loc[date, t])
            except (KeyError, TypeError):
                return {"status": "error", "error": f"Missing price data for {t} at {date}"}

        target_weights = _compute_weights(strategy, df[:date], tickers, weights)

        total_value = calculate_portfolio_value(portfolio, current_prices)
        for ticker, target_w in target_weights.items():
            if ticker not in current_prices:
                continue
            target_value = total_value * target_w
            pos = portfolio.get_positions().get(ticker, {"long": 0, "short": 0, "long_cost_basis": 0.0, "short_cost_basis": 0.0, "short_margin_used": 0.0})
            current_value = pos["long"] * current_prices[ticker]
            diff = target_value - current_value

            if abs(diff) > total_value * 0.001:
                shares = abs(diff) / current_prices[ticker]
                if diff > 0:
                    executor.execute_trade(ticker, "buy", shares, current_prices[ticker], portfolio)
                else:
                    executor.execute_trade(ticker, "sell", shares, current_prices[ticker], portfolio)

                trades_log.append({
                    "date": str(date.date()),
                    "ticker": ticker,
                    "action": "buy" if diff > 0 else "sell",
                    "shares": round(shares, 2),
                    "price": round(current_prices[ticker], 2),
                })

        new_value = calculate_portfolio_value(portfolio, current_prices)
        equity_curve.append(new_value)
        dates.append(str(date.date()))

    equity_arr = np.array(equity_curve)
    returns_series = pd.Series(equity_arr).pct_change().dropna()

    final_value = equity_curve[-1]
    total_return = (final_value / initial_capital - 1) * 100
    annualized_return = ((final_value / initial_capital) ** (252 / len(equity_curve)) - 1) * 100 if len(equity_curve) > 1 else 0

    metrics = perf.compute_metrics([
        {"Date": pd.Timestamp(d), "Portfolio Value": v}
        for d, v in zip(dates, equity_curve[1:])
    ]) if len(equity_curve) > 2 else {}

    return {
        "status": "ok",
        "agent": "run_backtest",
        "strategy": strategy,
        "tickers": tickers,
        "initial_capital": initial_capital,
        "final_value": final_value,
        "total_return_pct": round(total_return, 4),
        "annualized_return_pct": round(annualized_return, 4),
        "sharpe_ratio": metrics.get("sharpe_ratio"),
        "sortino_ratio": metrics.get("sortino_ratio"),
        "max_drawdown_pct": metrics.get("max_drawdown"),
        "max_drawdown_date": metrics.get("max_drawdown_date"),
        "num_trades": len(trades_log),
        "trades": trades_log[:100],
        "equity_curve": [round(v, 2) for v in equity_curve],
    }


def _compute_weights(
    strategy: str,
    history: pd.DataFrame,
    tickers: list[str],
    fixed_weights: list[float] | None,
) -> dict[str, float]:
    n = len(tickers)
    if n == 0:
        return {}

    if strategy == "equal_weight" or not strategy:
        w = 1.0 / n
        return {t: w for t in tickers}

    if strategy == "fixed" and fixed_weights and len(fixed_weights) == n:
        total = sum(fixed_weights)
        return {t: w / total for t, w in zip(tickers, fixed_weights)}

    if strategy == "momentum":
        import numpy as np
        lookback = 60
        hist = history.iloc[-lookback:] if len(history) > lookback else history
        momentum_scores = {}
        for t in tickers:
            if t in hist.columns and len(hist[t].dropna()) > 1:
                ret = hist[t].iloc[-1] / hist[t].iloc[0] - 1
                momentum_scores[t] = ret
            else:
                momentum_scores[t] = 0.0
        total_mom = sum(max(s, 0) for s in momentum_scores.values())
        if total_mom > 0:
            return {t: max(momentum_scores[t], 0) / total_mom for t in tickers}
        w = 1.0 / n
        return {t: w for t in tickers}

    if strategy == "mean_reversion":
        lookback = 20
        hist = history.iloc[-lookback:] if len(history) > lookback else history
        inverses = {}
        for t in tickers:
            if t in hist.columns and len(hist[t].dropna()) > 1:
                ret = hist[t].iloc[-1] / hist[t].iloc[0] - 1
                inverses[t] = max(1 - ret, 0.01)
            else:
                inverses[t] = 1.0
        total_inv = sum(inverses.values())
        return {t: inverses[t] / total_inv for t in tickers}

    w = 1.0 / n
    return {t: w for t in tickers}
