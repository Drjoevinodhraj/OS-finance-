from __future__ import annotations

import json
import math
import os
import pickle
import random
import threading
from dataclasses import dataclass
from typing import Any, Callable

from src.orchestrator.core.step import PythonStep


class MLModel:
    def fit(self, X: list[list[float]], y: list[float]) -> None:
        raise NotImplementedError

    def predict(self, X: list[list[float]]) -> list[float]:
        raise NotImplementedError


class LinearRegression(MLModel):
    def __init__(self):
        self.coef_: list[float] = []
        self.intercept_: float = 0.0

    def fit(self, X: list[list[float]], y: list[float]) -> None:
        n = len(X)
        if n == 0:
            return
        m = len(X[0]) if n > 0 else 0
        x_mean = [sum(row[j] for row in X) / n for j in range(m)]
        y_mean = sum(y) / n
        num = [0.0] * m
        den = [0.0] * m
        for i in range(n):
            for j in range(m):
                num[j] += (X[i][j] - x_mean[j]) * (y[i] - y_mean)
                den[j] += (X[i][j] - x_mean[j]) ** 2
        self.coef_ = [num[j] / (den[j] + 1e-10) for j in range(m)]
        self.intercept_ = y_mean - sum(
            self.coef_[j] * x_mean[j] for j in range(m)
        )

    def predict(self, X: list[list[float]]) -> list[float]:
        return [
            self.intercept_ + sum(self.coef_[j] * row[j] for j in range(len(self.coef_)))
            for row in X
        ]


class MovingAverageModel(MLModel):
    def __init__(self, window: int = 20):
        self.window = window
        self.history: list[float] = []

    def fit(self, X: list[list[float]], y: list[float]) -> None:
        self.history = y[:]

    def predict(self, X: list[list[float]]) -> list[float]:
        if not self.history:
            return [0.0] * len(X)
        return [sum(self.history[-self.window:]) / min(len(self.history), self.window)] * len(X)


class SimpleRegressor(MLModel):
    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.w: list[float] = []
        self.b: float = 0.0

    def fit(self, X: list[list[float]], y: list[float]) -> None:
        n = len(X)
        m = len(X[0]) if n > 0 else 0
        self.w = [0.0] * m
        self.b = 0.0
        lr = 0.01
        for _ in range(100):
            dw = [0.0] * m
            db = 0.0
            for i in range(n):
                pred = self.b + sum(self.w[j] * X[i][j] for j in range(m))
                err = pred - y[i]
                for j in range(m):
                    dw[j] += err * X[i][j]
                db += err
            for j in range(m):
                dw[j] = dw[j] / n + (self.alpha / n) * self.w[j]
                self.w[j] -= lr * dw[j]
            self.b -= lr * db / n

    def predict(self, X: list[list[float]]) -> list[float]:
        return [
            self.b + sum(self.w[j] * row[j] for j in range(len(self.w)))
            for row in X
        ]


class ModelRegistry:
    _instance: ModelRegistry | None = None
    _lock = threading.Lock()

    def __init__(self):
        self._models: dict[str, MLModel] = {}
        self._metadata: dict[str, dict[str, Any]] = {}

    @classmethod
    def get_instance(cls) -> ModelRegistry:
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = ModelRegistry()
        return cls._instance

    def register(self, name: str, model: MLModel, metadata: dict | None = None) -> None:
        self._models[name] = model
        self._metadata[name] = metadata or {}

    def get(self, name: str) -> MLModel | None:
        return self._models.get(name)

    def list(self) -> list[str]:
        return list(self._models.keys())

    def save(self, name: str, path: str) -> None:
        model = self._models.get(name)
        if not model:
            raise KeyError(f"Unknown model: '{name}'")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump({"model": model, "metadata": self._metadata.get(name)}, f)

    def load(self, name: str, path: str) -> MLModel:
        with open(path, "rb") as f:
            data = pickle.load(f)
        self._models[name] = data["model"]
        self._metadata[name] = data.get("metadata", {})
        return data["model"]


class MLStep(PythonStep):
    def __init__(
        self,
        step_id: str,
        description: str,
        model_name: str,
        mode: str = "train",
        model_cls: type[MLModel] = LinearRegression,
        model_params: dict | None = None,
        feature_fn: Callable[[dict], list[list[float]]] | None = None,
        target_fn: Callable[[dict], list[float]] | None = None,
        predict_fn: Callable[[dict], list[list[float]]] | None = None,
        output_key: str = "predictions",
    ):
        super().__init__(
            step_id=step_id,
            description=description,
            fn=self._run,
            compensate_fn=self._compensate,
        )
        self.model_name = model_name
        self.mode = mode
        self.model_cls = model_cls
        self.model_params = model_params or {}
        self.feature_fn = feature_fn
        self.target_fn = target_fn
        self.predict_fn = predict_fn
        self.output_key = output_key

    def _run(self, data: dict[str, Any]) -> dict[str, Any]:
        registry = ModelRegistry.get_instance()
        model = registry.get(self.model_name)

        if self.mode == "train":
            X = self.feature_fn(data) if self.feature_fn else data.get("X", [])
            y = self.target_fn(data) if self.target_fn else data.get("y", [])
            if not X or not y:
                return {"status": "error", "error": f"No training data for '{self.model_name}'"}
            model = self.model_cls(**self.model_params) if model is None else model
            model.fit(X, y)
            registry.register(self.model_name, model, {"trained_at": __import__("datetime").datetime.utcnow().isoformat()})
            return {
                "status": "ok",
                "mode": "train",
                "model_name": self.model_name,
                "model_type": self.model_cls.__name__,
                "samples": len(X),
            }

        if self.mode == "predict":
            if model is None:
                return {"status": "error", "error": f"Model '{self.model_name}' not found — train first"}
            X_pred = self.predict_fn(data) if self.predict_fn else data.get("X_pred", data.get("X", []))
            if not X_pred:
                return {"status": "error", "error": "No prediction data"}
            preds = model.predict(X_pred)
            return {
                "status": "ok",
                "mode": "predict",
                "model_name": self.model_name,
                self.output_key: preds,
                "count": len(preds),
            }

        return {"status": "error", "error": f"Unknown mode: '{self.mode}'"}

    def _compensate(self, data: dict[str, Any]) -> None:
        if self.mode == "train":
            registry = ModelRegistry.get_instance()
            if registry.get(self.model_name):
                pass


class ARIMAModel(MLModel):
    """Pure-Python ARIMA(p,d,q) — differencing + AR + MA components."""

    def __init__(self, p: int = 1, d: int = 1, q: int = 1):
        self.p = p
        self.d = d
        self.q = q
        self.ar_coefs: list[float] = []
        self.ma_coefs: list[float] = []
        self.mean: float = 0.0
        self.residuals: list[float] = []

    def _diff(self, series: list[float], order: int = 1) -> list[float]:
        result = series[:]
        for _ in range(order):
            result = [result[i] - result[i - 1] for i in range(1, len(result))]
        return result

    def _invert_diff(self, series: list[float], original: list[float], order: int = 1) -> list[float]:
        result = series[:]
        for _ in range(order):
            last = original[-len(result) - 1] if len(original) > len(result) else 0
            result = [last + result[0]] + [result[i-1] + result[i] for i in range(1, len(result))]
        return result

    def fit(self, X: list[list[float]], y: list[float]) -> None:
        if not y or len(y) < self.p + self.q + 2:
            self.ar_coefs = [0.0] * self.p
            self.ma_coefs = [0.0] * self.q
            self.mean = y[-1] if y else 0.0
            return
        differenced = self._diff(y, self.d)
        n = len(differenced)
        if n < self.p + self.q + 1:
            self.mean = y[-1]
            return
        self.mean = sum(differenced) / n
        centered = [v - self.mean for v in differenced]
        self.residuals = centered[:]
        self.ar_coefs = [0.0] * self.p
        self.ma_coefs = [0.0] * self.q
        lr = 0.005
        for _ in range(200):
            total_err = 0.0
            for t in range(max(self.p, self.q), n):
                pred = 0.0
                for j in range(self.p):
                    if t - j - 1 >= 0:
                        pred += self.ar_coefs[j] * centered[t - j - 1]
                for j in range(self.q):
                    if t - j - 1 >= 0 and t - j - 1 < len(self.residuals):
                        pred += self.ma_coefs[j] * self.residuals[t - j - 1]
                err = centered[t] - pred
                for j in range(self.p):
                    if t - j - 1 >= 0:
                        self.ar_coefs[j] += lr * err * centered[t - j - 1]
                if t < len(self.residuals):
                    for j in range(self.q):
                        if t - j - 1 >= 0:
                            self.ma_coefs[j] += lr * err * self.residuals[t - j - 1]
                total_err += err * err
            if total_err / n < 1e-6:
                break
        self.residuals = [0.0] * n

    def predict(self, X: list[list[float]]) -> list[float]:
        if not self.ar_coefs and not self.ma_coefs:
            return [self.mean] * len(X)
        result: list[float] = []
        dummy = [self.mean] * max(self.p, self.q)
        residuals = [0.0] * max(self.q, 1)
        for _ in range(len(X)):
            pred = self.mean
            for j in range(self.p):
                idx = len(dummy) - j - 1
                if idx >= 0:
                    pred += self.ar_coefs[j] * (dummy[idx] - self.mean) if idx < len(dummy) else 0
            for j in range(self.q):
                idx = len(residuals) - j - 1
                if idx >= 0:
                    pred += self.ma_coefs[j] * residuals[idx] if idx < len(residuals) else 0
            result.append(pred)
            dummy.append(pred)
            residuals.append(0.0)
        if self.d > 0:
            fake_original = [result[0]] * (self.d + 1) + result
            result = self._invert_diff(result, fake_original, self.d)
        return result


class DecisionTree(MLModel):
    """Pure-Python decision tree for regression."""

    def __init__(self, max_depth: int = 5, min_samples_split: int = 2):
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.tree: dict | None = None

    def _build_tree(self, X: list[list[float]], y: list[float], depth: int = 0) -> dict:
        n = len(y)
        if n < self.min_samples_split or depth >= self.max_depth or len(set(y)) == 1:
            return {"value": sum(y) / n if n > 0 else 0.0}
        best_split: dict | None = None
        best_var = float("inf")
        m = len(X[0]) if X else 0
        for feat in range(m):
            values = sorted(set(row[feat] for row in X))
            for val in values:
                left_y = [y[i] for i in range(n) if X[i][feat] <= val]
                right_y = [y[i] for i in range(n) if X[i][feat] > val]
                if not left_y or not right_y:
                    continue
                left_var = sum((v - sum(left_y)/len(left_y))**2 for v in left_y) / len(left_y) if len(left_y) > 1 else 0
                right_var = sum((v - sum(right_y)/len(right_y))**2 for v in right_y) / len(right_y) if len(right_y) > 1 else 0
                weighted = (len(left_y) * left_var + len(right_y) * right_var) / n
                if weighted < best_var:
                    best_var = weighted
                    best_split = {"feature": feat, "threshold": val}
        if best_split is None or best_var == float("inf"):
            return {"value": sum(y) / n if n > 0 else 0.0}
        feat, thresh = best_split["feature"], best_split["threshold"]
        left_X = [X[i] for i in range(n) if X[i][feat] <= thresh]
        left_y = [y[i] for i in range(n) if X[i][feat] <= thresh]
        right_X = [X[i] for i in range(n) if X[i][feat] > thresh]
        right_y = [y[i] for i in range(n) if X[i][feat] > thresh]
        return {
            "feature": feat,
            "threshold": thresh,
            "left": self._build_tree(left_X, left_y, depth + 1),
            "right": self._build_tree(right_X, right_y, depth + 1),
        }

    def _predict_one(self, node: dict, row: list[float]) -> float:
        if "value" in node:
            return node["value"]
        if row[node["feature"]] <= node["threshold"]:
            return self._predict_one(node["left"], row)
        return self._predict_one(node["right"], row)

    def fit(self, X: list[list[float]], y: list[float]) -> None:
        self.tree = self._build_tree(X, y)

    def predict(self, X: list[list[float]]) -> list[float]:
        if self.tree is None:
            return [0.0] * len(X)
        return [self._predict_one(self.tree, row) for row in X]


class RandomForest(MLModel):
    """Pure-Python Random Forest (bagged decision trees)."""

    def __init__(self, n_estimators: int = 10, max_depth: int = 5, min_samples_split: int = 2, max_features: str = "sqrt"):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.max_features = max_features
        self.trees: list[DecisionTree] = []

    def fit(self, X: list[list[float]], y: list[float]) -> None:
        self.trees = []
        n = len(X)
        m = len(X[0]) if X else 0
        n_features = max(1, int(math.sqrt(m))) if self.max_features == "sqrt" else m
        for _ in range(self.n_estimators):
            indices = [random.randint(0, n - 1) for _ in range(n)]
            bootstrap_X = [X[i] for i in indices]
            bootstrap_y = [y[i] for i in indices]
            tree = DecisionTree(max_depth=self.max_depth, min_samples_split=self.min_samples_split)
            tree.fit(bootstrap_X, bootstrap_y)
            self.trees.append(tree)

    def predict(self, X: list[list[float]]) -> list[float]:
        if not self.trees:
            return [0.0] * len(X)
        all_preds = [tree.predict(X) for tree in self.trees]
        return [sum(preds[i] for preds in all_preds) / len(self.trees) for i in range(len(X))]
