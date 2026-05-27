"""ML Trainer API — train/predict with ML models."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/ml", tags=["ml"])


class TrainRequest(BaseModel):
    model_type: str = "linear"  # linear, arima, rf
    X: list[list[float]]
    y: list[float]
    params: dict[str, Any] = {}


class PredictRequest(BaseModel):
    X: list[list[float]]


MODELS: dict[str, Any] = {}


@router.post("/train")
async def train_model(request: TrainRequest):
    """Train an ML model."""
    try:
        from src.orchestrator.core.ml_step import LinearRegression, ARIMAModel, RandomForest

        model_id = f"model_{len(MODELS)}"
        if request.model_type == "linear":
            model = LinearRegression()
        elif request.model_type == "arima":
            order = tuple(request.params.get("order", [5, 1, 0]))
            model = ARIMAModel(order=order)
        elif request.model_type == "rf":
            model = RandomForest(
                n_estimators=request.params.get("n_estimators", 10),
                max_depth=request.params.get("max_depth", 3),
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unknown model: {request.model_type}")

        if request.model_type == "arima":
            model.fit(request.X, [request.y])
        else:
            model.fit(request.X, request.y)

        MODELS[model_id] = model
        return {"model_id": model_id, "model_type": request.model_type, "status": "trained"}
    except Exception as e:
        logger.exception("ML training failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/predict/{model_id}")
async def predict_model(model_id: str, request: PredictRequest):
    """Make predictions with a trained model."""
    if model_id not in MODELS:
        raise HTTPException(status_code=404, detail="Model not found")
    try:
        model = MODELS[model_id]
        predictions = model.predict(request.X)
        return {"model_id": model_id, "predictions": predictions}
    except Exception as e:
        logger.exception("ML prediction failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models")
async def list_models():
    """List trained models."""
    return {
        "models": [
            {"model_id": k, "model_type": type(v).__name__}
            for k, v in MODELS.items()
        ],
        "count": len(MODELS),
    }
