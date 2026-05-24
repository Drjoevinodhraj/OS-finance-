from __future__ import annotations

from typing import Any

from src.orchestrator.core.step import AgentStep, PythonStep
from src.orchestrator.core.workflow import Workflow

_FINLLM_AVAILABLE = False
try:
    from src.orchestrator.agents.finllm import finchat_agent, finsent_agent, finllm_analyze_workflow
    _FINLLM_AVAILABLE = True
except ImportError:
    pass


def create_finllm_chat_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="FinLLM-Chat")
    wf.add_step(
        AgentStep(
            step_id="finchat",
            description="Answer financial questions using FinChat-XS (360M)",
            agent_fn=finchat_agent if _FINLLM_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {"query": data.get("query", "")},
        )
    )
    return wf


def create_finllm_sentiment_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="FinLLM-Sentiment")
    wf.add_step(
        AgentStep(
            step_id="finsent",
            description="Analyze financial sentiment using Llama-FinSent-S",
            agent_fn=finsent_agent if _FINLLM_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {"text": data.get("text", "")},
        )
    )
    return wf


def create_finllm_analysis_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="FinLLM-Analysis")
    wf.add_steps(
        AgentStep(
            step_id="finchat",
            description="Financial Q&A via FinChat-XS",
            agent_fn=finchat_agent if _FINLLM_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {"query": data.get("query", "")},
        ),
        AgentStep(
            step_id="finsent",
            description="Sentiment analysis via Llama-FinSent-S",
            agent_fn=finsent_agent if _FINLLM_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {"text": data.get("text", data.get("query", ""))},
        ),
        PythonStep(
            step_id="combine",
            description="Combine chat and sentiment results",
            fn=_combine_results,
        ),
    )
    return wf


def _noop_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    return {"status": "unavailable", "message": "FinLLM models not loaded"}


def _combine_results(data: dict[str, Any]) -> dict[str, Any]:
    results = data.get("step_results", {})
    chat = results.get("finchat", {})
    sent = results.get("finsent", {})
    return {
        "status": "ok",
        "chat_response": chat.get("response", ""),
        "sentiment": sent.get("sentiment", ""),
        "combined": f"[Chat] {chat.get('response', 'N/A')} | [Sentiment] {sent.get('sentiment', 'N/A')}",
    }
