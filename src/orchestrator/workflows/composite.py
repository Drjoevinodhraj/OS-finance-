from __future__ import annotations

from typing import Any

from src.orchestrator.core.step import AgentStep, CompositeStep, FinanceStep, PythonStep
from src.orchestrator.core.workflow import Workflow
from src.orchestrator.workflows.finance import (
    create_cost_allocation_workflow,
    create_depreciation_run_workflow,
)
from src.orchestrator.workflows.research import create_research_handoff_workflow


def create_research_to_allocation_workflow(
    workflow_id: str | None = None,
    evidence_agent_fn: Any = None,
    interpreter_agent_fn: Any = None,
    nexus_connector: Any = None,
) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Research-to-Cost-Allocation")
    research_wf = create_research_handoff_workflow(
        evidence_agent_fn=evidence_agent_fn,
        interpreter_agent_fn=interpreter_agent_fn,
    )
    allocation_wf = create_cost_allocation_workflow(connector=nexus_connector)

    wf.add_steps(
        CompositeStep(
            step_id="research-phase",
            description="Research and analyze cost centers",
            sub_workflow=research_wf,
        ),
        FinanceStep(
            step_id="prepare-allocation",
            description="Prepare allocation parameters based on research",
            operation="cost_allocation.prepare",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "period": data.get("period"),
                "research_findings": data.get("step_results", {})
                .get("research-phase", {})
                .get("sub_workflow_result", {}),
            },
            connector=nexus_connector,
        ),
        CompositeStep(
            step_id="execute-allocation",
            description="Execute cost allocation workflow",
            sub_workflow=allocation_wf,
        ),
        PythonStep(
            step_id="generate-report",
            description="Generate allocation report with research context",
            fn=_generate_allocation_report,
        ),
    )
    return wf


def create_full_finance_close_workflow(
    workflow_id: str | None = None,
    nexus_connector: Any = None,
) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Full-Finance-Close")
    depr_wf = create_depreciation_run_workflow(connector=nexus_connector)
    alloc_wf = create_cost_allocation_workflow(connector=nexus_connector)
    from src.orchestrator.workflows.finance import create_cash_reconciliation_workflow
    reconc_wf = create_cash_reconciliation_workflow(connector=nexus_connector)

    wf.add_steps(
        FinanceStep(
            step_id="verify-period-open",
            description="Verify the accounting period is open",
            operation="period.verify_open",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "period": data.get("period"),
            },
            connector=nexus_connector,
        ),
        CompositeStep(
            step_id="depreciation-phase",
            description="Run depreciation for the period",
            sub_workflow=depr_wf,
        ),
        CompositeStep(
            step_id="allocation-phase",
            description="Run cost allocation for the period",
            sub_workflow=alloc_wf,
        ),
        CompositeStep(
            step_id="reconciliation-phase",
            description="Reconcile cash for the period",
            sub_workflow=reconc_wf,
        ),
        FinanceStep(
            step_id="close-period",
            description="Close the accounting period",
            operation="period.close",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "period": data.get("period"),
                "verified_steps": ["depreciation", "allocation", "reconciliation"],
            },
            connector=nexus_connector,
        ),
        PythonStep(
            step_id="generate-close-report",
            description="Generate period close summary report",
            fn=_generate_close_report,
        ),
    )
    return wf


def _generate_allocation_report(data: dict[str, Any]) -> dict[str, Any]:
    step_results = data.get("step_results", {})
    return {
        "status": "report_generated",
        "research_phase": "completed" if "research-phase" in step_results else "skipped",
        "allocation_phase": "completed" if "execute-allocation" in step_results else "skipped",
    }


def _generate_close_report(data: dict[str, Any]) -> dict[str, Any]:
    step_results = data.get("step_results", {})
    phases = ["depreciation-phase", "allocation-phase", "reconciliation-phase"]
    return {
        "status": "period_closed",
        "phases_completed": [p for p in phases if p in step_results],
    }
