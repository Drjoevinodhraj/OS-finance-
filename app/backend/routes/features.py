"""Feature Studio API — technical indicators and feature engineering."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/features", tags=["features"])


class FeatureRequest(BaseModel):
    ticker: str
    start_date: str = "2024-01-01"
    end_date: str = ""


@router.post("/compute")
async def compute_features(request: FeatureRequest):
    """Compute technical indicators and features for a ticker."""
    try:
        import os
        from datetime import date
        import pandas as pd
        import numpy as np
        from v2.data.client import FDClient
        from v2.features import FeaturePipeline

        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        end = request.end_date or date.today().isoformat()

        with FDClient(api_key=api_key) as fd:
            prices = fd.get_prices(request.ticker, request.start_date, end)

        if not prices:
            raise HTTPException(status_code=404, detail="No price data found")

        df = pd.DataFrame([{
            "date": getattr(p, "date", "") or getattr(p, "time", ""),
            "close": getattr(p, "close", 0),
            "high": getattr(p, "high", 0),
            "low": getattr(p, "low", 0),
            "volume": getattr(p, "volume", 0),
            "open": getattr(p, "open", 0),
        } for p in prices])
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)

        pipeline = FeaturePipeline()
        pipeline.add_sma(window=20)
        pipeline.add_sma(window=50)
        pipeline.add_sma(window=200)
        pipeline.add_ema(window=12)
        pipeline.add_ema(window=26)
        pipeline.add_rsi(window=14)
        pipeline.add_macd()
        pipeline.add_bollinger(window=20)
        pipeline.add_atr(window=14)
        pipeline.add_stochastic(k_window=14, d_window=3)

        features_df = pipeline.compute(df)

        latest = features_df.iloc[-1].to_dict() if len(features_df) > 0 else {}
        latest_clean = {k: float(v) if isinstance(v, (np.floating, np.integer)) else v for k, v in latest.items()}
        if "date" in latest_clean:
            latest_clean["date"] = str(latest_clean["date"])

        columns = [c for c in features_df.columns if c not in ("date",)]
        summary = {}
        for col in columns:
            series = features_df[col].dropna()
            if len(series) > 0:
                summary[col] = {
                    "latest": float(series.iloc[-1]) if isinstance(series.iloc[-1], (np.floating, np.integer)) else series.iloc[-1],
                    "mean": float(series.mean()),
                    "min": float(series.min()),
                    "max": float(series.max()),
                }

        return {
            "ticker": request.ticker,
            "feature_count": len(columns),
            "latest": latest_clean,
            "summary": summary,
            "total_rows": len(features_df),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Feature computation failed")
        raise HTTPException(status_code=500, detail=str(e))
