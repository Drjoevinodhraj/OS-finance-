from __future__ import annotations

from typing import Any

from src.orchestrator.core.step import AgentStep, PythonStep
from src.orchestrator.core.workflow import Workflow

_BT_AVAILABLE = False
try:
    from src.orchestrator.agents.backtest import run_backtest_agent
    _BT_AVAILABLE = True
except ImportError:
    pass


def _noop_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    return {"status": "unavailable", "message": "backtesting module not available"}


def create_run_backtest_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Run Backtest")
    wf.add_step(
        AgentStep(
            step_id="backtest",
            description="Run strategy backtest using existing Portfolio/TradeExecutor/Metrics engine",
            agent_fn=run_backtest_agent if _BT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "prices": data.get("prices", []),
                "tickers": data.get("tickers", []),
                "strategy": data.get("strategy", "equal_weight"),
                "initial_capital": data.get("initial_capital", 1_000_000),
                "rebalance_freq": data.get("rebalance_freq", "M"),
                "commission": data.get("commission", 0.001),
                "weights": data.get("weights", None),
            },
        )
    )
    return wf


def create_optimize_and_backtest_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Optimize + Backtest")
    wf.add_steps(
        AgentStep(
            step_id="optimize",
            description="Optimize portfolio via Rust quant-engine",
            agent_fn=_get_opt_agent(),
            input_mapper=lambda data: {
                "method": data.get("method", "max_sharpe"),
                "expected_returns": data.get("expected_returns", []),
                "covariance": data.get("covariance", []),
                "risk_free_rate": data.get("risk_free_rate", 0.02),
            },
        ),
        PythonStep(
            step_id="extract-weights",
            description="Extract weights from optimization result",
            fn=_extract_weights,
        ),
        AgentStep(
            step_id="backtest",
            description="Backtest the optimized portfolio",
            agent_fn=run_backtest_agent if _BT_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "prices": data.get("prices", []),
                "tickers": data.get("tickers", []),
                "strategy": "fixed",
                "initial_capital": data.get("initial_capital", 1_000_000),
                "weights": data.get("_optimized_weights", None),
            },
        ),
        PythonStep(
            step_id="report",
            description="Combine optimization + backtest results",
            fn=_combine_results,
        ),
    )
    return wf


def _get_opt_agent() -> Any:
    try:
        from src.orchestrator.agents.optimization import portfolio_optimizer_agent
        return portfolio_optimizer_agent
    except ImportError:
        return _noop_agent


def _extract_weights(data: dict[str, Any]) -> dict[str, Any]:
    results = data.get("step_results", {})
    opt = results.get("optimize", {}).get("result", {})
    weights = opt.get("weights", [])
    return {
        "status": "ok",
        "_optimized_weights": weights,
        "weights": [round(w, 6) for w in weights] if weights else [],
    }


def _combine_results(data: dict[str, Any]) -> dict[str, Any]:
    results = data.get("step_results", {})
    opt = results.get("optimize", {}).get("result", {})
    bt = results.get("backtest", {})

    lines = ["# Optimize + Backtest Report", ""]

    lines.append("## Portfolio Optimization")
    lines.append(f"- Method: {opt.get('result_type', 'N/A')}")
    w = opt.get("weights")
    if w:
        lines.append(f"- Weights: {[round(wi, 4) for wi in w]}")
    lines.append(f"- Expected Return: {opt.get('expected_return', 'N/A')}")
    lines.append(f"- Volatility: {opt.get('volatility', 'N/A')}")
    if opt.get("sharpe_ratio") is not None:
        lines.append(f"- Sharpe Ratio: {opt['sharpe_ratio']:.4f}")
    lines.append("")

    lines.append("## Backtest Results")
    lines.append(f"- Strategy: {bt.get('strategy', 'N/A')}")
    lines.append(f"- Total Return: {bt.get('total_return_pct', 'N/A')}%")
    lines.append(f"- Final Value: ${bt.get('final_value', 0):,.2f}")
    if bt.get("sharpe_ratio") is not None:
        lines.append(f"- Sharpe Ratio: {bt['sharpe_ratio']:.4f}")
    if bt.get("sortino_ratio") is not None:
        lines.append(f"- Sortino Ratio: {bt['sortino_ratio']:.4f}")
    if bt.get("max_drawdown_pct") is not None:
        lines.append(f"- Max Drawdown: {bt['max_drawdown_pct']:.2f}%")
    lines.append(f"- Total Trades: {bt.get('num_trades', 0)}")

    return {
        "status": "ok",
        "report": "\n".join(lines),
        "optimization": {
            "weights": opt.get("weights"),
            "expected_return": opt.get("expected_return"),
            "volatility": opt.get("volatility"),
            "sharpe_ratio": opt.get("sharpe_ratio"),
        },
        "backtest": {
            "total_return_pct": bt.get("total_return_pct"),
            "final_value": bt.get("final_value"),
            "sharpe_ratio": bt.get("sharpe_ratio"),
            "sortino_ratio": bt.get("sortino_ratio"),
            "max_drawdown_pct": bt.get("max_drawdown_pct"),
            "num_trades": bt.get("num_trades"),
            "equity_curve": bt.get("equity_curve"),
        },
    }
