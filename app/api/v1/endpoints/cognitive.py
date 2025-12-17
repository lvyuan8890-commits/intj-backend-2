# -*- coding: utf-8 -*-
"""
认知链分析API端点
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict, Optional
import logging

from app.services.cognitive_chain_agent import cognitive_chain_agent, CognitiveChainResult

logger = logging.getLogger(__name__)

router = APIRouter()


class AnalyzeChainRequest(BaseModel):
    """认知链分析请求"""
    conversation: List[Dict]  # [{role: user/assistant, content: str}]


class AnalyzeChainResponse(BaseModel):
    """认知链分析响应"""
    thinking_chain: str
    core_problem: str
    cognitive_pattern: str
    blind_spot: str
    potential: str
    next_action: str
    todos: List[str]


@router.post("/analyze-chain", response_model=AnalyzeChainResponse)
async def analyze_cognitive_chain(request: AnalyzeChainRequest):
    """
    分析对话历史，识别用户思维模式链条
    
    用于右侧工具栏的认知觉醒面板
    """
    try:
        result = await cognitive_chain_agent.analyze(request.conversation)
        return AnalyzeChainResponse(
            thinking_chain=result.thinking_chain,
            core_problem=result.core_problem,
            cognitive_pattern=result.cognitive_pattern,
            blind_spot=result.blind_spot,
            potential=result.potential,
            next_action=result.next_action,
            todos=result.todos
        )
    except Exception as e:
        logger.error(f"Analyze chain error: {e}")
        return AnalyzeChainResponse(
            thinking_chain="分析失败",
            core_problem="请重试",
            cognitive_pattern="未知",
            blind_spot="暂无分析",
            potential="继续对话",
            next_action="刷新页面",
            todos=[]
        )
