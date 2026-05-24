from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def earnings_surprise(
    actual_eps: pd.Series,
    estimated_eps: pd.Series,
) -> pd.Series:
    surprise = (actual_eps - estimated_eps) / estimated_eps.abs().clip(lower=0.01)
    return surprise.clip(-5.0, 5.0)


def standardized_earnings_surprise(
    actual_eps: pd.Series,
    estimated_eps: pd.Series,
    window: int = 20,
) -> pd.Series:
    raw = earnings_surprise(actual_eps, estimated_eps)
    rolling_mean = raw.rolling(window=window, min_periods=2).mean()
    rolling_std = raw.rolling(window=window, min_periods=2).std().clip(lower=0.001)
    return (raw - rolling_mean) / rolling_std


def kpi_momentum(
    values: pd.Series,
    periods: list[int] | None = None,
) -> pd.DataFrame:
    if periods is None:
        periods = [1, 4, 12]
    result = pd.DataFrame(index=values.index)
    for p in periods:
        result[f"momentum_{p}"] = values.pct_change(periods=p)
    return result


def relative_kpi_momentum(
    company: pd.Series,
    peers: pd.DataFrame,
    periods: list[int] | None = None,
) -> pd.DataFrame:
    if periods is None:
        periods = [1, 4, 12]
    company_mom = kpi_momentum(company, periods)
    peer_means = {}
    for p in periods:
        peer_means[f"peer_mean_{p}"] = peers.pct_change(periods=p).mean(axis=1)
    result = company_mom.copy()
    for col, p in zip(peer_means.keys(), periods):
        result[f"relative_{p}"] = company_mom[f"momentum_{p}"] - peer_means[col]
    return result


def cross_sector_lead_lag(
    target: pd.Series,
    sector_benchmark: pd.Series,
    lookback: int = 5,
) -> pd.Series:
    lagged = sector_benchmark.shift(1)
    correlation = target.rolling(window=lookback).corr(lagged)
    return correlation.fillna(0.0)


def _mda_feature_importance(
    model_fn: Any,
    X: pd.DataFrame,
    y: pd.Series,
    n_repeats: int = 5,
    seed: int = 42,
) -> pd.Series:
    rng = np.random.default_rng(seed)
    baseline = model_fn(X, y)
    scores = {}
    for col in X.columns:
        losses = []
        for _ in range(n_repeats):
            X_shuffled = X.copy()
            X_shuffled[col] = X_shuffled[col].sample(frac=1, random_state=rng).values
            shuffled_score = model_fn(X_shuffled, y)
            losses.append(baseline - shuffled_score)
        scores[col] = np.mean(losses)
    return pd.Series(scores).sort_values(ascending=False)


def _mdi_feature_importance(
    importances: np.ndarray,
    feature_names: list[str],
) -> pd.Series:
    return pd.Series(importances, index=feature_names).sort_values(ascending=False)


def _sfi_feature_importance(
    model_fn: Any,
    X: pd.DataFrame,
    y: pd.Series,
    n_repeats: int = 10,
    seed: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    results = {}
    baseline = model_fn(X, y)
    for col in X.columns:
        losses = []
        for _ in range(n_repeats):
            X_shuffled = X.copy()
            X_shuffled[col] = X_shuffled[col].sample(frac=1, random_state=rng).values
            losses.append(baseline - model_fn(X_shuffled, y))
        results[col] = {
            "mean_importance": np.mean(losses),
            "std_importance": np.std(losses, ddof=1) if len(losses) > 1 else 0.0,
            "p_value": _approx_p_value(losses),
        }
    return pd.DataFrame(results).T.sort_values("mean_importance", ascending=False)


def _approx_p_value(losses: list[float]) -> float:
    if not losses:
        return 1.0
    t_stat = np.mean(losses) / (np.std(losses, ddof=1) / max(np.sqrt(len(losses)), 1))
    from scipy.stats import t as t_dist
    p = 2.0 * (1.0 - t_dist.cdf(abs(t_stat), df=len(losses) - 1))
    return float(p) if not np.isnan(p) else 1.0


def sma(values: pd.Series, window: int) -> pd.Series:
    return values.rolling(window=window, min_periods=1).mean()


def ema(values: pd.Series, window: int) -> pd.Series:
    return values.ewm(span=window, adjust=False).mean()


def rsi(values: pd.Series, window: int = 14) -> pd.Series:
    delta = values.diff()
    gain = delta.clip(lower=0).rolling(window=window).mean()
    loss = (-delta.clip(upper=0)).rolling(window=window).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.fillna(50.0)


def macd(values: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    ema_fast = ema(values, fast)
    ema_slow = ema(values, slow)
    macd_line = ema_fast - ema_slow
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    return pd.DataFrame({
        "macd": macd_line,
        "signal": signal_line,
        "histogram": macd_line - signal_line,
    })


def bollinger_bands(values: pd.Series, window: int = 20, num_std: float = 2.0) -> pd.DataFrame:
    middle = sma(values, window)
    std = values.rolling(window=window, min_periods=1).std().fillna(0)
    return pd.DataFrame({
        "middle": middle,
        "upper": middle + num_std * std,
        "lower": middle - num_std * std,
        "width": 2 * num_std * std / middle.replace(0, np.nan),
    })


def atr(high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
    tr = pd.concat([
        high - low,
        (high - close.shift(1)).abs(),
        (low - close.shift(1)).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(window=window).mean()


def stochastic(high: pd.Series, low: pd.Series, close: pd.Series, k_window: int = 14, d_window: int = 3) -> pd.DataFrame:
    hh = high.rolling(window=k_window).max()
    ll = low.rolling(window=k_window).min()
    k = 100.0 * (close - ll) / (hh - ll).replace(0, np.nan)
    d = k.rolling(window=d_window).mean()
    return pd.DataFrame({"k": k.fillna(50.0), "d": d.fillna(50.0)})


class FeaturePipeline:
    def __init__(self):
        self._features: list[tuple[str, dict]] = []

    def add_sma(self, window: int = 20):
        self._features.append(("sma", {"window": window}))

    def add_ema(self, window: int = 20):
        self._features.append(("ema", {"window": window}))

    def add_rsi(self, window: int = 14):
        self._features.append(("rsi", {"window": window}))

    def add_macd(self, fast: int = 12, slow: int = 26, signal: int = 9):
        self._features.append(("macd", {"fast": fast, "slow": slow, "signal": signal}))

    def add_bollinger(self, window: int = 20, num_std: float = 2.0):
        self._features.append(("bollinger", {"window": window, "num_std": num_std}))

    def add_atr(self, window: int = 14):
        self._features.append(("atr", {"window": window}))

    def add_stochastic(self, k_window: int = 14, d_window: int = 3):
        self._features.append(("stochastic", {"k_window": k_window, "d_window": d_window}))

    def add_earnings_surprise(self, window: int | None = 20):
        self._features.append(("earnings_surprise", {"window": window}))

    def compute(self, data: pd.DataFrame) -> pd.DataFrame:
        result = pd.DataFrame(index=data.index)
        for kind, params in self._features:
            if kind == "sma":
                result[f"sma_{params['window']}"] = sma(data["close"], params["window"])
            elif kind == "ema":
                result[f"ema_{params['window']}"] = ema(data["close"], params["window"])
            elif kind == "rsi":
                result["rsi"] = rsi(data["close"], params["window"])
            elif kind == "macd":
                m = macd(data["close"], params["fast"], params["slow"], params["signal"])
                result["macd"] = m["macd"]
                result["macd_signal"] = m["signal"]
                result["macd_histogram"] = m["histogram"]
            elif kind == "bollinger":
                b = bollinger_bands(data["close"], params["window"], params["num_std"])
                result["bb_upper"] = b["upper"]
                result["bb_middle"] = b["middle"]
                result["bb_lower"] = b["lower"]
                result["bb_width"] = b["width"]
            elif kind == "atr":
                result["atr"] = atr(data["high"], data["low"], data["close"], params["window"])
            elif kind == "stochastic":
                s = stochastic(data["high"], data["low"], data["close"], params["k_window"], params["d_window"])
                result["stoch_k"] = s["k"]
                result["stoch_d"] = s["d"]
            elif kind == "earnings_surprise":
                if "actual_eps" in data and "estimated_eps" in data:
                    if params["window"]:
                        result["std_earnings_surprise"] = standardized_earnings_surprise(
                            data["actual_eps"], data["estimated_eps"], params["window"]
                        )
                    else:
                        result["earnings_surprise"] = earnings_surprise(data["actual_eps"], data["estimated_eps"])
        return result

    def as_feature_matrix(self, data: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
        features = self.compute(data)
        return features.values, list(features.columns)
