from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

CLI_MODULE = "src.orchestrator.cli"
SAMPLE_CSV = Path(__file__).parent.parent.parent / "data" / "samples" / "acme_sales_q1_2024.csv"


@pytest.mark.skipif(not SAMPLE_CSV.exists(), reason="Sample CSV not found")
class TestCliE2E:
    def test_ai_finance_team_json_output(self):
        result = subprocess.run(
            [sys.executable, "-m", CLI_MODULE, "ai-finance-team",
             "--company", "Acme Corp",
             "--raw-data", str(SAMPLE_CSV),
             "--data", json.dumps({"budgeted_revenue": 120000}),
             "--json"],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        output = json.loads(result.stdout)
        assert output["status"] == "completed"
        assert output["workflow_name"] == "AI-Finance-Team"

    def test_ai_finance_team_with_log_flag(self):
        result = subprocess.run(
            [sys.executable, "-m", CLI_MODULE, "ai-finance-team",
             "--company", "Acme Corp",
             "--raw-data", str(SAMPLE_CSV),
             "--data", json.dumps({"budgeted_revenue": 120000}),
             "--log"],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        assert "# Workflow Execution Log" in result.stdout

    def test_ai_finance_team_single_role(self):
        result = subprocess.run(
            [sys.executable, "-m", CLI_MODULE, "ai-finance-team",
             "--company", "Acme Corp",
             "--raw-data", str(SAMPLE_CSV),
             "--data", json.dumps({"budgeted_revenue": 120000}),
             "--mode", "single-role",
             "--role", "revenue-analyst",
             "--json"],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        output = json.loads(result.stdout)
        assert output["status"] == "completed"

    def test_ai_finance_team_skip_steps(self):
        result = subprocess.run(
            [sys.executable, "-m", CLI_MODULE, "ai-finance-team",
             "--company", "Acme Corp",
             "--raw-data", str(SAMPLE_CSV),
             "--data", json.dumps({"budgeted_revenue": 120000}),
             "--skip-steps", "report-generator,delivery",
             "--json"],
            capture_output=True, text=True, timeout=30,
        )
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        output = json.loads(result.stdout)
        assert output["status"] == "completed"

    def test_list_workflows_command(self):
        result = subprocess.run(
            [sys.executable, "-m", CLI_MODULE, "--list"],
            capture_output=True, text=True, timeout=15,
        )
        assert result.returncode == 0
        assert "ai-finance-team" in result.stdout
        assert "sentiment-research" in result.stdout

    def test_unknown_workflow_returns_error(self):
        result = subprocess.run(
            [sys.executable, "-m", CLI_MODULE, "nonexistent-workflow"],
            capture_output=True, text=True, timeout=15,
        )
        assert result.returncode != 0
