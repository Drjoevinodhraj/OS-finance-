from __future__ import annotations

import asyncio

import pytest

from src.orchestrator.connectors.nexus import NexusConnector
from src.orchestrator.workflows.finance import (
    create_cash_reconciliation_workflow,
    create_cost_allocation_workflow,
    create_depreciation_run_workflow,
)


class TestDepreciationRunWorkflow:
    def test_creates_four_steps(self):
        wf = create_depreciation_run_workflow()
        assert len(wf.steps) == 4
        step_ids = [s.id for s in wf.steps]
        assert step_ids == [
            "calculate-depreciation",
            "validate-depreciation",
            "post-to-gl",
            "update-asset-register",
        ]

    def test_fails_without_nexus_connector(self):
        wf = create_depreciation_run_workflow()
        result = asyncio.run(
            wf.run(
                {
                    "tenant_id": "acme",
                    "asset_ids": ["A1", "A2"],
                    "period": "2026-05",
                }
            )
        )
        assert result.success is False
        assert result.context.state.value in ("compensated", "failed")

    def test_executes_with_dummy_connector(self):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        wf = create_depreciation_run_workflow(connector=DummyConnector)
        result = asyncio.run(
            wf.run(
                {
                    "tenant_id": "acme",
                    "asset_ids": ["A1", "A2"],
                    "period": "2026-05",
                }
            )
        )
        assert result.success is True
        assert "depreciation.calculate" in DummyConnector.executed_ops
        assert "depreciation.validate" in DummyConnector.executed_ops
        assert "gl.post_depreciation" in DummyConnector.executed_ops
        assert "asset.register_depreciation" in DummyConnector.executed_ops

    def test_operator_order_is_preserved(self, monkeypatch):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        wf = create_depreciation_run_workflow(connector=DummyConnector)
        asyncio.run(
            wf.run(
                {
                    "tenant_id": "acme",
                    "asset_ids": [],
                    "period": "2026-05",
                }
            )
        )
        expected_order = [
            "depreciation.calculate",
            "depreciation.validate",
            "gl.post_depreciation",
            "asset.register_depreciation",
        ]
        assert DummyConnector.executed_ops == expected_order

    def test_workflow_id_contains_depreciation(self):
        wf = create_depreciation_run_workflow()
        assert "depreciation" in wf.id.lower()


class TestCostAllocationWorkflow:
    def test_creates_three_steps(self):
        wf = create_cost_allocation_workflow()
        assert len(wf.steps) == 3
        step_ids = [s.id for s in wf.steps]
        assert step_ids == [
            "gather-costs",
            "apply-allocation-rules",
            "post-allocated-costs",
        ]

    def test_executes_with_dummy_connector(self):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        wf = create_cost_allocation_workflow(connector=DummyConnector)
        result = asyncio.run(
            wf.run(
                {
                    "tenant_id": "acme",
                    "period": "2026-05",
                    "cost_centers": ["ENG", "SALES", "OPS"],
                }
            )
        )
        assert result.success is True
        assert "cost_allocation.gather" in DummyConnector.executed_ops
        assert "cost_allocation.apply" in DummyConnector.executed_ops
        assert "gl.post_allocated_costs" in DummyConnector.executed_ops

    def test_passes_allocation_method(self):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        wf = create_cost_allocation_workflow(connector=DummyConnector)
        asyncio.run(
            wf.run(
                {
                    "tenant_id": "acme",
                    "period": "2026-05",
                    "cost_centers": ["ENG"],
                    "allocation_method": "equal",
                }
            )
        )
        assert DummyConnector.executed_ops == [
            "cost_allocation.gather",
            "cost_allocation.apply",
            "gl.post_allocated_costs",
        ]


class TestCashReconciliationWorkflow:
    def test_creates_three_steps(self):
        wf = create_cash_reconciliation_workflow()
        assert len(wf.steps) == 3
        step_ids = [s.id for s in wf.steps]
        assert step_ids == [
            "match-transactions",
            "identify-discrepancies",
            "create-adjusting-entries",
        ]

    def test_executes_with_dummy_connector(self):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        wf = create_cash_reconciliation_workflow(connector=DummyConnector)
        result = asyncio.run(
            wf.run(
                {
                    "tenant_id": "acme",
                    "period": "2026-05",
                    "bank_statement_id": "BS-001",
                }
            )
        )
        assert result.success is True
        assert "reconciliation.match" in DummyConnector.executed_ops
        assert "reconciliation.discrepancies" in DummyConnector.executed_ops
        assert "gl.adjusting_entries" in DummyConnector.executed_ops
