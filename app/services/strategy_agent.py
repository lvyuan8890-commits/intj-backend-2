# -*- coding: utf-8 -*-
"""
Strategy Agent - 策略工具规划Agent
负责选择和调度合适的思维工具
"""

import logging
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum

logger = logging.getLogger(__name__)


# ========== 数据模型 ==========

class ToolType(str, Enum):
    """思维工具类型"""
    DECISION_MATRIX = "decision_matrix"      # 决策矩阵
    FIVE_WHYS = "five_whys"                  # 五问法
    SWOT = "swot"                            # SWOT分析
    PRIORITY_MATRIX = "priority_matrix"      # 优先级矩阵
    OBSTACLE_ANALYSIS = "obstacle_analysis"  # 障碍分析
    PROS_CONS = "pros_cons"                  # 利弊分析
    ROOT_CAUSE = "root_cause"                # 根因分析


class ToolRecommendation(BaseModel):
    """工具推荐"""
    tool_type: ToolType = Field(description="推荐的工具类型")
    reason: str = Field(description="推荐理由")
    priority: int = Field(default=1, description="优先级 1-5，1最高")
    estimated_value: float = Field(default=0.7, description="预估价值 0-1")


class ToolOutput(BaseModel):
    """工具执行输出"""
    tool_type: ToolType = Field(description="工具类型")
    title: str = Field(description="输出标题")
    content: Dict[str, Any] = Field(description="结构化输出内容")
    summary: str = Field(description="简要总结")
    next_steps: List[str] = Field(default_factory=list, description="建议的下一步")


# ========== Strategy Agent ==========

class StrategyAgent:
    """
    策略工具规划Agent
    
    根据用户问题和认知分析结果，选择最合适的思维工具，
    并生成结构化的分析输出。
    """
    
    # 工具描述库
    TOOLS = {
        ToolType.DECISION_MATRIX: {
            "name": "决策矩阵",
            "description": "多维度权衡决策选项，适用于有多个选择的场景",
            "keywords": ["选择", "决定", "哪个", "应该", "比较", "权衡"],
            "scenario": "decision"
        },
        ToolType.FIVE_WHYS: {
            "name": "五问法",
            "description": "通过连续追问'为什么'找到问题根因",
            "keywords": ["为什么", "原因", "根本", "总是", "反复"],
            "scenario": "root_cause"
        },
        ToolType.SWOT: {
            "name": "SWOT分析",
            "description": "分析优势、劣势、机会、威胁",
            "keywords": ["形势", "机会", "风险", "优势", "劣势", "转型", "职业"],
            "scenario": "strategic"
        },
        ToolType.PRIORITY_MATRIX: {
            "name": "优先级矩阵",
            "description": "按紧急程度和重要性排序任务",
            "keywords": ["优先", "先做", "时间", "效率", "任务", "太多"],
            "scenario": "prioritization"
        },
        ToolType.OBSTACLE_ANALYSIS: {
            "name": "障碍分析",
            "description": "识别阻碍目标实现的障碍和应对策略",
            "keywords": ["阻碍", "困难", "障碍", "无法", "做不到", "卡住"],
            "scenario": "problem_solving"
        },
        ToolType.PROS_CONS: {
            "name": "利弊分析",
            "description": "列出选项的优缺点进行对比",
            "keywords": ["好处", "坏处", "利弊", "后果", "影响"],
            "scenario": "decision"
        },
        ToolType.ROOT_CAUSE: {
            "name": "根因分析",
            "description": "深入挖掘问题的本质原因",
            "keywords": ["本质", "深层", "真正", "实际上", "其实"],
            "scenario": "root_cause"
        }
    }
    
    def __init__(self):
        logger.info("StrategyAgent initialized with %d tools", len(self.TOOLS))
    
    async def select_tools(
        self, 
        user_input: str, 
        analysis: Optional[Dict] = None
    ) -> List[ToolRecommendation]:
        """
        根据用户输入和分析结果选择合适的工具
        
        Args:
            user_input: 用户输入文本
            analysis: CriticAgent的分析结果（可选）
            
        Returns:
            List[ToolRecommendation]: 推荐的工具列表，按优先级排序
        """
        recommendations = []
        input_lower = user_input.lower()
        
        for tool_type, tool_info in self.TOOLS.items():
            score = 0
            matched_keywords = []
            
            # 关键词匹配
            for keyword in tool_info["keywords"]:
                if keyword in input_lower:
                    score += 1
                    matched_keywords.append(keyword)
            
            # 如果有匹配，生成推荐
            if score > 0:
                reason = f"检测到关键词: {', '.join(matched_keywords)}"
                
                # 根据分析结果调整优先级
                priority = max(1, 5 - score)  # 匹配越多优先级越高
                
                if analysis:
                    # 根据情绪状态调整
                    emotion = analysis.get("emotional_state", "")
                    if emotion in ["Anxious", "Confused"]:
                        if tool_type in [ToolType.PRIORITY_MATRIX, ToolType.FIVE_WHYS]:
                            priority = min(priority, 2)
                            reason += "；焦虑/困惑状态适合使用此工具"
                
                recommendations.append(ToolRecommendation(
                    tool_type=tool_type,
                    reason=reason,
                    priority=priority,
                    estimated_value=min(1.0, score * 0.3)
                ))
        
        # 如果没有匹配，推荐默认工具
        if not recommendations:
            recommendations.append(ToolRecommendation(
                tool_type=ToolType.FIVE_WHYS,
                reason="未检测到明确场景，推荐使用五问法进行深入探索",
                priority=3,
                estimated_value=0.5
            ))
        
        # 按优先级排序
        recommendations.sort(key=lambda x: x.priority)
        
        return recommendations[:3]  # 最多返回3个推荐
    
    async def generate_tool_output(
        self, 
        tool_type: ToolType, 
        context: str,
        user_input: str
    ) -> ToolOutput:
        """
        执行指定工具并生成结构化输出
        
        Args:
            tool_type: 要执行的工具类型
            context: 上下文信息
            user_input: 用户原始输入
            
        Returns:
            ToolOutput: 工具执行的结构化输出
        """
        tool_info = self.TOOLS.get(tool_type, {})
        tool_name = tool_info.get("name", str(tool_type))
        
        # 根据工具类型生成不同的输出结构
        if tool_type == ToolType.DECISION_MATRIX:
            return await self._generate_decision_matrix(user_input)
        elif tool_type == ToolType.FIVE_WHYS:
            return await self._generate_five_whys(user_input)
        elif tool_type == ToolType.SWOT:
            return await self._generate_swot(user_input)
        elif tool_type == ToolType.PRIORITY_MATRIX:
            return await self._generate_priority_matrix(user_input)
        elif tool_type == ToolType.OBSTACLE_ANALYSIS:
            return await self._generate_obstacle_analysis(user_input)
        elif tool_type == ToolType.PROS_CONS:
            return await self._generate_pros_cons(user_input)
        else:
            return await self._generate_generic_analysis(tool_type, user_input)
    
    # ========== 工具生成方法 ==========
    
    async def _generate_decision_matrix(self, user_input: str) -> ToolOutput:
        """生成决策矩阵"""
        return ToolOutput(
            tool_type=ToolType.DECISION_MATRIX,
            title="决策矩阵分析",
            content={
                "options": ["选项A", "选项B"],
                "criteria": [
                    {"name": "成本", "weight": 0.3},
                    {"name": "收益", "weight": 0.4},
                    {"name": "风险", "weight": 0.3}
                ],
                "scores": {
                    "选项A": {"成本": 7, "收益": 8, "风险": 6},
                    "选项B": {"成本": 6, "收益": 7, "风险": 8}
                },
                "recommendation": "需要根据实际情况填充选项和评分"
            },
            summary="决策矩阵帮助你系统性地比较不同选项",
            next_steps=["明确你面临的具体选项", "确定评判标准和权重", "为每个选项打分"]
        )
    
    async def _generate_five_whys(self, user_input: str) -> ToolOutput:
        """生成五问法分析"""
        return ToolOutput(
            tool_type=ToolType.FIVE_WHYS,
            title="五问法根因分析",
            content={
                "problem": user_input[:50] + "..." if len(user_input) > 50 else user_input,
                "whys": [
                    {"level": 1, "question": "为什么会这样？", "answer": "待填写"},
                    {"level": 2, "question": "为什么会导致上述原因？", "answer": "待填写"},
                    {"level": 3, "question": "更深层的原因是什么？", "answer": "待填写"},
                    {"level": 4, "question": "这背后的本质是什么？", "answer": "待填写"},
                    {"level": 5, "question": "根本原因是什么？", "answer": "待探索"}
                ],
                "root_cause": "通过持续追问来发现"
            },
            summary="通过连续追问'为什么'来挖掘问题的根本原因",
            next_steps=["回答第一个'为什么'", "对答案继续追问", "直到发现无法再追问的根因"]
        )
    
    async def _generate_swot(self, user_input: str) -> ToolOutput:
        """生成SWOT分析"""
        return ToolOutput(
            tool_type=ToolType.SWOT,
            title="SWOT形势分析",
            content={
                "strengths": ["待识别：你的优势是什么？"],
                "weaknesses": ["待识别：你的劣势是什么？"],
                "opportunities": ["待识别：外部有什么机会？"],
                "threats": ["待识别：外部有什么威胁？"],
                "strategies": {
                    "SO": "利用优势抓住机会",
                    "WO": "克服劣势抓住机会",
                    "ST": "利用优势应对威胁",
                    "WT": "最小化劣势和威胁"
                }
            },
            summary="SWOT分析帮助你全面评估形势，制定策略",
            next_steps=["列出你的优势和劣势", "分析外部机会和威胁", "制定组合策略"]
        )
    
    async def _generate_priority_matrix(self, user_input: str) -> ToolOutput:
        """生成优先级矩阵"""
        return ToolOutput(
            tool_type=ToolType.PRIORITY_MATRIX,
            title="优先级矩阵",
            content={
                "quadrants": {
                    "urgent_important": {
                        "label": "立即做",
                        "items": ["待填写"]
                    },
                    "not_urgent_important": {
                        "label": "计划做",
                        "items": ["待填写"]
                    },
                    "urgent_not_important": {
                        "label": "委托/快速处理",
                        "items": ["待填写"]
                    },
                    "not_urgent_not_important": {
                        "label": "考虑放弃",
                        "items": ["待填写"]
                    }
                }
            },
            summary="将任务按紧急性和重要性分类，聚焦高价值活动",
            next_steps=["列出所有待办事项", "评估每项的紧急性和重要性", "优先处理重要且紧急的事项"]
        )
    
    async def _generate_obstacle_analysis(self, user_input: str) -> ToolOutput:
        """生成障碍分析"""
        return ToolOutput(
            tool_type=ToolType.OBSTACLE_ANALYSIS,
            title="障碍分析",
            content={
                "goal": "待明确：你的目标是什么？",
                "obstacles": [
                    {
                        "type": "internal",
                        "description": "内部障碍：心态、技能、资源不足等",
                        "countermeasure": "待制定"
                    },
                    {
                        "type": "external",
                        "description": "外部障碍：环境、他人、条件限制等",
                        "countermeasure": "待制定"
                    }
                ],
                "key_obstacle": "识别最关键的障碍"
            },
            summary="识别阻碍你达成目标的障碍，并制定应对策略",
            next_steps=["明确你的目标", "列出所有障碍", "找出最关键的障碍并制定应对策略"]
        )
    
    async def _generate_pros_cons(self, user_input: str) -> ToolOutput:
        """生成利弊分析"""
        return ToolOutput(
            tool_type=ToolType.PROS_CONS,
            title="利弊分析",
            content={
                "decision": "待明确：你在考虑什么决定？",
                "pros": ["待列出：优点/好处"],
                "cons": ["待列出：缺点/坏处"],
                "weighted_analysis": {
                    "pros_weight": 0,
                    "cons_weight": 0,
                    "net_score": 0
                }
            },
            summary="列出选择的优缺点，帮助做出更理性的决定",
            next_steps=["明确决策内容", "列出所有优点", "列出所有缺点", "权衡后做出决定"]
        )
    
    async def _generate_generic_analysis(self, tool_type: ToolType, user_input: str) -> ToolOutput:
        """生成通用分析"""
        return ToolOutput(
            tool_type=tool_type,
            title=f"{tool_type.value}分析",
            content={
                "input": user_input[:100],
                "analysis": "待进行深入分析"
            },
            summary="需要更多信息来完成此分析",
            next_steps=["提供更多背景信息", "明确分析目标"]
        )
    
    def get_available_tools(self) -> Dict[str, str]:
        """获取所有可用工具的描述"""
        return {
            tool_type.value: info["description"]
            for tool_type, info in self.TOOLS.items()
        }


# 全局实例
strategy_agent = StrategyAgent()
