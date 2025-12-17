"""
对话策略服务 - 完整状态机实现
管理对话状态转换和策略选择
"""

import logging
from enum import Enum
from typing import Dict, Optional, List
from pydantic import BaseModel
from datetime import datetime

logger = logging.getLogger(__name__)


class DialogueStage(str, Enum):
    """对话阶段"""
    EXPLORATION = "exploration"      # 探索期：收集信息
    TRUST_BUILDING = "trust_building"  # 建立信任：共情倾听
    DEEP_ANALYSIS = "deep_analysis"   # 深度分析：指出盲点
    ACTION_GUIDANCE = "action_guidance"  # 行动引导：具体建议
    CONSOLIDATION = "consolidation"   # 巩固期：防止回退


class UserProfile(BaseModel):
    """用户认知画像"""
    core_needs: List[str] = []  # 核心需求
    personality_traits: List[str] = []  # 人格特征
    cognitive_patterns: List[str] = []  # 认知模式
    emotional_baseline: str = "neutral"  # 情绪基线
    growth_stage: str = "awareness"  # 成长阶段
    conversation_count: int = 0  # 对话次数
    last_updated: datetime = None


class DialogueContext(BaseModel):
    """对话上下文"""
    current_stage: DialogueStage = DialogueStage.EXPLORATION
    user_profile: UserProfile = UserProfile()
    recent_topics: List[str] = []  # 最近话题
    strategy_history: List[str] = []  # 策略历史
    expected_response_type: Optional[str] = None  # 预期反应类型


class DialogueStrategyService:
    """对话策略服务"""
    
    def __init__(self):
        # 用户上下文缓存 (实际应该用 Redis)
        self.contexts: Dict[str, DialogueContext] = {}
        
    def get_context(self, user_id: str) -> DialogueContext:
        """获取或创建用户上下文"""
        if user_id not in self.contexts:
            self.contexts[user_id] = DialogueContext()
        return self.contexts[user_id]
    
    def update_profile(self, user_id: str, analysis: Dict):
        """根据分析结果更新用户画像"""
        context = self.get_context(user_id)
        profile = context.user_profile
        
        # 提取核心需求
        if "core_need" in analysis:
            need = analysis["core_need"]
            if need and need not in profile.core_needs:
                profile.core_needs.append(need)
        
        # 提取人格特征
        if "personality_hints" in analysis:
            for trait in analysis["personality_hints"]:
                if trait not in profile.personality_traits:
                    profile.personality_traits.append(trait)
        
        # 更新认知模式
        if "cognitive_pattern" in analysis:
            pattern = analysis["cognitive_pattern"]
            if pattern and pattern not in profile.cognitive_patterns:
                profile.cognitive_patterns.append(pattern)
        
        # 更新情绪基线
        if "emotional_state" in analysis:
            profile.emotional_baseline = analysis["emotional_state"]
        
        profile.conversation_count += 1
        profile.last_updated = datetime.now()
    
    def determine_stage(self, user_id: str, analysis: Dict) -> DialogueStage:
        """根据分析结果和历史确定当前阶段"""
        context = self.get_context(user_id)
        profile = context.user_profile
        current_stage = context.current_stage
        
        # 状态转换逻辑
        if profile.conversation_count < 3:
            # 前3轮：探索期
            return DialogueStage.EXPLORATION
        
        elif current_stage == DialogueStage.EXPLORATION:
            # 如果用户开始倾诉深层内容，进入建立信任
            if analysis.get("risk_level") in ["Medium", "High"]:
                return DialogueStage.TRUST_BUILDING
            return DialogueStage.EXPLORATION
        
        elif current_stage == DialogueStage.TRUST_BUILDING:
            # 如果用户接受分析，进入深度分析
            if len(profile.cognitive_patterns) > 0:
                return DialogueStage.DEEP_ANALYSIS
            return DialogueStage.TRUST_BUILDING
        
        elif current_stage == DialogueStage.DEEP_ANALYSIS:
            # 如果用户准备改变，进入行动引导
            if "准备" in analysis.get("behavior_prediction", "") or \
               "想要" in analysis.get("behavior_prediction", ""):
                return DialogueStage.ACTION_GUIDANCE
            return DialogueStage.DEEP_ANALYSIS
        
        elif current_stage == DialogueStage.ACTION_GUIDANCE:
            # 如果用户有进步，进入巩固期
            if profile.conversation_count > 10:
                return DialogueStage.CONSOLIDATION
            return DialogueStage.ACTION_GUIDANCE
        
        return current_stage
    
    def get_response_strategy(self, user_id: str, stage: DialogueStage) -> Dict:
        """获取当前阶段的回复策略"""
        context = self.get_context(user_id)
        profile = context.user_profile
        
        strategies = {
            DialogueStage.EXPLORATION: {
                "tone": "好奇、开放",
                "focus": "收集信息，了解背景",
                "structure": "先回应，再提问",
                "question_type": "开放式问题",
                "example": "听起来你最近遇到了一些挑战。能具体说说是什么让你感到压力吗？"
            },
            DialogueStage.TRUST_BUILDING: {
                "tone": "温暖、理解",
                "focus": "共情倾听，建立安全感",
                "structure": "共情+轻度分析+鼓励",
                "question_type": "探索感受",
                "example": "我能理解这种感觉确实不好受。你觉得这背后最让你在意的是什么？"
            },
            DialogueStage.DEEP_ANALYSIS: {
                "tone": "直接、理性",
                "focus": "指出认知盲点",
                "structure": "观察+分析+反问",
                "question_type": "苏格拉底式提问",
                "example": "我注意到你总说'应该'。但谁规定的应该？这个标准真的合理吗？"
            },
            DialogueStage.ACTION_GUIDANCE: {
                "tone": "务实、具体",
                "focus": "可执行的下一步",
                "structure": "肯定+建议+问责",
                "question_type": "行动计划",
                "example": "既然你已经意识到了，下一步打算怎么做？从最小的改变开始如何？"
            },
            DialogueStage.CONSOLIDATION: {
                "tone": "肯定、警醒",
                "focus": "巩固成长，防止回退",
                "structure": "回顾+肯定+提醒",
                "question_type": "反思性问题",
                "example": "对比一个月前，你已经有很大进步了。但要小心，压力大的时候容易回到老模式。"
            }
        }
        
        return strategies.get(stage, strategies[DialogueStage.EXPLORATION])
    
    def build_system_instruction(self, user_id: str, stage: DialogueStage) -> str:
        """构建当前阶段的系统指令"""
        context = self.get_context(user_id)
        profile = context.user_profile
        strategy = self.get_response_strategy(user_id, stage)
        
        # 基础人设
        base_instruction = """你是用户的【挚友兼战略顾问】。

核心原则：
1. 像朋友聊天，不要像AI
2. 绝对禁止使用 Markdown 符号（*, #, -, ```）
3. 不要用"首先、其次、最后"这种书面语
4. 每次回复控制在 3-5 句话
5. 结尾用一个引导性问题

"""
        
        # 当前阶段策略
        stage_instruction = f"""
当前对话阶段：{stage.value}
语气：{strategy['tone']}
重点：{strategy['focus']}
结构：{strategy['structure']}
提问类型：{strategy['question_type']}
"""
        
        # 用户画像
        profile_instruction = ""
        if profile.core_needs:
            profile_instruction += f"\n用户核心需求：{', '.join(profile.core_needs[:3])}"
        if profile.personality_traits:
            profile_instruction += f"\n人格特征：{', '.join(profile.personality_traits[:3])}"
        if profile.cognitive_patterns:
            profile_instruction += f"\n认知模式：{', '.join(profile.cognitive_patterns[:2])}"
        
        return base_instruction + stage_instruction + profile_instruction


# 全局实例
dialogue_strategy_service = DialogueStrategyService()
