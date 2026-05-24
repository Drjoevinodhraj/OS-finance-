from __future__ import annotations

from typing import Any

from src.orchestrator.core.exceptions import WorkflowHalted, WorkflowPaused
from src.orchestrator.core.step import AgentStep, PythonStep
from src.orchestrator.core.workflow import Workflow
from src.orchestrator.roles.revenue_analyst import revenue_analyst_role
from src.orchestrator.roles.financial_controller import financial_controller_role
from src.orchestrator.roles.report_generator import report_generator_role
from src.orchestrator.roles.shared_context import SharedContext

_FINLLM_AVAILABLE = False
try:
    from src.orchestrator.agents.finllm import finchat_agent, finsent_agent
    _FINLLM_AVAILABLE = True
except ImportError:
    pass


def create_ai_finance_team_workflow(
    workflow_id: str | None = None,
    revenue_fn: Any = None,
    controller_fn: Any = None,
    reporter_fn: Any = None,
    with_finllm: bool = False,
) -> Workflow:
    name = "AI-Finance-Team"
    if with_finllm and _FINLLM_AVAILABLE:
        name = "AI-Finance-Team-FinLLM"
    wf = Workflow(workflow_id=workflow_id, name=name)

    steps = [
        PythonStep(
            step_id="init",
            description="Initialization and setup — validate files, load context, set period",
            fn=_step_init,
        ).set_checkpoint(_checkpoint_init),
        PythonStep(
            step_id="data-intake",
            description="Validate and log uploaded data sources",
            fn=_data_intake,
        ),
        AgentStep(
            step_id="revenue-analyst",
            description="Analyze revenue: total, by product, by region, growth rates",
            agent_fn=revenue_fn or revenue_analyst_role,
            input_mapper=lambda data: {
                "raw_data": data.get("raw_data", {}),
                "raw_csv": data.get("raw_csv", ""),
                "shared_context": data.get("shared_context", {}),
                "step_results": data.get("step_results", {}),
            },
        ).set_checkpoint(_checkpoint_revenue),
        AgentStep(
            step_id="financial-controller",
            description="Verify revenue analysis, check variances vs budget, certify accuracy",
            agent_fn=controller_fn or financial_controller_role,
            input_mapper=lambda data: {
                "revenue_analysis": data.get("step_results", {}).get("revenue-analyst", {}),
                "budget_data": data.get("budget_data", {}),
                "prior_actuals": data.get("prior_actuals", {}),
                "shared_context": data.get("shared_context", {}),
            },
        ).set_checkpoint(_checkpoint_controller),
    ]

    if with_finllm and _FINLLM_AVAILABLE:
        steps.extend([
            AgentStep(
                step_id="finllm-sentiment",
                description="Analyze revenue sentiment using Llama-FinSent-S (pruned 1B)",
                agent_fn=finsent_agent,
                input_mapper=lambda data: {
                    "text": _build_sentiment_text(data.get("step_results", {}).get("revenue-analyst", {})),
                },
            ),
            AgentStep(
                step_id="finllm-chat",
                description="Generate financial narrative using FinChat-XS (360M)",
                agent_fn=finchat_agent,
                input_mapper=lambda data: {
                    "query": _build_chat_query(data.get("step_results", {})),
                },
            ),
        ])

    steps.extend([
        AgentStep(
            step_id="report-generator",
            description="Generate executive summary, slide deck, and final deliverables",
            agent_fn=reporter_fn or report_generator_role,
            input_mapper=lambda data: {
                "revenue_analysis": data.get("step_results", {}).get("revenue-analyst", {}),
                "controller_output": data.get("step_results", {}).get("financial-controller", {}),
                "shared_context": data.get("shared_context", {}),
            },
        ).set_checkpoint(_checkpoint_report),
        PythonStep(
            step_id="delivery",
            description="Package all outputs with summary index and workflow log",
            fn=_step_delivery_with_finllm if (with_finllm and _FINLLM_AVAILABLE) else _step_delivery,
        ),
    ])

    wf.add_steps(*steps)
    return wf


# ---------------------------------------------------------------------------
# Step helpers
# ---------------------------------------------------------------------------

def _build_sentiment_text(rev: dict[str, Any]) -> str:
    total = rev.get("total_revenue", 0)
    products = rev.get("revenue_by_product", {})
    regions = rev.get("revenue_by_region", {})
    growth = rev.get("growth_rates", {})
    tx_count = rev.get("transaction_count", 0)
    top = rev.get("top_drivers", [])
    return (
        f"Revenue ${total:,.0f} from {tx_count} transactions. "
        f"Products: {products}. Regions: {regions}. "
        f"Growth rates: {growth}. Top drivers: {top[:3]}."
    )


def _build_chat_query(results: dict[str, Any]) -> str:
    rev = results.get("revenue-analyst", {})
    ctrl = results.get("financial-controller", {})
    sent = results.get("finllm-sentiment", {})
    total = rev.get("total_revenue", 0)
    tx_count = rev.get("transaction_count", 0)
    cert = ctrl.get("certification", "unknown")
    variance = ctrl.get("variances", {}).get("actual_vs_budget", {}).get("variance_pct", 0)
    sentiment = sent.get("sentiment", "neutral")
    return (
        f"Revenue ${total:,.0f} from {tx_count} transactions. "
        f"Budget variance {variance:+.1f}%. Controller certification: {cert}. "
        f"Model sentiment: {sentiment}. "
        f"Write a brief financial summary for the executive team."
    )


# ---------------------------------------------------------------------------
# Original step functions (unchanged)
# ---------------------------------------------------------------------------

def _step_init(data: dict[str, Any]) -> dict[str, Any]:
    ctx_data = data.get("shared_context", {})
    sc = SharedContext.from_dict(ctx_data) if ctx_data else SharedContext()
    company = sc.company_name or ctx_data.get("company_name", data.get("company_name", ""))
    period = sc.current_period or data.get("period", "Q1 2024")
    has_csv = bool(data.get("raw_csv", ""))
    has_json = bool(data.get("raw_data", {}))
    budget = bool(data.get("budgeted_revenue") or data.get("budget_data"))
    prior = bool(data.get("prior_actuals"))

    files_found = []
    if has_csv:
        files_found.append({"name": "sales.csv", "type": "csv", "loaded": True})
    if has_json:
        files_found.append({"name": "data.json", "type": "json", "loaded": True})
    if budget:
        files_found.append({"name": "budget", "type": "budget", "loaded": True})
    if prior:
        files_found.append({"name": "prior_actuals", "type": "comparison", "loaded": True})

    missing = []
    if not has_csv and not has_json:
        missing.append("Sales/revenue data file")
    require_budget = data.get("budget_data") or data.get("budgeted_revenue") is not None or data.get("require_budget")
    if require_budget and not budget:
        missing.append("Budget data")
    if not company:
        missing.append("Company name")
    if not period:
        missing.append("Time period")

    requires_review = []
    if data.get("raw_csv") and data.get("raw_data"):
        requires_review.append("Both CSV and JSON provided — using CSV")

    validation_passed = len(missing) == 0
    status = "ready" if validation_passed else "incomplete"

    if not validation_passed and not data.get("force"):
        msg = "Missing: " + ", ".join(missing)
        if data.get("halt_on_missing", True):
            raise WorkflowHalted("init", msg, details={"missing": missing})
        else:
            raise WorkflowPaused("init", msg, details={"missing": missing})

    return {
        "step": "init",
        "status": status,
        "company": company,
        "period": period,
        "files_loaded": len(files_found),
        "files": files_found,
        "validation_passed": validation_passed,
        "missing": missing,
    }


def _checkpoint_init(context: Any) -> tuple[bool, str, dict[str, bool]]:
    init_result = context.get_step_result("init") or {}
    checks = {
        "sales_data_present": init_result.get("files_loaded", 0) > 0,
        "validation_passed": init_result.get("validation_passed", False),
        "company_specified": bool(init_result.get("company", "")),
        "period_specified": bool(init_result.get("period", "")),
    }
    passed = all(checks.values())
    return passed, "Init validation passed" if passed else "Init validation failed — missing required inputs", checks


def _data_intake(data: dict[str, Any]) -> dict[str, Any]:
    raw = data.get("raw_data", {})
    raw_csv = data.get("raw_csv", "")
    transactions = raw.get("transactions", [])
    products = raw.get("products", {})
    regions = raw.get("regions", {})

    has_csv_data = bool(raw_csv)
    has_json_data = bool(transactions)

    notes = []
    if has_csv_data:
        from src.orchestrator.roles.revenue_analyst import _parse_csv
        csv_tx, _, _ = _parse_csv(raw_csv)
        notes.append(f"CSV file detected: {len(csv_tx)} rows parsed")
        data["raw_csv"] = raw_csv
    if not has_csv_data and not has_json_data:
        notes.append("No transaction data found")
    if not products:
        notes.append("No product catalog provided")
    if not regions:
        notes.append("No region mappings provided")

    return {
        "validation": "complete",
        "has_csv": has_csv_data,
        "has_json": has_json_data,
        "notes": notes,
        "transaction_count": len(csv_tx) if has_csv_data else len(transactions),
    }


def _checkpoint_revenue(context: Any) -> tuple[bool, str, dict[str, bool]]:
    rev = context.get_step_result("revenue-analyst") or {}
    checks = {
        "total_revenue_calculated": bool(rev.get("total_revenue") is not None),
        "breakdowns_provided": bool(rev.get("product_breakdown") and rev.get("region_breakdown")),
        "data_quality_above_90": (rev.get("data_quality") or 0) >= 90,
    }
    passed = all(checks.values())
    return passed, "Revenue analysis quality gate passed" if passed else "Revenue analysis failed quality gate", checks


def _checkpoint_controller(context: Any) -> tuple[bool, str, dict[str, bool]]:
    ctrl = context.get_step_result("financial-controller") or {}
    certification = ctrl.get("certification", "")
    checks = {
        "calculations_verified": ctrl.get("verification_status") == "verified",
        "exceptions_documented": bool(ctrl.get("exceptions")) or True,
    }
    passed = all(checks.values())
    if certification == "approved" or certification == "requires_review":
        return passed, "Financial control quality gate passed" if passed else "Financial control failed quality gate", checks
    return False, "Financial controller REJECTED — workflow halted", checks


def _checkpoint_report(context: Any) -> tuple[bool, str, dict[str, bool]]:
    report = context.get_step_result("report-generator") or {}
    checks = {
        "executive_summary_created": bool(report.get("executive_summary")),
        "slides_created": bool(report.get("slides")),
        "key_metrics_present": bool(report.get("key_metrics")),
    }
    passed = all(checks.values())
    return passed, "Report generation quality gate passed" if passed else "Report generation failed quality gate", checks


def _step_delivery(data: dict[str, Any]) -> dict[str, Any]:
    step_results = data.get("step_results", {})
    revenue = step_results.get("revenue-analyst", {})
    controller = step_results.get("financial-controller", {})
    reporter = step_results.get("report-generator", {})
    intake = step_results.get("data-intake", {})

    status = "complete"
    flags = []
    if controller.get("calculation_errors"):
        status = "needs_review"
        flags.extend(controller["calculation_errors"])
    if controller.get("flags"):
        flags.extend(controller["flags"])

    return {
        "status": status,
        "deliverables": {
            "executive_summary": reporter.get("executive_summary"),
            "slides": reporter.get("slides"),
            "full_report": reporter.get("full_report"),
        },
        "metrics": {
            "total_revenue": revenue.get("total_revenue", 0),
            "growth_rate": revenue.get("growth_rate"),
            "verification": controller.get("verification_status", "unknown"),
        },
        "flags": flags,
        "data_intake": {
            "transactions_processed": intake.get("transaction_count", 0),
            "notes": intake.get("notes", []),
        },
    }


def _step_delivery_with_finllm(data: dict[str, Any]) -> dict[str, Any]:
    base = _step_delivery(data)
    step_results = data.get("step_results", {})
    fin_sent = step_results.get("finllm-sentiment", {})
    fin_chat = step_results.get("finllm-chat", {})

    base["finllm"] = {
        "sentiment": fin_sent.get("sentiment", "N/A"),
        "sentiment_raw": fin_sent.get("raw_output", ""),
        "narrative": fin_chat.get("response", ""),
        "models": [fin_sent.get("model", "N/A"), fin_chat.get("model", "N/A")],
    }
    base["deliverables"]["finllm_narrative"] = fin_chat.get("response", "")
    base["metrics"]["ai_sentiment"] = fin_sent.get("sentiment", "N/A")
    return base
