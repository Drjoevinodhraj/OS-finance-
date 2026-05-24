from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.tree import Tree

from src.orchestrator.core.state import WorkflowState
from src.orchestrator.core.workflow import Workflow
from src.orchestrator.connectors.nexus import NexusConnector
from src.orchestrator.workflows.composite import (
    create_full_finance_close_workflow,
    create_research_to_allocation_workflow,
)
from src.orchestrator.workflows.finance import (
    create_cash_reconciliation_workflow,
    create_cost_allocation_workflow,
    create_depreciation_run_workflow,
)
from src.orchestrator.workflows.research import (
    create_research_handoff_workflow,
    create_sentiment_research_workflow,
)
from src.orchestrator.workflows.finllm import (
    create_finllm_chat_workflow,
    create_finllm_sentiment_workflow,
    create_finllm_analysis_workflow,
    _FINLLM_AVAILABLE,
)
from src.orchestrator.workflows.quant import (
    create_monte_carlo_workflow,
    create_option_pricing_workflow,
    create_risk_analysis_workflow,
    create_full_quant_workflow,
    _QUANT_AVAILABLE,
)
from src.orchestrator.workflows.optimization import (
    create_portfolio_optimization_workflow,
    create_efficient_frontier_workflow,
    create_full_optimization_workflow,
    _OPT_AVAILABLE,
)
from src.orchestrator.workflows.backtest import (
    create_run_backtest_workflow,
    create_optimize_and_backtest_workflow,
    _BT_AVAILABLE,
)
from src.orchestrator.workflows.data_pipeline import (
    create_ingest_csv_workflow,
    create_generate_synthetic_workflow,
    create_full_data_ingest_workflow,
    _DP_AVAILABLE,
)
from src.orchestrator.workflows.ml import (
    create_train_linear_workflow,
    create_predict_workflow,
    create_full_ml_workflow,
    create_ma_forecast_workflow,
    _ML_AVAILABLE,
)
from src.orchestrator.workflows.ai_finance_team import create_ai_finance_team_workflow
from src.orchestrator.workflows.v2_pipeline import (
    create_v2_feature_engineering_workflow,
    create_v2_cross_validation_workflow,
    create_v2_stats_workflow,
    create_v2_full_pipeline_workflow,
    _V2_AVAILABLE,
)
from src.orchestrator.roles.shared_context import SharedContext

console = Console()

WORKFLOW_REGISTRY: dict[str, str] = {
    "sentiment-research": "Multi-agent sentiment research (evidence → fundamentals → technicals → consolidate)",
    "research-handoff": "Three-stage research handoff (evidence → interpretation → gaps)",
    "depreciation-run": "Depreciation run with GL posting and asset register update (requires Nexus PHP)",
    "cost-allocation": "Cost allocation with GL posting (requires Nexus PHP)",
    "cash-reconciliation": "Bank reconciliation with adjusting entries (requires Nexus PHP)",
    "research-to-allocation": "Research → Cost allocation composite workflow",
    "full-finance-close": "Complete period close: depreciation + allocation + reconciliation",
    "ai-finance-team": "Full AI Finance Team: data intake → revenue analysis → financial control → report → delivery",
    "ai-finance-team-finllm": "AI Finance Team + FinLLM sentiment analysis & narrative generation",
    "finllm-chat": "Financial Q&A using FinChat-XS 360M model",
    "finllm-sentiment": "Financial sentiment analysis using Llama-FinSent-S (pruned 1B)",
    "finllm-analysis": "Combined: financial Q&A + sentiment analysis",
    "monte-carlo": "Monte Carlo simulation via stochastic-rs (GBM/Heston/SABR/OU/CIR)",
    "option-pricing": "Option pricing via stochastic-rs (BSM/Heston/SABR)",
    "risk-analysis": "Risk metrics via stochastic-rs (VaR/CVaR/drawdown/Sharpe/tail risk)",
    "full-quant": "Full quant suite: risk metrics + Monte Carlo + option pricing + report",
    "portfolio-optimization": "Portfolio optimization via Rust quant-engine (Markowitz/Risk Parity/Black-Litterman)",
    "efficient-frontier": "Compute the Markowitz efficient frontier",
    "full-optimization": "Full optimization suite: max-sharpe + min-variance + risk-parity + frontier + compare",
    "run-backtest": "Run strategy backtest (equal_weight/momentum/mean_reversion/fixed)",
    "optimize-and-backtest": "Optimize portfolio then backtest the result",
    "ingest-csv": "Ingest CSV data into normalized format",
    "generate-synthetic": "Generate synthetic market data via geometric Brownian motion",
    "full-data-ingest": "Full data ingestion: CSV + synthetic + API",
    "train-linear": "Train a linear regression model using MLStep",
    "predict": "Predict using a trained ML model",
    "full-ml": "Train + predict + summary ML workflow",
    "ma-forecast": "Moving average forecast workflow",
    "v2-features": "v2 feature engineering — technical indicators, earnings surprise, KPI momentum",
    "v2-cpcv": "v2 Combinatorial Purged Cross-Validation",
    "v2-stats": "v2 descriptive statistics",
    "v2-full-pipeline": "v2 full pipeline: features + CPCV + stats",
}

SINGLE_ROLE_WORKFLOWS = {
    "revenue-analyst": "Run only the Revenue Analyst role",
    "financial-controller": "Run only the Financial Controller role",
    "report-generator": "Run only the Report Generator role",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Hybrid Workflow Orchestrator — combines AI agent research with "
        "finance operations (Saga pattern). Integrates with nexus-finance-operations (PHP).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "workflow",
        nargs="?",
        help="Workflow to run",
    )
    parser.add_argument(
        "--ticker",
        help="Ticker symbol for research workflows",
    )
    parser.add_argument(
        "--tenant",
        default="default",
        help="Tenant ID for finance operations (default: default)",
    )
    parser.add_argument(
        "--period",
        help="Accounting period (e.g. 2026-05)",
    )
    parser.add_argument(
        "--data",
        help="JSON string or file path with initial workflow data",
    )
    parser.add_argument(
        "--nexus-script",
        help="Path to the nexus-cli.php script",
    )
    parser.add_argument(
        "--company",
        help="Company name for AI Finance Team workflow",
    )
    parser.add_argument(
        "--raw-data",
        help="JSON file with raw transaction data for AI Finance Team",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available workflows",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output result as JSON",
    )
    parser.add_argument(
        "--mode",
        default="full",
        choices=["full", "single-role", "partial"],
        help="Execution mode: full (default), single-role, or partial",
    )
    parser.add_argument(
        "--role",
        help="Role to execute in single-role mode (e.g. revenue-analyst)",
    )
    parser.add_argument(
        "--skip-steps",
        help="Comma-separated list of step IDs to skip",
    )
    parser.add_argument(
        "--csv-filepath",
        help="Path to CSV file for data ingestion workflows",
    )
    parser.add_argument(
        "--tickers",
        help="Comma-separated list of ticker symbols",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force execution even if validation fails",
    )
    parser.add_argument(
        "--log",
        action="store_true",
        help="Print workflow execution log after completion",
    )
    return parser


def list_workflows() -> None:
    table = Table(title="Available Workflows", title_style="bold cyan")
    table.add_column("Workflow", style="cyan")
    table.add_column("Description", style="white")
    for name, desc in WORKFLOW_REGISTRY.items():
        table.add_row(name, desc)
    console.print(table)

    console.print("\n[bold]Single Role Mode:[/bold]")
    table2 = Table(title="Available Roles", title_style="bold magenta")
    table2.add_column("Role", style="magenta")
    table2.add_column("Description", style="white")
    for name, desc in SINGLE_ROLE_WORKFLOWS.items():
        table2.add_row(name, desc)
    console.print(table2)


def create_workflow(name: str, args: argparse.Namespace) -> Workflow:
    nexus = None
    if args.nexus_script:
        NexusConnector.configure(nexus_script=args.nexus_script)
        nexus = NexusConnector

    if args.mode == "single-role":
        role = args.role or name
        return _create_single_role_workflow(role, nexus)

    factories = {
        "sentiment-research": lambda: create_sentiment_research_workflow(),
        "research-handoff": lambda: create_research_handoff_workflow(),
        "depreciation-run": lambda: create_depreciation_run_workflow(connector=nexus),
        "cost-allocation": lambda: create_cost_allocation_workflow(connector=nexus),
        "cash-reconciliation": lambda: create_cash_reconciliation_workflow(connector=nexus),
        "research-to-allocation": lambda: create_research_to_allocation_workflow(
            nexus_connector=nexus,
        ),
        "full-finance-close": lambda: create_full_finance_close_workflow(
            nexus_connector=nexus,
        ),
        "ai-finance-team": lambda: create_ai_finance_team_workflow(),
        "ai-finance-team-finllm": lambda: create_ai_finance_team_workflow(with_finllm=True),
        "finllm-chat": lambda: create_finllm_chat_workflow(),
        "finllm-sentiment": lambda: create_finllm_sentiment_workflow(),
        "finllm-analysis": lambda: create_finllm_analysis_workflow(),
        "monte-carlo": lambda: create_monte_carlo_workflow(),
        "option-pricing": lambda: create_option_pricing_workflow(),
        "risk-analysis": lambda: create_risk_analysis_workflow(),
        "full-quant": lambda: create_full_quant_workflow(),
        "portfolio-optimization": lambda: create_portfolio_optimization_workflow(),
        "efficient-frontier": lambda: create_efficient_frontier_workflow(),
        "full-optimization": lambda: create_full_optimization_workflow(),
        "run-backtest": lambda: create_run_backtest_workflow(),
        "optimize-and-backtest": lambda: create_optimize_and_backtest_workflow(),
        "ingest-csv": lambda: create_ingest_csv_workflow(),
        "generate-synthetic": lambda: create_generate_synthetic_workflow(),
        "full-data-ingest": lambda: create_full_data_ingest_workflow(),
        "train-linear": lambda: create_train_linear_workflow(),
        "predict": lambda: create_predict_workflow(),
        "full-ml": lambda: create_full_ml_workflow(),
        "ma-forecast": lambda: create_ma_forecast_workflow(),
        "v2-features": lambda: create_v2_feature_engineering_workflow(),
        "v2-cpcv": lambda: create_v2_cross_validation_workflow(),
        "v2-stats": lambda: create_v2_stats_workflow(),
        "v2-full-pipeline": lambda: create_v2_full_pipeline_workflow(),
    }
    factory = factories.get(name)
    if not factory:
        console.print(f"[red]Unknown workflow: {name}[/red]")
        sys.exit(1)
    return factory()


def _create_single_role_workflow(role: str, nexus: Any) -> Workflow:
    from src.orchestrator.core.workflow import Workflow
    from src.orchestrator.core.step import AgentStep, PythonStep
    from src.orchestrator.roles.revenue_analyst import revenue_analyst_role
    from src.orchestrator.roles.financial_controller import financial_controller_role
    from src.orchestrator.roles.report_generator import report_generator_role

    role_map = {
        "revenue-analyst": (AgentStep(
            step_id="revenue-analyst",
            description="Analyze revenue: total, by product, by region, growth rates (single role)",
            agent_fn=revenue_analyst_role,
            input_mapper=lambda data: {
                "raw_data": data.get("raw_data", {}),
                "raw_csv": data.get("raw_csv", ""),
                "shared_context": data.get("shared_context", {}),
                "step_results": data.get("step_results", {}),
            },
        ), "Revenue-Analyst-Single"),
        "financial-controller": (AgentStep(
            step_id="financial-controller",
            description="Verify revenue analysis, check variances vs budget, certify accuracy (single role)",
            agent_fn=financial_controller_role,
            input_mapper=lambda data: {
                "revenue_analysis": data.get("revenue_analysis", data.get("step_results", {}).get("revenue-analyst", {})),
                "budget_data": data.get("budget_data", {}),
                "prior_actuals": data.get("prior_actuals", {}),
                "shared_context": data.get("shared_context", {}),
            },
        ), "Financial-Controller-Single"),
        "report-generator": (AgentStep(
            step_id="report-generator",
            description="Generate executive summary, slide deck, and final deliverables (single role)",
            agent_fn=report_generator_role,
            input_mapper=lambda data: {
                "revenue_analysis": data.get("revenue_analysis", {}),
                "controller_output": data.get("controller_output", {}),
                "shared_context": data.get("shared_context", {}),
            },
        ), "Report-Generator-Single"),
    }
    if role not in role_map:
        console.print(f"[red]Unknown role: {role}[/red]")
        console.print(f"[yellow]Available roles: {', '.join(role_map.keys())}[/yellow]")
        sys.exit(1)
    step, wf_name = role_map[role]
    wf = Workflow(workflow_id=None, name=wf_name)
    wf.add_step(step)
    return wf


def build_initial_data(args: argparse.Namespace) -> dict[str, Any]:
    data: dict[str, Any] = {"tenant_id": args.tenant}
    if args.ticker:
        data["ticker"] = args.ticker
    if args.period:
        data["period"] = args.period
    if args.data:
        if args.data.startswith("{"):
            parsed = json.loads(args.data)
        else:
            with open(args.data) as f:
                parsed = json.load(f)
        data.update(parsed)
    if args.company:
        data.setdefault("shared_context", {})["company_name"] = args.company
    if args.raw_data:
        if args.raw_data.endswith(".csv"):
            with open(args.raw_data) as f:
                data["raw_csv"] = f.read()
        else:
            with open(args.raw_data) as f:
                data["raw_data"] = json.load(f)
    if args.company and "shared_context" not in data:
        data["shared_context"] = SharedContext(company_name=args.company).to_dict()
    elif args.company:
        ctx = SharedContext.from_dict(data["shared_context"])
        ctx.company_name = args.company
        data["shared_context"] = ctx.to_dict()
    if args.csv_filepath:
        data["csv_filepath"] = args.csv_filepath
    if args.tickers:
        data["tickers"] = [t.strip() for t in args.tickers.split(",")]
    if args.force:
        data["force"] = True
        data["halt_on_missing"] = False
    return data


def _build_json_result(result: Any, include_log: bool = False) -> dict:
    context = result.context
    data = {
        "status": context.state.value,
        "workflow_name": context.workflow_name,
        "workflow_id": context.workflow_id,
        "mode": context.execution_mode,
        "duration_seconds": context.duration_seconds,
        "step_count": len(context.step_records),
        "steps": [
            {
                "step_id": r.step_id, "status": r.status, "error": r.error,
            }
            for r in context.step_records
        ],
    }
    if context.error:
        data["error"] = context.error
    if context.checkpoints:
        data["checkpoints"] = [
            {"gate": c.gate, "passed": c.passed, "message": c.message}
            for c in context.checkpoints
        ]
    if include_log:
        data["execution_log"] = context.generate_log()
    return data


def display_result(result: Any, as_json: bool = False) -> None:
    if as_json:
        return
    context = result.context
    status_style = {
        WorkflowState.COMPLETED: "green",
        WorkflowState.FAILED: "red",
        WorkflowState.COMPENSATED: "yellow",
        WorkflowState.PAUSED: "yellow",
        WorkflowState.HALTED: "red",
    }.get(context.state, "white")
    error_line = f"\n[bold]Error:[/bold] [red]{context.error}[/red]" if context.error else ""
    mode_line = f"\n[bold]Mode:[/bold] {context.execution_mode}"
    dur_line = ""
    if context.duration_seconds is not None:
        dur_line = f"\n[bold]Duration:[/bold] {context._fmt_seconds(context.duration_seconds)}"
    console.print(
        Panel(
            f"[bold]Workflow:[/bold] {context.workflow_name}\n"
            f"[bold]ID:[/bold] {context.workflow_id}\n"
            f"[bold]State:[/bold] [{status_style}]{context.state.value}[/{status_style}]{error_line}"
            f"{mode_line}{dur_line}\n"
            f"[bold]Steps:[/bold] {len(context.step_records)}",
            title="Workflow Result",
            border_style=status_style,
        )
    )
    tree = Tree("Step Execution")
    for record in context.step_records:
        label = f"[cyan]{record.step_id}[/cyan]: {record.description} — "
        if record.error:
            label += f"[red]FAILED[/red] ({record.error})"
        elif record.status == "skipped":
            label += "[yellow]SKIPPED[/yellow]"
        else:
            label += "[green]OK[/green]"
        tree.add(label)
    console.print(tree)

    if context.checkpoints:
        cp_tree = Tree("Quality Gates")
        for cp in context.checkpoints:
            icon = "[green]✓[/green]" if cp.passed else "[red]✗[/red]"
            gate_label = f"{icon} {cp.gate}: {cp.message}"
            cp_tree.add(gate_label)
        console.print(cp_tree)

    if context.escalations:
        esc_tree = Tree("Escalations")
        for esc in context.escalations:
            icon = "[yellow]⚠️[/yellow]" if esc.level == "warning" else "[red]🚨[/red]"
            esc_label = f"{icon} [{esc.level}] {esc.step_id}: {esc.reason}"
            esc_tree.add(esc_label)
        console.print(esc_tree)


async def run_workflow(name: str, args: argparse.Namespace) -> None:
    data = build_initial_data(args)
    workflow = create_workflow(name, args)
    skip = args.skip_steps.split(",") if args.skip_steps else None
    if not args.json:
        console.print(f"[bold]Starting workflow:[/bold] {name}")
        console.print(f"[dim]Workflow ID: {workflow.id}[/dim]")
        console.print(f"[dim]Mode: {args.mode or 'full'}[/dim]")
        if args.role:
            console.print(f"[dim]Role: {args.role}[/dim]")
        if skip:
            console.print(f"[dim]Skipping steps: {skip}[/dim]")
    result = await workflow.run(data, mode=args.mode or "full", skip_steps=skip)
    if args.json:
        json_data = _build_json_result(result, include_log=args.log)
        console.print(json.dumps(json_data, indent=2, default=str))
    else:
        display_result(result)
        if args.log:
            log = result.context.generate_log()
            console.print("\n[bold]Workflow Log:[/bold]")
            console.print(log)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if args.list or not args.workflow:
        list_workflows()
        return
    asyncio.run(run_workflow(args.workflow, args))


if __name__ == "__main__":
    main()
