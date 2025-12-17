"""
升级版 Critic Agent - 深度认知分析
"""

import logging
from typing import List, Optional
from pydantic import BaseModel, Field
from zhipuai import ZhipuAI
from app.core.config import settings

logger = logging.getLogger(__name__)


class CognitiveDistortion(BaseModel):
    """认知扭曲"""
    name: str
    description: str


class DeepAnalysis(BaseModel):
    """深度分析结果"""
    # 基础分析
    emotional_state: str = Field(description="情绪状态")
    risk_level: str = Field(description="风险等级: Low/Medium/High")
    distortions: List[CognitiveDistortion] = Field(default_factory=list)
    
    # 深度分析
    core_need: str = Field(default="", description="核心需求")
    personality_hints: List[str] = Field(default_factory=list, description="人格特征线索")
    behavior_prediction: str = Field(default="", description="行为走向预测")
    cognitive_pattern: str = Field(default="", description="认知模式")
    growth_stage: str = Field(default="awareness", description="成长阶段")
    
    # 策略建议
    suggested_strategy: str = Field(default="", description="建议策略")


class EnhancedCriticAgent:
    """增强版 Critic Agent"""
    
    def __init__(self):
        if not settings.GLM_API_KEY:
            logger.warning("⚠️ GLM_API_KEY not found")
            self.client = None
        else:
            self.client = ZhipuAI(api_key=settings.GLM_API_KEY)
        
        self.analysis_prompt = """你是一个深度认知分析专家。分析用户输入，提取以下信息：

1. emotional_state: 情绪状态（如：焦虑、迷茫、愤怒、平静等）
2. risk_level: 风险等级（Low/Medium/High）
3. core_need: 核心需求（如：寻求认可、需要方向、渴望控制等）
4. personality_hints: 人格特征线索（如：完美主义、回避型、控制欲强等）
5. behavior_prediction: 行为走向（如：可能放弃、正在突破、准备行动等）
6. cognitive_pattern: 认知模式（如：灾难化思维、全或无思维、过度概括等）
7. growth_stage: 成长阶段（awareness意识期/contemplation思考期/action行动期）
8. suggested_strategy: 建议策略（exploration探索/trust_building建立信任/deep_analysis深度分析/action_guidance行动引导）

返回 JSON 格式，简洁准确。"""
    
    async def analyze(self, user_input: str) -> DeepAnalysis:
        """深度分析用户输入"""
        if not self.client:
            return DeepAnalysis(
                emotional_state="Unknown",
                risk_level="Low",
                suggested_strategy="exploration"
            )
        
        try:
            response = self.client.chat.completions.create(
                model="glm-4-flash",
                messages=[
                    {"role": "system", "content": self.analysis_prompt},
                    {"role": "user", "content": f"分析这段话：{user_input}"}
                ],
                temperature=0.3
            )
            
            result_text = response.choices[0].message.content
            logger.info(f"[Critic] Analysis result: {result_text}")
            
            # 解析 JSON
            import json
            try:
                data = json.loads(result_text)
                return DeepAnalysis(**data)
            except:
                # 如果解析失败，返回默认值
                return DeepAnalysis(
                    emotional_state="Neutral",
                    risk_level="Low",
                    suggested_strategy="exploration"
                )
        
        except Exception as e:
            logger.error(f"[Critic] Analysis error: {e}")
            return DeepAnalysis(
                emotional_state="Unknown",
                risk_level="Low",
                suggested_strategy="exploration"
            )


# 全局实例
enhanced_critic_agent = EnhancedCriticAgent()
