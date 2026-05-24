from __future__ import annotations

from datetime import datetime
from typing import Any


def fpna_analyst_role(data: dict[str, Any]) -> dict[str, Any]:
    ctx = data.get("shared_context", {})
    raw_data = data.get("raw_data", {})
    revenue_analysis = data.get("revenue_analysis", {})
    cogs_analysis = data.get("cogs_analysis", {})
    opex_analysis = data.get("opex_analysis", {})

    currency = ctx.get("currency_symbol", "$") or ctx.get("base_currency", "$")
    period = ctx.get("current_period", "Unknown")
    company = ctx.get("company_name", "Unknown")
    forecast_period = ctx.get("forecast_period", "Next Period")

    total_revenue = revenue_analysis.get("total_revenue", 0)
    total_cogs = cogs_analysis.get("total_cogs", 0)
    total_opex = opex_analysis.get("total_opex", 0)
    gross_profit = cogs_analysis.get("gross_profit", total_revenue - total_cogs)
    operating_income = opex_analysis.get("operating_income", gross_profit - total_opex)
    gross_margin = cogs_analysis.get("gross_margin_pct",
                                      round(gross_profit / total_revenue * 100, 1) if total_revenue else 0)
    operating_margin = opex_analysis.get("operating_margin",
                                          round(operating_income / total_revenue * 100, 1) if total_revenue else 0)

    budget_data = raw_data.get("budget_data", {})
    budgeted_revenue = budget_data.get("budgeted_revenue", 0)
    budgeted_cogs = budget_data.get("budgeted_cogs", 0)
    budgeted_opex = budget_data.get("budgeted_opex", 0)
    budgeted_ebitda = budget_data.get("budgeted_ebitda", 0)

    ebitda = operating_income  # simplified: no D&A in these roles
    net_income = ebitda
    budgeted_net_income = budgeted_ebitda or (budgeted_revenue - budgeted_cogs - budgeted_opex)

    revenue_var = _calc_variance(total_revenue, budgeted_revenue, "Revenue")
    cogs_var = _calc_variance(total_cogs, budgeted_cogs, "COGS")
    opex_var = _calc_variance(total_opex, budgeted_opex, "OpEx")
    ebitda_var = _calc_variance(ebitda, budgeted_net_income, "EBITDA")

    variances = {}
    for v in [revenue_var, cogs_var, opex_var, ebitda_var]:
        if v:
            variances[v["name"]] = v

    kpi_definitions = {
        "total_revenue": total_revenue,
        "total_cogs": total_cogs,
        "gross_profit": gross_profit,
        "gross_margin_pct": gross_margin,
        "total_opex": total_opex,
        "operating_income": operating_income,
        "operating_margin_pct": operating_margin,
        "ebitda": ebitda,
        "net_income": net_income,
        "ebitda_margin_pct": round(ebitda / total_revenue * 100, 1) if total_revenue else 0,
    }

    forecast_method = raw_data.get("forecast_method", "linear extrapolation")
    growth_rate = revenue_analysis.get("growth_rates", {}).get("overall", 0)
    forecast_revenue = total_revenue * (1 + growth_rate / 100) if growth_rate else total_revenue
    forecast_gross_margin = raw_data.get("forecast_gross_margin_pct", gross_margin)
    forecast_cogs = forecast_revenue * (1 - forecast_gross_margin / 100) if forecast_gross_margin else total_cogs
    forecast_opex_growth = raw_data.get("forecast_opex_growth_pct", 3.0)
    forecast_opex = total_opex * (1 + forecast_opex_growth / 100)
    forecast_operating_income = forecast_revenue - forecast_cogs - forecast_opex

    forecast = {
        "period": forecast_period,
        "method": forecast_method,
        "revenue": round(forecast_revenue, 2),
        "cogs": round(forecast_cogs, 2),
        "opex": round(forecast_opex, 2),
        "operating_income": round(forecast_operating_income, 2),
        "gross_margin_pct": round(forecast_gross_margin, 1),
        "ebitda_margin_pct": round(forecast_operating_income / forecast_revenue * 100, 1) if forecast_revenue else 0,
    }

    growth_targets = ctx.get("growth_targets", {})
    rt = growth_targets.get("revenue_growth_yoy", 0.20)
    revenue_growth_actual = growth_rate / 100
    ebitda_target = ctx.get("ebitda_margin_target", 30.0)

    flags: list[str] = []
    recommendations: list[str] = []

    for v in variances.values():
        vpct = v.get("variance_pct", 0)
        if abs(vpct) > 20:
            flags.append(f"{v['name']} variance {vpct:+.1f}% — critical, escalate")
        elif abs(vpct) > 10:
            flags.append(f"{v['name']} variance {vpct:+.1f}% — requires review")

    if kpi_definitions["ebitda_margin_pct"] < ebitda_target:
        flags.append(
            f"EBITDA margin {kpi_definitions['ebitda_margin_pct']:.1f}% below target {ebitda_target:.1f}%"
        )
    if revenue_growth_actual < rt:
        flags.append(
            f"Revenue growth {revenue_growth_actual*100:.1f}% below target {rt*100:.0f}%"
        )

    if kpi_definitions["ebitda_margin_pct"] < ebitda_target:
        gap = ebitda_target - kpi_definitions["ebitda_margin_pct"]
        recommendations.append(
            f"Improve EBITDA margin by {gap:.1f}pp through revenue growth and cost optimization"
        )
    if forecast["operating_income"] < operating_income:
        recommendations.append(
            "Forecast shows declining operating income — review cost structure"
        )
    recommendations.append("Update forecast with latest actuals and market conditions")

    if not total_revenue:
        flags.append("No revenue data available for FP&A analysis")

    kpi_breakdown = [
        {"kpi": "Revenue", "actual": total_revenue, "budget": budgeted_revenue,
         "var_pct": revenue_var["variance_pct"] if revenue_var else 0,
         "status": "on_track" if revenue_var and abs(revenue_var["variance_pct"]) < 5 else "review"},
        {"kpi": "Gross Margin", "actual": gross_margin, "budget": ctx.get("gross_margin_target", 60.0),
         "var_pct": gross_margin - ctx.get("gross_margin_target", 60.0),
         "status": "on_track" if gross_margin >= ctx.get("gross_margin_target", 60.0) else "review"},
        {"kpi": "Operating Margin", "actual": operating_margin, "budget": ctx.get("operating_margin_target", 25.0),
         "var_pct": operating_margin - ctx.get("operating_margin_target", 25.0),
         "status": "on_track" if operating_margin >= ctx.get("operating_margin_target", 25.0) else "review"},
        {"kpi": "EBITDA Margin", "actual": kpi_definitions["ebitda_margin_pct"],
         "budget": ebitda_target,
         "var_pct": kpi_definitions["ebitda_margin_pct"] - ebitda_target,
         "status": "on_track" if kpi_definitions["ebitda_margin_pct"] >= ebitda_target else "review"},
    ]

    continuous_improvement = [
        "Refine forecast model with rolling 12-month projections",
        "Monitor revenue growth rate vs target monthly",
        "Review cost structure for efficiency improvements",
    ]
    if revenue_growth_actual < rt:
        continuous_improvement.insert(
            0,
            f"Bridge revenue growth gap of {(rt - revenue_growth_actual)*100:.1f}pp",
        )

    report_lines = [
        f"# FP&A Analysis Report",
        f"**Company:** {company}  ",
        f"**Period:** {period}  ",
        f"**Forecast Period:** {forecast_period}  ",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}  ",
        "",
        "## Executive Summary",
        f"- **Revenue:** {currency}{total_revenue:,.0f}",
        f"- **Gross Margin:** {gross_margin:.1f}%",
        f"- **Operating Margin:** {operating_margin:.1f}%",
        f"- **EBITDA Margin:** {kpi_definitions['ebitda_margin_pct']:.1f}% (Target: {ebitda_target:.1f}%)",
        f"- **Forecast Revenue ({forecast_period}):** {currency}{forecast['revenue']:,.0f}",
        "",
        "## Variance Analysis",
        "| KPI | Actual | Budget | Variance % |",
        "|-----|--------|--------|-----------|",
    ]
    for v in [revenue_var, cogs_var, opex_var, ebitda_var]:
        if v:
            report_lines.append(
                f"| {v['name']} | {currency}{v.get('actual', 0):,.0f} | {currency}{v.get('budget', 0):,.0f} "
                f"| {v.get('variance_pct', 0):+.1f}% |"
            )

    report_lines.extend([
        "",
        "## KPI Dashboard",
        "| KPI | Actual | Target | Variance | Status |",
        "|-----|--------|--------|----------|--------|",
    ])
    for k in kpi_breakdown:
        var_s = f"{k['var_pct']:+.1f}%" if isinstance(k['var_pct'], float) else f"{k['var_pct']}"
        report_lines.append(f"| {k['kpi']} | {k['actual']} | {k['budget']} | {var_s} | {k['status']} |")

    report_lines.extend([
        "",
        "## Forecast",
        f"- **Method:** {forecast_method}",
        f"- **Expected Revenue:** {currency}{forecast['revenue']:,.0f}",
        f"- **Expected Gross Margin:** {forecast['gross_margin_pct']:.1f}%",
        f"- **Expected Operating Income:** {currency}{forecast['operating_income']:,.0f}",
        f"- **Expected EBITDA Margin:** {forecast['ebitda_margin_pct']:.1f}%",
    ])

    if flags:
        report_lines.extend(["", "## Flags", ""])
        report_lines.extend(f"- ⚠ {f}" for f in flags)

    if recommendations:
        report_lines.extend(["", "## Strategic Recommendations", ""])
        report_lines.extend(f"- {r}" for r in recommendations)

    report_lines.extend(["", "## Continuous Improvement", ""])
    report_lines.extend(f"- {ci}" for ci in continuous_improvement)

    handoff_lines = [
        f"## FP&A Analyst → Report Generator Handoff",
        f"The FP&A analysis for {company} ({period}) is complete.",
        f"- **Actual Revenue:** {currency}{total_revenue:,.0f}",
        f"- **Actual EBITDA Margin:** {kpi_definitions['ebitda_margin_pct']:.1f}%",
        f"- **Forecast ({forecast_period}):** {currency}{forecast['revenue']:,.0f}",
        f"- **Flags:** {len(flags)} items",
        "",
        "**Key items for Report Generator:**",
    ]
    for k in kpi_breakdown:
        if k["status"] == "review":
            handoff_lines.append(f"- {k['kpi']} requires attention ({k['var_pct']:+.1f}% vs target)")
    handoff_lines.extend([
        "",
        f"*Handoff generated by FP&A Analyst*",
    ])

    return {
        "role": "FP&A Analyst",
        "period": period,
        "company": company,
        "forecast_period": forecast_period,
        "kpi_definitions": kpi_definitions,
        "kpi_breakdown": kpi_breakdown,
        "variances": variances,
        "forecast": forecast,
        "flags": flags,
        "recommendations": recommendations,
        "report": "\n".join(report_lines),
        "handoff": "\n".join(handoff_lines),
        "continuous_improvement": continuous_improvement,
    }


def _calc_variance(
    actual: float, budget: float, name: str
) -> dict[str, Any] | None:
    if not budget:
        return None
    var_pct = round((actual - budget) / budget * 100, 1)
    direction = "favorable" if (actual >= budget and name != "COGS" and name != "OpEx") or \
        (actual <= budget and name in ("COGS", "OpEx")) else "unfavorable"
    return {
        "name": name,
        "actual": actual,
        "budget": budget,
        "variance": actual - budget,
        "variance_pct": var_pct,
        "direction": direction,
    }
