"""Execution Simulator API — Almgren-Chriss market impact & trade scheduling."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/execution", tags=["execution"])


class ImpactRequest(BaseModel):
    ticker: str
    shares: float
    n_periods: int = 10
    risk_aversion: float = 1e-6


class ScheduleRequest(BaseModel):
    ticker: str
    shares: float
    n_periods: int = 10
    risk_aversion: float = 1e-6


@router.post("/impact")
async def compute_impact(request: ImpactRequest):
    """Compute market impact for a trade."""
    try:
        import os
        import numpy as np
        from v2.data.client import FDClient
        from v2.pipeline.execution import market_impact

        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        with FDClient(api_key=api_key) as fd:
            prices = fd.get_prices(request.ticker, "2024-06-01", "2025-06-01")

        if not prices:
            raise HTTPException(status_code=404, detail="No price data")

        closes = [getattr(p, "close", 0) for p in prices if getattr(p, "close", 0)]
        volumes = [getattr(p, "volume", 0) for p in prices if getattr(p, "volume", 0)]

        if not closes or not volumes:
            raise HTTPException(status_code=404, detail="Insufficient price/volume data")

        price = closes[-1]
        daily_volume = np.mean(volumes[-20:]) if len(volumes) >= 20 else np.mean(volumes)
        daily_vol = np.std(np.diff(np.log(closes[-min(60, len(closes)):]))) if len(closes) >= 2 else 0.02

        impact = market_impact(request.shares, price, daily_volume, daily_vol)
        return {
            "ticker": request.ticker,
            "price": price,
            "daily_volume": int(daily_volume),
            "daily_volatility": round(daily_vol * 100, 2),
            "trade_value": round(request.shares * price, 2),
            "impact": impact,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Market impact computation failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/schedule")
async def compute_schedule(request: ScheduleRequest):
    """Compute optimal execution schedule using Almgren-Chriss."""
    try:
        import os
        import numpy as np
        from v2.data.client import FDClient
        from v2.pipeline.execution import almgren_chriss

        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        with FDClient(api_key=api_key) as fd:
            prices = fd.get_prices(request.ticker, "2024-06-01", "2025-06-01")

        if not prices:
            raise HTTPException(status_code=404, detail="No price data")

        closes = [getattr(p, "close", 0) for p in prices if getattr(p, "close", 0)]
        volumes = [getattr(p, "volume", 0) for p in prices if getattr(p, "volume", 0)]

        if not closes or not volumes:
            raise HTTPException(status_code=404, detail="Insufficient data")

        price = closes[-1]
        daily_volume = np.mean(volumes[-20:]) if len(volumes) >= 20 else np.mean(volumes)
        daily_vol = np.std(np.diff(np.log(closes[-min(60, len(closes)):]))) if len(closes) >= 2 else 0.02

        schedule = almgren_chriss(
            request.shares, price, daily_volume, daily_vol,
            n_periods=request.n_periods, risk_aversion=request.risk_aversion,
        )
        return {
            "ticker": request.ticker,
            "price": price,
            "daily_volume": int(daily_volume),
            "daily_volatility": round(daily_vol * 100, 2),
            "total_shares": request.shares,
            "schedule": [
                {
                    "period": int(s.get("period", i)),
                    "shares": float(s.get("shares", 0)),
                    "fraction": float(s.get("fraction", 0)),
                    "price_impact": float(s.get("price_impact", 0)),
                }
                for i, s in enumerate(schedule.get("schedule", []))
            ],
            "total_cost": schedule.get("total_cost", 0),
            "avg_price_impact": schedule.get("avg_price_impact", 0),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Execution schedule failed")
        raise HTTPException(status_code=500, detail=str(e))
