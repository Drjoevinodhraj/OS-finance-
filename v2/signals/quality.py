"""Quality signal — profitability, stability, and financial health."""

from __future__ import annotations

import numpy as np

from v2.signals.base import BaseSignal
from v2.models import SignalResult


class QualitySignal(BaseSignal):
    """Multi-factor quality signal.

    Combines:
      - Return on Equity (ROE) — higher is better
      - Return on Assets (ROA) — higher is better
      - Gross Margin — higher is better
      - Net Margin — higher is better
      - Debt-to-Equity (inverted) — lower is better
      - Interest Coverage — higher is better

    Bullish = high profitability, stable margins, low leverage.
    """

    @property
    def name(self) -> str:
        return "quality"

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

        if not metrics:
            return SignalResult(
                signal_name=self.name, value=0.0,
                metadata={"error": "no financial metrics"},
            )

        m = metrics[0]
        components: dict[str, float] = {}
        scores: list[float] = []

        # Return on Equity
        roe = m.return_on_equity
        if roe is not None:
            components["roe"] = roe
            scores.append(self._normalize_to_signal(roe * 5.0))

        # Return on Assets
        roa = m.return_on_assets
        if roa is not None:
            components["roa"] = roa
            scores.append(self._normalize_to_signal(roa * 5.0))

        # Return on Invested Capital
        roic = m.return_on_invested_capital
        if roic is not None:
            components["roic"] = roic
            scores.append(self._normalize_to_signal(roic * 5.0))

        # Gross Margin
        gm = m.gross_margin
        if gm is not None:
            components["gross_margin"] = gm
            scores.append(self._normalize_to_signal(gm * 2.0 - 1.0))

        # Net Margin
        nm = m.net_margin
        if nm is not None:
            components["net_margin"] = nm
            scores.append(self._normalize_to_signal(nm * 2.0 - 1.0))

        # Operating Margin
        om = m.operating_margin
        if om is not None:
            components["operating_margin"] = om
            scores.append(self._normalize_to_signal(om * 2.0 - 1.0))

        # Debt-to-Equity (inverted: low debt = high score)
        dte = m.debt_to_equity
        if dte is not None and dte > 0:
            dte_score = self._normalize_to_signal(-dte * 2.0 + 1.0)
            components["debt_to_equity"] = dte
            scores.append(dte_score)

        # Interest Coverage
        ic = m.interest_coverage
        if ic is not None and ic > 0:
            ic_score = self._normalize_to_signal(ic * 0.1 - 1.0)
            components["interest_coverage"] = ic
            scores.append(ic_score)

        if not scores:
            return SignalResult(
                signal_name=self.name, value=0.0,
                metadata={"error": "no quality metrics available"},
            )

        composite = float(np.mean(scores))

        return SignalResult(
            signal_name=self.name,
            value=composite,
            components=components,
            metadata={
                "ticker": ticker,
                "n_factors": len(scores),
            },
        )
