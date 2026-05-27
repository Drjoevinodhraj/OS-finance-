"""Quantitative signal registry.

Concrete signals register here as they are implemented.
See v2/signals/base.py for the BaseSignal ABC.
"""

from __future__ import annotations

from v2.signals.base import BaseSignal
from v2.signals.momentum import MomentumSignal, MeanReversionSignal, TrendStrengthSignal
from v2.signals.value import ValueSignal
from v2.signals.quality import QualitySignal


SIGNAL_REGISTRY: dict[str, type[BaseSignal]] = {
    "momentum": MomentumSignal,
    "mean_reversion": MeanReversionSignal,
    "trend_strength": TrendStrengthSignal,
    "value": ValueSignal,
    "quality": QualitySignal,
}


def compute_all_signals(
    ticker: str,
    end_date: str,
    *,
    api_key: str | None = None,
) -> dict[str, SignalResult]:
    """Compute every registered signal for a ticker."""
    results = {}
    for name, cls in SIGNAL_REGISTRY.items():
        try:
            signal = cls()
            results[name] = signal.compute(ticker, end_date, api_key=api_key)
        except Exception as exc:
            results[name] = SignalResult(
                signal_name=name, value=0.0,
                metadata={"error": str(exc)},
            )
    return results
