"""Signal Lab API — Momentum, Value, Quality signals."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/signals", tags=["signals"])


class SignalRequest(BaseModel):
    ticker: str
    end_date: str = ""


@router.post("/compute")
async def compute_signals(request: SignalRequest):
    """Compute all signals for a ticker."""
    try:
        import os
        from datetime import date
        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        end = request.end_date or date.today().isoformat()

        results = {}

        from v2.signals.momentum import MomentumSignal, MeanReversionSignal, TrendStrengthSignal
        from v2.signals.value import ValueSignal
        from v2.signals.quality import QualitySignal

        signals = [
            ("momentum", MomentumSignal()),
            ("mean_reversion", MeanReversionSignal()),
            ("trend_strength", TrendStrengthSignal()),
            ("value", ValueSignal()),
            ("quality", QualitySignal()),
        ]

        for name, sig in signals:
            try:
                result = sig.compute(request.ticker, end, api_key=api_key)
                results[name] = {
                    "signal": result.signal,
                    "value": result.value,
                    "metadata": result.metadata,
                }
            except Exception as e:
                logger.warning("Signal %s failed for %s: %s", name, request.ticker, e)
                results[name] = {"signal": "neutral", "value": 0.0, "error": str(e)}

        return {"ticker": request.ticker, "end_date": end, "signals": results}
    except Exception as e:
        logger.exception("Signal computation failed")
        raise HTTPException(status_code=500, detail=str(e))
