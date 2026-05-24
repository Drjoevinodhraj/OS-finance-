from __future__ import annotations

import json
import os
import subprocess
import sys
from typing import Any

_QUANT_ENGINE_PATH: str | None = None


def configure(quant_engine_path: str) -> None:
    global _QUANT_ENGINE_PATH
    _QUANT_ENGINE_PATH = quant_engine_path


def _get_quant_engine_path() -> str:
    global _QUANT_ENGINE_PATH
    if _QUANT_ENGINE_PATH:
        return _QUANT_ENGINE_PATH

    # Look relative to project root
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(script_dir, "..", "..", ".."))
    candidates = [
        os.path.join(project_root, "bin", "quant-engine"),
        os.path.join(project_root, "quant_engine", "target", "release", "quant_engine"),
        os.path.join(project_root, "quant_engine", "target", "debug", "quant_engine"),
    ]
    for path in candidates:
        if os.path.exists(path):
            _QUANT_ENGINE_PATH = path
            return path
    raise FileNotFoundError(
        "quant-engine binary not found. Build with: cargo build --release in quant_engine/"
    )


def _run_command(command: str, **params: Any) -> dict[str, Any]:
    """Send command to quant-engine CLI via stdin JSON."""
    payload = {"command": command, **params}
    binary = _get_quant_engine_path()
    try:
        proc = subprocess.run(
            [binary],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        return {"status": "error", "error": "quant-engine timed out"}
    except FileNotFoundError:
        return {"status": "error", "error": f"quant-engine binary not found at {binary}"}

    if proc.returncode != 0:
        return {"status": "error", "error": proc.stderr.strip() or "quant-engine failed"}

    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"status": "error", "error": "Invalid JSON response from quant-engine"}

    return result


def markowitz_max_sharpe(
    expected_returns: list[float],
    covariance: list[list[float]],
    risk_free_rate: float = 0.02,
) -> dict[str, Any]:
    return _run_command(
        "markowitz",
        expected_returns=expected_returns,
        covariance=covariance,
        risk_free_rate=risk_free_rate,
    )


def markowitz_min_variance(
    expected_returns: list[float],
    covariance: list[list[float]],
) -> dict[str, Any]:
    return _run_command(
        "markowitz",
        expected_returns=expected_returns,
        covariance=covariance,
        target_return=None,
    )


def markowitz_target_return(
    expected_returns: list[float],
    covariance: list[list[float]],
    target_return: float,
) -> dict[str, Any]:
    return _run_command(
        "markowitz",
        expected_returns=expected_returns,
        covariance=covariance,
        target_return=target_return,
    )


def efficient_frontier(
    expected_returns: list[float],
    covariance: list[list[float]],
    num_points: int = 50,
) -> dict[str, Any]:
    return _run_command(
        "efficient_frontier",
        expected_returns=expected_returns,
        covariance=covariance,
        num_points=num_points,
    )


def risk_parity(
    covariance: list[list[float]],
) -> dict[str, Any]:
    return _run_command("risk_parity", covariance=covariance)


def black_litterman(
    market_caps: list[float],
    covariance: list[list[float]],
    views: list[dict[str, Any]],
    risk_aversion: float = 2.5,
    tau: float = 0.05,
) -> dict[str, Any]:
    return _run_command(
        "black_litterman",
        market_caps=market_caps,
        covariance=covariance,
        views=views,
        risk_aversion=risk_aversion,
        tau=tau,
    )


def portfolio_stats(
    weights: list[float],
    expected_returns: list[float],
    covariance: list[list[float]],
    risk_free_rate: float = 0.02,
) -> dict[str, Any]:
    return _run_command(
        "portfolio_stats",
        weights=weights,
        expected_returns=expected_returns,
        covariance=covariance,
        risk_free_rate=risk_free_rate,
    )


def compute_stats(data: list[float]) -> dict[str, Any]:
    return _run_command("stats", data=data)
