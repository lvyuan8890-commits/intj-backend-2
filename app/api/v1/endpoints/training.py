# -*- coding: utf-8 -*-
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.core.database import get_db
from app.services.intj_service import intj_service
from app.dependencies.auth_deps import get_current_user
from app.models.user import User

router = APIRouter()

@router.post("/analysis/generate")
async def generate_analysis(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """生成认知分析报告"""
    try:
        return await intj_service.generate_analysis_report(str(current_user.id), db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/scenario/generate")
async def generate_scenario(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """生成战略决策场景"""
    try:
        return await intj_service.generate_strategic_scenario(str(current_user.id), db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/simulation/run")
async def run_simulation(
    payload: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """运行蒙特卡洛模拟"""
    scenario_id = payload.get("scenario_id")
    choice_id = payload.get("choice_id")
    
    if not scenario_id or not choice_id:
        raise HTTPException(status_code=400, detail="Missing scenario_id or choice_id")
        
    try:
        return await intj_service.run_monte_carlo_simulation(scenario_id, choice_id, str(current_user.id), db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
