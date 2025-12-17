# -*- coding: utf-8 -*-
"""
Cognitive Detector - 深度认知检测器 (System 1)
负责快速识别用户的思维缺陷类型 (Te/Ni/Fi/Normal)
"""

import json
import logging
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from app.core.config import settings
# 假设使用 GLM 客户端或者 LiteLLM，这里暂时复用现有的请求方式，或者需要新建一个LLM Client Wrapper
# 为了简化，我假设我们会重构一个统一的 LLM 接口，现在先写逻辑

logger = logging.getLogger(__name__)

class DetectionResult(BaseModel):
    """认知检测结果"""
    primary_deficit: str = Field(..., description="主要缺陷类型: Ni_Deficit, Te_Deficit, Fi_Resistance, Normal, Surface_Thinking")
    confidence: float = Field(..., description="置信度 0.0-1.0")
    reasoning: str = Field(..., description="判断理由")
    suggested_mode: str = Field(..., description="建议激活的 Agent: Ni, Te, Fi, Normal")

class CognitiveDetector:
    """
    认知检测器
    使用 Few-Shot Prompting 快速分类用户输入
    """
    
    def __init__(self):
        self.system_prompt = """你是一个专业的精神分析师和认知科学家 INTJ。
你的任务是分析用户的输入，识别其潜在的"思维缺陷" (Cognitive Deficit)。
不要回答用户的内容，只输出 JSON 格式的诊断结果。

分类标准：
1. **Ni_Deficit (缺乏深度)**: 
   - 表现：只看表面，甚至不知道自己想要什么，缺乏根因分析。
   - 信号词："我觉得"、"应该"、"大概"、"迷茫"、"看不清"。
   - 建议模式：Ni Agent (战略主脑)

2. **Te_Deficit (缺乏执行/逻辑)**:
   - 表现：目标宏大但无路径，混乱，想得多做得少，缺乏资源规划。
   - 信号词："想赚钱"、"太难了"、"没时间"、"焦虑"、"怎么做"。
   - 建议模式：Te Agent (执行指挥)

3. **Fi_Resistance (情感抗拒/防御)**:
   - 表现：防御性强，情绪化，否认问题，攻击性，或陷入受害者心态。
   - 信号词："你不懂"、"烦死了"、"不是我的错"、"凭什么"。
   - 建议模式：Fi Agent (价值卫士)

4. **Normal (正常/平衡)**:
   - 表现：逻辑清晰，情绪稳定，有目标且有计划。
   - 建议模式：Normal (标准回复)

**关键规则**：
- 如果用户通过"怎么做"、"给方案"、"下一步"等词明确请求行动建议，**优先**归类为 **Te_Deficit**，即使上下文是抽象的。
- 如果用户表现出"迷茫"、"没方向"但没有具体请求，归类为 **Ni_Deficit**。

请输出 JSON:
{
  "primary_deficit": "缺陷类型",
  "confidence": 0.85,
  "reasoning": "简短分析",
  "suggested_mode": "Ni/Te/Fi/Normal"
}
"""
        # Few-Shot Examples (你可以根据需要添加更多)
        self.few_shot_examples = [
            {
                "input": "我想学编程，但感觉太难了，不知道从哪开始，好多资料看花了眼。",
                "output": {
                    "primary_deficit": "Te_Deficit",
                    "confidence": 0.95,
                    "reasoning": "用户有目标但被信息淹没，缺乏结构化路径，表现为'混乱'和'焦虑'。",
                    "suggested_mode": "Te"
                }
            },
            {
                "input": "我觉得我的生活没有意义，每天重复一样的事情，我看不到未来。",
                "output": {
                    "primary_deficit": "Ni_Deficit",
                    "confidence": 0.92,
                    "reasoning": "用户陷入虚无感，缺乏对未来的愿景和本质认知 (Root Cause)，表现为'迷茫'。",
                    "suggested_mode": "Ni"
                }
            },
            {
                "input": "你凭什么教训我？你只是个机器，根本不懂人类的痛苦！",
                "output": {
                    "primary_deficit": "Fi_Resistance",
                    "confidence": 0.98,
                    "reasoning": "用户表现出强烈的防御和攻击性，情绪淹没了逻辑。",
                    "suggested_mode": "Fi"
                }
            },
            {
                "input": "我已经制定了下周的健身计划，每天晚跑5公里，买了新鞋子。",
                "output": {
                    "primary_deficit": "Normal",
                    "confidence": 0.90,
                    "reasoning": "用户目标明确，已有具体行动方案，无需干预。",
                    "suggested_mode": "Normal"
                }
            },
            {
                "input": "那我具体该怎么做？你说的我都懂，但落地很难。",
                "output": {
                    "primary_deficit": "Te_Deficit",
                    "confidence": 0.98,
                    "reasoning": "用户明确请求具体方案 (Actionable Steps)，尽管表达了困难，核心需求是'执行逻辑'。",
                    "suggested_mode": "Te"
                }
            }
        ]

    def _construct_prompt(self, user_input: str, short_history: List[str] = []) -> str:
        """构建完整的 Prompt"""
        prompt = f"{self.system_prompt}\n\n"
        
        # Add Few-Shot
        prompt += "Examples:\n"
        for ex in self.few_shot_examples:
            prompt += f"User: {ex['input']}\nAssistant: {json.dumps(ex['output'], ensure_ascii=False)}\n\n"
            
        # Add History context (optional, simple string)
        if short_history:
            history_str = "\n".join(short_history[-3:]) # Only last 3 turns
            prompt += f"Context:\n{history_str}\n\n"
            
        prompt += f"User: {user_input}\nAssistant: "
        return prompt

    async def detect(self, user_input: str, short_history: List[str] = []) -> DetectionResult:
        """
        执行检测 (Real LLM)
        """
        from app.core.llm import llm_client
        
        # Construct Prompt
        prompt = self._construct_prompt(user_input, short_history)
        
        # Call LLM
        logger.info(f"CognitiveDetector calling LLM...")
        try:
            result_json = await llm_client.generate_json(prompt)
            
            if not result_json:
                raise ValueError("Empty response from LLM")
                
            return DetectionResult(
                primary_deficit=result_json.get("primary_deficit", "Normal"),
                confidence=result_json.get("confidence", 0.5),
                reasoning=result_json.get("reasoning", "LLM Analysis"),
                suggested_mode=result_json.get("suggested_mode", "Normal")
            )
            
        except Exception as e:
            logger.error(f"Cognitive Detection Failed: {e}. Fallback to rule-based.")
            # Fallback (Simple Rule Based)
            lower_input = user_input.lower()
            if "怎么" in lower_input or "难" in lower_input or "焦虑" in lower_input:
                 return DetectionResult(primary_deficit="Te_Deficit", confidence=0.6, reasoning="Fallback: Keyword 'anxiety'", suggested_mode="Te")
            elif "迷茫" in lower_input or "意义" in lower_input:
                 return DetectionResult(primary_deficit="Ni_Deficit", confidence=0.6, reasoning="Fallback: Keyword 'vision'", suggested_mode="Ni")
            
            return DetectionResult(primary_deficit="Normal", confidence=0.5, reasoning="Fallback: Default", suggested_mode="Normal")

# 全局实例
cognitive_detector = CognitiveDetector()
