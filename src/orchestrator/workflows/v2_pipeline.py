from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.orchestrator.core.step import PythonStep
from src.orchestrator.core.workflow import Workflow

_V2_AVAILABLE = False
try:
    from v2.features import FeaturePipeline, sma, ema, rsi
    from v2.validation import combinatorial_purged_cross_validation
    _V2_AVAILABLE = True
except ImportError:
    pass


def _compute_features(data: dict[str, Any]) -> dict[str, Any]:
    prices = data.get("prices", [])
    if not prices:
        return {"error": "no price data provided"}
    close = pd.Series(prices, name="close")
    high = pd.Series(data.get("high", prices), name="high")
    low = pd.Series(data.get("low", prices), name="low")
    df = pd.DataFrame({"close": close, "high": high, "low": low})

    pipeline = FeaturePipeline()
    pipeline.add_sma(20)
    pipeline.add_ema(20)
    pipeline.add_rsi(14)
    pipeline.add_macd()
    pipeline.add_bollinger()
    pipeline.add_atr(14)
    pipeline.add_stochastic()
    features = pipeline.compute(df)

    return {
        "status": "ok",
        "feature_count": len(features.columns),
        "feature_names": list(features.columns),
        "feature_values": features.tail(5).to_dict(orient="records"),
    }


def _run_cross_validation(data: dict[str, Any]) -> dict[str, Any]:
    returns = data.get("returns", [])
    if not returns or len(returns) < 50:
        return {"error": "at least 50 return values required for CPCV"}
    returns_series = pd.Series(returns, name="returns")

    def dummy_strategy(train: pd.Series) -> pd.Series:
        signal = train.rolling(20).mean()
        direction = signal.diff().apply(lambda x: 1.0 if x > 0 else -1.0 if x < 0 else 0.0)
        return direction.fillna(0.0)

    result = combinatorial_purged_cross_validation(
        returns=returns_series,
        strategy_fn=dummy_strategy,
        n_groups=data.get("n_groups", 16),
        n_test_groups=data.get("n_test_groups", 6),
        seed=data.get("seed", 42),
    )
    return result


def _compute_stats(data: dict[str, Any]) -> dict[str, Any]:
    values = data.get("values", [])
    if not values:
        return {"error": "no values provided"}
    arr = np.array(values)
    return {
        "status": "ok",
        "n": len(arr),
        "mean": float(np.mean(arr)),
        "std": float(np.std(arr, ddof=1)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "median": float(np.median(arr)),
        "q1": float(np.percentile(arr, 25)),
        "q3": float(np.percentile(arr, 75)),
        "skewness": float(pd.Series(arr).skew()),
        "kurtosis": float(pd.Series(arr).kurt()),
    }


def create_v2_feature_engineering_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="v2 Feature Engineering")
    wf.add_step(
        PythonStep(
            step_id="compute-features",
            description="Compute technical indicators and fundamental features using v2 pipeline",
            fn=_compute_features if _V2_AVAILABLE else (lambda d: {"status": "unavailable"}),
        )
    )
    return wf


def create_v2_cross_validation_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="v2 Cross Validation")
    wf.add_step(
        PythonStep(
            step_id="run-cpcv",
            description="Run Combinatorial Purged Cross-Validation using v2 validation module",
            fn=_run_cross_validation if _V2_AVAILABLE else (lambda d: {"status": "unavailable"}),
        )
    )
    return wf


def create_v2_stats_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="v2 Descriptive Statistics")
    wf.add_step(
        PythonStep(
            step_id="compute-stats",
            description="Compute descriptive statistics using v2 pipeline",
            fn=_compute_stats,
        )
    )
    return wf


def create_v2_full_pipeline_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="v2 Full Pipeline")
    wf.add_steps(
        PythonStep(
            step_id="compute-features",
            description="Compute v2 features (technical indicators + earnings surprise)",
            fn=_compute_features if _V2_AVAILABLE else (lambda d: {"status": "unavailable"}),
        ),
        PythonStep(
            step_id="run-cpcv",
            description="Run CPCV validation on strategy",
            fn=_run_cross_validation if _V2_AVAILABLE else (lambda d: {"status": "unavailable"}),
        ),
        PythonStep(
            step_id="compute-stats",
            description="Compute descriptive statistics",
            fn=_compute_stats,
        ),
    )
    return wf
