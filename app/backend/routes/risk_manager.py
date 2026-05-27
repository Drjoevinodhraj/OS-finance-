"""Risk Manager API — VaR, CVaR, stress tests, drawdown analysis."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/risk", tags=["risk"])


class RiskAnalysisRequest(BaseModel):
    tickers: list[str]
    start_date: str = "2024-01-01"
    end_date: str = ""


@router.post("/analyze")
async def analyze_risk(request: RiskAnalysisRequest):
    """Run comprehensive risk analysis on a set of tickers."""
    try:
        import os
        from datetime import date
        import pandas as pd
        import numpy as np
        from v2.data.client import FDClient

        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        end = request.end_date or date.today().isoformat()

        prices_dict: dict[str, pd.Series] = {}
        with FDClient(api_key=api_key) as fd:
            for ticker in request.tickers:
                prices = fd.get_prices(ticker, request.start_date, end)
                if prices:
                    dates = [getattr(p, "date", "") or getattr(p, "time", "") for p in prices]
                    closes = [getattr(p, "close", 0) for p in prices]
                    prices_dict[ticker] = pd.Series(closes, index=pd.to_datetime(dates))

        if not prices_dict:
            raise HTTPException(status_code=404, detail="No price data found")

        portfolio_df = pd.DataFrame(prices_dict)
        returns = portfolio_df.pct_change().dropna()
        weights = pd.Series([1.0 / len(request.tickers)] * len(request.tickers), index=request.tickers)

        from v2.risk.manager import (
            tail_risk_metrics, stress_test, drawdown_control,
            volatility_position_sizing,
        )

        portfolio_values = portfolio_df.sum(axis=1)
        drawdown = drawdown_control(portfolio_values, max_drawdown=0.20)

        asset_vols = returns.std() * np.sqrt(252)
        vol_sizing = volatility_position_sizing(0.15, asset_vols)

        portfolio_returns = returns.dot(weights)
        tail = tail_risk_metrics(portfolio_returns)

        stress = stress_test(returns, weights=weights)

        result = {
            "portfolio_value": float(portfolio_values.iloc[-1]) if len(portfolio_values) > 0 else 0,
            "total_return": float(portfolio_values.iloc[-1] / portfolio_values.iloc[0] - 1) if len(portfolio_values) > 1 else 0,
            "volatility": {
                t: float(v) for t, v in zip(request.tickers, asset_vols)
            },
            "drawdown": {
                "current": float(drawdown.get("current_drawdown", 0)),
                "in_drawdown": drawdown.get("in_drawdown", False),
                "max_drawdown": float(drawdown.get("max_drawdown", 0)),
                "scale_factor": float(drawdown.get("scale_factor", 1.0)),
            },
            "tail_risk": {
                "var_95": float(tail.get("var_95", 0)),
                "cvar_95": float(tail.get("cvar_95", 0)),
                "var_99": float(tail.get("var_99", 0)),
                "cvar_99": float(tail.get("cvar_99", 0)),
                "skewness": float(tail.get("skewness", 0)),
                "kurtosis": float(tail.get("kurtosis", 0)),
            },
            "stress_test": {
                "scenarios": {
                    k: {"impact": float(v.get("impact", 0)), "new_value": float(v.get("new_value", 0))}
                    for k, v in stress.items()
                } if stress else {},
            },
            "vol_sizing": {
                str(k): float(v) for k, v in vol_sizing.items()
            },
        }

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Risk analysis failed")
        raise HTTPException(status_code=500, detail=str(e))
