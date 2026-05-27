"""Event Study API — CAR analysis around earnings events."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/event-study", tags=["event-study"])


class EventStudyRequest(BaseModel):
    tickers: list[str]
    earnings_limit: int = 8


@router.post("/run")
async def run_event_study(request: EventStudyRequest):
    """Run event study to compute CARs around earnings events."""
    try:
        from v2.event_study import compute_car
        from v2.data.client import FDClient

        with FDClient() as fd:
            result = compute_car(request.tickers, fd, earnings_limit=request.earnings_limit)

        return {
            "status": "ok",
            "tickers": request.tickers,
            "aggregate": result.aggregate.model_dump() if result.aggregate else None,
            "events": [e.model_dump() for e in result.events[:50]],
        }
    except Exception as e:
        logger.exception("Event study failed")
        raise HTTPException(status_code=500, detail=str(e))
