from __future__ import annotations

from typing import Any

from src.orchestrator.core.step import AgentStep, PythonStep
from src.orchestrator.core.workflow import Workflow

_DP_AVAILABLE = False
try:
    from src.orchestrator.agents.data_pipeline import (
        ingest_csv_agent, ingest_api_agent, generate_synthetic_agent,
    )
    _DP_AVAILABLE = True
except ImportError:
    pass


def _noop_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    return {"status": "unavailable", "message": "data_pipeline module not available"}


def create_ingest_csv_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Ingest CSV")
    wf.add_step(
        AgentStep(
            step_id="ingest-csv",
            description="Parse CSV data into normalized format",
            agent_fn=ingest_csv_agent if _DP_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "filepath": data.get("filepath"),
                "text": data.get("text"),
                "tickers": data.get("tickers"),
            },
        )
    )
    return wf


def create_generate_synthetic_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Generate Synthetic Data")
    wf.add_step(
        AgentStep(
            step_id="generate-synthetic",
            description="Generate synthetic price data using GBM",
            agent_fn=generate_synthetic_agent if _DP_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "tickers": data.get("tickers", ["AAPL", "MSFT", "GOOGL"]),
                "n_days": data.get("n_days", 252),
                "base_price": data.get("base_price", 100.0),
                "mu": data.get("mu", 0.05),
                "sigma": data.get("sigma", 0.2),
                "seed": data.get("seed", 42),
            },
        )
    )
    return wf


def create_full_data_ingest_workflow(workflow_id: str | None = None) -> Workflow:
    wf = Workflow(workflow_id=workflow_id, name="Full Data Ingest")
    wf.add_steps(
        AgentStep(
            step_id="ingest-csv",
            description="Read sample data from CSV",
            agent_fn=ingest_csv_agent if _DP_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "filepath": data.get("csv_filepath", "data/samples/acme_sales_q1_2024.csv"),
                "tickers": data.get("tickers"),
            },
        ),
        AgentStep(
            step_id="generate-synthetic",
            description="Generate synthetic market data",
            agent_fn=generate_synthetic_agent if _DP_AVAILABLE else _noop_agent,
            input_mapper=lambda data: {
                "tickers": data.get("tickers", ["AAPL", "MSFT", "GOOGL"]),
                "n_days": data.get("n_days", 252),
                "base_price": data.get("base_price", 100.0),
                "mu": data.get("mu", 0.05),
                "sigma": data.get("sigma", 0.2),
                "seed": data.get("seed", 42),
            },
        ),
        AgentStep(
            step_id="ingest-api",
            description="Fetch real market data via API",
            agent_fn=_get_api_agent(),
            input_mapper=lambda data: {
                "tickers": data.get("api_tickers", []),
                "start_date": data.get("start_date", "2024-01-01"),
                "end_date": data.get("end_date", "2024-12-31"),
            },
        ),
        PythonStep(
            step_id="data-summary",
            description="Summarize ingested data",
            fn=_summarize_data,
        ),
    )
    return wf


def _get_api_agent():
    try:
        from src.orchestrator.agents.data_pipeline import ingest_api_agent
        return ingest_api_agent
    except ImportError:
        return _noop_agent


def _summarize_data(data: dict[str, Any]) -> dict[str, Any]:
    results = data.get("step_results", {})
    csv_res = results.get("ingest-csv", {})
    syn_res = results.get("generate-synthetic", {})
    api_res = results.get("ingest-api", {})

    lines = ["# Data Ingest Summary", ""]

    lines.append("## CSV Source")
    lines.append(f"- Status: {csv_res.get('status', 'N/A')}")
    lines.append(f"- Rows: {csv_res.get('total_rows', 0)}")
    lines.append(f"- Columns: {csv_res.get('columns', [])}")
    lines.append(f"- Tickers: {csv_res.get('tickers', [])}")
    lines.append("")

    lines.append("## Synthetic Data")
    lines.append(f"- Status: {syn_res.get('status', 'N/A')}")
    lines.append(f"- Tickers: {syn_res.get('tickers', [])}")
    lines.append(f"- Days: {syn_res.get('n_days', 0)}")
    lines.append(f"- Parameters: mu={syn_res.get('mu', 0)}, sigma={syn_res.get('sigma', 0)}")
    lines.append("")

    lines.append("## API Source")
    lines.append(f"- Status: {api_res.get('status', 'N/A')}")
    lines.append(f"- Tickers: {api_res.get('tickers', [])}")
    lines.append(f"- Data Types: {api_res.get('data_types', [])}")
    errors = api_res.get("errors")
    if errors:
        lines.append(f"- Errors: {errors}")
    lines.append("")

    return {
        "status": "ok",
        "report": "\n".join(lines),
        "csv": {"rows": csv_res.get("total_rows", 0), "tickers": csv_res.get("tickers", [])},
        "synthetic": {"tickers": syn_res.get("tickers", []), "days": syn_res.get("n_days", 0)},
        "api": {"tickers": api_res.get("tickers", []), "errors": api_res.get("errors")},
    }
