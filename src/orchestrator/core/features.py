from __future__ import annotations
import math


def sma(values: list[float], window: int) -> list[float]:
    if not values or window <= 0:
        return [0.0] * len(values) if values else []
    result = [0.0] * len(values)
    for i in range(len(values)):
        start = max(0, i - window + 1)
        result[i] = sum(values[start:i + 1]) / (i - start + 1)
    return result


def ema(values: list[float], window: int) -> list[float]:
    if not values or window <= 0:
        return [0.0] * len(values) if values else []
    result = [0.0] * len(values)
    k = 2.0 / (window + 1)
    result[0] = values[0]
    for i in range(1, len(values)):
        result[i] = values[i] * k + result[i - 1] * (1 - k)
    return result


def rsi(values: list[float], window: int = 14) -> list[float]:
    if not values or len(values) < 2:
        return [50.0] * len(values) if values else []
    result = [50.0] * len(values)
    for i in range(window, len(values)):
        gains, losses = 0.0, 0.0
        for j in range(i - window + 1, i + 1):
            diff = values[j] - values[j - 1]
            if diff > 0:
                gains += diff
            else:
                losses -= diff
        avg_gain = gains / window
        avg_loss = losses / window
        if avg_loss == 0:
            result[i] = 100.0
        else:
            rs = avg_gain / avg_loss
            result[i] = 100.0 - 100.0 / (1.0 + rs)
    return result


def macd(values: list[float], fast: int = 12, slow: int = 26, signal: int = 9) -> dict[str, list[float]]:
    ema_fast = ema(values, fast)
    ema_slow = ema(values, slow)
    macd_line = [ema_fast[i] - ema_slow[i] for i in range(len(values))]
    signal_line = ema(macd_line, signal)
    histogram = [macd_line[i] - signal_line[i] for i in range(len(values))]
    return {"macd": macd_line, "signal": signal_line, "histogram": histogram}


def bollinger_bands(values: list[float], window: int = 20, num_std: float = 2.0) -> dict[str, list[float]]:
    middle = sma(values, window)
    upper = [0.0] * len(values)
    lower = [0.0] * len(values)
    for i in range(len(values)):
        start = max(0, i - window + 1)
        segment = values[start:i + 1]
        mean = middle[i]
        variance = sum((v - mean) ** 2 for v in segment) / len(segment) if segment else 0
        std = math.sqrt(variance)
        upper[i] = mean + num_std * std
        lower[i] = mean - num_std * std
    return {"middle": middle, "upper": upper, "lower": lower}


def atr(high: list[float], low: list[float], close: list[float], window: int = 14) -> list[float]:
    n = len(close)
    if n < 2:
        return [0.0] * n
    tr = [0.0] * n
    for i in range(1, n):
        tr[i] = max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1]))
    return sma(tr, window)


def stochastic(high: list[float], low: list[float], close: list[float], k_window: int = 14, d_window: int = 3) -> dict[str, list[float]]:
    n = len(close)
    k = [50.0] * n
    for i in range(k_window, n):
        hh = max(high[i - k_window + 1:i + 1])
        ll = min(low[i - k_window + 1:i + 1])
        if hh - ll == 0:
            k[i] = 50.0
        else:
            k[i] = (close[i] - ll) / (hh - ll) * 100.0
    d = sma(k, d_window)
    return {"k": k, "d": d}


class FeaturePipeline:
    """Configurable pipeline of technical indicators."""

    def __init__(self):
        self._features: list[tuple[str, dict]] = []
        self._columns: list[str] = []

    def add_sma(self, window: int = 20, name: str | None = None):
        self._features.append(("sma", {"window": window, "name": name or f"sma_{window}"}))

    def add_ema(self, window: int = 20, name: str | None = None):
        self._features.append(("ema", {"window": window, "name": name or f"ema_{window}"}))

    def add_rsi(self, window: int = 14, name: str = "rsi"):
        self._features.append(("rsi", {"window": window, "name": name}))

    def add_macd(self, fast: int = 12, slow: int = 26, signal: int = 9):
        self._features.append(("macd", {"fast": fast, "slow": slow, "signal": signal}))

    def add_bollinger(self, window: int = 20, num_std: float = 2.0):
        self._features.append(("bollinger", {"window": window, "num_std": num_std}))

    def add_atr(self, window: int = 14):
        self._features.append(("atr", {"window": window}))

    def add_stochastic(self, k_window: int = 14, d_window: int = 3):
        self._features.append(("stochastic", {"k_window": k_window, "d_window": d_window}))

    def compute(self, close: list[float], high: list[float] | None = None, low: list[float] | None = None) -> dict[str, list[float]]:
        result: dict[str, list[float]] = {}
        h = high or close
        l = low or close
        for kind, params in self._features:
            if kind == "sma":
                val = sma(close, params["window"])
                result[params["name"]] = val
            elif kind == "ema":
                val = ema(close, params["window"])
                result[params["name"]] = val
            elif kind == "rsi":
                result[params["name"]] = rsi(close, params["window"])
            elif kind == "macd":
                bands = macd(close, params["fast"], params["slow"], params["signal"])
                result["macd"] = bands["macd"]
                result["macd_signal"] = bands["signal"]
                result["macd_histogram"] = bands["histogram"]
            elif kind == "bollinger":
                bands = bollinger_bands(close, params["window"], params["num_std"])
                result["bb_middle"] = bands["middle"]
                result["bb_upper"] = bands["upper"]
                result["bb_lower"] = bands["lower"]
                result["bb_width"] = [(bands["upper"][i] - bands["lower"][i]) / (bands["middle"][i] or 1) for i in range(len(close))]
            elif kind == "atr":
                if high is not None and low is not None:
                    result["atr"] = atr(h, l, close, params["window"])
            elif kind == "stochastic":
                if high is not None and low is not None:
                    stoch = stochastic(h, l, close, params["k_window"], params["d_window"])
                    result["stoch_k"] = stoch["k"]
                    result["stoch_d"] = stoch["d"]
        return result

    def as_feature_matrix(self, close: list[float], high: list[float] | None = None, low: list[float] | None = None) -> tuple[list[list[float]], list[str]]:
        features = self.compute(close, high, low)
        col_names = list(features.keys())
        n = len(close)
        matrix: list[list[float]] = []
        for i in range(n):
            row = [features[col][i] if i < len(features[col]) else 0.0 for col in col_names]
            matrix.append(row)
        return matrix, col_names
