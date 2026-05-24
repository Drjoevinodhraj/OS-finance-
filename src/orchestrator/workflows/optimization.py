from __future__ import annotations

from typing import Any

from src.orchestrator.core.step import AgentStep, PythonStep
from src.orchestrator.core.workflow import Workflow

_OPT_AVAILABLE = False
try:
    from src.orchestrator.agents.optimization import portfolio_optimizer_agent, efficient_frontier_agent
    _OPT_AVAILABLE = True
except ImportError:
    pass


def _noop_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    return {"status": "unavailable", "message": "quant-engine binary not built"}


def create_portfolio_optimization_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Portfolio Optimization")
    wf.add_step(
        AgentStep(
            step_id="optimize",
            description="Optimize portfolio using Markowitz / Risk Parity / Black-Litterman",
            agent_fn=portfolio_optimizer_agent if _OPT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "method": data.get("method", "max_sharpe"),
                "expected_returns": data.get("expected_returns", []),
                "covariance": data.get("covariance", []),
                "risk_free_rate": data.get("risk_free_rate", 0.02),
                "market_caps": data.get("market_caps", []),
                "views": data.get("views", []),
            },
        )
    )
    return wf


def create_efficient_frontier_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Efficient Frontier")
    wf.add_step(
        AgentStep(
            step_id="frontier",
            description="Compute the Markowitz efficient frontier",
            agent_fn=efficient_frontier_agent if _OPT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "expected_returns": data.get("expected_returns", []),
                "covariance": data.get("covariance", []),
                "num_points": data.get("num_points", 50),
            },
        )
    )
    return wf


def create_full_optimization_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Full Optimization Suite")
    wf.add_steps(
        AgentStep(
            step_id="max-sharpe",
            description="Maximum Sharpe ratio portfolio",
            agent_fn=portfolio_optimizer_agent if _OPT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "method": "max_sharpe",
                "expected_returns": data.get("expected_returns", []),
                "covariance": data.get("covariance", []),
                "risk_free_rate": data.get("risk_free_rate", 0.02),
            },
        ),
        AgentStep(
            step_id="min-variance",
            description="Minimum variance portfolio",
            agent_fn=portfolio_optimizer_agent if _OPT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "method": "min_variance",
                "expected_returns": data.get("expected_returns", []),
                "covariance": data.get("covariance", []),
                "risk_free_rate": data.get("risk_free_rate", 0.02),
            },
        ),
        AgentStep(
            step_id="risk-parity",
            description="Risk parity portfolio (equal risk contribution)",
            agent_fn=portfolio_optimizer_agent if _OPT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "method": "risk_parity",
                "expected_returns": data.get("expected_returns", []),
                "covariance": data.get("covariance", []),
            },
        ),
        AgentStep(
            step_id="frontier",
            description="Efficient frontier curve",
            agent_fn=efficient_frontier_agent if _OPT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "expected_returns": data.get("expected_returns", []),
                "covariance": data.get("covariance", []),
                "num_points": data.get("num_points", 50),
            },
        ),
        PythonStep(
            step_id="compare",
            description="Compare all optimization strategies",
            fn=_compare_strategies,
        ),
    )
    return wf


def _compare_strategies(data: dict[str, Any]) -> dict[str, Any]:
    results = data.get("step_results", {})
    lines = ["# Portfolio Optimization Comparison", ""]

    strategies = {
        "max-sharpe": results.get("max-sharpe", {}).get("result", {}),
        "min-variance": results.get("min-variance", {}).get("result", {}),
        "risk-parity": results.get("risk-parity", {}).get("result", {}),
    }

    for name, result in strategies.items():
        w = result.get("weights", [])
        r = result.get("expected_return")
        v = result.get("volatility")
        s = result.get("sharpe_ratio")

        lines.append(f"## {name}")
        if w:
            lines.append(f"- Weights: {[round(wi, 4) for wi in w]}")
        if r is not None:
            lines.append(f"- Expected Return: {r:.4%}")
        if v is not None:
            lines.append(f"- Volatility: {v:.4%}")
        if s is not None:
            lines.append(f"- Sharpe Ratio: {s:.4f}")
        lines.append("")

    frontier = results.get("frontier", {}).get("result", {}).get("frontier", [])
    lines.append(f"## Efficient Frontier")
    lines.append(f"- Points computed: {len(frontier)}")

    if frontier:
        rets = [p["expected_return"] for p in frontier]
        vols = [p["volatility"] for p in frontier]
        lines.append(f"- Return range: [{min(rets):.4%}, {max(rets):.4%}]")
        lines.append(f"- Volatility range: [{min(vols):.4%}, {max(vols):.4%}]")
    lines.append("")

    return {
        "status": "ok",
        "report": "\n".join(lines),
        "strategies": strategies,
    }
