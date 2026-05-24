from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v2.features import (
    FeaturePipeline,
    bollinger_bands,
    earnings_surprise,
    ema,
    macd,
    rsi,
    sma,
    standardized_earnings_surprise,
    stochastic,
)


def test_sma() -> None:
    values = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    result = sma(values, 3)
    assert len(result) == 5
    assert result.iloc[-1] == 4.0


def test_ema() -> None:
    values = pd.Series([10.0, 12.0, 13.0, 11.0, 14.0])
    result = ema(values, 3)
    assert len(result) == 5
    assert not result.isna().any()


def test_rsi() -> None:
    values = pd.Series([45.0, 46.0, 47.0, 48.0, 49.0, 50.0, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0])
    result = rsi(values, 14)
    assert len(result) == 16
    assert 90.0 <= result.iloc[-1] <= 100.0


def test_macd() -> None:
    values = pd.Series(np.linspace(100, 110, 50))
    result = macd(values, 12, 26, 9)
    assert "macd" in result.columns
    assert "signal" in result.columns
    assert "histogram" in result.columns
    assert not result["macd"].isna().all()


def test_bollinger_bands() -> None:
    values = pd.Series(np.random.default_rng(42).normal(100, 5, 100))
    result = bollinger_bands(values, 20, 2.0)
    assert "upper" in result.columns
    assert "middle" in result.columns
    assert "lower" in result.columns
    assert (result["upper"] >= result["middle"]).all()
    assert (result["middle"] >= result["lower"]).all()


def test_stochastic() -> None:
    high = pd.Series(np.linspace(105, 115, 50))
    low = pd.Series(np.linspace(95, 105, 50))
    close = pd.Series(np.linspace(100, 110, 50))
    result = stochastic(high, low, close, 14, 3)
    assert "k" in result.columns
    assert "d" in result.columns


def test_earnings_surprise() -> None:
    actual = pd.Series([1.5, 2.0, 1.8, 2.2])
    estimated = pd.Series([1.2, 1.8, 2.0, 2.0])
    result = earnings_surprise(actual, estimated)
    assert len(result) == 4
    assert result.iloc[0] > 0


def test_standardized_earnings_surprise() -> None:
    actual = pd.Series([1.5, 2.0, 1.8, 2.2, 2.5, 2.3])
    estimated = pd.Series([1.2, 1.8, 2.0, 2.0, 2.2, 2.4])
    result = standardized_earnings_surprise(actual, estimated, window=4)
    assert len(result) == 6


def test_feature_pipeline() -> None:
    n = 100
    close = pd.Series(np.linspace(100, 110, n), name="close")
    high = close + 2.0
    low = close - 2.0
    df = pd.DataFrame({"close": close, "high": high, "low": low})

    pipeline = FeaturePipeline()
    pipeline.add_sma(20)
    pipeline.add_rsi(14)
    pipeline.add_macd()
    pipeline.add_bollinger()
    pipeline.add_atr(14)
    pipeline.add_stochastic()

    features = pipeline.compute(df)
    assert len(features.columns) >= 10
    assert "rsi" in features.columns
    assert "sma_20" in features.columns
    assert "macd" in features.columns
    assert "bb_upper" in features.columns
    assert "atr" in features.columns
    assert "stoch_k" in features.columns

    matrix, names = pipeline.as_feature_matrix(df)
    assert isinstance(matrix, np.ndarray)
    assert len(names) == len(features.columns)
    assert matrix.shape[0] == n
    assert matrix.shape[1] == len(names)
