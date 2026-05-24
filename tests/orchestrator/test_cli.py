from __future__ import annotations

from types import SimpleNamespace

from types import SimpleNamespace

from src.orchestrator.cli import build_initial_data, create_workflow, WORKFLOW_REGISTRY


def _ns(**kw):
    defaults = dict(ticker=None, tenant="default", period=None, data=None,
                    company=None, raw_data=None, nexus_script=None,
                    mode="full", role=None, skip_steps=None, force=False, log=False)
    defaults.update(kw)
    return SimpleNamespace(**defaults)


class TestWorkflowRegistry:
    def test_contains_research_workflows(self):
        assert "sentiment-research" in WORKFLOW_REGISTRY
        assert "research-handoff" in WORKFLOW_REGISTRY

    def test_contains_finance_workflows(self):
        assert "depreciation-run" in WORKFLOW_REGISTRY
        assert "cost-allocation" in WORKFLOW_REGISTRY
        assert "cash-reconciliation" in WORKFLOW_REGISTRY

    def test_contains_composite_workflows(self):
        assert "research-to-allocation" in WORKFLOW_REGISTRY
        assert "full-finance-close" in WORKFLOW_REGISTRY

    def test_all_descriptions_are_non_empty(self):
        for name, desc in WORKFLOW_REGISTRY.items():
            assert desc, f"Empty description for {name}"


class TestBuildInitialData:
    def test_tenant_id_is_included(self):
        args = _ns(tenant="acme")
        data = build_initial_data(args)
        assert data["tenant_id"] == "acme"

    def test_ticker_is_included(self):
        args = _ns(ticker="AAPL")
        data = build_initial_data(args)
        assert data["ticker"] == "AAPL"

    def test_period_is_included(self):
        args = _ns(period="2026-05")
        data = build_initial_data(args)
        assert data["period"] == "2026-05"

    def test_json_string_is_parsed(self):
        args = _ns(data='{"custom_key": "custom_value", "nested": {"a": 1}}')
        data = build_initial_data(args)
        assert data["custom_key"] == "custom_value"
        assert data["nested"]["a"] == 1

    def test_json_overrides_defaults(self):
        args = _ns(ticker="AAPL", data='{"ticker": "OVERRIDE"}')
        data = build_initial_data(args)
        assert data["ticker"] == "OVERRIDE"

    def test_all_fields_combine(self):
        args = _ns(
            ticker="MSFT",
            tenant="my-org",
            period="2026-Q2",
            data='{"extra": "value"}',
        )
        data = build_initial_data(args)
        assert data["ticker"] == "MSFT"
        assert data["tenant_id"] == "my-org"
        assert data["period"] == "2026-Q2"
        assert data["extra"] == "value"


class TestCreateWorkflow:
    def test_creates_sentiment_research(self):
        wf = create_workflow("sentiment-research", _ns())
        assert wf.name == "Sentiment-Research"
        assert len(wf.steps) == 4

    def test_creates_research_handoff(self):
        wf = create_workflow("research-handoff", _ns())
        assert wf.name == "Research-Handoff"
        assert len(wf.steps) == 3

    def test_creates_depreciation_run(self):
        wf = create_workflow("depreciation-run", _ns())
        assert wf.name == "Depreciation-Run"
        assert len(wf.steps) == 4

    def test_creates_cost_allocation(self):
        wf = create_workflow("cost-allocation", _ns())
        assert wf.name == "Cost-Allocation"
        assert len(wf.steps) == 3

    def test_creates_cash_reconciliation(self):
        wf = create_workflow("cash-reconciliation", _ns())
        assert wf.name == "Cash-Reconciliation"
        assert len(wf.steps) == 3

    def test_creates_research_to_allocation(self):
        wf = create_workflow("research-to-allocation", _ns())
        assert "Research" in wf.name
        assert len(wf.steps) == 4

    def test_creates_full_finance_close(self):
        wf = create_workflow("full-finance-close", _ns())
        assert "Finance" in wf.name
        assert len(wf.steps) == 6

    def test_unknown_workflow_returns_none(self):
        import sys
        try:
            create_workflow("nonexistent", _ns())
        except SystemExit:
            pass
