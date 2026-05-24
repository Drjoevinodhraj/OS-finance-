from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from v2.validation import (
    _align_signals,
    _build_train_mask,
    combinatorial_purged_cross_validation,
    probability_of_backtest_overfitting,
)


def test_build_train_mask() -> None:
    groups = [slice(0, 10), slice(10, 20), slice(20, 30), slice(30, 40)]
    mask = _build_train_mask(groups, {1}, purge_width=2, embargo_width=2)
    assert len(mask) == 40
    assert not mask[10:20].any()
    assert not mask[20:22].any()
    assert mask[0:10].all()


def test_build_train_mask_multiple_test_groups() -> None:
    groups = [slice(0, 5), slice(5, 10), slice(10, 15), slice(15, 20)]
    mask = _build_train_mask(groups, {0, 2}, purge_width=2, embargo_width=2)
    assert not mask[0:7].any()
    assert mask[7:10].all()
    assert not mask[10:17].any()


def test_align_signals() -> None:
    train_idx = pd.date_range("2020-01-01", periods=100, freq="D")
    test_idx = pd.date_range("2020-04-10", periods=10, freq="D")
    signals = pd.Series(np.random.default_rng(42).normal(0, 1, 100), index=train_idx)
    result = _align_signals(signals, train_idx, test_idx)
    assert len(result) == 10
    assert result.index.equals(test_idx)


def test_cpcv_returns_error_for_short_data() -> None:
    returns = pd.Series([0.01] * 30)
    result = combinatorial_purged_cross_validation(
        returns=returns,
        strategy_fn=lambda train: pd.Series(0.5, index=train.index),
        n_groups=16,
        n_test_groups=6,
    )
    assert result["status"] == "error"


def test_cpcv_invalid_groups() -> None:
    returns = pd.Series(np.random.default_rng(42).normal(0.001, 0.02, 500))
    with pytest.raises(ValueError, match="n_test_groups must be less than n_groups"):
        combinatorial_purged_cross_validation(
            returns=returns,
            strategy_fn=lambda train: pd.Series(0.5, index=train.index),
            n_groups=4,
            n_test_groups=4,
        )


def test_pbo_returns_error_for_short_data() -> None:
    returns = pd.Series([0.01] * 30)
    result = probability_of_backtest_overfitting(
        returns=returns,
        strategy_fn=lambda train: pd.Series(0.5, index=train.index),
        n_groups=16,
        n_test_groups=6,
    )
    assert result["status"] == "error"
