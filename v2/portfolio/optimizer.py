"""v2 portfolio optimizer.

Mean-variance optimization, eigenvalue cleaning (Marchenko-Pastur),
Black-Litterman, risk parity, and efficient frontier computation.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def _portfolio_stats(
    weights: np.ndarray,
    mean_returns: np.ndarray,
    cov_matrix: np.ndarray,
) -> tuple[float, float]:
    ret = weights @ mean_returns
    vol = np.sqrt(weights @ cov_matrix @ weights)
    return ret, vol


def _neg_sharpe(
    weights: np.ndarray,
    mean_returns: np.ndarray,
    cov_matrix: np.ndarray,
    risk_free: float = 0.0,
) -> float:
    ret, vol = _portfolio_stats(weights, mean_returns, cov_matrix)
    return -(ret - risk_free) / vol if vol > 0 else 0.0


def mean_variance_optimize(
    mean_returns: pd.Series,
    cov_matrix: pd.DataFrame,
    risk_free: float = 0.0,
    target_return: float | None = None,
    bounds: tuple[float, float] = (-1.0, 1.0),
    max_leverage: float = 1.0,
) -> dict[str, Any]:
    """Mean-variance optimization — max Sharpe or min variance for target return.

    Args:
        mean_returns: Expected returns for each asset.
        cov_matrix: Covariance matrix.
        risk_free: Risk-free rate for Sharpe optimization.
        target_return: If set, minimize variance for this target return.
                       If None, maximize Sharpe ratio.
        bounds: Weight bounds per asset.
        max_leverage: Maximum gross leverage.

    Returns:
        Dict with 'weights', 'expected_return', 'expected_risk', and 'sharpe'.
    """
    assets = mean_returns.index.tolist()
    n = len(assets)
    mu = mean_returns.values
    cov = cov_matrix.values

    w_bounds = [bounds] * n

    constraints: list[dict] = [{"type": "eq", "fun": lambda w: np.sum(np.abs(w)) - max_leverage}]

    if target_return is not None:
        constraints.append(
            {"type": "eq", "fun": lambda w: w @ mu - target_return}
        )
        init_guess = np.array([max_leverage / n] * n)
        result = minimize(
            lambda w: w @ cov @ w,
            init_guess,
            method="SLSQP",
            bounds=w_bounds,
            constraints=constraints,
        )
    else:
        init_guess = np.array([max_leverage / n] * n)
        result = minimize(
            _neg_sharpe,
            init_guess,
            args=(mu, cov, risk_free),
            method="SLSQP",
            bounds=w_bounds,
            constraints=constraints,
        )

    optimal_w = result.x
    ret, vol = _portfolio_stats(optimal_w, mu, cov)
    sharpe = (ret - risk_free) / vol if vol > 0 else 0.0

    return {
        "weights": dict(zip(assets, optimal_w)),
        "expected_return": ret,
        "expected_risk": vol,
        "sharpe": sharpe,
    }


def efficient_frontier(
    mean_returns: pd.Series,
    cov_matrix: pd.DataFrame,
    n_points: int = 50,
    bounds: tuple[float, float] = (-1.0, 1.0),
    max_leverage: float = 1.0,
) -> list[dict[str, Any]]:
    """Compute the efficient frontier.

    Args:
        mean_returns: Expected returns for each asset.
        cov_matrix: Covariance matrix.
        n_points: Number of points on the frontier.
        bounds: Weight bounds.
        max_leverage: Maximum gross leverage.

    Returns:
        List of dicts with 'return', 'risk', 'sharpe', 'weights' for each point.
    """
    min_ret = mean_returns.min()
    max_ret = mean_returns.max()
    targets = np.linspace(min_ret, max_ret, n_points)

    frontier = []
    for target in targets:
        try:
            opt = mean_variance_optimize(
                mean_returns, cov_matrix,
                target_return=target,
                bounds=bounds,
                max_leverage=max_leverage,
            )
            frontier.append(opt)
        except Exception:
            continue

    return frontier


def risk_parity_weights(
    cov_matrix: pd.DataFrame,
    max_leverage: float = 1.0,
) -> dict[str, float]:
    """Equal risk contribution portfolio.

    Args:
        cov_matrix: Covariance matrix.
        max_leverage: Maximum gross leverage.

    Returns:
        Dict mapping asset -> weight.
    """
    assets = cov_matrix.index.tolist()
    n = len(assets)
    cov = cov_matrix.values

    def _risk_contribution(w: np.ndarray) -> np.ndarray:
        portfolio_vol = np.sqrt(w @ cov @ w)
        marginal = cov @ w
        rc = w * marginal / portfolio_vol
        return rc

    def _risk_parity_objective(w: np.ndarray) -> float:
        rc = _risk_contribution(w)
        target = np.mean(rc)
        return np.sum((rc - target) ** 2)

    constraints = [
        {"type": "eq", "fun": lambda w: np.sum(np.abs(w)) - max_leverage},
        {"type": "ineq", "fun": lambda w: w},
    ]
    init = np.array([max_leverage / n] * n)
    result = minimize(
        _risk_parity_objective,
        init,
        method="SLSQP",
        bounds=[(0.0, max_leverage)] * n,
        constraints=constraints,
    )

    w = result.x
    w = w / w.sum() * max_leverage
    return dict(zip(assets, w))


def black_litterman(
    market_caps: pd.Series,
    cov_matrix: pd.DataFrame,
    views: list[dict] | None = None,
    tau: float = 0.05,
    delta: float = 2.5,
) -> dict[str, Any]:
    """Black-Litterman model for expected returns.

    Args:
        market_caps: Market capitalizations for each asset.
        cov_matrix: Covariance matrix.
        views: List of views, each with 'ticker', 'value', and 'confidence'.
        tau: Scaling factor for prior uncertainty.
        delta: Risk aversion coefficient.

    Returns:
        Dict with 'posterior_returns', 'posterior_cov', 'weights'.
    """
    assets = market_caps.index.tolist()
    n = len(assets)
    cov = cov_matrix.values

    prior_weights = market_caps.values / market_caps.values.sum()
    prior_returns = delta * cov @ prior_weights

    if not views:
        opt = mean_variance_optimize(
            pd.Series(prior_returns, index=assets),
            cov_matrix,
        )
        return {
            "posterior_returns": dict(zip(assets, prior_returns)),
            "posterior_cov": cov_matrix.to_dict(),
            "weights": opt["weights"],
            "expected_return": opt["expected_return"],
            "expected_risk": opt["expected_risk"],
            "sharpe": opt["sharpe"],
        }

    P = np.zeros((len(views), n))
    Q = np.zeros(len(views))
    Omega = np.zeros((len(views), len(views)))

    for i, view in enumerate(views):
        ticker = view["ticker"]
        if ticker in assets:
            P[i, assets.index(ticker)] = 1.0
            Q[i] = view["value"]
            confidence = view.get("confidence", 0.5)
            Omega[i, i] = (1.0 - confidence) / confidence

    M_inv = np.linalg.inv(np.linalg.inv(tau * cov) + P.T @ np.linalg.inv(Omega) @ P)
    posterior_returns = M_inv @ (
        np.linalg.inv(tau * cov) @ prior_returns + P.T @ np.linalg.inv(Omega) @ Q
    )
    posterior_cov = cov + M_inv

    opt = mean_variance_optimize(
        pd.Series(posterior_returns, index=assets),
        pd.DataFrame(posterior_cov, index=assets, columns=assets),
    )

    return {
        "posterior_returns": dict(zip(assets, posterior_returns)),
        "posterior_cov": pd.DataFrame(posterior_cov, index=assets, columns=assets).to_dict(),
        "weights": opt["weights"],
        "expected_return": opt["expected_return"],
        "expected_risk": opt["expected_risk"],
        "sharpe": opt["sharpe"],
    }


def clean_covariance(
    returns: pd.DataFrame,
    method: str = "marchenko_pastur",
) -> pd.DataFrame:
    """Clean a covariance matrix using eigenvalue methods.

    Args:
        returns: Asset return series.
        method: 'marchenko_pastur' for eigenvalue clipping.

    Returns:
        Cleaned covariance matrix.
    """
    cov = returns.cov().values
    corr = returns.corr().values
    eigenvalues, eigenvectors = np.linalg.eigh(corr)

    if method == "marchenko_pastur":
        t, n = returns.shape
        q = t / n if n > 0 else 1.0
        sigma = np.std(eigenvalues)
        lambda_max = sigma * (1 + np.sqrt(1.0 / q)) ** 2

        eigenvalues_cleaned = np.where(eigenvalues > lambda_max, eigenvalues, 0.0)
    else:
        eigenvalues_cleaned = eigenvalues

    cleaned_corr = eigenvectors @ np.diag(eigenvalues_cleaned) @ eigenvectors.T
    np.fill_diagonal(cleaned_corr, 1.0)

    std = np.sqrt(np.diag(cov))
    cleaned_cov = np.outer(std, std) * cleaned_corr

    return pd.DataFrame(cleaned_cov, index=returns.columns, columns=returns.columns)
