from __future__ import annotations

from datetime import datetime
from typing import Any


def opex_analyst_role(data: dict[str, Any]) -> dict[str, Any]:
    ctx = data.get("shared_context", {})
    raw_data = data.get("raw_data", {})
    revenue_analysis = data.get("revenue_analysis", {})

    currency = ctx.get("currency_symbol", "$") or ctx.get("base_currency", "$")
    period = ctx.get("current_period", "Unknown")
    company = ctx.get("company_name", "Unknown")

    transactions = raw_data.get("transactions", [])
    expense_data = raw_data.get("expense_data", {})

    opex_transactions = [t for t in transactions if _is_opex(t)]
    total_revenue = revenue_analysis.get("total_revenue", 0)

    categories = [
        "sales_marketing", "rd", "general_admin", "facilities",
        "it", "professional_services", "travel", "payroll_taxes",
        "insurance", "utilities", "other",
    ]

    opex_by_category: dict[str, float] = {}
    monthly_opex: dict[str, float] = {}
    opex_by_department: dict[str, float] = {}
    category_labels = {
        "sales_marketing": "Sales & Marketing",
        "rd": "R&D",
        "general_admin": "General & Administrative",
        "facilities": "Facilities",
        "it": "IT",
        "professional_services": "Professional Services",
        "travel": "Travel",
        "payroll_taxes": "Payroll Taxes",
        "insurance": "Insurance",
        "utilities": "Utilities",
        "other": "Other",
    }

    for cat in categories:
        opex_by_category[cat] = 0

    for t in opex_transactions:
        cat = t.get("expense_category", "other")
        amt = t.get("amount", 0)
        pk = t.get("period", "unknown")
        dept = t.get("department", "unknown")

        if cat in opex_by_category:
            opex_by_category[cat] = opex_by_category.get(cat, 0) + amt
        else:
            opex_by_category["other"] = opex_by_category.get("other", 0) + amt
        monthly_opex[pk] = monthly_opex.get(pk, 0) + amt
        opex_by_department[dept] = opex_by_department.get(dept, 0) + amt

    total_opex = sum(opex_by_category.values())
    opex_as_pct_of_revenue = round(total_opex / total_revenue * 100, 1) if total_revenue else 0
    operating_income = total_revenue - total_opex
    operating_margin = round(operating_income / total_revenue * 100, 1) if total_revenue else 0

    opex_pct_by_category = {}
    if total_opex:
        for cat, amt in opex_by_category.items():
            opex_pct_by_category[category_labels.get(cat, cat)] = round(amt / total_opex * 100, 1)

    budgeted_opex = expense_data.get("budgeted_opex", 0)
    opex_variance = None
    if budgeted_opex and total_opex:
        var_pct = round((total_opex - budgeted_opex) / budgeted_opex * 100, 1)
        direction = "unfavorable" if total_opex > budgeted_opex else "favorable"
        opex_variance = {
            "actual": total_opex,
            "budget": budgeted_opex,
            "variance": total_opex - budgeted_opex,
            "variance_pct": var_pct,
            "direction": direction,
        }

    flags: list[str] = []
    recommendations: list[str] = []

    if budgeted_opex and opex_variance and abs(opex_variance["variance_pct"]) > 10:
        flags.append(
            f"Total OpEx variance {opex_variance['variance_pct']:+.1f}% vs budget — "
            f"{opex_variance['direction']}"
        )

    operating_margin_target = ctx.get("operating_margin_target", 25.0)
    if operating_margin < operating_margin_target:
        flags.append(
            f"Operating margin {operating_margin:.1f}% below target {operating_margin_target:.1f}%"
        )

    sg_a_categories = {"sales_marketing", "general_admin", "facilities", "it",
                        "professional_services", "travel", "other"}
    sg_a_total = sum(v for k, v in opex_by_category.items() if k in sg_a_categories)
    rd_total = opex_by_category.get("rd", 0)
    sg_a_pct = round(sg_a_total / total_opex * 100, 1) if total_opex else 0
    rd_pct = round(rd_total / total_opex * 100, 1) if total_opex else 0

    if sg_a_pct > 40:
        recommendations.append("SG&A is over 40% of OpEx — review cost optimization opportunities")
    if rd_pct < 10 and total_opex > 0:
        recommendations.append("R&D spend is under 10% of OpEx — consider increasing investment")

    top_expense_categories = sorted(
        [(category_labels.get(cat, cat), amt) for cat, amt in opex_by_category.items() if amt > 0],
        key=lambda x: x[1], reverse=True,
    )[:5]

    monthly_breakdown = []
    for m in sorted(monthly_opex):
        monthly_breakdown.append({"month": m, "opex": monthly_opex[m]})

    department_breakdown = []
    for dept, amt in sorted(opex_by_department.items(), key=lambda x: x[1], reverse=True):
        department_breakdown.append({"department": dept, "opex": amt})

    if not opex_transactions:
        flags.append("No OpEx transactions found — verify data completeness")

    continuous_improvement = [
        "Review departmental spending against budget monthly",
        "Track OpEx as percentage of revenue trend",
        "Identify automation opportunities in G&A",
    ]
    if operating_margin < operating_margin_target:
        gap = operating_margin_target - operating_margin
        continuous_improvement.insert(
            0,
            f"Target {gap:.1f}pp operating margin improvement through OpEx reduction",
        )

    report_lines = [
        f"# Operating Expense Analysis Report",
        f"**Company:** {company}  ",
        f"**Period:** {period}  ",
        f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}  ",
        "",
        "## Executive Summary",
        f"- **Total OpEx:** {currency}{total_opex:,.0f}",
        f"- **OpEx as % of Revenue:** {opex_as_pct_of_revenue:.1f}%",
        f"- **Operating Income:** {currency}{operating_income:,.0f}",
        f"- **Operating Margin:** {operating_margin:.1f}% (Target: {operating_margin_target:.1f}%)",
        "",
        "## Expense Category Breakdown",
    ]
    for label, amt in top_expense_categories:
        pct = round(amt / total_opex * 100, 1) if total_opex else 0
        report_lines.append(f"- **{label}:** {currency}{amt:,.0f} ({pct:.1f}%)")

    report_lines.extend([
        "",
        f"**SG&A Total:** {currency}{sg_a_total:,.0f} ({sg_a_pct:.1f}% of OpEx)",
        f"**R&D Total:** {currency}{rd_total:,.0f} ({rd_pct:.1f}% of OpEx)",
    ])

    if opex_variance:
        report_lines.extend([
            "",
            "## Variance Analysis",
            f"- **Budgeted OpEx:** {currency}{budgeted_opex:,.0f}",
            f"- **Actual vs Budget:** {opex_variance['variance']:,.0f} ({opex_variance['variance_pct']:+.1f}%) — {opex_variance['direction'].title()}",
        ])

    if monthly_breakdown:
        report_lines.extend(["", "## Monthly OpEx Trend", "| Month | OpEx |"])
        report_lines.append("|-------|------|")
        for m in monthly_breakdown:
            report_lines.append(f"| {m['month']} | {currency}{m['opex']:,.0f} |")

    if department_breakdown:
        report_lines.extend(["", "## Department Breakdown", "| Department | OpEx |"])
        report_lines.append("|------------|------|")
        for d in department_breakdown:
            report_lines.append(f"| {d['department']} | {currency}{d['opex']:,.0f} |")

    if flags:
        report_lines.extend(["", "## Flags", ""])
        report_lines.extend(f"- ⚠ {f}" for f in flags)

    if recommendations:
        report_lines.extend(["", "## Recommendations", ""])
        report_lines.extend(f"- {r}" for r in recommendations)

    report_lines.extend(["", "## Continuous Improvement", ""])
    report_lines.extend(f"- {ci}" for ci in continuous_improvement)

    handoff_lines = [
        f"## OpEx Analyst → Financial Controller Handoff",
        f"The OpEx analysis for {company} ({period}) is complete.",
        f"- Total OpEx: {currency}{total_opex:,.0f}",
        f"- Operating Margin: {operating_margin:.1f}% (Target: {operating_margin_target:.1f}%)",
        f"- **Top Expense:** {top_expense_categories[0][0] if top_expense_categories else 'N/A'}",
        f"- **Flags:** {len(flags)} items requiring attention",
    ]
    if opex_variance:
        handoff_lines.append(f"- Budget variance: {opex_variance['variance_pct']:+.1f}% ({opex_variance['direction']})")
    handoff_lines.extend([
        "",
        "**Key items for Financial Controller review:**",
    ])
    if opex_variance and abs(opex_variance['variance_pct']) > 10:
        handoff_lines.append(f"1. OpEx variance {opex_variance['variance_pct']:+.1f}% — review budget assumptions")
    if operating_margin < operating_margin_target:
        handoff_lines.append(f"2. Operating margin below target — confirm cost reduction strategy")
    handoff_lines.extend([
        f"3. Department-level expense data available for {len(department_breakdown)} departments",
        "",
        "*Handoff generated by OpEx Analyst*",
    ])

    return {
        "role": "OpEx Analyst",
        "period": period,
        "company": company,
        "total_opex": total_opex,
        "opex_by_category": opex_by_category,
        "opex_pct_by_category": opex_pct_by_category,
        "opex_as_pct_of_revenue": opex_as_pct_of_revenue,
        "opex_by_department": opex_by_department,
        "monthly_opex": monthly_opex,
        "operating_income": operating_income,
        "operating_margin": operating_margin,
        "sg_a_total": sg_a_total,
        "rd_total": rd_total,
        "sg_a_pct": sg_a_pct,
        "rd_pct": rd_pct,
        "top_expense_categories": top_expense_categories,
        "monthly_breakdown": monthly_breakdown,
        "department_breakdown": department_breakdown,
        "opex_variance": opex_variance,
        "opex_transaction_count": len(opex_transactions),
        "flags": flags,
        "recommendations": recommendations,
        "report": "\n".join(report_lines),
        "handoff": "\n".join(handoff_lines),
        "continuous_improvement": continuous_improvement,
    }


def _is_opex(t: dict[str, Any]) -> bool:
    txn_type = t.get("type", "").lower()
    if txn_type in ("opex", "operating_expense", "expense"):
        return True
    if t.get("expense_category") is not None:
        return True
    return False
