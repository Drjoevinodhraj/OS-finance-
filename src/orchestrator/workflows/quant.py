from __future__ import annotations

from typing import Any

from src.orchestrator.core.step import AgentStep, PythonStep
from src.orchestrator.core.workflow import Workflow

_QUANT_AVAILABLE = False
try:
    from src.orchestrator.agents.stochastic import (
        monte_carlo_agent,
        option_pricing_agent,
        risk_metrics_agent,
    )
    _QUANT_AVAILABLE = True
except ImportError:
    pass


def _noop_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    return {"status": "unavailable", "message": "stochastic-rs not installed (pip install stochastic-rs)"}


def create_monte_carlo_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Monte Carlo Simulation")
    wf.add_step(
        AgentStep(
            step_id="monte-carlo",
            description="Run Monte Carlo simulation using GBM / Heston / SABR / OU / CIR",
            agent_fn=monte_carlo_agent if _QUANT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "model_type": data.get("model_type", "gbm"),
                "n_paths": data.get("n_paths", 1000),
                "n_steps": data.get("n_steps", 252),
                "spot": data.get("spot", 100.0),
                "mu": data.get("mu", 0.05),
                "sigma": data.get("sigma", 0.2),
                "t": data.get("t", 1.0),
                "seed": data.get("seed", 42),
            },
        )
    )
    return wf


def create_option_pricing_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Option Pricing")
    wf.add_step(
        AgentStep(
            step_id="option-pricing",
            description="Price options using BSM / Heston / SABR models (stochastic-rs)",
            agent_fn=option_pricing_agent if _QUANT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "model": data.get("model", "bsm"),
                "spot": data.get("spot", 100.0),
                "strike": data.get("strike", 100.0),
                "rate": data.get("rate", 0.05),
                "time": data.get("time", 1.0),
                "vol": data.get("vol", 0.2),
                "option_type": data.get("option_type", "call"),
            },
        )
    )
    return wf


def create_risk_analysis_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Risk Analysis")
    wf.add_step(
        AgentStep(
            step_id="risk-metrics",
            description="Compute VaR, CVaR, drawdown, volatility, Sharpe, tail risk",
            agent_fn=risk_metrics_agent if _QUANT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "prices": data.get("prices", []),
                "returns": data.get("returns", []),
                "alpha": data.get("alpha", 0.05),
            },
        )
    )
    return wf


def create_full_quant_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Full Quant Suite")
    wf.add_steps(
        AgentStep(
            step_id="risk-metrics",
            description="Compute VaR, CVaR, drawdown, volatility, Sharpe, tail risk",
            agent_fn=risk_metrics_agent if _QUANT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "prices": data.get("prices", []),
                "returns": data.get("returns", []),
                "alpha": data.get("alpha", 0.05),
            },
        ),
        AgentStep(
            step_id="monte-carlo",
            description="Monte Carlo simulation via stochastic-rs",
            agent_fn=monte_carlo_agent if _QUANT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "model_type": data.get("model_type", "gbm"),
                "n_paths": data.get("n_paths", 1000),
                "n_steps": data.get("n_steps", 252),
                "spot": data.get("spot", data.get("prices", [100])[-1] if data.get("prices") else 100.0),
                "mu": data.get("mu", 0.05),
                "sigma": data.get("sigma", 0.2),
                "t": data.get("t", 1.0),
                "seed": data.get("seed", 42),
            },
        ),
        AgentStep(
            step_id="option-pricing",
            description="Option pricing via stochastic-rs",
            agent_fn=option_pricing_agent if _QUANT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "model": data.get("option_model", "bsm"),
                "spot": data.get("spot", 100.0),
                "strike": data.get("strike", 100.0),
                "rate": data.get("rate", 0.05),
                "time": data.get("time", 1.0),
                "vol": data.get("vol", 0.2),
                "option_type": data.get("option_type", "call"),
            },
        ),
        PythonStep(
            step_id="quant-report",
            description="Combine all quant results into summary report",
            fn=_combine_quant_results,
        ),
    )
    return wf


def _fmt(val: Any, spec: str = ".4f") -> str:
    if val is None or val == "N/A" or (isinstance(val, float) and (val != val)):
        return "N/A"
    try:
        return format(val, spec)
    except (ValueError, TypeError):
        return str(val)


def _combine_quant_results(data: dict[str, Any]) -> dict[str, Any]:
    results = data.get("step_results", {})
    risk = results.get("risk-metrics", {}).get("metrics", {})
    mc = results.get("monte-carlo", {}).get("statistics", {})
    option = results.get("option-pricing", {}).get("results", {})

    report_lines = ["# Full Quant Suite Report", ""]
    if risk:
        report_lines.extend([
            "## Risk Metrics",
            f"- VaR (95%): {_fmt(risk.get('var_95'))}",
            f"- CVaR (95%): {_fmt(risk.get('cvar_95'))}",
            f"- Max Drawdown: {_fmt(risk.get('max_drawdown'), '.2%')}",
            f"- Volatility: {_fmt(risk.get('volatility'), '.2%')}",
            f"- Sharpe Ratio: {_fmt(risk.get('sharpe_ratio'))}",
            "",
        ])
    if mc:
        report_lines.extend([
            "## Monte Carlo Simulation",
            f"- Mean Final: {_fmt(mc.get('mean_final'))}",
            f"- Std Final: {_fmt(mc.get('std_final'))}",
            f"- 95% CI: [{_fmt(mc.get('q05_final'))}, {_fmt(mc.get('q95_final'))}]",
            "",
        ])
    if option:
        report_lines.extend([
            "## Option Pricing",
        ])
        for model_name, opt_res in option.items():
            if "price" in opt_res:
                report_lines.append(f"- {model_name}: {_fmt(opt_res['price'])}")
        report_lines.append("")

    return {
        "status": "ok",
        "report": "\n".join(report_lines),
        "risk_metrics": risk,
        "monte_carlo": mc,
        "option_pricing": option,
    }
