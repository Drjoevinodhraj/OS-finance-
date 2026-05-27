"""Momentum signal — trend following and mean reversion."""

from __future__ import annotations

import numpy as np
import pandas as pd

from v2.signals.base import BaseSignal
from v2.models import SignalResult


class MomentumSignal(BaseSignal):
    """12-1 month momentum (famous Jegadeesh-Titman) plus shorter-term trends.

    Combines:
      - 12-month momentum (skip last month)
      - 6-month momentum
      - 3-month momentum
    Weighted: 50% long-term, 30% medium, 20% short.
    """

    @property
    def name(self) -> str:
        return "momentum"

    def compute(
        self,
        ticker: str,
        end_date: str,
        *,
        api_key: str | None = None,
    ) -> SignalResult:
        from v2.data.client import FDClient
        with FDClient(api_key=api_key) as fd:
            prices = fd.get_prices(ticker, "2023-01-01", end_date)

        if not prices:
            return SignalResult(
                signal_name=self.name, value=0.0,
                metadata={"error": "no price data"},
            )

        df = pd.DataFrame([p.model_dump() for p in prices])
        df["time"] = pd.to_datetime(df["time"])
        df = df.sort_values("time").set_index("time")
        close = df["close"]
        latest = close.iloc[-1]

        mom_12m = close.iloc[-1] / close.iloc[-252] - 1 if len(close) >= 252 else 0.0
        mom_6m = close.iloc[-1] / close.iloc[-126] - 1 if len(close) >= 126 else 0.0
        mom_3m = close.iloc[-1] / close.iloc[-63] - 1 if len(close) >= 63 else 0.0
        mom_1m = close.iloc[-1] / close.iloc[-21] - 1 if len(close) >= 21 else 0.0

        composite = 0.35 * mom_12m + 0.30 * mom_6m + 0.20 * mom_3m + 0.15 * mom_1m
        signal = self._normalize_to_signal(composite * 2.0)

        components = {
            "momentum_12m": float(mom_12m),
            "momentum_6m": float(mom_6m),
            "momentum_3m": float(mom_3m),
            "momentum_1m": float(mom_1m),
        }

        return SignalResult(
            signal_name=self.name,
            value=signal,
            z_score=float(composite / max(close.pct_change().std(), 1e-6)) if len(close) > 1 else 0.0,
            components=components,
            metadata={"latest_price": float(latest), "n_periods": len(close)},
        )


class MeanReversionSignal(BaseSignal):
    """Short-term mean reversion using RSI and Bollinger Band position."""

    @property
    def name(self) -> str:
        return "mean_reversion"

    def compute(
        self,
        ticker: str,
        end_date: str,
        *,
        api_key: str | None = None,
    ) -> SignalResult:
        from v2.data.client import FDClient
        with FDClient(api_key=api_key) as fd:
            prices = fd.get_prices(ticker, "2023-01-01", end_date)

        if not prices:
            return SignalResult(
                signal_name=self.name, value=0.0,
                metadata={"error": "no price data"},
            )

        df = pd.DataFrame([p.model_dump() for p in prices])
        df["time"] = pd.to_datetime(df["time"])
        df = df.sort_values("time").set_index("time")
        close = df["close"]

        rsi_val = self._compute_rsi(close, 14)
        bb_mid = close.rolling(20).mean().iloc[-1]
        bb_std = close.rolling(20).std().iloc[-1]
        bb_pos = (close.iloc[-1] - bb_mid) / bb_std if bb_std > 0 else 0.0

        # RSI < 30 = oversold (bullish), RSI > 70 = overbought (bearish)
        rsi_signal = (50.0 - rsi_val) / 50.0
        # BB low = oversold, BB high = overbought
        bb_signal = -bb_pos / 2.0

        composite = 0.6 * rsi_signal + 0.4 * bb_signal

        return SignalResult(
            signal_name=self.name,
            value=self._normalize_to_signal(composite),
            z_score=float(bb_pos),
            components={
                "rsi": float(rsi_val),
                "bb_position": float(bb_pos),
                "rsi_signal": float(rsi_signal),
                "bb_signal": float(bb_signal),
            },
            metadata={"latest_price": float(close.iloc[-1])},
        )


class TrendStrengthSignal(BaseSignal):
    """Trend strength using ADX-like calculation and moving average crossover."""

    @property
    def name(self) -> str:
        return "trend_strength"

    def compute(
        self,
        ticker: str,
        end_date: str,
        *,
        api_key: str | None = None,
    ) -> SignalResult:
        from v2.data.client import FDClient
        with FDClient(api_key=api_key) as fd:
            prices = fd.get_prices(ticker, "2023-01-01", end_date)

        if not prices:
            return SignalResult(
                signal_name=self.name, value=0.0,
                metadata={"error": "no price data"},
            )

        df = pd.DataFrame([p.model_dump() for p in prices])
        df["time"] = pd.to_datetime(df["time"])
        df = df.sort_values("time").set_index("time")
        close = df["close"]

        sma_50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else close.mean()
        sma_200 = close.rolling(200).mean().iloc[-1] if len(close) >= 200 else close.mean()
        ema_20 = close.ewm(span=20).mean().iloc[-1]

        # MA crossover signal
        if sma_200 > 0:
            cross = (sma_50 - sma_200) / sma_200
        else:
            cross = 0.0

        # Price relative to EMA-20
        ema_position = (close.iloc[-1] - ema_20) / ema_20

        composite = 0.5 * cross + 0.5 * ema_position

        return SignalResult(
            signal_name=self.name,
            value=self._normalize_to_signal(composite * 3.0),
            components={
                "sma_50": float(sma_50),
                "sma_200": float(sma_200),
                "ema_20": float(ema_20),
                "ma_cross": float(cross),
                "ema_position": float(ema_position),
            },
            metadata={"latest_price": float(close.iloc[-1])},
        )
