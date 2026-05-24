from __future__ import annotations

from typing import Any

from src.orchestrator.core.step import AgentStep, PythonStep, Step
from src.orchestrator.core.workflow import Workflow

_AGENT_ADAPTERS_AVAILABLE = False
try:
    from src.orchestrator.agents.adapters import AGENT_REGISTRY
    _AGENT_ADAPTERS_AVAILABLE = True
except ImportError:
    AGENT_REGISTRY = {}


def create_sentiment_research_workflow(
    workflow_id: str | None = None,
    sentiment_agent_fn: Any = None,
    fundamentals_agent_fn: Any = None,
    technicals_agent_fn: Any = None,
) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Sentiment-Research")

    sentiment_fn = sentiment_agent_fn or AGENT_REGISTRY.get("sentiment", _dummy_agent)
    fundamentals_fn = fundamentals_agent_fn or AGENT_REGISTRY.get("fundamentals", _dummy_agent)
    technicals_fn = technicals_agent_fn or AGENT_REGISTRY.get("technicals", _dummy_agent)

    wf.add_steps(
        AgentStep(
            step_id="gather-evidence",
            description="Gather market data, news, and fundamentals",
            agent_fn=sentiment_fn,
            input_mapper=lambda data: {"ticker": data.get("ticker"), "data": data},
        ),
        AgentStep(
            step_id="analyze-fundamentals",
            description="Analyze fundamental metrics and valuation",
            agent_fn=fundamentals_fn,
            input_mapper=lambda data: {
                "ticker": data.get("ticker"),
                "metrics": data.get("metrics"),
            },
        ),
        AgentStep(
            step_id="analyze-technicals",
            description="Analyze technical indicators and price action",
            agent_fn=technicals_fn,
            input_mapper=lambda data: {
                "ticker": data.get("ticker"),
                "prices": data.get("prices"),
            },
        ),
        PythonStep(
            step_id="consolidate-signals",
            description="Consolidate all signals into final recommendation",
            fn=_consolidate_signals,
        ),
    )
    return wf


def create_research_handoff_workflow(
    workflow_id: str | None = None,
    evidence_agent_fn: Any = None,
    interpreter_agent_fn: Any = None,
    gaps_agent_fn: Any = None,
) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Research-Handoff")

    evidence_fn = evidence_agent_fn or AGENT_REGISTRY.get("all", _dummy_agent)
    interpreter_fn = interpreter_agent_fn or AGENT_REGISTRY.get("valuation", _dummy_agent)
    gaps_fn = gaps_agent_fn or _dummy_agent

    wf.add_steps(
        AgentStep(
            step_id="evidence-packet",
            description="Gather factual evidence: price, range, valuation, growth, balance sheet, analyst stance, catalysts",
            agent_fn=evidence_fn,
            input_mapper=lambda data: {"ticker": data.get("ticker"), "data": data},
        ),
        AgentStep(
            step_id="research-interpretation",
            description="Interpret evidence: core view, setup, catalysts, risks, key metrics",
            agent_fn=interpreter_fn,
            input_mapper=lambda data: {
                "ticker": data.get("ticker"),
                "evidence": data.get("step_results", {}).get("evidence-packet"),
            },
        ),
        AgentStep(
            step_id="open-questions",
            description="Identify gaps: confirmed items, needs verification, missing data, source concerns",
            agent_fn=gaps_fn,
            input_mapper=lambda data: {
                "ticker": data.get("ticker"),
                "evidence": data.get("step_results", {}).get("evidence-packet"),
                "interpretation": data.get("step_results", {}).get("research-interpretation"),
            },
        ),
    )
    return wf


def _dummy_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    return {"status": "ok", "input_keys": list(input_data.keys())}


def _consolidate_signals(data: dict[str, Any]) -> dict[str, Any]:
    results = data.get("step_results", {})
    return {
        "status": "consolidated",
        "signals_processed": list(results.keys()),
    }
