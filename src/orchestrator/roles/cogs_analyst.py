from __future__ import annotations

from datetime import datetime
from typing import Any


def cogs_analyst_role(data: dict[str, Any]) -> dict[str, Any]:
    ctx = data.get("shared_context", {})
    raw_data = data.get("raw_data", {})
    revenue_analysis = data.get("revenue_analysis", {})

    currency = ctx.get("currency_symbol", "$") or ctx.get("base_currency", "$")
    period = ctx.get("current_period", "Unknown")
    company = ctx.get("company_name", "Unknown")

    transactions = raw_data.get("transactions", [])
    products = raw_data.get("products", {})
    cost_data = raw_data.get("cost_data", {})

    cogs_transactions = [t for t in transactions if _is_cogs(t)]
    material_costs = sum(t.get("material_cost", 0) for t in cogs_transactions)
    labor_costs = sum(t.get("labor_cost", 0) for t in cogs_transactions)
    overhead_costs = sum(t.get("overhead_cost", 0) for t in cogs_transactions)
    total_cogs = material_costs + labor_costs + overhead_costs

    total_revenue = revenue_analysis.get("total_revenue", 0)
    gross_profit = total_revenue - total_cogs
    gross_margin_pct = (gross_profit / total_revenue * 100) if total_revenue else 0

    cost_by_category = {
        "materials": material_costs,
        "labor": labor_costs,
        "overhead": overhead_costs,
    }
    cogs_pct_by_category = {}
    if total_cogs:
        for cat, amt in cost_by_category.items():
            cogs_pct_by_category[cat] = round(amt / total_cogs * 100, 1)

    cogs_pct_of_revenue = round(total_cogs / total_revenue * 100, 1) if total_revenue else 0

    cost_by_product: dict[str, float] = {}
    cost_by_region: dict[str, float] = {}
    monthly_cogs: dict[str, float] = {}
    for t in cogs_transactions:
        prod = t.get("product", "unknown")
        reg = t.get("region", "unknown")
        amt = t.get("material_cost", 0) + t.get("labor_cost", 0) + t.get("overhead_cost", 0)
        pk = t.get("period", "unknown")
        cost_by_product[prod] = cost_by_product.get(prod, 0) + amt
        cost_by_region[reg] = cost_by_region.get(reg, 0) + amt
        monthly_cogs[pk] = monthly_cogs.get(pk, 0) + amt

    unit_costs: dict[str, float] = {}
    unit_counts: dict[str, int] = {}
    for t in cogs_transactions:
        prod = t.get("product", "unknown")
        qty = t.get("quantity", 0)
        m = t.get("material_cost", 0)
        l = t.get("labor_cost", 0)
        o = t.get("overhead_cost", 0)
        if qty:
            unit_costs[prod] = unit_costs.get(prod, 0) + (m + l + o) / qty
            unit_counts[prod] = unit_counts.get(prod, 0) + 1

    avg_unit_cost_by_product = {}
    for prod, total_uc in unit_costs.items():
        cnt = unit_counts.get(prod, 1)
        avg_unit_cost_by_product[prod] = round(total_uc / cnt, 2)

    flags: list[str] = []
    recommendations: list[str] = []
    if total_revenue and gross_margin_pct < ctx.get("gross_margin_target", 60.0):
        flags.append(
            f"Gross margin {gross_margin_pct:.1f}% below target {ctx.get('gross_margin_target', 60.0):.1f}%"
        )
    if cogs_pct_of_revenue > 50:
        flags.append(f"COGS is {cogs_pct_of_revenue:.1f}% of revenue — above 50% threshold")
    if material_costs > total_cogs * 0.7:
        recommendations.append("Review material sourcing — material costs dominate COGS")
    if labor_costs > total_cogs * 0.5:
        recommendations.append("Evaluate labor efficiency — labor costs exceed 50% of COGS")

    budgeted_cogs = cost_data.get("budgeted_cogs", 0)
    cogs_variance = None
    if budgeted_cogs and total_cogs:
        var_pct = round((total_cogs - budgeted_cogs) / budgeted_cogs * 100, 1)
        direction = "unfavorable" if total_cogs > budgeted_cogs else "favorable"
        cogs_variance = {
            "actual": total_cogs,
            "budget": budgeted_cogs,
            "variance": total_cogs - budgeted_cogs,
            "variance_pct": var_pct,
            "direction": direction,
        }
        if abs(var_pct) > 10:
            flags.append(f"COGS variance {var_pct:+.1f}% vs budget — requires review")

    product_breakdown = []
    for prod, rev in revenue_analysis.get("revenue_by_product", {}).items():
        prod_cogs = cost_by_product.get(prod, 0)
        prod_gp = rev - prod_cogs
        prod_gm = (prod_gp / rev * 100) if rev else 0
        product_breakdown.append({
            "name": prod, "revenue": rev, "cogs": prod_cogs,
            "gross_profit": prod_gp, "gross_margin_pct": round(prod_gm, 1),
        })
    product_breakdown.sort(key=lambda x: x["cogs"], reverse=True)

    monthly_breakdown = []
    for m in sorted(monthly_cogs):
        monthly_breakdown.append({"month": m, "cogs": monthly_cogs[m]})

    region_breakdown = []
    for reg, amt in sorted(cost_by_region.items(), key=lambda x: x[1], reverse=True):
        region_breakdown.append({"name": reg, "cogs": amt})

    if not cogs_transactions:
        flags.append("No COGS transactions found — verify data completeness")

    cogs_def = ctx.get("cogs_definition", "Direct Materials + Direct Labor + Manufacturing Overhead")
    cogs_included = ctx.get("cogs_included", [])
    cogs_excluded = ctx.get("cogs_excluded", [])

    continuous_improvement = [
        "Monitor unit-level cost trends month over month",
        "Review material variance against standard costs",
        "Track labor productivity metrics",
    ]
    if gross_margin_pct < ctx.get("gross_margin_target", 60.0):
        continuous_improvement.insert(0, f"Focus on reducing COGS by 1-2% to close the {ctx.get('gross_margin_target', 60.0) - gross_margin_pct:.1f}pp margin gap")

    report_lines = [
        f"# COGS Analysis Report",
        f"**Company:** {company}  ",
        f"**Period:** {period}  ",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}  ",
        f"**Definition:** {cogs_def}  ",
        f"**Included:** {', '.join(cogs_included)}  ",
        f"**Excluded:** {', '.join(cogs_excluded)}  ",
        "",
        "## Executive Summary",
        f"- **Total COGS:** {currency}{total_cogs:,.0f}",
        f"- **COGS as % of Revenue:** {cogs_pct_of_revenue:.1f}%",
        f"- **Gross Profit:** {currency}{gross_profit:,.0f}",
        f"- **Gross Margin:** {gross_margin_pct:.1f}%",
        f"- **Target Gross Margin:** {ctx.get('gross_margin_target', 60.0):.1f}%",
        "",
        "## Cost Category Breakdown",
    ]
    for cat, amt in sorted(cost_by_category.items(), key=lambda x: x[1], reverse=True):
        pct = cogs_pct_by_category.get(cat, 0)
        report_lines.append(f"- **{cat.title()}:** {currency}{amt:,.0f} ({pct:.1f}% of COGS)")

    if cogs_variance:
        report_lines.extend([
            "",
            "## Variance Analysis",
            f"- **Budgeted COGS:** {currency}{budgeted_cogs:,.0f}",
            f"- **Actual vs Budget:** {cogs_variance['variance']:,.0f} ({cogs_variance['variance_pct']:+.1f}%) — {cogs_variance['direction'].title()}",
        ])

    report_lines.extend([
        "",
        "## Product Margin Analysis",
        "| Product | Revenue | COGS | Gross Profit | Gross Margin |",
        "|---------|---------|------|-------------|-------------|",
    ])
    for p in product_breakdown:
        report_lines.append(
            f"| {p['name']} | {currency}{p['revenue']:,.0f} | {currency}{p['cogs']:,.0f} "
            f"| {currency}{p['gross_profit']:,.0f} | {p['gross_margin_pct']:.1f}% |"
        )

    if monthly_breakdown:
        report_lines.extend(["", "## Monthly COGS Trend", "| Month | COGS |"])
        report_lines.append("|-------|------|")
        for m in monthly_breakdown:
            report_lines.append(f"| {m['month']} | {currency}{m['cogs']:,.0f} |")

    if avg_unit_cost_by_product:
        report_lines.extend(["", "## Unit Cost Analysis", "| Product | Avg Unit Cost |"])
        report_lines.append("|---------|--------------|")
        for prod, uc in sorted(avg_unit_cost_by_product.items()):
            report_lines.append(f"| {prod} | {currency}{uc:,.2f} |")

    if flags:
        report_lines.extend(["", "## Flags", ""])
        report_lines.extend(f"- ⚠ {f}" for f in flags)

    if recommendations:
        report_lines.extend(["", "## Recommendations", ""])
        report_lines.extend(f"- {r}" for r in recommendations)

    report_lines.extend(["", "## Continuous Improvement", ""])
    report_lines.extend(f"- {ci}" for ci in continuous_improvement)

    handoff_lines = [
        f"## COGS Analyst → Financial Controller Handoff",
        f"The COGS analysis for {company} ({period}) is complete.",
        f"- Total COGS: {currency}{total_cogs:,.0f}",
        f"- Gross Margin: {gross_margin_pct:.1f}%",
        f"- **Flags:** {len(flags)} items requiring attention",
    ]
    if cogs_variance:
        handoff_lines.append(f"- Budget variance: {cogs_variance['variance_pct']:+.1f}% ({cogs_variance['direction']})")
    handoff_lines.extend([
        "",
        "**Key items for Financial Controller review:**",
    ])
    if cogs_variance and abs(cogs_variance['variance_pct']) > 10:
        handoff_lines.append(f"1. COGS variance {cogs_variance['variance_pct']:+.1f}% — verify costing methodology")
    if gross_margin_pct < ctx.get("gross_margin_target", 60.0):
        handoff_lines.append(f"2. Gross margin below target — confirm margin improvement plan")
    handoff_lines.extend([
        f"3. Product margin data available for {len(product_breakdown)} products",
        "",
        "*Handoff generated by COGS Analyst*",
    ])

    return {
        "role": "COGS Analyst",
        "period": period,
        "company": company,
        "total_cogs": total_cogs,
        "material_costs": material_costs,
        "labor_costs": labor_costs,
        "overhead_costs": overhead_costs,
        "cost_by_category": cost_by_category,
        "cogs_pct_by_category": cogs_pct_by_category,
        "cogs_pct_of_revenue": cogs_pct_of_revenue,
        "cost_by_product": cost_by_product,
        "cost_by_region": cost_by_region,
        "monthly_cogs": monthly_cogs,
        "gross_profit": gross_profit,
        "gross_margin_pct": round(gross_margin_pct, 1),
        "product_breakdown": product_breakdown,
        "monthly_breakdown": monthly_breakdown,
        "region_breakdown": region_breakdown,
        "avg_unit_cost_by_product": avg_unit_cost_by_product,
        "cogs_variance": cogs_variance,
        "cogs_transaction_count": len(cogs_transactions),
        "flags": flags,
        "recommendations": recommendations,
        "report": "\n".join(report_lines),
        "handoff": "\n".join(handoff_lines),
        "continuous_improvement": continuous_improvement,
        "definitions": {
            "cogs_definition": cogs_def,
            "cogs_included": cogs_included,
            "cogs_excluded": cogs_excluded,
        },
    }


def _is_cogs(t: dict[str, Any]) -> bool:
    txn_type = t.get("type", "").lower()
    if txn_type in "cogs":
        return True
    if t.get("material_cost") is not None or t.get("labor_cost") is not None or t.get("overhead_cost") is not None:
        return True
    return False
