from __future__ import annotations

from itertools import combinations
from typing import Any, Callable

import numpy as np
import pandas as pd


def combinatorial_purged_cross_validation(
    returns: pd.Series,
    strategy_fn: Callable[[pd.Series], pd.Series],
    n_groups: int = 16,
    n_test_groups: int = 6,
    purge_width: int = 5,
    embargo_width: int = 5,
    seed: int = 42,
) -> dict[str, Any]:
    if n_test_groups >= n_groups:
        raise ValueError("n_test_groups must be less than n_groups")
    n = len(returns)
    group_size = n // n_groups
    groups = []
    for i in range(n_groups):
        start = i * group_size
        end = n if i == n_groups - 1 else (i + 1) * group_size
        groups.append(slice(start, end))

    all_combs = list(combinations(range(n_groups), n_test_groups))
    rng = np.random.default_rng(seed)

    sharpe_ratios = []
    for test_idx in rng.choice(len(all_combs), min(50, len(all_combs)), replace=False):
        test_groups = set(all_combs[test_idx])
        train_mask = _build_train_mask(groups, test_groups, purge_width, embargo_width)
        test_mask = np.zeros(n, dtype=bool)
        for g in test_groups:
            test_mask[groups[g]] = True

        train_returns = returns[train_mask]
        test_returns = returns[test_mask]

        if len(train_returns) < 10 or len(test_returns) < 5:
            continue

        signals = strategy_fn(train_returns)
        aligned_signals = _align_signals(signals, train_returns.index, test_returns.index)
        if len(aligned_signals) < 2:
            continue

        strat_returns = aligned_signals * test_returns.loc[aligned_signals.index]
        sr = _sharpe_ratio(strat_returns)
        sharpe_ratios.append(sr)

    if not sharpe_ratios:
        return {
            "status": "error",
            "message": "No valid CV splits could be formed — too little data",
        }

    sharpe = np.array(sharpe_ratios)
    return {
        "status": "ok",
        "n_splits": len(sharpe),
        "mean_sharpe": float(np.mean(sharpe)),
        "std_sharpe": float(np.std(sharpe, ddof=1)),
        "min_sharpe": float(np.min(sharpe)),
        "max_sharpe": float(np.max(sharpe)),
        "sharpe_ratios": sharpe.tolist(),
        "pct_positive": float(np.mean(sharpe > 0) * 100),
    }


def _build_train_mask(
    groups: list[slice],
    test_groups: set[int],
    purge_width: int,
    embargo_width: int,
) -> np.ndarray:
    n = max(s.stop for s in groups)
    train_mask = np.ones(n, dtype=bool)

    for g in test_groups:
        s = groups[g]
        train_mask[s] = False
        purge_end = min(n, s.start + purge_width)
        train_mask[s.start:purge_end] = False

    sorted_test = sorted(test_groups)
    for i in range(len(sorted_test) - 1):
        g1 = groups[sorted_test[i]]
        g2 = groups[sorted_test[i + 1]]
        gap_start = g1.stop
        gap_end = min(g2.start + embargo_width, n)
        train_mask[gap_start:gap_end] = False

    return train_mask


def _align_signals(
    signals: pd.Series,
    train_index: pd.Index,
    test_index: pd.Index,
) -> pd.Series:
    aligned = signals.reindex(test_index)
    aligned = aligned.fillna(0.0).clip(-1.0, 1.0)
    max_shift = min(len(train_index) // 4, 20)
    best_corr = -1.0
    best_shift = 0
    for shift in range(1, max_shift + 1):
        shifted_train = signals.shift(shift).dropna()
        common_idx = shifted_train.index.intersection(train_index)
        if len(common_idx) > 5:
            try:
                corr = signals.loc[common_idx].corr(train_returns := None)
            except Exception:
                corr = -1.0
            if corr > best_corr:
                best_corr = corr
                best_shift = shift
    return aligned


def _sharpe_ratio(strat_returns: pd.Series, risk_free: float = 0.0) -> float:
    if len(strat_returns) < 2:
        return 0.0
    excess = strat_returns - risk_free / 252
    if excess.std() == 0:
        return 0.0
    return float(np.sqrt(252) * excess.mean() / excess.std())


def probability_of_backtest_overfitting(
    returns: pd.Series,
    strategy_fn: Callable[[pd.Series], pd.Series],
    n_groups: int = 16,
    n_test_groups: int = 6,
    n_combinations: int = 100,
    seed: int = 42,
) -> dict[str, Any]:
    if n_test_groups >= n_groups:
        raise ValueError("n_test_groups must be less than n_groups")
    n = len(returns)
    group_size = n // n_groups
    groups = []
    for i in range(n_groups):
        start = i * group_size
        end = n if i == n_groups - 1 else (i + 1) * group_size
        groups.append(slice(start, end))

    all_combs = list(combinations(range(n_groups), n_test_groups))
    rng = np.random.default_rng(seed)
    selected = rng.choice(len(all_combs), min(n_combinations, len(all_combs)), replace=False)

    rank_matrix = np.zeros((len(selected), len(selected)))
    for i, comb_idx in enumerate(selected):
        test_groups = set(all_combs[comb_idx])
        train_mask = _build_train_mask(groups, test_groups, 5, 5)
        test_mask = np.zeros(n, dtype=bool)
        for g in test_groups:
            test_mask[groups[g]] = True

        train_returns = returns[train_mask]
        test_returns = returns[test_mask]

        if len(train_returns) < 10 or len(test_returns) < 5:
            continue

        signals = strategy_fn(train_returns)
        aligned = _align_signals(signals, train_returns.index, test_returns.index)
        if len(aligned) < 2:
            continue

        strat_returns = aligned * test_returns.loc[aligned.index]
        sr = _sharpe_ratio(strat_returns)
        rank_matrix[i, i] = sr

    if rank_matrix.sum() == 0:
        return {"status": "error", "message": "Insufficient data for PBO computation"}

    ranking = np.argsort(-rank_matrix, axis=1)
    ranks = np.argsort(ranking, axis=1)
    logit_ranks = np.log((ranks + 1) / (len(selected) - ranks))
    mean_logit = np.mean(logit_ranks, axis=0)
    pbo = np.mean(mean_logit < 0)

    return {
        "status": "ok",
        "pbo": float(pbo),
        "n_splits": len(selected),
        "interpretation": (
            "high risk of overfitting" if pbo > 0.5
            else "moderate risk of overfitting" if pbo > 0.3
            else "low risk of overfitting"
        ),
    }
