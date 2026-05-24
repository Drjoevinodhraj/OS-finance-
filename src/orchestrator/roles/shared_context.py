from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SharedContext:
    company_name: str = ""
    industry: str = ""
    fiscal_year: str = "January - December"
    base_currency: str = "USD"
    reporting_entity: str = "Consolidated (all subsidiaries)"

    fiscal_calendar: dict[str, str] = field(default_factory=lambda: {
        "Q1": "January 1 - March 31",
        "Q2": "April 1 - June 30",
        "Q3": "July 1 - September 30",
        "Q4": "October 1 - December 31",
    })

    monthly_close_deadline: str = "5th business day"
    quarterly_close_deadline: str = "10th business day"
    annual_close_deadline: str = "January 31st"

    revenue_recognition: str = "Accrual basis (ASC 606)"
    revenue_exclusions: list[str] = field(default_factory=lambda: [
        "Sales tax / VAT",
        "Shipping fees passed through",
        "Third-party commissions",
    ])

    cogs_definition: str = "Direct Materials + Direct Labor + Manufacturing Overhead"
    cogs_included: list[str] = field(default_factory=lambda: [
        "Raw materials / inventory",
        "Production labor",
        "Factory overhead",
        "Shipping to customer (if absorbed)",
        "Payment processing fees (if applicable)",
    ])
    cogs_excluded: list[str] = field(default_factory=lambda: [
        "Sales & marketing",
        "R&D",
        "General & administrative",
        "Shipping from supplier (capitalize to inventory)",
    ])

    growth_targets: dict[str, float] = field(default_factory=lambda: {
        "revenue_growth_yoy": 0.20,
        "customer_growth": 0.15,
        "transaction_growth": 0.13,
    })

    gross_margin_target: float = 60.0
    operating_margin_target: float = 25.0
    ebitda_margin_target: float = 30.0

    efficiency_metrics: dict[str, float] = field(default_factory=lambda: {
        "cac_max": 500,
        "ltv_min": 3000,
        "ltv_cac_ratio": 6.0,
        "payback_months": 12,
    })

    working_capital_targets: dict[str, float] = field(default_factory=lambda: {
        "dso_days": 45,
        "dpo_min_days": 30,
        "dpo_max_days": 60,
        "inventory_turns_min": 8,
        "inventory_turns_max": 12,
    })

    variance_thresholds: dict[str, dict] = field(default_factory=lambda: {
        "green": {"max_pct": 5, "color": "green", "action": "Monitor, no action"},
        "yellow": {"min_pct": 5, "max_pct": 10, "color": "yellow", "action": "Document, explain if material"},
        "orange": {"min_pct": 10, "max_pct": 20, "color": "orange", "action": "Requires written explanation"},
        "red": {"min_pct": 20, "color": "red", "action": "Escalate immediately, executive review"},
    })

    materiality_threshold_pct: float = 2.0

    date_format: str = "YYYY-MM-DD"
    currency_symbol: str = "$"
    percentage_format: str = "one decimal place"
    number_format: str = "round to nearest thousand"

    product_lines: list[dict] = field(default_factory=lambda: [
        {"name": "Product Line A", "description": "Core product", "status": "Active"},
        {"name": "Product Line B", "description": "Growth product", "status": "Active"},
        {"name": "Product Line C", "description": "Legacy product", "status": "Active"},
        {"name": "Services", "description": "Professional services, support", "status": "Active"},
    ])

    product_statuses: list[str] = field(default_factory=lambda: [
        "Active", "EOL", "Discontinued", "Beta",
    ])

    geographic_regions: dict[str, str] = field(default_factory=lambda: {
        "North": "US Northeast, Midwest",
        "South": "US Southeast, Southwest",
        "East": "US East Coast",
        "West": "US West Coast",
    })

    customer_segments: dict[str, dict] = field(default_factory=lambda: {
        "Enterprise": {"min_employees": 1000, "min_acv": 100000},
        "Mid-Market": {"min_employees": 100, "max_employees": 1000, "min_acv": 10000, "max_acv": 100000},
        "SMB": {"max_employees": 100, "max_acv": 10000},
    })

    branding_colors: dict[str, str] = field(default_factory=lambda: {
        "primary": "#0066CC",
        "positive": "#00CC66",
        "negative": "#CC0000",
        "caution": "#FFCC00",
        "neutral": "#666666",
    })

    depreciation_method: str = "Straight-line"
    depreciation_useful_lives: dict[str, int] = field(default_factory=lambda: {
        "Equipment": 5,
        "Software": 3,
        "Furniture": 7,
        "Leasehold improvements": 10,
    })

    revenue_reserves: dict[str, float] = field(default_factory=lambda: {
        "returns_reserve_pct": 0.02,
        "bad_debt_reserve_pct": 0.015,
        "warranty_reserve_pct": 0.005,
    })

    capitalization_thresholds: dict[str, float] = field(default_factory=lambda: {
        "fixed_assets": 5000,
        "software_development": 50000,
    })

    current_period: str = ""
    comparison_period: str = ""
    forecast_period: str = ""

    audit_trail_format: list[str] = field(default_factory=lambda: [
        "source", "method", "assumptions", "verifier", "date",
    ])

    definitions: dict[str, str] = field(default_factory=lambda: {
        "Revenue": "Total recognized sales after returns and discounts",
        "COGS": "Direct costs of goods and services sold",
        "Operating Expenses": "SG&A plus R&D",
        "EBITDA": "Earnings Before Interest, Tax, Depreciation, Amortization",
        "AR": "Accounts Receivable",
        "AP": "Accounts Payable",
        "CAC": "Customer Acquisition Cost",
        "LTV": "Lifetime Value",
    })

    extra: dict[str, Any] = field(default_factory=dict)

    # --- convenience accessors ---

    @property
    def currency(self) -> str:
        return self.base_currency

    @currency.setter
    def currency(self, value: str) -> None:
        self.base_currency = value

    # --- variance classification ---

    def classify_variance(self, variance_pct: float) -> dict[str, Any]:
        abs_v = abs(variance_pct)
        direction = "favorable" if variance_pct >= 0 else "unfavorable"
        color = "green"
        action = "Monitor, no action"
        level = "green"
        for name, spec in self.variance_thresholds.items():
            if abs_v >= spec.get("min_pct", 0) and abs_v < spec.get("max_pct", float("inf")):
                color = spec["color"]
                action = spec["action"]
                level = name
                break
        return {
            "level": level,
            "color": color,
            "action": action,
            "direction": direction,
            "variance_pct": round(variance_pct, 2),
        }

    def is_material(self, amount: float, net_income: float) -> bool:
        if net_income == 0:
            return amount != 0
        return abs(amount / net_income) > (self.materiality_threshold_pct / 100)

    # --- formatting helpers ---

    def format_currency(self, value: float) -> str:
        if abs(value) < 100:
            return f"{self.currency_symbol}{value:,.0f}"
        return f"{self.currency_symbol}{value:,.0f}"

    def format_pct(self, value: float) -> str:
        return f"{value:.1f}%"

    def format_number(self, value: float) -> str:
        if abs(value) >= 1_000_000_000:
            return f"{value / 1_000_000_000:.2f}B"
        if abs(value) >= 1_000_000:
            return f"{value / 1_000_000:.2f}M"
        if abs(value) >= 1_000:
            return f"{value / 1_000:.1f}K"
        return f"{value:,.2f}"

    def format_growth(self, value: float) -> str:
        sign = "+" if value >= 0 else ""
        return f"{sign}{value:.1f}%"

    # --- serialization ---

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_name": self.company_name,
            "industry": self.industry,
            "fiscal_year": self.fiscal_year,
            "base_currency": self.base_currency,
            "reporting_entity": self.reporting_entity,
            "fiscal_calendar": dict(self.fiscal_calendar),
            "monthly_close_deadline": self.monthly_close_deadline,
            "quarterly_close_deadline": self.quarterly_close_deadline,
            "annual_close_deadline": self.annual_close_deadline,
            "revenue_recognition": self.revenue_recognition,
            "revenue_exclusions": list(self.revenue_exclusions),
            "cogs_definition": self.cogs_definition,
            "cogs_included": list(self.cogs_included),
            "cogs_excluded": list(self.cogs_excluded),
            "growth_targets": dict(self.growth_targets),
            "gross_margin_target": self.gross_margin_target,
            "operating_margin_target": self.operating_margin_target,
            "ebitda_margin_target": self.ebitda_margin_target,
            "efficiency_metrics": dict(self.efficiency_metrics),
            "working_capital_targets": dict(self.working_capital_targets),
            "variance_thresholds": {k: dict(v) for k, v in self.variance_thresholds.items()},
            "materiality_threshold_pct": self.materiality_threshold_pct,
            "date_format": self.date_format,
            "currency_symbol": self.currency_symbol,
            "percentage_format": self.percentage_format,
            "number_format": self.number_format,
            "product_lines": [dict(p) for p in self.product_lines],
            "product_statuses": list(self.product_statuses),
            "geographic_regions": dict(self.geographic_regions),
            "customer_segments": {k: dict(v) for k, v in self.customer_segments.items()},
            "branding_colors": dict(self.branding_colors),
            "depreciation_method": self.depreciation_method,
            "depreciation_useful_lives": dict(self.depreciation_useful_lives),
            "revenue_reserves": dict(self.revenue_reserves),
            "capitalization_thresholds": dict(self.capitalization_thresholds),
            "current_period": self.current_period,
            "comparison_period": self.comparison_period,
            "forecast_period": self.forecast_period,
            "audit_trail_format": list(self.audit_trail_format),
            "definitions": dict(self.definitions),
            "extra": dict(self.extra),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SharedContext:
        ctx = cls(
            company_name=data.get("company_name", ""),
            industry=data.get("industry", ""),
            fiscal_year=data.get("fiscal_year", "January - December"),
            base_currency=data.get("base_currency", "USD"),
            reporting_entity=data.get("reporting_entity", "Consolidated (all subsidiaries)"),
            monthly_close_deadline=data.get("monthly_close_deadline", "5th business day"),
            quarterly_close_deadline=data.get("quarterly_close_deadline", "10th business day"),
            annual_close_deadline=data.get("annual_close_deadline", "January 31st"),
            revenue_recognition=data.get("revenue_recognition", "Accrual basis (ASC 606)"),
            cogs_definition=data.get("cogs_definition", ""),
            gross_margin_target=data.get("gross_margin_target", 60.0),
            operating_margin_target=data.get("operating_margin_target", 25.0),
            ebitda_margin_target=data.get("ebitda_margin_target", 30.0),
            materiality_threshold_pct=data.get("materiality_threshold_pct", 2.0),
            date_format=data.get("date_format", "YYYY-MM-DD"),
            currency_symbol=data.get("currency_symbol", "$"),
            percentage_format=data.get("percentage_format", "one decimal place"),
            number_format=data.get("number_format", "round to nearest thousand"),
            depreciation_method=data.get("depreciation_method", "Straight-line"),
            current_period=data.get("current_period", ""),
            comparison_period=data.get("comparison_period", ""),
            forecast_period=data.get("forecast_period", ""),
        )
        if "fiscal_calendar" in data:
            ctx.fiscal_calendar = dict(data["fiscal_calendar"])
        if "revenue_exclusions" in data:
            ctx.revenue_exclusions = list(data["revenue_exclusions"])
        if "cogs_included" in data:
            ctx.cogs_included = list(data["cogs_included"])
        if "cogs_excluded" in data:
            ctx.cogs_excluded = list(data["cogs_excluded"])
        if "growth_targets" in data:
            ctx.growth_targets = dict(data["growth_targets"])
        if "efficiency_metrics" in data:
            ctx.efficiency_metrics = dict(data["efficiency_metrics"])
        if "working_capital_targets" in data:
            ctx.working_capital_targets = dict(data["working_capital_targets"])
        if "variance_thresholds" in data:
            ctx.variance_thresholds = {k: dict(v) for k, v in data["variance_thresholds"].items()}
        if "product_lines" in data:
            ctx.product_lines = [dict(p) for p in data["product_lines"]]
        if "product_statuses" in data:
            ctx.product_statuses = list(data["product_statuses"])
        if "geographic_regions" in data:
            ctx.geographic_regions = dict(data["geographic_regions"])
        if "customer_segments" in data:
            ctx.customer_segments = {k: dict(v) for k, v in data["customer_segments"].items()}
        if "branding_colors" in data:
            ctx.branding_colors = dict(data["branding_colors"])
        if "depreciation_useful_lives" in data:
            ctx.depreciation_useful_lives = dict(data["depreciation_useful_lives"])
        if "revenue_reserves" in data:
            ctx.revenue_reserves = dict(data["revenue_reserves"])
        if "capitalization_thresholds" in data:
            ctx.capitalization_thresholds = dict(data["capitalization_thresholds"])
        if "audit_trail_format" in data:
            ctx.audit_trail_format = list(data["audit_trail_format"])
        if "definitions" in data:
            ctx.definitions = dict(data["definitions"])
        if "extra" in data:
            ctx.extra = dict(data["extra"])
        return ctx
