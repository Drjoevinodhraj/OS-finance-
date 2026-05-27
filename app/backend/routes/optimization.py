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
        raise HTTPException(status_code=503, detail="Quant engine binary not found. Build it with: cargo build --release in quant_engine/")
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

@router.get("/optimize/frontier")
async def get_efficient_frontier(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
):
    try:
        selected_tickers = DEFAULT_TICKERS
        if tickers:
            selected_tickers = [t.strip().upper() for t in tickers.split(",")]

        n = len(selected_tickers)
        expected_returns = [MEAN_RETURNS.get(t, 0.15) for t in selected_tickers]
        cov = COV_MATRIX[:n, :n].tolist()

        command = {
            "command": "efficient_frontier",
            "expected_returns": expected_returns,
            "covariance": cov,
            "num_points": 25,
        }

        result = call_quant_engine(command)

        frontier = result.get("frontier", [])
        return {
            "tickers": selected_tickers,
            "frontier": frontier,
            "expected_returns": expected_returns,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/optimize/portfolio")
async def get_optimal_portfolio(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
    risk_free_rate: float = Query(0.0434, description="Risk-free rate"),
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
            "risk_free_rate": risk_free_rate,
        }

        result = call_quant_engine(command)

        weights = result.get("weights", [])
        portfolio_allocations = {}
        for ticker, weight in zip(selected_tickers, weights):
            portfolio_allocations[ticker] = round(weight * 100, 2)

        return {
            "tickers": selected_tickers,
            "weights": weights,
            "allocations": portfolio_allocations,
            "expected_return": result.get("expected_return"),
            "volatility": result.get("volatility"),
            "sharpe_ratio": result.get("sharpe_ratio"),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/optimize/risk-parity")
async def get_risk_parity_portfolio(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
):
    try:
        selected_tickers = DEFAULT_TICKERS
        if tickers:
            selected_tickers = [t.strip().upper() for t in tickers.split(",")]

        n = len(selected_tickers)
        expected_returns = [MEAN_RETURNS.get(t, 0.15) for t in selected_tickers]
        cov = COV_MATRIX[:n, :n].tolist()

        command = {
            "command": "risk_parity",
            "covariance": cov,
        }

        result = call_quant_engine(command)

        weights = result.get("weights", [])
        portfolio_allocations = {}
        for ticker, weight in zip(selected_tickers, weights):
            portfolio_allocations[ticker] = round(weight * 100, 2)

        return {
            "tickers": selected_tickers,
            "weights": weights,
            "allocations": portfolio_allocations,
            "risk_contributions": result.get("risk_contributions"),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
