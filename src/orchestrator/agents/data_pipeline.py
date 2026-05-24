from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def _get_pipeline() -> Any:
    from src.data.pipeline import DataPipeline
    return DataPipeline(cache_ttl_seconds=300)


def ingest_csv_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    pipeline = _get_pipeline()
    filepath = input_data.get("filepath")
    text = input_data.get("text")
    tickers = input_data.get("tickers")
    if not filepath and not text:
        return {"status": "error", "error": "filepath or text required"}
    return pipeline.from_csv(filepath=filepath, text=text, tickers=tickers)


def ingest_json_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    pipeline = _get_pipeline()
    filepath = input_data.get("filepath")
    data = input_data.get("data")
    if not filepath and data is None:
        return {"status": "error", "error": "filepath or data required"}
    return pipeline.from_json(filepath=filepath, data=data)


def ingest_api_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    pipeline = _get_pipeline()
    tickers = input_data.get("tickers", [])
    if not tickers:
        return {"status": "error", "error": "tickers list required"}
    return pipeline.from_api(
        tickers=tickers,
        start_date=input_data.get("start_date"),
        end_date=input_data.get("end_date"),
        data_types=input_data.get("data_types", ["prices"]),
    )


def generate_synthetic_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    pipeline = _get_pipeline()
    tickers = input_data.get("tickers", ["AAPL", "MSFT", "GOOGL"])
    return pipeline.generate_synthetic(
        tickers=tickers,
        n_days=int(input_data.get("n_days", 252)),
        base_price=float(input_data.get("base_price", 100.0)),
        mu=float(input_data.get("mu", 0.05)),
        sigma=float(input_data.get("sigma", 0.2)),
        seed=input_data.get("seed", 42),
    )


def load_data_dir_agent(input_data: dict[str, Any]) -> dict[str, Any]:
    pipeline = _get_pipeline()
    dir_path = input_data.get("dir_path", "data/samples")
    if not dir_path:
        return {"status": "error", "error": "dir_path required"}
    return pipeline.from_dir(dir_path=dir_path)


ALL_AGENTS = {
    "ingest-csv": ingest_csv_agent,
    "ingest-json": ingest_json_agent,
    "ingest-api": ingest_api_agent,
    "generate-synthetic": generate_synthetic_agent,
    "load-data-dir": load_data_dir_agent,
}
