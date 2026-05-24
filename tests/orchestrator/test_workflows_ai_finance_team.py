from __future__ import annotations

import asyncio

from src.orchestrator.roles.shared_context import SharedContext
from src.orchestrator.workflows.ai_finance_team import create_ai_finance_team_workflow


SAMPLE_TRANSACTIONS = [
    {"id": "T1", "product": "Widget Pro", "region": "NA", "amount": 100000, "period": "2026-01", "customer_type": "Enterprise"},
    {"id": "T2", "product": "Widget Basic", "region": "EU", "amount": 40000, "period": "2026-01", "customer_type": "SMB"},
    {"id": "T3", "product": "Widget Pro", "region": "NA", "amount": 120000, "period": "2026-02", "customer_type": "Enterprise"},
]


class TestAIFinanceTeamWorkflow:
    def test_creates_six_steps(self):
        wf = create_ai_finance_team_workflow()
        assert len(wf.steps) == 6
        step_ids = [s.id for s in wf.steps]
        assert step_ids == [
            "init",
            "data-intake",
            "revenue-analyst",
            "financial-controller",
            "report-generator",
            "delivery",
        ]

    def test_runs_full_workflow_with_sample_data(self):
        wf = create_ai_finance_team_workflow()
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(
                company_name="Acme Corp",
                current_period="Q1 2026",
            ).to_dict(),
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "budget_data": {"budgeted_revenue": 300000},
        }))
        assert result.success is True

    def test_revenue_analyst_step_executes(self):
        wf = create_ai_finance_team_workflow()
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(company_name="Test").to_dict(),
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
        }))
        ctx = result.context
        revenue_result = ctx.get_step_result("revenue-analyst")
        assert revenue_result is not None
        assert revenue_result["total_revenue"] == 260000

    def test_controller_verifies_after_revenue(self):
        wf = create_ai_finance_team_workflow()
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(company_name="Test").to_dict(),
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
            "budget_data": {"budgeted_revenue": 300000},
        }))
        ctx = result.context
        controller_result = ctx.get_step_result("financial-controller")
        assert controller_result is not None
        assert controller_result["verification_status"] == "verified"

    def test_report_generates_after_controller(self):
        wf = create_ai_finance_team_workflow()
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(
                company_name="Acme",
                current_period="Q1 2026",
            ).to_dict(),
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
        }))
        ctx = result.context
        report_result = ctx.get_step_result("report-generator")
        assert report_result is not None
        assert report_result["status"] == "complete"
        assert "executive_summary" in report_result

    def test_delivery_packages_all_outputs(self):
        wf = create_ai_finance_team_workflow()
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(company_name="Test").to_dict(),
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
        }))
        ctx = result.context
        delivery = ctx.get_step_result("delivery")
        assert delivery is not None
        assert delivery["status"] == "complete"
        assert "deliverables" in delivery
        assert "metrics" in delivery

    def test_data_intake_logs_notes(self):
        wf = create_ai_finance_team_workflow()
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(company_name="Test").to_dict(),
            "raw_data": {"transactions": [], "products": {}, "regions": {}},
        }))
        ctx = result.context
        intake = ctx.get_step_result("data-intake")
        assert intake is not None
        assert len(intake["notes"]) >= 2

    def test_all_step_records_recorded(self):
        wf = create_ai_finance_team_workflow()
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(company_name="Test").to_dict(),
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
        }))
        assert len(result.context.step_records) == 6
        for rec in result.context.step_records:
            assert rec.status == "completed"

    def test_workflow_id_contains_finance(self):
        wf = create_ai_finance_team_workflow()
        assert "finance" in wf.id.lower()

    def test_custom_roles_can_be_injected(self):
        def mock_revenue(data):
            return {
                "total_revenue": 999, "revenue_by_product": {}, "monthly_revenue": {},
                "product_breakdown": [{"name": "X", "revenue": 999, "pct": 100.0}],
                "region_breakdown": [{"name": "NA", "revenue": 999, "pct": 100.0}],
                "customer_breakdown": [], "monthly_breakdown": [],
                "flags": [], "recommendations": [], "data_quality": 100,
                "status": "complete", "records_processed": 0, "records_excluded": 0,
                "pass_to_next": {"total_revenue": 999},
            }

        def mock_controller(data):
            return {
                "verification_status": "verified", "variances": {}, "flags": [],
                "exceptions": [], "certification": "approved",
                "calculation_notes": [], "reconciliations": [],
                "data_quality_score": 100,
            }

        def mock_reporter(data):
            return {
                "executive_summary": "Mock report", "slides": [], "status": "complete",
                "product_rows": [], "region_rows": [], "full_report": "Mock",
                "key_metrics": {}, "strengths": [], "improvements": [],
                "recommendations": [], "customer_breakdown": [],
            }

        wf = create_ai_finance_team_workflow(
            revenue_fn=mock_revenue,
            controller_fn=mock_controller,
            reporter_fn=mock_reporter,
        )
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(company_name="Test").to_dict(),
            "raw_data": {"transactions": SAMPLE_TRANSACTIONS},
        }))
        ctx = result.context
        assert ctx.get_step_result("revenue-analyst")["total_revenue"] == 999
        assert ctx.get_step_result("financial-controller")["certification"] == "approved"
        assert "Mock report" in ctx.get_step_result("report-generator")["executive_summary"]

    def test_with_real_csv_sample_data(self):
        import os
        sample_path = "data/samples/acme_sales_q1_2024.csv"
        if not os.path.exists(sample_path):
            return
        with open(sample_path) as f:
            csv_data = f.read()
        wf = create_ai_finance_team_workflow()
        result = asyncio.run(wf.run({
            "shared_context": SharedContext(
                company_name="Acme Corp",
                current_period="Q1 2024",
            ).to_dict(),
            "raw_csv": csv_data,
            "budget_data": {"budgeted_revenue": 120000},
        }))
        ctx = result.context
        revenue = ctx.get_step_result("revenue-analyst")
        assert revenue["transaction_count"] == 25
        assert revenue["total_revenue"] == 273150
        assert result.success is True
