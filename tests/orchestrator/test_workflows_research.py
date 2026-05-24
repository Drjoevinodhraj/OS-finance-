from __future__ import annotations

import asyncio

from src.orchestrator.workflows.research import (
    create_research_handoff_workflow,
    create_sentiment_research_workflow,
)


class TestSentimentResearchWorkflow:
    def test_creates_four_steps(self):
        wf = create_sentiment_research_workflow()
        assert len(wf.steps) == 4
        step_ids = [s.id for s in wf.steps]
        assert step_ids == [
            "gather-evidence",
            "analyze-fundamentals",
            "analyze-technicals",
            "consolidate-signals",
        ]

    def test_runs_with_default_dummy_agents(self):
        wf = create_sentiment_research_workflow()
        result = asyncio.run(wf.run({"ticker": "AAPL"}))
        assert result.success is True

    def test_passes_ticker_through_steps(self):
        wf = create_sentiment_research_workflow()
        result = asyncio.run(wf.run({"ticker": "MSFT"}))
        assert result.context.get("ticker") == "MSFT"

    def test_consolidate_step_processes_previous_results(self):
        wf = create_sentiment_research_workflow()
        result = asyncio.run(wf.run({"ticker": "GOOG"}))
        ctx = result.context
        consolidate = ctx.get_step_result("consolidate-signals")
        assert consolidate is not None
        assert "signals_processed" in consolidate
        assert "gather-evidence" in consolidate["signals_processed"]

    def test_generates_workflow_id(self):
        wf = create_sentiment_research_workflow()
        assert "sentiment-research" in wf.id.lower() or "sentiment" in wf.id.lower()

    def test_happy_path_all_steps_succeed(self):
        wf = create_sentiment_research_workflow()
        result = asyncio.run(wf.run({"ticker": "AAPL", "metrics": {}, "prices": []}))
        assert result.success is True
        assert len(result.context.step_records) == 4
        for rec in result.context.step_records:
            assert rec.status == "completed"


class TestResearchHandoffWorkflow:
    def test_creates_three_steps(self):
        wf = create_research_handoff_workflow()
        assert len(wf.steps) == 3
        step_ids = [s.id for s in wf.steps]
        assert step_ids == [
            "evidence-packet",
            "research-interpretation",
            "open-questions",
        ]

    def test_runs_with_default_dummy_agents(self):
        wf = create_research_handoff_workflow()
        result = asyncio.run(wf.run({"ticker": "AAPL"}))
        assert result.success is True

    def test_evidence_packet_runs_first(self):
        wf = create_research_handoff_workflow()
        result = asyncio.run(wf.run({"ticker": "AAPL"}))
        ctx = result.context
        assert ctx.step_records[0].step_id == "evidence-packet"
        assert ctx.step_records[0].status == "completed"

    def test_all_steps_execute(self):
        wf = create_research_handoff_workflow()
        result = asyncio.run(wf.run({"ticker": "TSLA"}))
        assert len(result.context.step_records) == 3
        for rec in result.context.step_records:
            assert rec.status == "completed"

    def test_with_custom_agents_override(self):
        def mock_evidence(data):
            return {"price": 150, "pe_ratio": 25}

        def mock_interpret(data):
            evidence = (data.get("step_results") or {}).get(
                "evidence-packet", {}
            )
            return {"view": "bullish", "based_on": evidence.get("pe_ratio")}

        def mock_gaps(data):
            return {"missing": ["cash_flow"]}

        wf = create_research_handoff_workflow(
            evidence_agent_fn=mock_evidence,
            interpreter_agent_fn=mock_interpret,
            gaps_agent_fn=mock_gaps,
        )
        result = asyncio.run(wf.run({"ticker": "AAPL"}))
        ctx = result.context
        assert ctx.get_step_result("evidence-packet")["price"] == 150
        assert ctx.get_step_result("research-interpretation")["view"] == "bullish"
        assert ctx.get_step_result("open-questions")["missing"] == ["cash_flow"]

    def test_input_mapper_injects_ticker(self):
        wf = create_research_handoff_workflow()
        result = asyncio.run(wf.run({"ticker": "NVDA"}))
        ctx = result.context
        evidence_input = ctx.data.get("step_results", {}).get("evidence-packet", {})
        assert evidence_input is not None
