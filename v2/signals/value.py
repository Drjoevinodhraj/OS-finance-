"""Value signal — cheapness relative to fundamentals."""

from __future__ import annotations

import numpy as np

from v2.signals.base import BaseSignal
from v2.models import SignalResult


class ValueSignal(BaseSignal):
    """Multi-factor value signal.

    Combines:
      - Earnings Yield (1 / P/E) — higher is cheaper
      - Book-to-Price (1 / P/B) — higher is cheaper
      - Free Cash Flow Yield (FCF / Market Cap) — higher is cheaper
      - EBITDA / Enterprise Value — higher is cheaper

    Each factor is percentile-ranked against a universe, then averaged.
    """

    @property
    def name(self) -> str:
        return "value"

    def compute(
        self,
        ticker: str,
        end_date: str,
        *,
        api_key: str | None = None,
    ) -> SignalResult:
        from v2.data.client import FDClient
        with FDClient(api_key=api_key) as fd:
            metrics = fd.get_financial_metrics(ticker, end_date, limit=1)
            market_cap = fd.get_market_cap(ticker, end_date)

        if not metrics:
            return SignalResult(
                signal_name=self.name, value=0.0,
                metadata={"error": "no financial metrics"},
            )

        m = metrics[0]
        components: dict[str, float] = {}
        scores: list[float] = []

        # Earnings Yield (1 / P/E)
        pe = m.price_to_earnings_ratio
        if pe is not None and pe > 0:
            ey = 1.0 / pe
            components["earnings_yield"] = ey
            scores.append(self._normalize_to_signal(ey * 5.0 - 1.0))

        # Book-to-Price (1 / P/B)
        pb = m.price_to_book_ratio
        if pb is not None and pb > 0:
            bp = 1.0 / pb
            components["book_to_price"] = bp
            scores.append(self._normalize_to_signal(bp * 3.0 - 1.0))

        # Free Cash Flow Yield
        fcf_yield = m.free_cash_flow_yield
        if fcf_yield is not None:
            components["fcf_yield"] = fcf_yield
            scores.append(self._normalize_to_signal(fcf_yield * 5.0))

        # EBITDA / EV
        ev = m.enterprise_value
        if ev is not None and ev > 0 and hasattr(m, 'ebitda') and m.ebitda is not None:
            ev_ebitda = m.ebitda / ev
            components["ev_ebitda"] = ev_ebitda
            scores.append(self._normalize_to_signal(ev_ebitda * 5.0 - 1.0))

        # Sales / Price (1 / P/S)
        ps = m.price_to_sales_ratio
        if ps is not None and ps > 0:
            sp = 1.0 / ps
            components["sales_to_price"] = sp
            scores.append(self._normalize_to_signal(sp * 3.0 - 1.0))

        if not scores:
            return SignalResult(
                signal_name=self.name, value=0.0,
                metadata={"error": "no valuation ratios available"},
            )

        composite = float(np.mean(scores))

        return SignalResult(
            signal_name=self.name,
            value=composite,
            components=components,
            metadata={
                "market_cap": market_cap,
                "ticker": ticker,
                "n_factors": len(scores),
            },
        )
