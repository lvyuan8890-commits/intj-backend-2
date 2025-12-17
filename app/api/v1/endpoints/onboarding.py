# -*- coding: utf-8 -*-
"""
Onboarding API - 新用户引导接口
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


class QuickAssessRequest(BaseModel):
    """快速测评请求"""
    answers: List[int]  # 3个问题的答案索引 [0-3, 0-3, 0-3]
    scores: Optional[Dict[str, int]] = None  # 可选的预计算分数


class QuickAssessResponse(BaseModel):
    """快速测评响应"""
    insight: str
    dimensions: List[Dict[str, Any]]


class RadarChartRequest(BaseModel):
    """雷达图请求"""
    scores: Dict[str, int]


class RadarChartResponse(BaseModel):
    """雷达图响应"""
    dimensions: List[str]
    scores: List[int]
    insight: str


@router.post("/analyze", response_model=QuickAssessResponse)
async def analyze_quick_assessment(request: QuickAssessRequest):
    """
    分析快速测评结果，生成认知洞察
    
    接收前端计算好的分数，生成个性化洞察文本
    """
    try:
        scores = request.scores or {}
        
        # 如果前端没有传分数，根据answers计算
        if not scores:
            scores = calculate_scores_from_answers(request.answers)
        
        # 生成洞察
        insight = generate_insight(scores)
        
        # 构造维度数据
        dimensions = [
            {"name": "战略思维", "score": scores.get("strategic", 50)},
            {"name": "执行力", "score": scores.get("execution", 50)},
            {"name": "情绪觉察", "score": scores.get("emotion", 50)},
            {"name": "人际洞察", "score": scores.get("interpersonal", 50)},
            {"name": "创新思维", "score": scores.get("innovation", 50)},
        ]
        
        return QuickAssessResponse(
            insight=insight,
            dimensions=dimensions
        )
        
    except Exception as e:
        logger.error(f"Analyze assessment error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/radar-chart", response_model=RadarChartResponse)
async def get_radar_chart_data(request: RadarChartRequest):
    """
    获取雷达图数据
    """
    try:
        scores = request.scores
        
        dimensions = ["战略思维", "执行力", "情绪觉察", "人际洞察", "创新思维"]
        score_values = [
            scores.get("strategic", 50),
            scores.get("execution", 50),
            scores.get("emotion", 50),
            scores.get("interpersonal", 50),
            scores.get("innovation", 50),
        ]
        
        insight = generate_insight(scores)
        
        return RadarChartResponse(
            dimensions=dimensions,
            scores=score_values,
            insight=insight
        )
        
    except Exception as e:
        logger.error(f"Radar chart error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def calculate_scores_from_answers(answers: List[int]) -> Dict[str, int]:
    """
    根据答案计算各维度分数
    
    这是一个简化版本，实际可以更复杂
    """
    # 问题权重矩阵
    weights = [
        # Q1: 面对重大决定时的感受
        [
            {"strategic": 40, "execution": 60, "emotion": 30, "interpersonal": 50, "innovation": 40},
            {"strategic": 50, "execution": 80, "emotion": 40, "interpersonal": 60, "innovation": 70},
            {"strategic": 70, "execution": 30, "emotion": 50, "interpersonal": 40, "innovation": 50},
            {"strategic": 60, "execution": 70, "emotion": 70, "interpersonal": 55, "innovation": 80},
        ],
        # Q2: 过去一年最大的遗憾
        [
            {"strategic": 50, "execution": 30, "emotion": 60, "interpersonal": 50, "innovation": 40},
            {"strategic": 40, "execution": 70, "emotion": 40, "interpersonal": 60, "innovation": 60},
            {"strategic": 60, "execution": 50, "emotion": 30, "interpersonal": 30, "innovation": 50},
            {"strategic": 30, "execution": 40, "emotion": 50, "interpersonal": 60, "innovation": 70},
        ],
        # Q3: 别人给建议时的反应
        [
            {"strategic": 50, "execution": 60, "emotion": 70, "interpersonal": 80, "innovation": 50},
            {"strategic": 60, "execution": 50, "emotion": 40, "interpersonal": 30, "innovation": 60},
            {"strategic": 80, "execution": 60, "emotion": 50, "interpersonal": 50, "innovation": 70},
            {"strategic": 55, "execution": 55, "emotion": 60, "interpersonal": 60, "innovation": 55},
        ],
    ]
    
    scores = {"strategic": 0, "execution": 0, "emotion": 0, "interpersonal": 0, "innovation": 0}
    
    for q_idx, answer in enumerate(answers):
        if 0 <= answer < 4 and q_idx < len(weights):
            w = weights[q_idx][answer]
            for key in scores:
                scores[key] += w[key]
    
    # 平均分
    for key in scores:
        scores[key] = round(scores[key] / len(answers))
    
    return scores


def generate_insight(scores: Dict[str, int]) -> str:
    """
    根据分数生成个性化洞察
    """
    names = {
        "strategic": "战略思维",
        "execution": "执行力",
        "emotion": "情绪觉察",
        "interpersonal": "人际洞察",
        "innovation": "创新思维"
    }
    
    # 找出最高和最低分
    sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    highest = sorted_scores[0]
    lowest = sorted_scores[-1]
    
    insight = f"你的{names[highest[0]]}表现出色({highest[1]}分)，这是你决策时的核心优势。"
    insight += f"而{names[lowest[0]]}({lowest[1]}分)可能是你当前的认知盲点，"
    insight += "这往往是影响决策质量的隐藏因素。"
    
    # 添加个性化建议
    if lowest[0] == "execution":
        insight += "建议从小目标开始，培养立即行动的习惯。"
    elif lowest[0] == "emotion":
        insight += "建议多留意自己的情绪变化，理解情绪背后的信号。"
    elif lowest[0] == "interpersonal":
        insight += "建议多观察他人的非语言信号，理解不同视角。"
    elif lowest[0] == "strategic":
        insight += "建议培养长期思考的习惯，考虑行动的二阶效应。"
    elif lowest[0] == "innovation":
        insight += "建议尝试打破常规思路，挑战自己的固有假设。"
    
    return insight
