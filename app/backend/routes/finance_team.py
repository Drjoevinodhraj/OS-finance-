"""AI Finance Team API — runs the full finance workflow via the orchestrator."""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.backend.database import get_db
from app.backend.services.api_key_service import ApiKeyService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/finance-team", tags=["finance-team"])


class FinanceTeamRequest(BaseModel):
    company_name: str = "Acme Corp"
    period: str = "Q1 2026"
    raw_data: dict[str, Any] | None = None
    raw_csv: str | None = None
    budget_data: dict[str, Any] | None = None
    prior_actuals: dict[str, Any] | None = None
    with_finllm: bool = False
    model_provider: str | None = None
    model_name: str | None = None


class FinanceTeamResponse(BaseModel):
    workflow_id: str | None = None
    status: str
    result: dict[str, Any] | None = None
    error: str | None = None


@router.post("/run", response_model=FinanceTeamResponse)
async def run_finance_team(request: FinanceTeamRequest, db: Session = Depends(get_db)):
    """Run the full AI Finance Team workflow.

    Pipeline: init → data-intake → revenue-analyst → financial-controller
             → (optional finllm-sentiment + finllm-chat) → report-generator → delivery
    """
    try:
        from src.orchestrator.workflows.ai_finance_team import create_ai_finance_team_workflow

        data: dict[str, Any] = {
            "company_name": request.company_name,
            "period": request.period,
            "tenant_id": "web-app",
        }

        if request.raw_data:
            data["raw_data"] = request.raw_data
        if request.raw_csv:
            data["raw_csv"] = request.raw_csv
        if request.budget_data:
            data["budget_data"] = request.budget_data
        if request.prior_actuals:
            data["prior_actuals"] = request.prior_actuals

        if request.model_provider or request.model_name:
            data["model_provider"] = request.model_provider or "openai"
            data["model_name"] = request.model_name or "gpt-4o"

        from src.orchestrator.roles.shared_context import SharedContext
        data["shared_context"] = SharedContext(
            company_name=request.company_name,
            current_period=request.period,
        ).to_dict()

        workflow = create_ai_finance_team_workflow(
            with_finllm=request.with_finllm,
        )

        result = await workflow.run(data, mode="full")

        context = result.context
        if context.state.value in ("completed", "compensated"):
            return FinanceTeamResponse(
                workflow_id=context.workflow_id,
                status=context.state.value,
                result={
                    "step_records": [
                        {
                            "step_id": r.step_id,
                            "description": r.description,
                            "status": r.status,
                            "result": r.result if hasattr(r, "result") else None,
                        }
                        for r in context.step_records
                    ],
                    "final_output": context.get_step_result("delivery"),
                },
            )
        else:
            return FinanceTeamResponse(
                workflow_id=context.workflow_id,
                status=context.state.value,
                error=context.error or "Workflow did not complete",
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Finance team workflow failed")
        raise HTTPException(status_code=500, detail=str(e))
