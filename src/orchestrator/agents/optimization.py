from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def _check_available() -> bool:
    try:
        from src.orchestrator.connectors.quant import _get_quant_engine_path
        _get_quant_engine_path()
        return True
    except Exception:
        return False


_AVAILABLE = _check_available()


def _get_quant() -> Any:
    from src.orchestrator.connectors import quant as qc
    return qc


def portfolio_optimizer_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    if not _AVAILABLE:
        return {"status": "error", "error": "quant-engine binary not built (cargo build --release in quant_engine/)"}

    qc = _get_quant()
    method = input_data.get("method", "max_sharpe").lower()
    expected_returns = input_data.get("expected_returns", [])
    covariance = input_data.get("covariance", [])
    risk_free_rate = float(input_data.get("risk_free_rate", 0.02))

    if not expected_returns or not covariance:
        return {"status": "error", "error": "expected_returns and covariance are required"}

    method_map = {
        "max_sharpe": lambda: qc.markowitz_max_sharpe(expected_returns, covariance, risk_free_rate),
        "min_variance": lambda: qc.markowitz_min_variance(expected_returns, covariance),
        "target_return": lambda: qc.markowitz_target_return(
            expected_returns, covariance,
            float(input_data.get("target_return", 0.10)),
        ),
        "risk_parity": lambda: qc.risk_parity(covariance),
        "black_litterman": lambda: qc.black_litterman(
            input_data.get("market_caps", []),
            covariance,
            input_data.get("views", []),
            float(input_data.get("risk_aversion", 2.5)),
            float(input_data.get("tau", 0.05)),
        ),
    }

    fn = method_map.get(method)
    if fn is None:
        return {"status": "error", "error": f"Unknown method: {method}. Choose: {list(method_map.keys())}"}

    result = fn()
    if result.get("status") == "error":
        return result

    return {
        "status": "ok",
        "agent": "portfolio_optimizer",
        "method": method,
        "n_assets": len(expected_returns),
        "result": result,
    }


def efficient_frontier_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    if not _AVAILABLE:
        return {"status": "error", "error": "quant-engine binary not built"}

    qc = _get_quant()
    expected_returns = input_data.get("expected_returns", [])
    covariance = input_data.get("covariance", [])
    num_points = int(input_data.get("num_points", 50))

    if not expected_returns or not covariance:
        return {"status": "error", "error": "expected_returns and covariance are required"}

    result = qc.efficient_frontier(expected_returns, covariance, num_points)
    if result.get("status") == "error":
        return result

    frontier = result.get("frontier", [])
    return {
        "status": "ok",
        "agent": "efficient_frontier",
        "num_points": len(frontier),
        "result": result,
        "summary": _frontier_summary(frontier),
    }


def _frontier_summary(frontier: list[dict[str, float]]) -> dict[str, float]:
    if not frontier:
        return {}
    returns = [p["expected_return"] for p in frontier]
    vols = [p["volatility"] for p in frontier]
    sharpes = [p["sharpe_ratio"] for p in frontier]
    return {
        "return_range": [min(returns), max(returns)],
        "volatility_range": [min(vols), max(vols)],
        "max_sharpe": max(sharpes),
        "min_volatility": min(vols),
    }


ALL_AGENTS = {
    "portfolio-optimizer": portfolio_optimizer_agent,
    "efficient-frontier": efficient_frontier_agent,
}
