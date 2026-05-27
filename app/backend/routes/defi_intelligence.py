from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.backend.services.defi_intelligence_service import defi_intelligence_service

router = APIRouter(prefix="/api/defi-intelligence")


@router.get("/stats")
async def get_stats():
    return defi_intelligence_service.get_stats()


@router.get("/agents")
async def get_agents(
    category: Optional[str] = Query(None, description="Filter by category"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    return defi_intelligence_service.get_agents(category=category, limit=limit, offset=offset)


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    agent = defi_intelligence_service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_id}' not found")
    return agent


@router.get("/mcp-servers")
async def get_mcp_servers():
    return {"servers": defi_intelligence_service.get_mcp_servers()}


@router.get("/contracts")
async def get_contracts():
    return defi_intelligence_service.get_contracts()


@router.get("/market-data")
async def get_market_data():
    return {"modules": defi_intelligence_service.get_market_data()}


@router.get("/standards")
async def get_standards():
    return {"standards": defi_intelligence_service.get_standards()}
