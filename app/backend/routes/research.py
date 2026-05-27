"""Research Suite API — direct multi-agent research pipeline."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.backend.database import get_db
from app.backend.services.api_key_service import ApiKeyService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/research", tags=["research"])


class ResearchRequest(BaseModel):
    ticker: str
    model_name: str = "gpt-4o"
    model_provider: str = "OpenAI"


@router.post("/run")
async def run_research(request: ResearchRequest, db: Session = Depends(get_db)):
    """Run 5 research analysts on a ticker and return consolidated signals."""
    try:
        api_key_service = ApiKeyService(db)
        api_keys = api_key_service.get_api_keys_dict()

        from src.utils.analysts import ANALYST_CONFIG

        analyst_ids = [
            "sentiment_analyst",
            "fundamentals_analyst",
            "technical_analyst",
            "valuation_analyst",
            "news_sentiment_analyst",
        ]

        portfolio = {
            "cash": 100_000,
            "positions": {},
            "realized_gains": [],
            "unrealized_gains": {},
            "margin_requirement": 0.0,
        }

        results = {}
        for aid in analyst_ids:
            config = ANALYST_CONFIG.get(aid, {})
            agent_func = config.get("agent_func")
            if not agent_func:
                logger.warning("No agent_func for %s", aid)
                continue

            suffix = uuid.uuid4().hex[:6]
            unique_id = f"{aid}_{suffix}"

            from app.backend.services.agent_service import create_agent_function
            agent_fn = create_agent_function(agent_func, unique_id)

            state = {
                "messages": [],
                "data": {
                    "tickers": [request.ticker],
                    "portfolio": portfolio,
                    "start_date": None,
                    "end_date": None,
                    "analyst_signals": {},
                },
                "metadata": {
                    "show_reasoning": True,
                    "model_name": request.model_name,
                    "model_provider": request.model_provider,
                    "request": type("Req", (), {"api_keys": api_keys})(),
                },
            }

            try:
                result = agent_fn(state)
                messages = result.get("messages", [])
                signal_text = messages[-1].content if messages else ""

                results[aid] = {
                    "signal": extract_signal(signal_text),
                    "confidence": extract_confidence(signal_text),
                    "reasoning": signal_text[:500] if signal_text else "No analysis generated.",
                    "label": config.get("display_name", aid),
                }
                portfolio = result.get("data", {}).get("portfolio", portfolio)
            except Exception as e:
                logger.exception("Analyst %s failed", aid)
                results[aid] = {
                    "signal": "neutral",
                    "confidence": 0.0,
                    "reasoning": f"Analysis unavailable: {e!s}",
                    "label": config.get("display_name", aid),
                }

        return {"ticker": request.ticker, "status": "complete", "analysts": results}

    except Exception as e:
        logger.exception("Research pipeline failed")
        raise HTTPException(status_code=500, detail=str(e))


def extract_signal(text: str) -> str:
    t = text.lower()
    if any(w in t for w in ["bullish", "buy", "outperform", "positive"]):
        return "bullish"
    if any(w in t for w in ["bearish", "sell", "underperform", "negative"]):
        return "bearish"
    return "neutral"


def extract_confidence(text: str) -> float:
    import re
    matches = re.findall(r"confidence[:\s]*(\d+\.?\d*)", text.lower())
    if matches:
        v = float(matches[-1])
        return min(v / 100.0 if v > 1 else v, 1.0)
    matches = re.findall(r"(\d+)%", text)
    if matches:
        return min(int(matches[-1]) / 100.0, 1.0)
    return 0.5
