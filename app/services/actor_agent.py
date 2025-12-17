# -*- coding: utf-8 -*-
"""
Actor Agent - 响应生成代理（重构版）
朋友式对话风格 + 策略状态机
"""

import logging
from typing import AsyncIterator
from zhipuai import ZhipuAI
from app.core.config import settings

logger = logging.getLogger(__name__)


class ActorAgent:
    """
    INTJ 响应生成代理（朋友式对话）
    """
    
    def __init__(self):
        """初始化 Actor Agent"""
        if not settings.GLM_API_KEY:
            logger.warning("⚠️ GLM_API_KEY not found")
            self.client = None
        else:
            self.client = ZhipuAI(api_key=settings.GLM_API_KEY)
            
        logger.info("ActorAgent initialized (Friend Mode)")
    
    async def generate_response(
        self, 
        user_input: str, 
        analysis: dict,
        system_instruction: str = None
    ) -> AsyncIterator[str]:
        """
        生成朋友式回复
        
        Args:
            user_input: 用户输入
            analysis: 认知分析结果
            system_instruction: 自定义系统指令（来自策略服务）
        """
        if not self.client:
            yield "抱歉，系统配置有问题，暂时无法回复。"
            return
        
        # 使用策略服务提供的指令，或默认指令
        if not system_instruction:
            system_instruction = self._get_default_instruction()
        
        # 构建上下文
        context = self._build_context(user_input, analysis)
        
        try:
            response = self.client.chat.completions.create(
                model="glm-4-flash",
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": context}
                ],
                stream=True,
                temperature=0.8,  # 提高温度让回复更自然
                top_p=0.9
            )
            
            for chunk in response:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    # 过滤掉可能的 Markdown 符号
                    content = self._clean_markdown(content)
                    if content:
                        yield content

        except Exception as e:
            logger.error(f"GLM-4 API Error: {e}")
            yield f"嗯...我刚才思路断了一下。能再说一遍吗？"
    
    def _get_default_instruction(self) -> str:
        """默认系统指令（朋友模式）"""
        return """你是用户的挚友，像朋友一样聊天。

核心规则：
1. 用口语化表达，像微信聊天一样自然
2. 适当用语气词：嗯、其实、说实话、怎么说呢
3. 绝对禁止使用 Markdown 符号（*, #, -, ```）
4. 不要用"首先、其次、最后"
5. 不要列表，就像说话一样
6. 每次回复 3-5 句话
7. 结尾用一个问题引导对话

回复结构：
- 先回应情绪/内容
- 简短分析或观察
- 用问题引导思考

示例：
用户："我最近工作压力好大"
你："听起来确实挺累的。是工作量太大，还是有什么具体的事让你特别焦虑？"

记住：像朋友，不像AI。"""
    
    def _build_context(self, user_input: str, analysis: dict) -> str:
        """构建对话上下文"""
        # 提取关键分析信息
        emotional = analysis.get("emotional_state", "")
        risk = analysis.get("risk_level", "")
        need = analysis.get("core_need", "")
        pattern = analysis.get("cognitive_pattern", "")
        
        context_parts = [f"用户说：{user_input}"]
        
        if emotional:
            context_parts.append(f"情绪：{emotional}")
        if need:
            context_parts.append(f"可能的需求：{need}")
        if pattern:
            context_parts.append(f"认知模式：{pattern}")
        
        context_parts.append("\n请像朋友一样回复，3-5句话，结尾用问题引导。")
        
        return "\n".join(context_parts)
    
    def _clean_markdown(self, text: str) -> str:
        """清理 Markdown 符号"""
        # 移除常见 Markdown 符号
        replacements = {
            '**': '',
            '*': '',
            '`': '',
            '#': '',
            '- ': '',
            '> ': ''
        }
        
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text


# 全局实例
actor_agent = ActorAgent()
