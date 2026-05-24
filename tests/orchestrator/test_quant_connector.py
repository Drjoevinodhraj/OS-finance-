from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from src.orchestrator.connectors.quant import compute_stats


def _quant_engine_binary() -> Path | None:
    candidates = [
        Path("quant_engine/target/release/quant_engine"),
        Path("quant_engine/target/debug/quant_engine"),
    ]
    for c in candidates:
        if c.exists():
            return c.resolve()
    return None


@pytest.mark.skipif(not _quant_engine_binary(), reason="quant-engine binary not built")
def test_quant_engine_stats() -> None:
    binary = _quant_engine_binary()
    payload = json.dumps({"command": "stats", "data": [1.0, 2.0, 3.0, 4.0, 5.0]})
    proc = subprocess.run([str(binary)], input=payload, capture_output=True, text=True)
    assert proc.returncode == 0
    result = json.loads(proc.stdout)
    assert result["status"] == "ok"
    assert result["result_type"] == "stats"
    assert result["expected_return"] == 3.0
    assert result["volatility"] == pytest.approx(1.5811, rel=1e-3)


@pytest.mark.skipif(not _quant_engine_binary(), reason="quant-engine binary not built")
def test_quant_engine_markowitz() -> None:
    binary = _quant_engine_binary()
    payload = json.dumps({
        "command": "markowitz",
        "expected_returns": [0.1, 0.12, 0.08],
        "covariance": [[0.1, 0.02, 0.01], [0.02, 0.15, 0.03], [0.01, 0.03, 0.08]],
    })
    proc = subprocess.run([str(binary)], input=payload, capture_output=True, text=True)
    assert proc.returncode == 0
    result = json.loads(proc.stdout)
    assert result["status"] == "ok"
    assert result["result_type"] == "max_sharpe"
    assert result["weights"] is not None
    assert len(result["weights"]) == 3
    assert abs(sum(result["weights"]) - 1.0) < 0.01


@pytest.mark.skipif(not _quant_engine_binary(), reason="quant-engine binary not built")
def test_quant_engine_stats_single_value() -> None:
    binary = _quant_engine_binary()
    payload = json.dumps({"command": "stats", "data": [42.0]})
    proc = subprocess.run([str(binary)], input=payload, capture_output=True, text=True)
    assert proc.returncode == 0
    result = json.loads(proc.stdout)
    assert result["expected_return"] == 42.0


@pytest.mark.skipif(not _quant_engine_binary(), reason="quant-engine binary not built")
def test_quant_engine_stats_empty() -> None:
    binary = _quant_engine_binary()
    payload = json.dumps({"command": "stats", "data": []})
    proc = subprocess.run([str(binary)], input=payload, capture_output=True, text=True)
    assert proc.returncode == 0
    result = json.loads(proc.stdout)
    assert result["expected_return"] == 0.0
