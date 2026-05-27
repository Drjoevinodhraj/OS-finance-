from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
import json
import subprocess
import numpy as np
from pathlib import Path

router = APIRouter(prefix="/api")

QUANT_ENGINE_PATH = None
for p in [
    Path(__file__).parent.parent.parent.parent / "quant_engine" / "target" / "release" / "quant_engine",
    Path(__file__).parent.parent.parent.parent / "quant_engine" / "target" / "debug" / "quant_engine",
]:
    if p.exists():
        QUANT_ENGINE_PATH = str(p)
        break

DEFAULT_TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA", "JPM", "V", "JNJ"]
MEAN_RETURNS = {
    "AAPL": 0.18, "MSFT": 0.22, "GOOGL": 0.16, "AMZN": 0.20, "META": 0.24,
    "NVDA": 0.35, "TSLA": 0.28, "JPM": 0.12, "V": 0.15, "JNJ": 0.10,
}

COV_MATRIX = np.array([
    [0.05, 0.02, 0.03, 0.02, 0.02, 0.04, 0.03, 0.01, 0.02, 0.01],
    [0.02, 0.04, 0.02, 0.03, 0.02, 0.03, 0.02, 0.01, 0.02, 0.01],
    [0.03, 0.02, 0.06, 0.02, 0.03, 0.03, 0.02, 0.01, 0.02, 0.01],
    [0.02, 0.03, 0.02, 0.08, 0.03, 0.04, 0.03, 0.01, 0.01, 0.01],
    [0.02, 0.02, 0.03, 0.03, 0.07, 0.04, 0.03, 0.01, 0.02, 0.01],
    [0.04, 0.03, 0.03, 0.04, 0.04, 0.10, 0.04, 0.02, 0.02, 0.01],
    [0.03, 0.02, 0.02, 0.03, 0.03, 0.04, 0.12, 0.01, 0.02, 0.01],
    [0.01, 0.01, 0.01, 0.01, 0.01, 0.02, 0.01, 0.03, 0.01, 0.01],
    [0.02, 0.02, 0.02, 0.01, 0.02, 0.02, 0.02, 0.01, 0.04, 0.01],
    [0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.03],
])

def call_quant_engine(command: dict) -> dict:
    if not QUANT_ENGINE_PATH:
        raise HTTPException(status_code=503, detail="Quant engine binary not found")
    try:
        result = subprocess.run(
            [QUANT_ENGINE_PATH],
            input=json.dumps(command),
            capture_output=True,
            text=True,
            timeout=30,
        )
        output = json.loads(result.stdout)
        if output.get("status") == "error":
            raise HTTPException(status_code=500, detail=output.get("error", "Quant engine error"))
        return output
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Quant engine timed out")
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid response from quant engine")

@router.get("/quant/run")
async def run_quant_analysis(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
):
    try:
        selected_tickers = DEFAULT_TICKERS
        if tickers:
            selected_tickers = [t.strip().upper() for t in tickers.split(",")]

        n = len(selected_tickers)
        expected_returns = np.array([MEAN_RETURNS.get(t, 0.15) for t in selected_tickers])
        cov = COV_MATRIX[:n, :n]

        equal_weights = np.ones(n) / n

        stats_cmd = {
            "command": "portfolio_stats",
            "weights": equal_weights.tolist(),
            "expected_returns": expected_returns.tolist(),
            "covariance": cov.tolist(),
            "risk_free_rate": 0.0434,
        }

        result = call_quant_engine(stats_cmd)

        returns_data = np.random.default_rng(42).normal(0.001, 0.02, 252)
        stats_cmd2 = {
            "command": "stats",
            "data": returns_data.tolist(),
        }
        stats_result = call_quant_engine(stats_cmd2)

        return {
            "sharpe_ratio": result.get("sharpe_ratio", 0.0),
            "volatility": result.get("volatility", 0.0),
            "expected_return": result.get("expected_return", 0.0),
            "tickers": selected_tickers,
            "weights": result.get("weights", equal_weights.tolist()),
            "mean": stats_result.get("mean", 0.0),
            "std_dev": stats_result.get("std_dev", 0.0),
            "skewness": stats_result.get("skewness", 0.0),
            "kurtosis": stats_result.get("kurtosis", 0.0),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/quant/markowitz")
async def get_markowitz_portfolio(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
    target_return: Optional[float] = Query(None, description="Target return"),
):
    try:
        selected_tickers = DEFAULT_TICKERS
        if tickers:
            selected_tickers = [t.strip().upper() for t in tickers.split(",")]

        n = len(selected_tickers)
        expected_returns = [MEAN_RETURNS.get(t, 0.15) for t in selected_tickers]
        cov = COV_MATRIX[:n, :n].tolist()

        command = {
            "command": "markowitz",
            "expected_returns": expected_returns,
            "covariance": cov,
            "risk_free_rate": 0.0434,
        }
        if target_return is not None:
            command["target_return"] = target_return

        result = call_quant_engine(command)

        return {
            "tickers": selected_tickers,
            "weights": result.get("weights", []),
            "expected_return": result.get("expected_return"),
            "volatility": result.get("volatility"),
            "sharpe_ratio": result.get("sharpe_ratio"),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
