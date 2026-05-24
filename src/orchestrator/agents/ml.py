from __future__ import annotations

from typing import Any

from src.orchestrator.core.ml_step import (
    LinearRegression,
    SimpleRegressor,
    MovingAverageModel,
    ModelRegistry,
)


def train_model_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    model_name = input_data.get("model_name", "default_model")
    model_type = input_data.get("model_type", "linear")
    X = input_data.get("X", [])
    y = input_data.get("y", [])

    if not X or not y:
        return {"status": "error", "error": "X and y required"}

    cls_map = {"linear": LinearRegression, "simple": SimpleRegressor, "ma": MovingAverageModel}
    model_cls = cls_map.get(model_type, LinearRegression)
    params = input_data.get("model_params", {})

    model = model_cls(**params)
    model.fit(X, y)
    registry = ModelRegistry.get_instance()
    registry.register(model_name, model, {
        "trained_at": __import__("datetime").datetime.utcnow().isoformat(),
        "model_type": model_type,
        "samples": len(X),
    })

    return {
        "status": "ok",
        "model_name": model_name,
        "model_type": model_type,
        "samples": len(X),
    }


def predict_model_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    model_name = input_data.get("model_name", "default_model")
    X_pred = input_data.get("X_pred", input_data.get("X", []))

    registry = ModelRegistry.get_instance()
    model = registry.get(model_name)
    if not model:
        return {"status": "error", "error": f"Model '{model_name}' not found"}

    predictions = model.predict(X_pred)
    return {
        "status": "ok",
        "model_name": model_name,
        "predictions": predictions,
        "count": len(predictions),
    }


def list_models_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    registry = ModelRegistry.get_instance()
    models = registry.list()
    return {
        "status": "ok",
        "models": models,
        "count": len(models),
    }


ALL_AGENTS = {
    "train-model": train_model_agent,
    "predict-model": predict_model_agent,
    "list-models": list_models_agent,
}
