"""Insider Trades API — pattern detection on insider transactions."""

from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/insider-trades", tags=["insider-trades"])


class InsiderTradeResponse(BaseModel):
    ticker: str
    insider_name: str
    title: str
    transaction_type: str
    shares: float
    price: float
    value: float
    filing_date: str
    holding_percent: float | None = None
    signal: str | None = None


class InsiderAnalysisResponse(BaseModel):
    ticker: str
    total_trades: int
    buy_trades: int
    sell_trades: int
    net_sentiment: str
    notable_trades: list[dict]
    analysis: str | None = None


TRACKED = ["AAPL", "MSFT", "GOOG", "AMZN", "NVDA", "META", "TSLA", "JPM", "V", "WMT"]


@router.get("/{ticker}")
async def get_insider_trades(ticker: str, limit: int = 20):
    """Fetch insider trades for a ticker."""
    try:
        from datetime import date
        from src.tools.api import get_insider_trades as fetch_insider_trades
        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        today = date.today().isoformat()
        trades = fetch_insider_trades(ticker, today, api_key=api_key)
        results = []
        for t in (trades or [])[:limit]:
            signal = "bullish" if getattr(t, "transaction_type", "") in ("BUY", "PURCHASE") else "bearish" if getattr(t, "transaction_type", "") in ("SELL", "SALE") else "neutral"
            results.append({
                "ticker": ticker,
                "insider_name": getattr(t, "insider_name", "Unknown"),
                "title": getattr(t, "title", ""),
                "transaction_type": getattr(t, "transaction_type", ""),
                "shares": getattr(t, "shares", 0),
                "price": getattr(t, "price", 0),
                "value": getattr(t, "value", 0),
                "filing_date": str(getattr(t, "filing_date", "")),
                "holding_percent": getattr(t, "holding_percent", None),
                "signal": signal,
            })
        return {"ticker": ticker, "count": len(results), "trades": results}
    except Exception as e:
        logger.exception("Insider trades failed for %s", ticker)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{ticker}/analysis")
async def analyze_insider_trades(ticker: str):
    """Analyze insider trading patterns for a ticker."""
    try:
        from datetime import date
        from src.tools.api import get_insider_trades as fetch_insider_trades
        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        today = date.today().isoformat()
        trades = fetch_insider_trades(ticker, today, api_key=api_key) or []
        buy_trades = sum(1 for t in trades if getattr(t, "transaction_type", "").upper() in ("BUY", "PURCHASE"))
        sell_trades = sum(1 for t in trades if getattr(t, "transaction_type", "").upper() in ("SELL", "SALE"))
        total = len(trades)
        buy_ratio = buy_trades / max(total, 1)
        if buy_ratio > 0.6:
            net_sentiment = "bullish"
        elif buy_ratio < 0.3:
            net_sentiment = "bearish"
        else:
            net_sentiment = "neutral"
        notable = sorted(
            [{
                "insider_name": getattr(t, "insider_name", ""),
                "title": getattr(t, "title", ""),
                "transaction_type": getattr(t, "transaction_type", ""),
                "value": getattr(t, "value", 0),
                "shares": getattr(t, "shares", 0),
            } for t in trades if getattr(t, "value", 0) and abs(getattr(t, "value", 0)) > 100000],
            key=lambda x: abs(x["value"]), reverse=True
        )[:5]
        analysis = (
            f"Insider sentiment for {ticker} is {net_sentiment.upper()} ({buy_trades}B/{sell_trades}S). "
            f"Notable insider activity includes {len(notable)} large transactions over ${'{:,}'.format(100000)}."
        ) if total > 0 else "No insider trading data available."
        return InsiderAnalysisResponse(
            ticker=ticker, total_trades=total, buy_trades=buy_trades,
            sell_trades=sell_trades, net_sentiment=net_sentiment,
            notable_trades=notable, analysis=analysis
        )
    except Exception as e:
        logger.exception("Insider analysis failed for %s", ticker)
        raise HTTPException(status_code=500, detail=str(e))
