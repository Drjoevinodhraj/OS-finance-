from __future__ import annotations

from src.orchestrator.core.ml_step import MLStep, LinearRegression, SimpleRegressor, MovingAverageModel, ModelRegistry

_ML_AVAILABLE = True
from src.orchestrator.core.step import PythonStep, AgentStep
from src.orchestrator.core.workflow import Workflow


def create_train_linear_workflow(workflow_id: str | None = None) -> Workflow:
    def extract_features(data: dict) -> list[list[float]]:
        return [[v] for v in data.get("X", [])]

    def extract_target(data: dict) -> list[float]:
        return data.get("y", [])

    wf = Workflow(workflow_id=workflow_id, name="Train Linear Regression")
    wf.add_step(
        MLStep(
            step_id="train-linreg",
            description="Train a linear regression model",
            model_name="linreg_model",
            mode="train",
            model_cls=LinearRegression,
            feature_fn=extract_features,
            target_fn=extract_target,
        )
    )
    return wf


def create_predict_workflow(workflow_id: str | None = None) -> Workflow:
    def extract_predict(data: dict) -> list[list[float]]:
        return [[v] for v in data.get("X_pred", [])]

    wf = Workflow(workflow_id=workflow_id, name="Predict with Trained Model")
    wf.add_step(
        MLStep(
            step_id="predict",
            description="Generate predictions from trained model",
            model_name="linreg_model",
            mode="predict",
            predict_fn=extract_predict,
            output_key="predictions",
        )
    )
    return wf


def create_full_ml_workflow(workflow_id: str | None = None) -> Workflow:
    def extract_features(data: dict) -> list[list[float]]:
        return data.get("X", [[v] for v in data.get("values", [])])

    def extract_target(data: dict) -> list[float]:
        return data.get("y", data.get("targets", []))

    def extract_predict(data: dict) -> list[list[float]]:
        return data.get("X_pred", data.get("X", [[v] for v in range(5)]))

    wf = Workflow(workflow_id=workflow_id, name="Full ML Workflow")
    wf.add_steps(
        MLStep(
            step_id="train",
            description="Train model on input data",
            model_name="ml_model",
            mode="train",
            model_cls=SimpleRegressor,
            feature_fn=extract_features,
            target_fn=extract_target,
        ),
        MLStep(
            step_id="predict",
            description="Predict using trained model",
            model_name="ml_model",
            mode="predict",
            predict_fn=extract_predict,
            output_key="predictions",
        ),
        PythonStep(
            step_id="summary",
            description="Summarize ML results",
            fn=lambda data: _summarize_ml(data),
        ),
    )
    return wf


def create_ma_forecast_workflow(workflow_id: str | None = None) -> Workflow:
    def extract_features(data: dict) -> list[list[float]]:
        vals = data.get("prices", data.get("values", []))
        return [[v] for v in vals]

    def extract_target(data: dict) -> list[float]:
        return data.get("prices", data.get("values", []))

    wf = Workflow(workflow_id=workflow_id, name="Moving Average Forecast")
    wf.add_steps(
        MLStep(
            step_id="train-ma",
            description="Fit moving average to historical prices",
            model_name="ma_forecast",
            mode="train",
            model_cls=MovingAverageModel,
            model_params={"window": 20},
            feature_fn=extract_features,
            target_fn=extract_target,
        ),
        MLStep(
            step_id="predict-ma",
            description="Forecast next period",
            model_name="ma_forecast",
            mode="predict",
            predict_fn=lambda data: [[0.0]],
            output_key="forecast",
        ),
    )
    return wf


def _summarize_ml(data: dict) -> dict:
    results = data.get("step_results", {})
    train = results.get("train", {})
    pred = results.get("predict", {})

    lines = ["# ML Workflow Summary", ""]
    lines.append(f"## Training")
    lines.append(f"- Model: {train.get('model_name', 'N/A')}")
    lines.append(f"- Type: {train.get('model_type', 'N/A')}")
    lines.append(f"- Samples: {train.get('samples', 0)}")
    lines.append(f"- Status: {train.get('status', 'N/A')}")
    lines.append("")
    lines.append(f"## Prediction")
    predictions = pred.get("predictions", [])
    lines.append(f"- Predictions: {predictions}")
    lines.append(f"- Count: {pred.get('count', 0)}")
    lines.append(f"- Status: {pred.get('status', 'N/A')}")

    return {
        "status": "ok",
        "report": "\n".join(lines),
        "model_name": train.get("model_name"),
        "samples": train.get("samples", 0),
        "predictions": predictions,
    }
