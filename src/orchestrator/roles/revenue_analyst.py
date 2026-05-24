from __future__ import annotations

import csv
import io
from datetime import datetime
from typing import Any


def revenue_analyst_role(data: dict[str, Any]) -> dict[str, Any]:
    ctx = data.get("shared_context", {})
    raw_data = data.get("raw_data", {})
    raw_csv = data.get("raw_csv", "")

    currency = ctx.get("currency_symbol", "$") or ctx.get("base_currency", "$")
    period = ctx.get("current_period", "Unknown")
    company = ctx.get("company_name", "Unknown")

    transactions, excluded, exclusion_reasons = _extract_transactions(raw_data, raw_csv)
    products = raw_data.get("products", {})
    regions = raw_data.get("regions", {})

    total_revenue = sum(t["amount"] for t in transactions)
    gross_revenue = sum(t.get("gross_amount", t["amount"]) for t in transactions)
    total_returns = sum(t.get("return_amount", 0) for t in transactions)
    total_discounts = sum(t.get("discount_amount", 0) for t in transactions)

    revenue_by_product: dict[str, float] = {}
    revenue_by_region: dict[str, float] = {}
    monthly_revenue: dict[str, float] = {}
    revenue_by_customer: dict[str, float] = {}
    monthly_tx_count: dict[str, int] = {}
    monthly_products: dict[str, dict[str, float]] = {}
    monthly_regions: dict[str, dict[str, float]] = {}
    transaction_count = len(transactions)

    all_months: list[str] = []
    for t in transactions:
        prod = t.get("product", "unknown")
        reg = t.get("region", "unknown")
        amt = t["amount"]
        period_key = t.get("period", "unknown")
        cust = t.get("customer_type", "unknown")

        revenue_by_product[prod] = revenue_by_product.get(prod, 0) + amt
        revenue_by_region[reg] = revenue_by_region.get(reg, 0) + amt
        monthly_revenue[period_key] = monthly_revenue.get(period_key, 0) + amt
        revenue_by_customer[cust] = revenue_by_customer.get(cust, 0) + amt
        monthly_tx_count[period_key] = monthly_tx_count.get(period_key, 0) + 1

        if period_key not in monthly_products:
            monthly_products[period_key] = {}
            monthly_regions[period_key] = {}
        monthly_products[period_key][prod] = monthly_products[period_key].get(prod, 0) + amt
        monthly_regions[period_key][reg] = monthly_regions[period_key].get(reg, 0) + amt

        if period_key not in all_months:
            all_months.append(period_key)

    all_months.sort()
    avg_ticket = total_revenue / transaction_count if transaction_count else 0
    revenue_per_customer = _compute_revenue_per_customer(revenue_by_customer, total_revenue)

    product_breakdown = _build_breakdown(revenue_by_product, total_revenue)
    region_breakdown = _build_breakdown(revenue_by_region, total_revenue)
    customer_breakdown = _build_breakdown(revenue_by_customer, total_revenue)
    monthly_breakdown = _build_monthly_breakdown(
        monthly_revenue, monthly_tx_count, total_revenue
    )

    growth_rates = _compute_growth_rates(monthly_revenue, all_months)
    monthly_breakdown = _enrich_monthly_with_growth(monthly_breakdown, growth_rates)

    flags = _check_flags(
        revenue_by_product, revenue_by_region, total_revenue, ctx,
        monthly_revenue, all_months, growth_rates,
        total_returns, total_discounts, gross_revenue,
    )

    top_product = max(product_breakdown, key=lambda x: x["pct"]) if product_breakdown else {}
    recommendations = _build_recommendations(
        product_breakdown, region_breakdown, top_product,
        flags, growth_rates, all_months,
    )

    top_drivers = sorted(
        revenue_by_product.items(), key=lambda x: -x[1]
    )[:10]

    data_quality, completeness_reason = _compute_data_quality(
        transaction_count, len(excluded), exclusion_reasons
    )

    date_range = _compute_date_range(transactions)

    report = _build_report(
        company, period, currency,
        total_revenue, gross_revenue, total_returns, total_discounts,
        transaction_count, avg_ticket, revenue_per_customer,
        product_breakdown, region_breakdown, customer_breakdown,
        monthly_breakdown, flags, recommendations,
        data_quality, len(excluded), exclusion_reasons,
        date_range, growth_rates,
    )

    handoff = _build_handoff(
        total_revenue, product_breakdown, region_breakdown,
        flags, data_quality, transaction_count, len(excluded),
        currency,
    )

    improvement_notes = _build_improvement_notes(
        exclusion_reasons, flags, data_quality,
        bool(revenue_by_product.get("unknown", 0)),
        bool(revenue_by_region.get("unknown", 0)),
    )

    prev_total = data.get("prior_actuals", {}).get("total_revenue", 0)
    period_change_pct = (
        ((total_revenue - prev_total) / prev_total) * 100
        if prev_total else None
    )

    result = {
        "role": "Revenue Analyst",
        "total_revenue": round(total_revenue, 2),
        "gross_revenue": round(gross_revenue, 2),
        "total_returns": round(total_returns, 2),
        "total_discounts": round(total_discounts, 2),
        "transaction_count": transaction_count,
        "average_ticket": round(avg_ticket, 2),
        "revenue_per_customer": revenue_per_customer,
        "revenue_by_product": revenue_by_product,
        "revenue_by_region": revenue_by_region,
        "monthly_revenue": monthly_revenue,
        "revenue_by_customer": revenue_by_customer,
        "product_breakdown": product_breakdown,
        "region_breakdown": region_breakdown,
        "customer_breakdown": customer_breakdown,
        "monthly_breakdown": monthly_breakdown,
        "flags": flags,
        "status": "complete",
        "data_quality": data_quality,
        "records_processed": transaction_count,
        "records_excluded": len(excluded),
        "exclusion_reasons": exclusion_reasons,
        "recommendations": recommendations,
        "top_drivers": [{"name": k, "revenue": round(v, 2)} for k, v in top_drivers],
        "growth_rates": growth_rates,
        "period_change_pct": round(period_change_pct, 1) if period_change_pct is not None else None,
        "report": report,
        "handoff": handoff,
        "continuous_improvement": improvement_notes,
        "date_range": date_range,
        "pass_to_next": {
            "total_revenue": round(total_revenue, 2),
            "revenue_by_product": revenue_by_product,
            "monthly_revenue": monthly_revenue,
            "product_breakdown": product_breakdown,
            "region_breakdown": region_breakdown,
            "customer_breakdown": customer_breakdown,
            "monthly_breakdown": monthly_breakdown,
            "growth_rates": growth_rates,
            "flags": flags,
            "total_returns": round(total_returns, 2),
            "total_discounts": round(total_discounts, 2),
        },
    }
    return result


# ---------------------------------------------------------------------------
# Data extraction
# ---------------------------------------------------------------------------

def _extract_transactions(
    raw_data: dict[str, Any], raw_csv: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    raw_tx = list(raw_data.get("transactions", []))
    if raw_tx:
        return _normalize_transactions(raw_tx)
    if raw_csv:
        return _parse_csv(raw_csv)
    return [], [], []


def _normalize_transactions(
    transactions: list[dict],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    clean = []
    excluded = []
    reasons = []
    for t in transactions:
        t = dict(t)
        if t.get("type") in ("return", "refund", "credit"):
            amt = -abs(t.get("amount", 0))
            t["amount"] = amt
            t["return_amount"] = abs(amt)
            t["gross_amount"] = 0
            clean.append(t)
            continue
        if t.get("type") == "discount":
            amt = -abs(t.get("amount", 0))
            t["amount"] = amt
            t["discount_amount"] = abs(amt)
            t["gross_amount"] = 0
            clean.append(t)
            continue
        if "amount" in t and t["amount"] is not None:
            t["gross_amount"] = abs(t["amount"])
            clean.append(t)
        elif "quantity" in t and "unit_price" in t:
            gross = t["quantity"] * t["unit_price"]
            t["amount"] = gross
            t["gross_amount"] = gross
            clean.append(t)
        elif "qty" in t and "price" in t:
            gross = t["qty"] * t["price"]
            t["amount"] = gross
            t["gross_amount"] = gross
            clean.append(t)
        else:
            excluded.append(t)
            reasons.append(f"Record missing amount fields: {t.get('id', 'unknown')}")
    return clean, excluded, reasons


def _parse_csv(raw_csv: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    reader = csv.DictReader(io.StringIO(raw_csv))
    clean = []
    excluded = []
    reasons = []
    for row in reader:
        t: dict[str, Any] = {}
        try:
            qty = float(row.get("quantity", row.get("qty", 0)))
            price = float(row.get("unit_price", row.get("price", 0)))
            amount = qty * price
            date = row.get("date", "")
            period = date[:7] if len(date) >= 7 else date
            row_type = row.get("type", "sale").strip().lower()

            if row_type in ("return", "refund", "credit"):
                t = {
                    "date": date,
                    "product": row.get("product", "unknown"),
                    "region": row.get("region", "unknown"),
                    "quantity": qty,
                    "unit_price": price,
                    "amount": -amount,
                    "return_amount": amount,
                    "gross_amount": 0,
                    "period": period,
                    "customer_type": row.get("customer_type", "unknown"),
                    "type": "return",
                }
            elif row_type == "discount":
                t = {
                    "date": date,
                    "product": row.get("product", "unknown"),
                    "region": row.get("region", "unknown"),
                    "quantity": qty,
                    "unit_price": price,
                    "amount": -amount,
                    "discount_amount": amount,
                    "gross_amount": 0,
                    "period": period,
                    "customer_type": row.get("customer_type", "unknown"),
                    "type": "discount",
                }
            else:
                t = {
                    "date": date,
                    "product": row.get("product", "unknown"),
                    "region": row.get("region", "unknown"),
                    "quantity": qty,
                    "unit_price": price,
                    "amount": amount,
                    "gross_amount": amount,
                    "period": period,
                    "customer_type": row.get("customer_type", "unknown"),
                    "type": "sale",
                }
            clean.append(t)
        except (ValueError, KeyError):
            excluded.append(row)
            reasons.append(f"CSV row failed to parse: {dict(row)}")
            continue
    return clean, excluded, reasons


# ---------------------------------------------------------------------------
# Analysis helpers
# ---------------------------------------------------------------------------

def _compute_revenue_per_customer(
    by_customer: dict[str, float], total: float
) -> dict[str, float]:
    if not by_customer:
        return {}
    return {
        k: round(total / len(by_customer), 2)
        for k in by_customer
    }


def _compute_growth_rates(
    monthly: dict[str, float], all_months: list[str]
) -> dict[str, float]:
    rates: dict[str, float] = {}
    for i in range(1, len(all_months)):
        prev = all_months[i - 1]
        curr = all_months[i]
        prev_val = monthly.get(prev, 0)
        curr_val = monthly.get(curr, 0)
        if prev_val:
            rates[curr] = round((curr_val - prev_val) / prev_val * 100, 1)
        else:
            rates[curr] = 0.0
    return rates


def _compute_growth_pct_for_regions(
    monthly_regions: dict[str, dict[str, float]],
    all_months: list[str],
    region: str,
) -> float | None:
    if len(all_months) < 2:
        return None
    first = all_months[0]
    last = all_months[-1]
    first_val = monthly_regions.get(first, {}).get(region, 0)
    last_val = monthly_regions.get(last, {}).get(region, 0)
    if first_val:
        return round((last_val - first_val) / first_val * 100, 1)
    return None


def _compute_date_range(transactions: list[dict]) -> dict[str, Any]:
    if not transactions:
        return {"start": None, "end": None, "days": 0}
    dates = [t.get("date", "") for t in transactions if t.get("date")]
    if not dates:
        return {"start": None, "end": None, "days": 0}
    parsed = []
    for d in dates:
        try:
            parsed.append(datetime.strptime(d[:10], "%Y-%m-%d"))
        except (ValueError, IndexError):
            pass
    if not parsed:
        return {"start": dates[0], "end": dates[-1], "days": 0}
    start = min(parsed)
    end = max(parsed)
    return {
        "start": start.strftime("%Y-%m-%d"),
        "end": end.strftime("%Y-%m-%d"),
        "days": (end - start).days + 1,
    }


def _compute_data_quality(
    clean_count: int, excluded_count: int, reasons: list[str]
) -> tuple[int, str]:
    total = clean_count + excluded_count
    if total == 0:
        return 100, "No data to evaluate"
    pct = int(round(clean_count / total * 100))
    if not reasons:
        return pct, "All records clean"
    return pct, f"{excluded_count} of {total} records excluded: {'; '.join(reasons)}"


# ---------------------------------------------------------------------------
# Breakdown builders
# ---------------------------------------------------------------------------

def _build_breakdown(data: dict[str, float], total: float) -> list[dict[str, Any]]:
    return [
        {"name": k, "revenue": round(v, 2), "pct": round(v / total * 100, 1) if total else 0}
        for k, v in sorted(data.items(), key=lambda x: -x[1])
    ]


def _build_monthly_breakdown(
    monthly: dict[str, float],
    monthly_tx: dict[str, int],
    total: float,
) -> list[dict[str, Any]]:
    return [
        {
            "month": k,
            "revenue": round(v, 2),
            "pct": round(v / total * 100, 1) if total else 0,
            "transactions": monthly_tx.get(k, 0),
        }
        for k, v in sorted(monthly.items())
    ]


def _enrich_monthly_with_growth(
    breakdown: list[dict], growth_rates: dict[str, float]
) -> list[dict]:
    for item in breakdown:
        item["growth_pct"] = growth_rates.get(item["month"])
    return breakdown


# ---------------------------------------------------------------------------
# Flagging
# ---------------------------------------------------------------------------

def _check_flags(
    by_product: dict, by_region: dict, total: float, ctx: dict,
    monthly_revenue: dict, all_months: list[str],
    growth_rates: dict[str, float],
    total_returns: float, total_discounts: float,
    gross_revenue: float,
) -> list[str]:
    flags = []
    if not by_product:
        flags.append("No product data to analyze")
    if not by_region:
        flags.append("No regional data to analyze")
    if not monthly_revenue:
        flags.append("No time-period data to analyze")

    for p, amt in by_product.items():
        pct = amt / total * 100 if total else 0
        if pct > 50:
            flags.append(f"Product '{p}' represents {pct:.0f}% of revenue — high concentration risk")

    for r, amt in by_region.items():
        pct = amt / total * 100 if total else 0
        if pct < 15:
            flags.append(f"Region '{r}' underperforming at {pct:.1f}% of revenue")

    for month, rate in growth_rates.items():
        if abs(rate) > 20:
            direction = "spike" if rate > 0 else "drop"
            flags.append(
                f"Unusual {direction} in {month}: revenue changed {rate:+.1f}% (>20% threshold)"
            )

    if len(all_months) >= 2:
        first = all_months[0]
        last = all_months[-1]
        first_val = monthly_revenue.get(first, 0)
        last_val = monthly_revenue.get(last, 0)
        if first_val and last_val:
            overall = (last_val - first_val) / first_val * 100
            if abs(overall) > 20:
                direction = "upward" if overall > 0 else "downward"
                flags.append(
                    f"Overall revenue trend strongly {direction}: {overall:+.1f}% from {first} to {last}"
                )

    if total_returns and gross_revenue:
        return_pct = total_returns / gross_revenue * 100
        if return_pct > 5:
            flags.append(f"Returns total {total_returns:,.0f} ({return_pct:.1f}% of gross revenue) — above 5% threshold")

    return flags


# ---------------------------------------------------------------------------
# Recommendations
# ---------------------------------------------------------------------------

def _build_recommendations(
    product_breakdown: list[dict], region_breakdown: list[dict],
    top_product: dict, flags: list[str],
    growth_rates: dict[str, float], all_months: list[str],
) -> list[str]:
    recs = []
    if top_product:
        recs.append(f"Accelerate {top_product['name']} sales — highest contributor")

    low_regions = [r for r in region_breakdown if r["pct"] < 20]
    for r in low_regions:
        recs.append(f"Investigate {r['name']} region — only {r['pct']:.1f}% of revenue")

    product_count = len(product_breakdown)
    if product_count > 0:
        smallest = min(product_breakdown, key=lambda x: x["pct"]) if product_count > 1 else None
        if smallest and smallest["pct"] < 10:
            recs.append(f"Review {smallest['name']} strategy — declining product")

    if growth_rates:
        dropping = [m for m, r in growth_rates.items() if r < 0]
        if dropping:
            recs.append(f"Investigate revenue drop in {', '.join(dropping)}")

    return recs


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def _build_report(
    company: str, period: str, currency: str,
    total_revenue: float, gross_revenue: float,
    total_returns: float, total_discounts: float,
    transaction_count: int, avg_ticket: float,
    revenue_per_customer: dict[str, float],
    product_breakdown: list[dict], region_breakdown: list[dict],
    customer_breakdown: list[dict], monthly_breakdown: list[dict],
    flags: list[str], recommendations: list[str],
    data_quality: int, excluded_count: int,
    exclusion_reasons: list[str],
    date_range: dict[str, Any], growth_rates: dict[str, float],
) -> str:
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Revenue Analysis Report",
        f"**Generated:** {ts}",
        f"**Period:** {period}",
        f"**Company:** {company}",
        f"**Date Range:** {date_range.get('start', 'N/A')} to {date_range.get('end', 'N/A')} ({date_range.get('days', 0)} days)",
        f"**Analyst:** Revenue Analyst Role",
        "",
        "## Executive Summary",
        f"- **Total Revenue:** {currency}{total_revenue:,.0f}",
        f"- **Gross Revenue:** {currency}{gross_revenue:,.0f}",
    ]
    if total_returns:
        lines.append(f"- **Returns:** {currency}{total_returns:,.0f}")
    if total_discounts:
        lines.append(f"- **Discounts:** {currency}{total_discounts:,.0f}")
    lines.extend([
        f"- **Transaction Count:** {transaction_count:,}",
        f"- **Average Ticket:** {currency}{avg_ticket:,.0f}",
        "",
        "## Revenue Breakdown",
    ])

    if monthly_breakdown:
        lines.append("")
        lines.append("### By Month")
        lines.append("| Month | Revenue | Transactions | Avg Value | Growth % |")
        lines.append("|-------|---------|--------------|-----------|----------|")
        for m in monthly_breakdown:
            growth = f"{m['growth_pct']:+.1f}%" if m.get("growth_pct") is not None else "N/A"
            avg = m["revenue"] / m["transactions"] if m["transactions"] else 0
            lines.append(
                f"| {m['month']} | {currency}{m['revenue']:,.0f} | {m['transactions']} | "
                f"{currency}{avg:,.0f} | {growth} |"
            )

    if product_breakdown:
        lines.append("")
        lines.append("### By Product")
        lines.append("| Product | Revenue | % of Total |")
        lines.append("|---------|---------|------------|")
        for p in product_breakdown:
            lines.append(f"| {p['name']} | {currency}{p['revenue']:,.0f} | {p['pct']:.1f}% |")

    if region_breakdown:
        lines.append("")
        lines.append("### By Region")
        lines.append("| Region | Revenue | % of Total |")
        lines.append("|--------|---------|------------|")
        for r in region_breakdown:
            lines.append(f"| {r['name']} | {currency}{r['revenue']:,.0f} | {r['pct']:.1f}% |")

    if customer_breakdown:
        lines.append("")
        lines.append("### By Customer Segment")
        lines.append("| Segment | Revenue | % of Total |")
        lines.append("|---------|---------|------------|")
        for c in customer_breakdown:
            lines.append(f"| {c['name']} | {currency}{c['revenue']:,.0f} | {c['pct']:.1f}% |")

    lines.append("")
    lines.append("## Anomalies & Flags")
    if flags:
        for f in flags:
            lines.append(f"🚩 {f}")
    else:
        lines.append("✅ No anomalies detected")

    lines.append("")
    lines.append("## Data Quality Notes")
    lines.append(f"- Records processed: {transaction_count:,}")
    lines.append(f"- Records excluded: {excluded_count:,}")
    if exclusion_reasons:
        for r in exclusion_reasons:
            lines.append(f"  - {r}")
    lines.append(f"- Data quality score: {data_quality}%")

    lines.append("")
    lines.append("## Recommendations")
    if recommendations:
        for i, rec in enumerate(recommendations, 1):
            lines.append(f"{i}. {rec}")
    else:
        lines.append("No specific recommendations at this time.")

    lines.append("")
    lines.append("---")
    lines.append("**Status:** COMPLETE ✓")
    lines.append("**Pass to:** Financial Controller for verification")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Handoff
# ---------------------------------------------------------------------------

def _build_handoff(
    total_revenue: float,
    product_breakdown: list[dict],
    region_breakdown: list[dict],
    flags: list[str],
    data_quality: int,
    processed: int,
    excluded: int,
    currency: str,
) -> str:
    total = processed + excluded
    lines = [
        "Revenue analysis complete. Passing verified data to Financial Controller.",
        "",
        "Data summary:",
        f"- Total revenue calculated: {currency}{total_revenue:,.0f}",
        f"- Breakdowns: by product ({len(product_breakdown)}), by region ({len(region_breakdown)})",
        f"- Flags: {len(flags)} anomalies identified",
        f"- Quality score: {data_quality}% ({excluded} of {total} records excluded)" if total else f"- Quality score: {data_quality}%",
        "",
        "Financial Controller: Please verify calculations and compare to budget.",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Continuous improvement
# ---------------------------------------------------------------------------

def _build_improvement_notes(
    exclusion_reasons: list[str],
    flags: list[str],
    data_quality: int,
    has_unknown_products: bool,
    has_unknown_regions: bool,
) -> list[str]:
    notes = []
    if exclusion_reasons:
        notes.append(f"Encountered {len(exclusion_reasons)} records that failed to parse — review data source quality")
    if has_unknown_products:
        notes.append("Unknown product codes detected — update product catalog mapping")
    if has_unknown_regions:
        notes.append("Unknown regions detected — update region mapping")
    return notes if notes else ["No issues encountered — data pipeline is clean"]
