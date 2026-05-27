"""Smoke tests for new v2 modules — backtesting, portfolio, risk, execution, signals.

Run: python3 -m pytest v2/test_new_modules.py -v
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def _make_test_data(n=100):
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    np.random.seed(42)
    prices = pd.DataFrame({
        "AAPL": 100 + np.cumsum(np.random.randn(n) * 0.5),
        "MSFT": 200 + np.cumsum(np.random.randn(n) * 0.8),
        "GOOG": 150 + np.cumsum(np.random.randn(n) * 0.6),
    }, index=dates)
    signals = pd.DataFrame({
        "AAPL": np.random.uniform(-1, 1, n),
        "MSFT": np.random.uniform(-1, 1, n),
        "GOOG": np.random.uniform(-1, 1, n),
    }, index=dates)
    returns = prices.pct_change().dropna()
    return dates, prices, signals, returns


# ---------------------------------------------------------------------------
# Backtesting
# ---------------------------------------------------------------------------

class TestBacktesting:
    def test_backtest_runs(self):
        _, prices, signals, _ = _make_test_data()
        from v2.backtesting.engine import backtest
        result = backtest(prices, signals)
        assert len(result.returns) > 0
        assert result.total_return != 0
        assert result.sharpe_ratio is not None

    def test_backtest_with_limits(self):
        _, prices, signals, _ = _make_test_data()
        from v2.backtesting.engine import backtest
        result = backtest(prices, signals, position_limits={"AAPL": 0.3}, max_leverage=1.0)
        assert result.sharpe_ratio is not None

    def test_backtest_with_rebalance(self):
        _, prices, signals, _ = _make_test_data()
        from v2.backtesting.engine import backtest
        result = backtest(prices, signals, rebalance_freq="W")
        assert result.sharpe_ratio is not None

    def test_backtest_transactions(self):
        _, prices, signals, _ = _make_test_data()
        from v2.backtesting.engine import backtest
        result = backtest(prices, signals, transaction_cost=0.001)
        assert len(result.transactions) > 0
        assert result.avg_turnover >= 0

    def test_backtest_summary(self):
        _, prices, signals, _ = _make_test_data()
        from v2.backtesting.engine import backtest
        result = backtest(prices, signals)
        summary = result.summary()
        for key in ("total_return", "sharpe_ratio", "max_drawdown", "win_rate"):
            assert key in summary


# ---------------------------------------------------------------------------
# Portfolio Optimization
# ---------------------------------------------------------------------------

class TestPortfolio:
    def test_mean_variance_optimize(self):
        _, _, _, returns = _make_test_data()
        from v2.portfolio.optimizer import mean_variance_optimize
        mu = returns.mean() * 252
        cov = returns.cov() * 252
        opt = mean_variance_optimize(mu, cov)
        assert len(opt["weights"]) == 3
        assert abs(sum(opt["weights"].values())) <= 1.1

    def test_mean_variance_target_return(self):
        _, _, _, returns = _make_test_data()
        from v2.portfolio.optimizer import mean_variance_optimize
        mu = returns.mean() * 252
        cov = returns.cov() * 252
        opt = mean_variance_optimize(mu, cov, target_return=mu.mean())
        assert len(opt["weights"]) == 3

    def test_efficient_frontier(self):
        _, _, _, returns = _make_test_data()
        from v2.portfolio.optimizer import efficient_frontier
        mu = returns.mean() * 252
        cov = returns.cov() * 252
        frontier = efficient_frontier(mu, cov, n_points=5)
        assert len(frontier) > 0

    def test_risk_parity(self):
        _, _, _, returns = _make_test_data()
        from v2.portfolio.optimizer import risk_parity_weights
        cov = returns.cov() * 252
        rp = risk_parity_weights(cov)
        assert len(rp) == 3
        assert all(w >= 0 for w in rp.values())

    def test_clean_covariance(self):
        _, _, _, returns = _make_test_data()
        from v2.portfolio.optimizer import clean_covariance
        cleaned = clean_covariance(returns)
        assert cleaned.shape == (3, 3)

    def test_black_litterman(self):
        _, _, _, returns = _make_test_data()
        from v2.portfolio.optimizer import black_litterman
        mcap = pd.Series({"AAPL": 2.5e12, "MSFT": 2.8e12, "GOOG": 1.8e12})
        cov = returns.cov() * 252
        views = [{"ticker": "AAPL", "value": 0.15, "confidence": 0.6}]
        bl = black_litterman(mcap, cov, views=views)
        assert "posterior_returns" in bl
        assert "weights" in bl


# ---------------------------------------------------------------------------
# Risk Management
# ---------------------------------------------------------------------------

class TestRisk:
    def test_volatility_sizing(self):
        _, _, _, returns = _make_test_data()
        from v2.risk.manager import volatility_position_sizing
        vols = returns.std() * np.sqrt(252)
        weights = volatility_position_sizing(0.15, vols)
        assert len(weights) == 3
        assert abs(weights.sum() - 1.0) < 0.01

    def test_drawdown_control(self):
        from v2.risk.manager import drawdown_control
        pv = pd.Series(100 * np.exp(np.cumsum(np.random.randn(100) * 0.01)))
        result = drawdown_control(pv, max_drawdown=0.20)
        assert "in_drawdown" in result
        assert "current_drawdown" in result

    def test_correlation_caps(self):
        _, _, _, returns = _make_test_data()
        from v2.risk.manager import correlation_exposure_caps
        weights = pd.Series({"AAPL": 0.4, "MSFT": 0.4, "GOOG": 0.2})
        adj = correlation_exposure_caps(weights, returns)
        assert len(adj) == 3

    def test_tail_risk(self):
        from v2.risk.manager import tail_risk_metrics
        returns = pd.Series(np.random.randn(500) * 0.02)
        tr = tail_risk_metrics(returns)
        assert tr["var"] < 0
        assert tr["cvar"] <= tr["var"]

    def test_stress_test(self):
        _, _, _, returns = _make_test_data()
        from v2.risk.manager import stress_test
        weights = pd.Series({"AAPL": 0.5, "MSFT": 0.3, "GOOG": 0.2})
        scenarios = {"crash": {"AAPL": -0.3, "MSFT": -0.25, "GOOG": -0.2}}
        result = stress_test(returns, weights, scenarios=scenarios)
        assert "crash" in result

    def test_risk_budget(self):
        _, _, _, returns = _make_test_data()
        from v2.risk.manager import risk_budget
        weights = pd.Series({"AAPL": 0.5, "MSFT": 0.3, "GOOG": 0.2})
        cov = returns.cov() * 252
        rb = risk_budget(weights, cov)
        assert abs(rb["pct_risk_contribution"].sum() - 1.0) < 0.01

    def test_risk_limits(self):
        _, _, _, returns = _make_test_data()
        from v2.risk.manager import check_risk_limits
        weights = pd.Series({"AAPL": 0.5, "MSFT": 0.3, "GOOG": 0.2})
        pv = pd.Series(100 * np.exp(np.cumsum(np.random.randn(200) * 0.01)))
        result = check_risk_limits(weights, returns, pv)
        assert "all_passed" in result
        assert "checks" in result


# ---------------------------------------------------------------------------
# Execution Pipeline
# ---------------------------------------------------------------------------

class TestExecution:
    def test_market_impact(self):
        from v2.pipeline.execution import market_impact
        imp = market_impact(1000, 150.0, 1_000_000, 0.02)
        assert imp["total_impact_bps"] > 0

    def test_almgren_chriss(self):
        from v2.pipeline.execution import almgren_chriss
        schedule = almgren_chriss(10000, 150.0, 1_000_000, 0.02, n_periods=10)
        assert len(schedule["schedule"]) == 10
        assert schedule["total_cost"] > 0

    def test_fill_probability(self):
        from v2.pipeline.execution import fill_probability
        prob = fill_probability(1000, 1_000_000)
        assert 0 < prob <= 1.0

    def test_compute_execution_cost(self):
        from v2.pipeline.execution import compute_execution_cost
        from v2.models import TradeOrder
        order = TradeOrder(ticker="AAPL", action="buy", shares=1000, price=150.0)
        cost = compute_execution_cost(order, 1_000_000, 0.02)
        assert cost["total_cost_bps"] > 0
        assert cost["fill_probability"] > 0

    def test_execute_orders(self):
        from v2.pipeline.execution import execute_orders
        from v2.models import TradeOrder
        orders = [
            TradeOrder(ticker="AAPL", action="buy", shares=1000, price=150.0),
            TradeOrder(ticker="MSFT", action="sell", shares=500, price=300.0),
        ]
        md = pd.DataFrame({"close": [150.0, 300.0], "volume": [1_000_000, 500_000]}, index=["AAPL", "MSFT"])
        result = execute_orders(orders, md)
        assert len(result.orders) == 2
        assert result.total_cost >= 0


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------

class TestSignals:
    def test_registry(self):
        from v2.signals import SIGNAL_REGISTRY
        assert "momentum" in SIGNAL_REGISTRY
        assert "value" in SIGNAL_REGISTRY
        assert "quality" in SIGNAL_REGISTRY
        assert len(SIGNAL_REGISTRY) == 5

    def test_signal_base_helpers(self):
        from v2.signals.momentum import MomentumSignal
        helpers = MomentumSignal()
        assert helpers._safe_float(5.0) == 5.0
        assert helpers._safe_float(None) == 0.0
        assert helpers._normalize_to_signal(5.0) == 1.0
        assert helpers._normalize_to_signal(-5.0) == -1.0
        assert helpers._sigmoid(3.0) > 0

    def test_value_property(self):
        from v2.signals.momentum import MomentumSignal
        assert MomentumSignal().name == "momentum"
        from v2.signals.value import ValueSignal
        assert ValueSignal().name == "value"
        from v2.signals.quality import QualitySignal
        assert QualitySignal().name == "quality"

    def test_signal_result_shape(self):
        from v2.models import SignalResult
        sr = SignalResult(signal_name="test", value=0.5)
        assert sr.value == 0.5
        assert sr.z_score is None
