"""Earnings Calendar API — historical earnings data with AI surprise predictions."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/earnings", tags=["earnings"])

TRACKED = ["AAPL", "MSFT", "GOOG", "AMZN", "NVDA", "META", "TSLA", "JPM", "V", "WMT"]


class EarningsResponse(BaseModel):
    ticker: str
    report_period: str
    fiscal_period: str | None = None
    filing_date: str
    currency: str | None = None
    revenue: float | None = None
    estimated_revenue: float | None = None
    revenue_surprise: str | None = None
    eps: float | None = None
    estimated_eps: float | None = None
    eps_surprise: str | None = None
    eps_surprise_pct: float | None = None
    finsent_score: float | None = None
    ai_prediction: str | None = None
    ai_confidence: float | None = None


@router.get("/calendar")
async def earnings_calendar():
    """Fetch latest earnings for all tracked tickers with AI predictions."""
    try:
        from v2.data.client import FDClient

        results: list[dict[str, Any]] = []
        with FDClient() as fd:
            for ticker in TRACKED:
                try:
                    earnings = fd.get_earnings(ticker)
                    if earnings is None:
                        continue

                    if earnings.quarterly:
                        data = earnings.quarterly
                        fiscal = earnings.fiscal_period or f"Q? {earnings.report_period[:4]}"
                    elif earnings.annual:
                        data = earnings.annual
                        fiscal = f"FY {earnings.report_period[:4]}"
                    else:
                        continue

                    eps_surprise_pct = _surprise_pct(data.earnings_per_share, data.estimated_earnings_per_share)
                    finsent = _calc_finsent(data, eps_surprise_pct)

                    record = EarningsResponse(
                        ticker=ticker,
                        report_period=earnings.report_period,
                        fiscal_period=fiscal,
                        filing_date=earnings.report_period,
                        currency=earnings.currency,
                        revenue=data.revenue,
                        estimated_revenue=data.estimated_revenue,
                        revenue_surprise=data.revenue_surprise,
                        eps=data.earnings_per_share,
                        estimated_eps=data.estimated_earnings_per_share,
                        eps_surprise=data.eps_surprise,
                        eps_surprise_pct=eps_surprise_pct,
                        finsent_score=finsent,
                    ).model_dump()
                    results.append(record)
                except Exception as e:
                    logger.warning("Failed to fetch earnings for %s: %s", ticker, e)

        # Run AI predictions via Ollama
        try:
            ai_results = await _run_ai_predictions([r["ticker"] for r in results], results)
            for r in results:
                if r["ticker"] in ai_results:
                    r["ai_prediction"] = ai_results[r["ticker"]]["prediction"]
                    r["ai_confidence"] = ai_results[r["ticker"]]["confidence"]
        except Exception as e:
            logger.warning("AI predictions failed: %s", e)

        return {"status": "ok", "count": len(results), "results": results}

    except Exception as e:
        logger.exception("Earnings calendar failed")
        raise HTTPException(status_code=500, detail=str(e))


async def _run_ai_predictions(tickers: list[str], earnings_data: list[dict]) -> dict[str, dict]:
    """Use Ollama to predict next earnings surprise based on past data."""
    import httpx

    predictions: dict[str, dict] = {}

    for ticker in tickers:
        data = next((e for e in earnings_data if e["ticker"] == ticker), None)
        if not data:
            continue

        prompt = f"""You are a financial analyst predicting earnings outcomes.
Given the following data for {ticker}, predict if they will BEAT, MISS, or MEET EPS estimates next quarter.

Current quarter data:
- EPS: {data.get("eps", "N/A")}
- Estimated EPS: {data.get("estimated_eps", "N/A")}
- EPS Surprise: {data.get("eps_surprise", "N/A")}
- Surprise %: {data.get("eps_surprise_pct", "N/A")}
- Revenue Surprise: {data.get("revenue_surprise", "N/A")}

Respond with ONLY a JSON object: {{"prediction": "BEAT"|"MISS"|"MEET", "confidence": 0.0-1.0}}"""

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    "http://localhost:11434/api/generate",
                    json={"model": "qwen3-coder", "prompt": prompt, "stream": False},
                )
                if resp.status_code == 200:
                    text = resp.json().get("response", "")
                    parsed = json.loads(text)
                    predictions[ticker] = parsed
        except Exception as e:
            logger.warning("AI prediction for %s failed: %s", ticker, e)

    return predictions


def _surprise_pct(actual: float | None, estimated: float | None) -> float | None:
    if actual is not None and estimated and estimated != 0:
        return round((actual - estimated) / abs(estimated) * 100, 2)
    return None


def _calc_finsent(data: Any, eps_surprise_pct: float | None) -> float:
    """Compute a FinSent score 0-100 from earnings data."""
    score = 50.0
    if eps_surprise_pct is not None:
        score += max(-30, min(30, eps_surprise_pct * 2))
    if data.revenue_surprise == "BEAT":
        score += 10
    elif data.revenue_surprise == "MISS":
        score -= 10
    if data.revenue and data.estimated_revenue and data.estimated_revenue > 0:
        rev_surprise = (data.revenue - data.estimated_revenue) / data.estimated_revenue * 100
        score += max(-10, min(10, rev_surprise))
    if data.net_income and data.net_income > 0:
        score += 5
    if data.free_cash_flow and data.free_cash_flow > 0:
        score += 5
    return max(0, min(100, round(score, 1)))
