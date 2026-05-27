from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from app.backend.services.thirdfi_service import thirdfi_service

router = APIRouter(prefix="/api/thirdfi")


@router.get("/funds")
async def get_all_funds():
    return {"funds": thirdfi_service.get_all_funds()}


@router.get("/funds/{fund_id}")
async def get_fund(fund_id: str):
    fund = thirdfi_service.get_fund(fund_id)
    if not fund:
        raise HTTPException(status_code=404, detail=f"Fund '{fund_id}' not found")
    return fund


@router.get("/funds/{fund_id}/composition")
async def get_fund_composition(fund_id: str):
    composition = thirdfi_service.get_composition(fund_id)
    if composition is None:
        raise HTTPException(status_code=404, detail=f"Fund '{fund_id}' not found")
    return {"fund_id": fund_id, "composition": composition}


@router.get("/networks")
async def get_networks():
    return {"networks": thirdfi_service.get_networks()}


@router.get("/contracts")
async def get_contracts():
    return {"contracts": thirdfi_service.get_contract_addresses()}
