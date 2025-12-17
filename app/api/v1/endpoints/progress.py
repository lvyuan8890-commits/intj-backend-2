# -*- coding: utf-8 -*-
"""
Progress API - 用户进度追踪接口
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
import logging
from datetime import datetime

router = APIRouter()
logger = logging.getLogger(__name__)


# 简单的内存存储（生产环境应使用数据库）
user_progress_store = {}


class ProgressResponse(BaseModel):
    """进度响应"""
    score: int
    level: str
    rank_percent: int
    onboarding_completed: bool


class AddScoreRequest(BaseModel):
    """添加分数请求"""
    action: str  # complete_chat, complete_analysis, add_todo, complete_todo, daily_feedback
    points: int


class AddScoreResponse(BaseModel):
    """添加分数响应"""
    new_score: int
    level: str
    level_up: bool
    message: str


def get_level(score: int) -> str:
    """根据分数获取等级"""
    if score >= 500:
        return "认知掌控者"
    elif score >= 301:
        return "战略观察家"
    elif score >= 151:
        return "逻辑建筑师"
    elif score >= 51:
        return "思维觉醒者"
    else:
        return "初学者"


def get_rank_percent(score: int) -> int:
    """
    根据分数计算排名百分比（模拟）
    分数越高，超越的人越多
    """
    if score >= 500:
        return 5
    elif score >= 300:
        return 15
    elif score >= 150:
        return 30
    elif score >= 50:
        return 50
    else:
        return 80


@router.get("/score", response_model=ProgressResponse)
async def get_progress(user_id: Optional[str] = "default"):
    """
    获取用户进度
    """
    try:
        progress = user_progress_store.get(user_id, {
            "score": 0,
            "level": "初学者",
            "onboarding_completed": False
        })
        
        return ProgressResponse(
            score=progress.get("score", 0),
            level=progress.get("level", "初学者"),
            rank_percent=get_rank_percent(progress.get("score", 0)),
            onboarding_completed=progress.get("onboarding_completed", False)
        )
        
    except Exception as e:
        logger.error(f"Get progress error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/add", response_model=AddScoreResponse)
async def add_score(request: AddScoreRequest, user_id: Optional[str] = "default"):
    """
    添加分数
    
    action 可以是:
    - complete_onboarding: +20
    - complete_chat: +5
    - complete_analysis: +10
    - add_todo: +3
    - complete_todo: +8
    - daily_feedback: +15
    """
    try:
        # 获取当前进度
        progress = user_progress_store.get(user_id, {
            "score": 0,
            "level": "初学者",
            "onboarding_completed": False
        })
        
        old_level = progress.get("level", "初学者")
        old_score = progress.get("score", 0)
        
        # 添加分数
        new_score = old_score + request.points
        new_level = get_level(new_score)
        level_up = new_level != old_level
        
        # 更新存储
        progress["score"] = new_score
        progress["level"] = new_level
        if request.action == "complete_onboarding":
            progress["onboarding_completed"] = True
        
        user_progress_store[user_id] = progress
        
        # 生成消息
        action_names = {
            "complete_onboarding": "完成认知诊断",
            "complete_chat": "完成一次对话",
            "complete_analysis": "完成对话分析",
            "add_todo": "添加待办事项",
            "complete_todo": "完成待办事项",
            "daily_feedback": "提交每日反馈"
        }
        action_name = action_names.get(request.action, request.action)
        message = f"{action_name} +{request.points}分"
        if level_up:
            message += f"，恭喜升级到 {new_level}！"
        
        return AddScoreResponse(
            new_score=new_score,
            level=new_level,
            level_up=level_up,
            message=message
        )
        
    except Exception as e:
        logger.error(f"Add score error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/reset")
async def reset_progress(user_id: Optional[str] = "default"):
    """
    重置用户进度（用于测试）
    """
    user_progress_store[user_id] = {
        "score": 0,
        "level": "初学者",
        "onboarding_completed": False
    }
    return {"message": "Progress reset successfully"}
