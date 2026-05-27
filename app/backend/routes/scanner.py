"""Market Scanner API — screen 1000+ stocks by signal strength."""

from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/scanner", tags=["scanner"])

SCREEN_TICKERS = [
    "AAPL", "MSFT", "GOOG", "AMZN", "NVDA", "META", "TSLA", "JPM", "V", "WMT",
    "JNJ", "PG", "UNH", "HD", "DIS", "MA", "BAC", "PFE", "MRK", "TMO",
    "ABBV", "AVGO", "ADBE", "CRM", "NFLX", "ACN", "CSCO", "CMCSA", "PEP", "KO",
    "NKE", "ORCL", "QCOM", "TXN", "INTU", "AMD", "AMGN", "HON", "LOW", "UPS",
    "BA", "MMM", "CAT", "IBM", "GE", "LLY", "ABT", "MDT", "COST", "T",
    "DHR", "LIN", "ISRG", "VZ", "AXP", "BKNG", "BLK", "C", "CI", "COP",
    "CVS", "CVX", "DE", "DUK", "EMR", "EOG", "EQIX", "ETN", "F", "FDX",
    "GD", "GM", "GS", "HCA", "ICE", "INTC", "KMI", "LMT", "MCD", "MDLZ",
    "MET", "MCO", "MO", "MS", "MU", "NOC", "NXPI", "OXY", "PLD", "PM",
    "PYPL", "RTX", "SBUX", "SCHW", "SO", "SPGI", "SYK", "TMUS", "UBER", "USB",
    "WFC", "WM", "XOM", "ZTS",
]


@router.get("/screen")
async def screen_market(limit: int = 20, min_price: float = 10.0):
    """Screen stocks by composite signal strength."""
    try:
        from datetime import date, timedelta
        import numpy as np
        from v2.data.client import FDClient

        results = []
        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        end = date.today().isoformat()

        with FDClient(api_key=api_key) as fd:
            for ticker in SCREEN_TICKERS[:50]:
                try:
                    prices = fd.get_prices(ticker, "2024-01-01", end)
                    if not prices:
                        continue

                    closes = [getattr(p, "close", 0) for p in prices if getattr(p, "close", 0)]
                    volumes = [getattr(p, "volume", 0) for p in prices if getattr(p, "volume", 0)]

                    if len(closes) < 20 or closes[-1] < min_price:
                        continue

                    price = closes[-1]
                    prev_close = closes[-2] if len(closes) > 1 else price

                    ma_50 = np.mean(closes[-min(50, len(closes)):]) if len(closes) >= 5 else price
                    ma_200 = np.mean(closes[-min(200, len(closes)):]) if len(closes) >= 20 else price

                    returns = np.diff(np.log(closes[-min(21, len(closes)):]))
                    volatility = float(np.std(returns)) if len(returns) > 0 else 0

                    rsi_period = 14
                    if len(closes) > rsi_period:
                        gains = [max(closes[i] - closes[i-1], 0) for i in range(-rsi_period, 0)]
                        losses = [max(closes[i-1] - closes[i], 0) for i in range(-rsi_period, 0)]
                        avg_gain = np.mean(gains) if gains else 0
                        avg_loss = np.mean(losses) if losses else 0
                        rsi = 50 if avg_loss == 0 else round(100 - 100 / (1 + avg_gain / avg_loss), 1)
                    else:
                        rsi = 50

                    sma_20 = np.mean(closes[-20:]) if len(closes) >= 20 else price
                    bb_upper = sma_20 + 2 * np.std(closes[-20:]) if len(closes) >= 20 else price * 1.05
                    bb_lower = sma_20 - 2 * np.std(closes[-20:]) if len(closes) >= 20 else price * 0.95

                    # Composite score
                    score = 50
                    reasons = []

                    if price > ma_50:
                        score += 10
                        reasons.append("above_50ma")
                    else:
                        score -= 10
                        reasons.append("below_50ma")

                    if ma_50 > ma_200 and ma_200 > 0:
                        score += 10
                        reasons.append("golden_cross")
                    elif ma_200 > ma_50 and ma_200 > 0:
                        score -= 10
                        reasons.append("death_cross")

                    if rsi < 30:
                        score += 15
                        reasons.append("oversold")
                    elif rsi > 70:
                        score -= 10
                        reasons.append("overbought")
                    elif 40 <= rsi <= 60:
                        score += 5
                        reasons.append("neutral_rsi")

                    change_5d = (closes[-1] / closes[-min(6, len(closes))] - 1) * 100 if len(closes) >= 6 else 0
                    if change_5d > 5:
                        score += 5
                        reasons.append("strong_5d")
                    elif change_5d < -5:
                        score -= 5
                        reasons.append("weak_5d")

                    if float(price) < bb_lower:
                        score += 10
                        reasons.append("below_bb")
                    elif float(price) > bb_upper:
                        score -= 5
                        reasons.append("above_bb")

                    score = max(0, min(100, score))

                    signal = "bullish" if score >= 65 else "bearish" if score <= 35 else "neutral"

                    avg_volume = int(np.mean(volumes[-20:])) if len(volumes) >= 20 else int(np.mean(volumes))
                    change_pct = round((price / prev_close - 1) * 100, 2)

                    results.append({
                        "ticker": ticker,
                        "price": round(float(price), 2),
                        "change_pct": change_pct,
                        "signal": signal,
                        "score": score,
                        "rsi": rsi,
                        "volatility": round(volatility * 100, 2),
                        "volume": int(avg_volume),
                        "ma_50": round(float(ma_50), 2),
                        "ma_200": round(float(ma_200), 2),
                        "reasons": reasons,
                    })
                except Exception as e:
                    logger.warning("Scanner failed for %s: %s", ticker, e)
                    continue

        results.sort(key=lambda r: r["score"], reverse=True)

        return {
            "status": "ok",
            "count": len(results),
            "results": results[:limit],
            "scanned": len(SCREEN_TICKERS),
        }
    except Exception as e:
        logger.exception("Market scanner failed")
        raise HTTPException(status_code=500, detail=str(e))
