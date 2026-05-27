"""v2 risk management.

Drawdown controls, volatility-based position sizing,
correlation exposure caps, tail risk metrics, and stress testing.
"""

from __future__ import annotations

from typing import Any, Callable

import numpy as np
import pandas as pd


def volatility_position_sizing(
    target_vol: float,
    asset_vols: pd.Series,
    max_weight: float = 0.5,
    min_weight: float = 0.01,
) -> pd.Series:
    """Volatility-parity position sizing.

    Args:
        target_vol: Target portfolio volatility (annualized).
        asset_vols: Annualized volatility for each asset.
        max_weight: Maximum weight per asset.
        min_weight: Minimum weight per asset.

    Returns:
        Series of target weights.
    """
    inv_vol = 1.0 / asset_vols.clip(lower=1e-6)
    weights = inv_vol / inv_vol.sum()
    scale = target_vol / (asset_vols * weights).sum()
    weights = weights * scale
    weights = weights.clip(min_weight, max_weight)
    return weights / weights.sum()


def drawdown_control(
    portfolio_values: pd.Series,
    current_weights: pd.Series | None = None,
    max_drawdown: float = 0.20,
    recovery_factor: float = 0.5,
) -> dict[str, Any]:
    """Apply drawdown-based risk control.

    If current drawdown exceeds max_drawdown, scale down exposure.
    Recovery factor determines how much to scale back up during recovery.

    Args:
        portfolio_values: Time series of portfolio value.
        current_weights: Current portfolio weights (optional, for scaling).
        max_drawdown: Maximum allowed drawdown (e.g. 0.20 = 20%).
        recovery_factor: Fraction of risk to restore during drawdown recovery.

    Returns:
        Dict with 'in_drawdown', 'current_drawdown', 'scale_factor',
        and 'adjusted_weights'.
    """
    peak = portfolio_values.expanding().max()
    dd = (portfolio_values - peak) / peak
    current_dd = float(dd.iloc[-1])
    in_drawdown = current_dd < -max_drawdown

    if in_drawdown:
        scale = max(0.0, 1.0 + current_dd / max_drawdown)
    else:
        scale = 1.0

    result: dict[str, Any] = {
        "in_drawdown": in_drawdown,
        "current_drawdown": current_dd,
        "peak_value": float(peak.iloc[-1]),
        "scale_factor": scale,
    }

    if current_weights is not None:
        result["adjusted_weights"] = current_weights * scale

    return result


def correlation_exposure_caps(
    weights: pd.Series,
    returns: pd.DataFrame,
    max_category_exposure: float = 0.4,
    correlation_threshold: float = 0.7,
) -> pd.Series:
    """Cap exposure to groups of highly-correlated assets.

    Args:
        weights: Current portfolio weights.
        returns: Historical returns for all assets.
        max_category_exposure: Max total weight for any correlated group.
        correlation_threshold: Correlation above this = same group.

    Returns:
        Adjusted weights with correlated exposures capped.
    """
    corr = returns.corr()
    adjusted = weights.copy()
    n = len(weights)
    assigned = set()

    for i in range(n):
        if i in assigned:
            continue
        group = [i]
        for j in range(i + 1, n):
            if j not in assigned and abs(corr.iloc[i, j]) > correlation_threshold:
                group.append(j)
        for idx in group:
            assigned.add(idx)

        group_weight = sum(abs(weights.iloc[idx]) for idx in group)
        if group_weight > max_category_exposure:
            scale = max_category_exposure / group_weight
            for idx in group:
                adjusted.iloc[idx] = weights.iloc[idx] * scale

    return adjusted


def tail_risk_metrics(
    returns: pd.Series,
    confidence: float = 0.95,
) -> dict[str, float]:
    """Compute Value-at-Risk and Conditional VaR.

    Args:
        returns: Portfolio return series.
        confidence: Confidence level (e.g. 0.95 for 95%).

    Returns:
        Dict with 'var' (historical VaR), 'cvar' (conditional VaR),
        'skewness', and 'kurtosis'.
    """
    var = float(returns.quantile(1 - confidence))
    cvar = float(returns[returns <= var].mean())

    skew = float(returns.skew())
    kurt = float(returns.kurtosis())

    return {
        "var": var,
        "cvar": cvar,
        "skewness": skew,
        "kurtosis": kurt,
        "confidence": confidence,
    }


def stress_test(
    returns: pd.DataFrame,
    weights: pd.Series,
    scenarios: dict[str, dict[str, float]] | None = None,
) -> dict[str, Any]:
    """Run scenario-based stress tests on a portfolio.

    Args:
        returns: Historical returns for all assets.
        weights: Current portfolio weights.
        scenarios: Dict of scenario_name -> asset_return_shocks.
                   If None, uses historical worst periods.

    Returns:
        Dict mapping scenario name to portfolio impact.
    """
    results: dict[str, Any] = {}

    if scenarios is None:
        scenarios = _default_stress_scenarios(returns, weights)

    for scenario_name, shocks in scenarios.items():
        impact = sum(
            weights.get(ticker, 0.0) * shock
            for ticker, shock in shocks.items()
        )
        results[scenario_name] = {
            "portfolio_impact": impact,
            "portfolio_value_change_pct": impact * 100.0,
        }

    return results


def _default_stress_scenarios(
    returns: pd.DataFrame,
    weights: pd.Series,
) -> dict[str, dict[str, float]]:
    scenarios: dict[str, dict[str, float]] = {}

    for ticker in weights.index:
        if ticker not in returns.columns:
            continue
        col = returns[ticker]
        worst_5 = col.nsmallest(5)
        scenario_label = f"worst_5d_{ticker}"
        scenarios[scenario_label] = {
            t: worst_5.mean() if t == ticker else 0.0
            for t in weights.index
        }

        covid_crash = -0.30
        scenarios[f"market_crash_{ticker}"] = {
            t: covid_crash for t in weights.index
        }

    return scenarios


def risk_budget(
    weights: pd.Series,
    cov_matrix: pd.DataFrame,
) -> pd.DataFrame:
    """Compute marginal and component risk contributions.

    Args:
        weights: Portfolio weights.
        cov_matrix: Covariance matrix.

    Returns:
        DataFrame with 'weight', 'marginal_risk', 'component_risk',
        and 'pct_risk_contribution'.
    """
    w = weights.values
    cov = cov_matrix.loc[weights.index, weights.index].values
    portfolio_vol = np.sqrt(w @ cov @ w)

    marginal_risk = (cov @ w) / portfolio_vol
    component_risk = w * marginal_risk
    pct_contrib = component_risk / portfolio_vol

    return pd.DataFrame({
        "weight": weights,
        "marginal_risk": marginal_risk,
        "component_risk": component_risk,
        "pct_risk_contribution": pct_contrib,
    }, index=weights.index)


def check_risk_limits(
    weights: pd.Series,
    returns: pd.DataFrame,
    portfolio_value: pd.Series,
    limits: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Comprehensive risk limit check.

    Args:
        weights: Current portfolio weights.
        returns: Historical returns.
        portfolio_value: Portfolio value over time.
        limits: Dict of limit overrides.

    Returns:
        Dict with all risk metrics and pass/fail for each limit.
    """
    if limits is None:
        limits = {
            "max_drawdown": 0.20,
            "max_leverage": 1.5,
            "max_concentration": 0.25,
            "min_sharpe": -0.5,
            "max_var_95": 0.02,
        }

    portfolio_returns = returns @ weights
    tail = tail_risk_metrics(portfolio_returns)
    dd = drawdown_control(portfolio_value)

    gross_leverage = abs(weights).sum()
    max_position = abs(weights).max()
    sharpe = portfolio_returns.mean() / portfolio_returns.std() * np.sqrt(252) if portfolio_returns.std() > 0 else 0.0

    checks = {
        "gross_leverage": {"value": float(gross_leverage), "limit": limits["max_leverage"], "passed": gross_leverage <= limits["max_leverage"]},
        "max_position": {"value": float(max_position), "limit": limits["max_concentration"], "passed": max_position <= limits["max_concentration"]},
        "current_drawdown": {"value": dd["current_drawdown"], "limit": -limits["max_drawdown"], "passed": not dd["in_drawdown"]},
        "var_95": {"value": tail["var"], "limit": -limits["max_var_95"], "passed": tail["var"] >= -limits["max_var_95"]},
        "sharpe_ratio": {"value": float(sharpe), "limit": limits["min_sharpe"], "passed": sharpe >= limits["min_sharpe"]},
    }

    return {
        "all_passed": all(c["passed"] for c in checks.values()),
        "checks": checks,
        "tail_risk": tail,
        "drawdown": dd,
    }
