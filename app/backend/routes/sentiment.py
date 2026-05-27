"""FinLLM Sentiment API — standalone financial sentiment analysis."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/sentiment", tags=["sentiment"])


class SentimentRequest(BaseModel):
    text: str
    model_provider: str = "anthropic"


@router.post("/analyze")
async def analyze_sentiment(request: SentimentRequest):
    """Analyze financial text sentiment using AI."""
    try:
        from src.llm.models import get_model
        from langchain_core.messages import HumanMessage

        model = get_model("claude-sonnet-4-20250514", request.model_provider)
        prompt = f"""Analyze the financial sentiment of the following text. 
Respond with ONLY a JSON object:
{{"sentiment": "bullish"|"bearish"|"neutral", "score": 0.0-1.0, "reasoning": "brief explanation"}}

Text: {request.text}"""
        response = model.invoke([HumanMessage(content=prompt)])
        content = response.content if hasattr(response, 'content') else str(response)
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            parsed = {"sentiment": "neutral", "score": 0.5, "reasoning": content[:200]}
        return parsed
    except Exception as e:
        logger.exception("Sentiment analysis failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/score/{ticker}")
async def ticker_sentiment_score(ticker: str):
    """Get aggregate sentiment score for a ticker from multiple sources."""
    try:
        from datetime import date
        from src.tools.api import get_company_news
        import os
        api_key = os.getenv("FINANCIAL_DATASETS_API_KEY", "")
        today = date.today().isoformat()
        news = get_company_news(ticker, today, api_key=api_key)
        if not news:
            return {"ticker": ticker, "score": 50.0, "source": "default", "articles_analyzed": 0}
        scores = []
        for article in (news or [])[:10]:
            title = getattr(article, "title", "") or ""
            text = getattr(article, "text", "") or ""
            content = (title + " " + text).lower()
            if any(w in content for w in ["beat", "surge", "growth", "profit", "upgrade", "positive"]):
                scores.append(70)
            elif any(w in content for w in ["miss", "decline", "loss", "downgrade", "negative", "risk"]):
                scores.append(30)
            else:
                scores.append(50)
        avg_score = sum(scores) / len(scores) if scores else 50.0
        return {"ticker": ticker, "score": round(avg_score, 1), "source": "news_sentiment", "articles_analyzed": len(scores)}
    except Exception as e:
        logger.exception("Sentiment score failed for %s", ticker)
        raise HTTPException(status_code=500, detail=str(e))
