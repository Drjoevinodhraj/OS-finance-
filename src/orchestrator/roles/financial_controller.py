from __future__ import annotations

from datetime import datetime
from typing import Any


def financial_controller_role(data: dict[str, Any]) -> dict[str, Any]:
    ctx = data.get("shared_context", {})
    revenue_analysis = data.get("revenue_analysis", {})
    budget_data = data.get("budget_data", {})
    prior_actuals = data.get("prior_actuals", {})

    total_revenue = revenue_analysis.get("total_revenue", 0)
    budgeted_revenue = budget_data.get("budgeted_revenue", 0)
    prior_revenue = prior_actuals.get("total_revenue", 0) if isinstance(prior_actuals, dict) else 0
    product_revenue = revenue_analysis.get("revenue_by_product", {})
    monthly_revenue = revenue_analysis.get("monthly_revenue", {})
    records_processed = revenue_analysis.get("records_processed", 0)
    records_excluded = revenue_analysis.get("records_excluded", 0)
    data_quality = revenue_analysis.get("data_quality", 100)
    total_returns = revenue_analysis.get("total_returns", 0)
    total_discounts = revenue_analysis.get("total_discounts", 0)
    growth_rates = revenue_analysis.get("growth_rates", {})

    variances: dict[str, Any] = {}
    flags: list[str] = []
    calculation_notes: list[str] = []
    reconciliations: list[str] = []

    _verify_calculations(
        revenue_analysis, calculation_notes, reconciliations,
        product_revenue, monthly_revenue,
    )

    actual_vs_budget = _variance_analysis(total_revenue, budgeted_revenue, ctx)
    if actual_vs_budget:
        variances["actual_vs_budget"] = actual_vs_budget
        severity = actual_vs_budget.get("severity", {})
        vpct = actual_vs_budget.get("variance_pct")
        if vpct is not None:
            if severity.get("level") == "red":
                flags.append(
                    f"Revenue variance {vpct:+.1f}% exceeds 20% threshold — escalate to executive review"
                )
            elif severity.get("level") == "orange":
                flags.append(
                    f"Revenue variance {vpct:+.1f}% exceeds 10% threshold — requires written explanation"
                )
            elif severity.get("level") == "yellow":
                flags.append(
                    f"Revenue variance {vpct:+.1f}% exceeds 5% monitoring threshold"
                )

    prior_variance = _period_comparison(total_revenue, prior_revenue)
    if prior_variance:
        variances["vs_prior_period"] = prior_variance
        chg = prior_variance.get("change_pct")
        if chg is not None and abs(chg) > 20:
            flags.append(
                f"Revenue changed {chg:+.1f}% vs prior period — significant shift"
            )

    exceptions = _build_exceptions(variances, calculation_notes, flags)

    has_calc_errors = bool(calculation_notes)
    has_critical = any("20%" in f for f in flags) or any("10%" in f for f in flags)
    if has_calc_errors:
        certification = "rejected"
    elif has_critical:
        certification = "requires_review"
    else:
        certification = "approved"

    verification_status = "failed" if has_calc_errors else "verified"

    confidence = _compute_confidence(data_quality, has_calc_errors, flags)

    materiality = _assess_materiality(total_revenue, budgeted_revenue, ctx)

    audit_trail = _build_audit_trail(
        revenue_analysis, total_revenue, budgeted_revenue, prior_revenue,
        variances, has_calc_errors,
    )

    rejected_reason = None
    if certification == "rejected":
        rejected_reason = "; ".join(calculation_notes)

    report = _build_report(
        ctx, total_revenue, budgeted_revenue, prior_revenue,
        variances, flags, exceptions, reconciliations,
        verification_status, certification, confidence,
        materiality, data_quality, records_processed, records_excluded,
        audit_trail,
    )

    handoff = _build_handoff(
        certification, confidence, verification_status,
        variances, flags,
    )

    improvement_notes = _build_improvement_notes(
        calculation_notes, flags, data_quality,
    )

    result = {
        "role": "Financial Controller",
        "verification_status": verification_status,
        "certification": certification,
        "rejected_reason": rejected_reason,
        "total_revenue": total_revenue,
        "budgeted_revenue": budgeted_revenue,
        "prior_revenue": prior_revenue,
        "variances": variances,
        "flags": flags,
        "exceptions": exceptions,
        "calculation_notes": calculation_notes,
        "reconciliations": reconciliations,
        "records_processed": records_processed,
        "records_excluded": records_excluded,
        "data_quality_score": data_quality,
        "confidence": confidence,
        "materiality": materiality,
        "audit_trail": audit_trail,
        "report": report,
        "handoff": handoff,
        "continuous_improvement": improvement_notes,
        "pass_to_next": {
            "variances": variances,
            "flags": flags,
            "exceptions": exceptions,
            "verification_status": verification_status,
            "certification": certification,
            "confidence": confidence,
            "materiality": materiality,
        },
    }
    return result


def _verify_calculations(
    analysis: dict,
    notes: list[str],
    reconciliations: list[str],
    product_revenue: dict[str, float],
    monthly_revenue: dict[str, float],
) -> None:
    currency = "$"
    total = analysis.get("total_revenue", 0)

    if product_revenue:
        product_sum = sum(product_revenue.values())
        if abs(product_sum - total) < 0.01:
            reconciliations.append(
                f"Product revenue reconciles: sum = {currency}{product_sum:,.0f} vs total = {currency}{total:,.0f}"
            )
        else:
            notes.append(
                f"Product revenue {currency}{product_sum:,.0f} does not match total {currency}{total:,.0f}"
            )

    if monthly_revenue:
        monthly_sum = sum(monthly_revenue.values())
        if abs(monthly_sum - total) < 0.01:
            reconciliations.append(
                f"Monthly revenue reconciles: sum = {currency}{monthly_sum:,.0f} vs total = {currency}{total:,.0f}"
            )
        else:
            notes.append(
                f"Monthly revenue {currency}{monthly_sum:,.0f} does not match total {currency}{total:,.0f}"
            )


def _variance_analysis(
    actual: float, budget: float, ctx: dict | None
) -> dict[str, Any] | None:
    if budget == 0:
        return None
    variance_amt = actual - budget
    variance_pct = (variance_amt / budget) * 100
    direction = "favorable" if variance_pct >= 0 else "unfavorable"

    severity = {"level": "green", "color": "green", "action": "Monitor, no action"}
    abs_pct = abs(variance_pct)
    if abs_pct >= 20:
        severity = {"level": "red", "color": "red", "action": "Escalate immediately, executive review"}
    elif abs_pct >= 10:
        severity = {"level": "orange", "color": "orange", "action": "Requires written explanation"}
    elif abs_pct >= 5:
        severity = {"level": "yellow", "color": "yellow", "action": "Document in report, explain if material"}

    return {
        "actual": round(actual, 2),
        "budget": round(budget, 2),
        "variance_amount": round(variance_amt, 2),
        "variance_pct": round(variance_pct, 2),
        "direction": direction,
        "severity": severity,
    }


def _period_comparison(
    current: float, prior: float
) -> dict[str, Any] | None:
    if prior == 0:
        return None
    change_amt = current - prior
    change_pct = (change_amt / prior) * 100
    direction = "increase" if change_pct >= 0 else "decrease"
    return {
        "current": round(current, 2),
        "prior": round(prior, 2),
        "change_amount": round(change_amt, 2),
        "change_pct": round(change_pct, 2),
        "direction": direction,
    }


def _build_exceptions(
    variances: dict, calculation_notes: list[str], flags: list[str]
) -> list[str]:
    exceptions = []
    for var_name, var_data in variances.items():
        if isinstance(var_data, dict) and var_data.get("variance_pct") is not None:
            vpct = var_data["variance_pct"]
            if abs(vpct) >= 5:
                direction = var_data.get("direction", "unknown")
                label = var_name.replace("_", " ").title()
                exceptions.append(
                    f"{label} variance {vpct:+.1f}% ({direction})"
                )
    exceptions.extend(calculation_notes)
    return exceptions


def _compute_confidence(
    data_quality: int, has_calc_errors: bool, flags: list[str]
) -> str:
    if has_calc_errors:
        return "low"
    if data_quality < 90 or len(flags) > 3:
        return "medium"
    return "high"


def _assess_materiality(
    total_revenue: float, budgeted_revenue: float, ctx: dict | None
) -> dict[str, Any]:
    net_income_est = total_revenue * 0.25
    threshold_pct = 2.0
    threshold_amt = net_income_est * (threshold_pct / 100)
    variance_amt = abs(total_revenue - budgeted_revenue) if budgeted_revenue else 0
    is_material = variance_amt > threshold_amt if threshold_amt > 0 else False
    return {
        "net_income_estimate": round(net_income_est, 2),
        "threshold_pct": threshold_pct,
        "threshold_amount": round(threshold_amt, 2),
        "variance_amount": round(variance_amt, 2),
        "is_material": is_material,
        "status": "MATERIAL" if is_material else "NOT MATERIAL",
    }


def _build_audit_trail(
    analysis: dict, total: float, budget: float, prior: float,
    variances: dict, has_errors: bool,
) -> list[dict[str, str]]:
    now = datetime.utcnow().strftime("%Y-%m-%d")
    entries = [
        {
            "calculation": "Total Revenue",
            "source": analysis.get("source", "Revenue Analysis Report"),
            "method": "Sum of product revenues from Revenue Analyst",
            "result": f"${total:,.0f}",
            "verifier": "Financial Controller",
            "date": now,
        },
    ]
    if budget:
        entries.append({
            "calculation": "Budget Variance",
            "source": "Budget data",
            "method": "(Actual - Budget) / Budget x 100",
            "result": f"{variances.get('actual_vs_budget', {}).get('variance_pct', 0):+.1f}%",
            "verifier": "Financial Controller",
            "date": now,
        })
    if prior:
        entries.append({
            "calculation": "Period Comparison",
            "source": "Prior period actuals",
            "method": "(Current - Prior) / Prior x 100",
            "result": f"{variances.get('vs_prior_period', {}).get('change_pct', 0):+.1f}%",
            "verifier": "Financial Controller",
            "date": now,
        })
    entries.append({
        "calculation": "Calculation Verification",
        "source": "Revenue Analysis Report",
        "method": "Independent recalculation of product/monthly totals",
        "result": "FAILED" if has_errors else "PASSED",
        "verifier": "Financial Controller",
        "date": now,
    })
    return entries


def _build_report(
    ctx: dict, total: float, budget: float, prior: float,
    variances: dict, flags: list[str], exceptions: list[str],
    reconciliations: list[str],
    verification_status: str, certification: str, confidence: str,
    materiality: dict, data_quality: int,
    processed: int, excluded: int,
    audit_trail: list[dict],
) -> str:
    currency = ctx.get("currency_symbol", "$") or "$"
    period = ctx.get("current_period", "Unknown")
    company = ctx.get("company_name", "Unknown")
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    icon = {"approved": "✅", "requires_review": "⚠️", "rejected": "🚫"}.get(certification, "❓")

    lines = [
        "# Financial Control Report",
        f"**Generated:** {ts}",
        f"**Period:** {period}",
        f"**Company:** {company}",
        f"**Controller:** Financial Controller Role",
        "",
        "## Verification Summary",
        f"- **Status:** {verification_status.upper()}",
        f"- **Certification:** {icon} {certification.replace('_', ' ').title()}",
        f"- **Confidence Level:** {confidence.upper()}",
        f"- **Data Quality Score:** {data_quality}%",
        "",
        "## Variance Analysis",
    ]

    if variances.get("actual_vs_budget"):
        vb = variances["actual_vs_budget"]
        sev = vb.get("severity", {})
        sev_icon = {"red": "🔴", "orange": "🟠", "yellow": "🟡", "green": "🟢"}.get(sev.get("level", "green"), "⚪")
        lines.append("")
        lines.append("### vs Budget")
        lines.append("| Metric | Actual | Budget | Variance $ | Variance % | Severity |")
        lines.append("|--------|--------|--------|------------|------------|----------|")
        lines.append(
            f"| Revenue | {currency}{vb['actual']:,.0f} | {currency}{vb['budget']:,.0f} | "
            f"{currency}{vb['variance_amount']:,.0f} | {vb['variance_pct']:+.1f}% | {sev_icon} |"
        )

    if variances.get("vs_prior_period"):
        pp = variances["vs_prior_period"]
        lines.append("")
        lines.append("### vs Prior Period")
        lines.append("| Metric | Current | Prior | Change $ | Change % |")
        lines.append("|--------|---------|-------|----------|----------|")
        lines.append(
            f"| Revenue | {currency}{pp['current']:,.0f} | {currency}{pp['prior']:,.0f} | "
            f"{currency}{pp['change_amount']:,.0f} | {pp['change_pct']:+.1f}% |"
        )

    lines.append("")
    lines.append("## Reconciliations")
    if reconciliations:
        for r in reconciliations:
            lines.append(f"- ✅ {r}")
    else:
        lines.append("- No reconciliations performed")

    lines.append("")
    lines.append("## Exceptions & Flags")
    if exceptions:
        for e in exceptions:
            lines.append(f"🚩 {e}")
    else:
        lines.append("✅ No exceptions flagged")
    if flags:
        for f in flags:
            lines.append(f"🚩 {f}")

    lines.append("")
    lines.append("## Materiality Assessment")
    lines.append(f"- Net income estimate: {currency}{materiality.get('net_income_estimate', 0):,.0f}")
    lines.append(f"- Threshold (2%): {currency}{materiality.get('threshold_amount', 0):,.0f}")
    lines.append(f"- Variance impact: {currency}{materiality.get('variance_amount', 0):,.0f}")
    lines.append(f"- Status: **{materiality.get('status', 'UNKNOWN')}**")

    lines.append("")
    lines.append("## Audit Trail")
    lines.append("| Calculation | Source | Method | Result | Verifier | Date |")
    lines.append("|-------------|--------|--------|--------|----------|------|")
    for entry in audit_trail:
        lines.append(
            f"| {entry['calculation']} | {entry['source']} | {entry['method']} | "
            f"{entry['result']} | {entry['verifier']} | {entry['date']} |"
        )

    lines.append("")
    lines.append("---")
    lines.append(f"**Status:** COMPLETE ✓")
    lines.append(f"**Pass to:** Report Generator for presentation creation")

    return "\n".join(lines)


def _build_handoff(
    certification: str, confidence: str, verification_status: str,
    variances: dict, flags: list[str],
) -> str:
    budget_var = variances.get("actual_vs_budget", {})
    var_pct = budget_var.get("variance_pct", "N/A")
    if isinstance(var_pct, float):
        var_pct = f"{var_pct:+.1f}%"

    lines = [
        f"Financial Controller verification complete.",
        "",
        f"Certification: {certification.replace('_', ' ').title()}",
        f"Confidence: {confidence.upper()}",
        "",
        "Verification Summary:",
        f"- Calculations: {verification_status.upper()}",
        f"- Budget variance: {var_pct}",
        f"- Flags: {len(flags)} items requiring attention",
        "",
        "Report Generator: Create presentation using verified data.",
        "Include all exceptions noted above.",
    ]
    return "\n".join(lines)


def _build_improvement_notes(
    calculation_notes: list[str], flags: list[str], data_quality: int,
) -> list[str]:
    notes = []
    if calculation_notes:
        notes.append(f"Calculation discrepancies found: {'; '.join(calculation_notes)}")
    if data_quality < 95:
        notes.append(f"Data quality ({data_quality}%) below 95% threshold — review data pipeline")
    if not flags and not calculation_notes:
        notes.append("No issues encountered — clean verification")
    return notes
