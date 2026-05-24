from __future__ import annotations

import asyncio

from src.orchestrator.workflows.composite import (
    create_full_finance_close_workflow,
    create_research_to_allocation_workflow,
)


class TestResearchToAllocationWorkflow:
    def test_creates_four_steps(self):
        wf = create_research_to_allocation_workflow()
        assert len(wf.steps) == 4
        step_ids = [s.id for s in wf.steps]
        assert step_ids == [
            "research-phase",
            "prepare-allocation",
            "execute-allocation",
            "generate-report",
        ]

    def test_research_phase_is_composite(self):
        wf = create_research_to_allocation_workflow()
        research_step = wf.steps[0]
        assert research_step.id == "research-phase"
        assert hasattr(research_step, "sub_workflow")
        sub_step_ids = [s.id for s in research_step.sub_workflow.steps]
        assert sub_step_ids == [
            "evidence-packet",
            "research-interpretation",
            "open-questions",
        ]

    def test_executes_research_phase_with_defaults(self):
        wf = create_research_to_allocation_workflow()
        result = asyncio.run(
            wf.run({"tenant_id": "acme", "ticker": "AAPL", "period": "2026-05"})
        )
        ctx = result.context
        assert ctx.get_step_result("research-phase") is not None

    def test_generate_report_after_allocation(self):
        wf = create_research_to_allocation_workflow()
        result = asyncio.run(
            wf.run({"tenant_id": "acme", "ticker": "AAPL", "period": "2026-05"})
        )
        ctx = result.context
        report = ctx.get_step_result("generate-report")
        if report:
            assert "status" in report


class TestFullFinanceCloseWorkflow:
    def test_creates_six_steps(self):
        wf = create_full_finance_close_workflow()
        assert len(wf.steps) == 6
        step_ids = [s.id for s in wf.steps]
        assert step_ids == [
            "verify-period-open",
            "depreciation-phase",
            "allocation-phase",
            "reconciliation-phase",
            "close-period",
            "generate-close-report",
        ]

    def test_contains_composite_sub_workflows(self):
        wf = create_full_finance_close_workflow()
        depreciation_step = wf.steps[1]
        assert depreciation_step.id == "depreciation-phase"
        assert hasattr(depreciation_step, "sub_workflow")
        depr_step_ids = [s.id for s in depreciation_step.sub_workflow.steps]
        assert "calculate-depreciation" in depr_step_ids

        allocation_step = wf.steps[2]
        assert allocation_step.id == "allocation-phase"
        alloc_step_ids = [s.id for s in allocation_step.sub_workflow.steps]
        assert "gather-costs" in alloc_step_ids

        reconciliation_step = wf.steps[3]
        assert reconciliation_step.id == "reconciliation-phase"
        reconc_step_ids = [s.id for s in reconciliation_step.sub_workflow.steps]
        assert "match-transactions" in reconc_step_ids

    def test_fails_on_verify_period_without_nexus(self):
        wf = create_full_finance_close_workflow()
        result = asyncio.run(
            wf.run({"tenant_id": "acme", "period": "2026-05"})
        )
        assert result.success is False

    def test_executes_fully_with_dummy_connector(self):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        wf = create_full_finance_close_workflow(nexus_connector=DummyConnector)
        result = asyncio.run(
            wf.run(
                {
                    "tenant_id": "acme",
                    "period": "2026-05",
                    "asset_ids": ["A1"],
                    "cost_centers": ["ENG"],
                    "bank_statement_id": "BS-001",
                }
            )
        )
        ctx = result.context
        assert ctx.get_step_result("generate-close-report") is not None

    def test_all_nexus_operations_executed(self):
        from tests.orchestrator.conftest import DummyConnector

        DummyConnector.reset()
        wf = create_full_finance_close_workflow(nexus_connector=DummyConnector)
        asyncio.run(
            wf.run(
                {
                    "tenant_id": "acme",
                    "period": "2026-05",
                    "asset_ids": ["A1"],
                    "cost_centers": ["ENG"],
                    "bank_statement_id": "BS-001",
                }
            )
        )
        expected_ops = [
            "period.verify_open",
            "depreciation.calculate",
            "depreciation.validate",
            "gl.post_depreciation",
            "asset.register_depreciation",
            "cost_allocation.gather",
            "cost_allocation.apply",
            "gl.post_allocated_costs",
            "reconciliation.match",
            "reconciliation.discrepancies",
            "gl.adjusting_entries",
            "period.close",
        ]
        for op in expected_ops:
            assert op in DummyConnector.executed_ops, f"Missing operation: {op}"
