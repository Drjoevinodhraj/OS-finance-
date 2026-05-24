from __future__ import annotations

from typing import Any


def report_generator_role(data: dict[str, Any]) -> dict[str, Any]:
    ctx = data.get("shared_context", {})
    revenue_analysis = data.get("revenue_analysis", {})
    controller_output = data.get("controller_output", {})

    company = ctx.get("company_name", "Your Company")
    period = ctx.get("current_period", "Current Period")
    currency = ctx.get("currency", "USD")

    total_revenue = revenue_analysis.get("total_revenue", 0)
    transaction_count = revenue_analysis.get("transaction_count", 0)
    avg_ticket = revenue_analysis.get("average_ticket", 0)
    product_breakdown = revenue_analysis.get("product_breakdown", [])
    region_breakdown = revenue_analysis.get("region_breakdown", [])
    customer_breakdown = revenue_analysis.get("customer_breakdown", [])
    monthly_breakdown = revenue_analysis.get("monthly_breakdown", [])
    monthly_revenue = revenue_analysis.get("monthly_revenue", {})
    flags = revenue_analysis.get("flags", [])
    recommendations = revenue_analysis.get("recommendations", [])
    data_quality = revenue_analysis.get("data_quality", 100)

    variances = controller_output.get("variances", {})
    controller_flags = controller_output.get("flags", [])
    exceptions = controller_output.get("exceptions", [])
    verification = controller_output.get("verification_status", "unknown")
    certification = controller_output.get("certification", "unknown")

    status_icon = "✅" if verification == "verified" else "⚠️"
    cert_icon = "✅" if certification == "approved" else "⚠️"

    budget_var = variances.get("actual_vs_budget", {})
    budget_line = _budget_line(budget_var, currency)

    all_flags = list(flags) + list(controller_flags)

    exec_summary = _build_executive_summary(
        company, period, currency, total_revenue, transaction_count, avg_ticket,
        verification, cert_icon, data_quality, budget_line, all_flags,
    )

    product_rows = [
        [r["name"], f"{currency} {_fmt(r['revenue'])}", f"{r['pct']:.1f}%"]
        for r in product_breakdown
    ]
    region_rows = [
        [r["name"], f"{currency} {_fmt(r['revenue'])}", f"{r['pct']:.1f}%"]
        for r in region_breakdown
    ]
    monthly_rows = [
        [m["month"], f"{currency} {_fmt(m['revenue'])}", f"{m['pct']:.1f}%"]
        for m in monthly_breakdown
    ]
    variance_rows = []
    for var_name, var_data in variances.items():
        if isinstance(var_data, dict):
            vpct = var_data.get("variance_pct")
            variance_rows.append([
                var_name.replace("_", " ").title(),
                _fmt(var_data.get("actual")),
                _fmt(var_data.get("budget")),
                f"{vpct:+.1f}%" if vpct is not None else "N/A",
            ])

    strengths = _build_strengths(budget_var, data_quality, product_breakdown)
    improvements = _build_improvements(all_flags, region_breakdown)

    slides = _build_slides(
        company, period, currency, total_revenue, transaction_count, avg_ticket,
        budget_var, verification, cert_icon, product_rows, region_rows, monthly_rows,
        variance_rows, strengths, improvements, recommendations, all_flags,
        monthly_revenue, customer_breakdown,
    )

    full_report_lines = [
        f"# {company} — {period} Financial Report",
        f"**Revenue:** {currency} {_fmt(total_revenue)}",
        f"**Transactions:** {transaction_count}",
        f"**Verification:** {status_icon} {verification}",
        f"**Data Quality:** {data_quality}%",
    ]
    if budget_var:
        full_report_lines.append(
            f"**vs Budget:** {budget_var.get('direction', 'N/A').title()} "
            f"({budget_var.get('variance_pct', 0):+.1f}%)"
        )

    return {
        "role": "Report Generator",
        "executive_summary": exec_summary,
        "full_report": "\n".join(full_report_lines),
        "slides": slides,
        "key_metrics": {
            "total_revenue": total_revenue,
            "transaction_count": transaction_count,
            "average_ticket": avg_ticket,
            "budget_variance": budget_var.get("variance_pct") if budget_var else None,
            "verification": verification,
            "certification": certification,
            "flag_count": len(all_flags),
            "data_quality": data_quality,
        },
        "strengths": strengths,
        "improvements": improvements,
        "recommendations": recommendations,
        "product_rows": product_rows,
        "region_rows": region_rows,
        "customer_breakdown": [
            {"name": c["name"], "revenue": c["revenue"], "pct": c["pct"]}
            for c in customer_breakdown
        ],
        "status": "complete",
    }


def _budget_line(budget_var: dict, currency: str) -> str:
    if not budget_var:
        return ""
    vpct = budget_var.get("variance_pct", 0)
    direction = budget_var.get("direction", "flat")
    icon = "🟢" if vpct and vpct > 0 else "🟡" if vpct and vpct < 0 else "⚪"
    return (
        f"{icon} **vs Budget:** {currency} {_fmt(budget_var.get('actual', 0))} "
        f"vs {currency} {_fmt(budget_var.get('budget', 0))} "
        f"({vpct:+.1f}%, {direction})"
    )


def _build_executive_summary(
    company: str, period: str, currency: str, revenue: float, tx_count: int,
    avg_ticket: float, verification: str, cert_icon: str, data_quality: int,
    budget_line: str, flags: list[str],
) -> str:
    lines = [
        f"## Executive Summary — {company}",
        f"**Period:** {period}",
        "",
        "### 📈 Key Metrics",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| **Total Revenue** | {currency} {_fmt(revenue)} |",
        f"| **Transactions** | {tx_count} |",
        f"| **Average Ticket** | {currency} {_fmt(avg_ticket)} |",
        f"| **Verification** | {cert_icon} {verification} |",
        f"| **Data Quality** | {data_quality}% |",
    ]
    if budget_line:
        lines.append("")
        lines.append(budget_line)
    if flags:
        lines.append("")
        lines.append("### ⚠️ Flags")
        for f in flags:
            lines.append(f"- {f}")
    return "\n".join(lines)


def _build_strengths(budget_var: dict, data_quality: int, product_breakdown: list) -> list[str]:
    s = []
    if budget_var and budget_var.get("variance_pct", 0) > 0:
        s.append(f"Beat revenue budget by {budget_var['variance_pct']:.1f}%")
    if data_quality >= 95:
        s.append(f"Data quality at {data_quality}% — clean data")
    if product_breakdown:
        top = max(product_breakdown, key=lambda x: x["pct"])
        if top["pct"] < 50:
            s.append("Healthy product mix — no single product dominates")
    return s


def _build_improvements(flags: list[str], region_breakdown: list) -> list[str]:
    imp = []
    low_regions = [r for r in region_breakdown if r["pct"] < 20]
    for r in low_regions:
        imp.append(f"{r['name']} region at {r['pct']:.1f}% — needs attention")
    if not imp:
        imp.append("No critical areas identified")
    return imp


def _build_slides(
    company, period, currency, revenue, tx_count, avg_ticket,
    budget_var, verification, cert_icon, product_rows, region_rows,
    monthly_rows, variance_rows, strengths, improvements,
    recommendations, all_flags, monthly_revenue, customer_breakdown,
) -> list[dict]:
    slides = [
        {
            "title": f"{company} — {period} Financial Review",
            "type": "title",
            "subtitle": "Prepared by AI Finance Team",
        },
        {
            "title": "Executive Summary",
            "type": "dashboard",
            "metrics": {
                "Revenue": f"{currency} {_fmt(revenue)}",
                "Transactions": str(tx_count),
                "Avg Deal": f"{currency} {_fmt(avg_ticket)}",
            },
        },
        {
            "title": "Revenue Trend",
            "type": "chart",
            "data": {k: v for k, v in sorted(monthly_revenue.items())},
        },
    ]
    if variance_rows:
        slides.append({
            "title": "Budget Performance",
            "type": "table",
            "headers": ["Metric", "Actual", "Budget", "Variance"],
            "rows": variance_rows,
        })
    slides.extend([
        {
            "title": "Product Mix",
            "type": "table",
            "headers": ["Product", "Revenue", "% of Total"],
            "rows": product_rows,
        },
        {
            "title": "Regional Performance",
            "type": "table",
            "headers": ["Region", "Revenue", "% of Total"],
            "rows": region_rows,
        },
        {
            "title": "Customer Segmentation",
            "type": "breakdown",
            "data": [{"name": c["name"], "pct": c["pct"]} for c in customer_breakdown],
        },
        {
            "title": "Key Insights",
            "type": "bullets",
            "items": strengths[:3],
        },
        {
            "title": "Areas for Improvement",
            "type": "bullets",
            "items": improvements[:3],
        },
        {
            "title": "Recommended Actions",
            "type": "bullets",
            "items": recommendations[:3] if recommendations else ["Review revenue strategy"],
        },
        {
            "title": "Month-over-Month",
            "type": "table",
            "headers": ["Month", "Revenue", "% of Quarter"],
            "rows": monthly_rows,
        },
        {
            "title": "Appendix",
            "type": "data",
            "notes": all_flags,
        },
    ])
    return slides


def _fmt(val: Any) -> str:
    if val is None:
        return "N/A"
    if isinstance(val, float):
        return f"{val:,.0f}"
    return str(val)
