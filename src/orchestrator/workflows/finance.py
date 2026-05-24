from __future__ import annotations

from typing import Any

from src.orchestrator.core.step import FinanceStep, PythonStep
from src.orchestrator.core.workflow import Workflow


def create_depreciation_run_workflow(
    workflow_id: str | None = None,
    connector: Any = None,
) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Depreciation-Run")

    wf.add_steps(
        FinanceStep(
            step_id="calculate-depreciation",
            description="Calculate depreciation for all assets",
            operation="depreciation.calculate",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "asset_ids": data.get("asset_ids"),
                "period": data.get("period"),
                "method": data.get("method", "straight_line"),
            },
            connector=connector,
        ),
        FinanceStep(
            step_id="validate-depreciation",
            description="Validate depreciation calculations",
            operation="depreciation.validate",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "depreciation_run_id": data.get("step_results", {})
                .get("calculate-depreciation", {})
                .get("result", {})
                .get("run_id"),
            },
            connector=connector,
        ),
        FinanceStep(
            step_id="post-to-gl",
            description="Post depreciation entries to General Ledger",
            operation="gl.post_depreciation",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "depreciation_run_id": data.get("step_results", {})
                .get("calculate-depreciation", {})
                .get("result", {})
                .get("run_id"),
                "validate": True,
            },
            connector=connector,
        ),
        FinanceStep(
            step_id="update-asset-register",
            description="Update asset register with accumulated depreciation",
            operation="asset.register_depreciation",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "depreciation_run_id": data.get("step_results", {})
                .get("calculate-depreciation", {})
                .get("result", {})
                .get("run_id"),
            },
            connector=connector,
        ),
    )
    return wf


def create_cost_allocation_workflow(
    workflow_id: str | None = None,
    connector: Any = None,
) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Cost-Allocation")

    wf.add_steps(
        FinanceStep(
            step_id="gather-costs",
            description="Gather all costs for the period",
            operation="cost_allocation.gather",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "period": data.get("period"),
                "cost_centers": data.get("cost_centers"),
            },
            connector=connector,
        ),
        FinanceStep(
            step_id="apply-allocation-rules",
            description="Apply allocation rules to distribute costs",
            operation="cost_allocation.apply",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "total_costs": data.get("step_results", {})
                .get("gather-costs", {})
                .get("result", {})
                .get("total"),
                "allocation_method": data.get("allocation_method", "proportional"),
            },
            connector=connector,
        ),
        FinanceStep(
            step_id="post-allocated-costs",
            description="Post allocated costs to GL",
            operation="gl.post_allocated_costs",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "allocation_id": data.get("step_results", {})
                .get("apply-allocation-rules", {})
                .get("result", {})
                .get("allocation_id"),
            },
            connector=connector,
        ),
    )
    return wf


def create_cash_reconciliation_workflow(
    workflow_id: str | None = None,
    connector: Any = None,
) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Cash-Reconciliation")

    wf.add_steps(
        FinanceStep(
            step_id="match-transactions",
            description="Match bank transactions against ledger entries",
            operation="reconciliation.match",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "period": data.get("period"),
                "bank_statement_id": data.get("bank_statement_id"),
            },
            connector=connector,
        ),
        FinanceStep(
            step_id="identify-discrepancies",
            description="Identify unmatched and discrepant items",
            operation="reconciliation.discrepancies",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "match_results": data.get("step_results", {})
                .get("match-transactions", {})
                .get("result", {}),
            },
            connector=connector,
        ),
        FinanceStep(
            step_id="create-adjusting-entries",
            description="Create adjusting journal entries",
            operation="gl.adjusting_entries",
            params_fn=lambda data: {
                "tenant_id": data.get("tenant_id"),
                "discrepancies": data.get("step_results", {})
                .get("identify-discrepancies", {})
                .get("result", {}),
            },
            connector=connector,
        ),
    )
    return wf
