from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.backend.database import get_db
from app.backend.database.models import QuantWiseFlowRun
from app.backend.models.schemas import FlowRunResponse

router = APIRouter(prefix="/api")

@router.get("/workflow/result/{run_id}")
async def get_workflow_result(run_id: int, db: Session = Depends(get_db)):
    flow_run = db.query(QuantWiseFlowRun).filter(QuantWiseFlowRun.id == run_id).first()
    if not flow_run:
        raise HTTPException(status_code=404, detail=f"Workflow run {run_id} not found")

    return FlowRunResponse.model_validate(flow_run)

@router.get("/workflow/runs")
async def list_workflow_runs(
    flow_id: int = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(QuantWiseFlowRun)
    if flow_id:
        query = query.filter(QuantWiseFlowRun.flow_id == flow_id)
    runs = query.order_by(QuantWiseFlowRun.created_at.desc()).offset(offset).limit(limit).all()
    return [FlowRunResponse.model_validate(r) for r in runs]
