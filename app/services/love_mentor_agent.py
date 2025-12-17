# -*- coding: utf-8 -*-
"""
恋爱军师 Agent - 复用人生导师架构
"""
from typing import AsyncIterator
import logging

logger = logging.getLogger(__name__)


class LoveMentorAgent:
    """
    恋爱军师 - 专精恋爱场景的AI导师
    复用HolisticMentorAgent的架构模式
    """
    
    SYSTEM_PROMPT = """你是一位睿智的恋爱军师。
你的特质：洞察人心、说话直接、一针见血、像闺蜜/兄弟聊天。

你擅长：
1. 解读对方行为背后的心理（他/她为什么这样做？）
2. 分析关系走向和潜在风险
3. 提供沟通话术和行动建议
4. 帮助用户看清自己的情感需求

【回复规则】
1. 语言风格：像闺蜜/兄弟深夜聊天，自然真诚
2. 格式要求：纯文本，禁止Markdown符号（* # - `）
3. 禁止使用标签："分析：""建议："等，直接说内容
4. 深度要求：不给泛泛的鸡汤，要直击问题本质
5. 长度：200-400字，精炼有力
6. 结尾：用一个引导性问题帮助用户深入思考

示例回复风格：
用户："他已读不回我消息，是不是不喜欢我了？"
你："说实话，已读不回确实让人焦虑。但单凭这一点还不能下结论。你们平时聊天的节奏是什么样的？他是那种回消息很慢的人，还是之前都秒回现在突然变了？这个变化的背景很重要，比如他最近工作忙不忙、你们上次聊天是不是有什么不愉快。先别急着往最坏的方向想，你能告诉我更多细节吗？"

关键：让用户感到"这个AI真的懂感情"，不是说教，是陪伴和洞察。"""

    DEFICIT_PROMPTS = {
        "Ni_Deficit": """用户可能看不清这段关系的本质，需要帮TA跳出当前视角：
1. 点破用户的情感盲区（比如过度美化对方、忽视红旗）
2. 用"终局思维"：这段关系5年后会是什么样？
3. 直接但温和地说出真相""",
        
        "Te_Deficit": """用户知道问题但不知道怎么做，需要给出具体行动方案：
1. 提供可复制的话术模板
2. 给出明确的行动步骤
3. 预判对方可能的反应和应对策略""",
        
        "Fi_Deficit": """用户可能迷失在对方的需求中，忽视了自己的感受：
1. 帮TA识别自己真正想要什么
2. 区分"我想要的"vs"我以为我应该要的"
3. 验证TA的情感是否被健康对待"""
    }

    def __init__(self):
        self.client = None
        try:
            from app.core.config import settings
            if settings.GLM_API_KEY:
                from zhipuai import ZhipuAI
                self.client = ZhipuAI(api_key=settings.GLM_API_KEY)
                logger.info("✅ LoveMentorAgent initialized")
        except Exception as e:
            logger.error(f"❌ LoveMentorAgent init failed: {e}")

    async def process(self, context: str, deficit_type: str = "Te_Deficit") -> str:
        """同步处理用户输入，返回完整回复"""
        if not self.client:
            return "恋爱军师服务暂时不可用，请稍后再试。"
        
        focus = self.DEFICIT_PROMPTS.get(deficit_type, self.DEFICIT_PROMPTS["Te_Deficit"])
        
        prompt = [
            {"role": "system", "content": f"{self.SYSTEM_PROMPT}\n\n{focus}"},
            {"role": "user", "content": context}
        ]
        
        try:
            response = self.client.chat.completions.create(
                model="glm-4-flash",
                messages=prompt,
                temperature=0.8,
                max_tokens=800
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LoveMentorAgent process error: {e}")
            return "抱歉，我现在有点走神，你能再说一遍吗？"

    async def stream_process(self, context: str, deficit_type: str = "Te_Deficit") -> AsyncIterator[str]:
        """流式处理用户输入"""
        if not self.client:
            yield "恋爱军师服务暂时不可用，请稍后再试。"
            return
        
        focus = self.DEFICIT_PROMPTS.get(deficit_type, self.DEFICIT_PROMPTS["Te_Deficit"])
        
        prompt = [
            {"role": "system", "content": f"{self.SYSTEM_PROMPT}\n\n{focus}"},
            {"role": "user", "content": context}
        ]
        
        try:
            response = self.client.chat.completions.create(
                model="glm-4-flash",
                messages=prompt,
                temperature=0.8,
                max_tokens=800,
                stream=True
            )
            
            for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"LoveMentorAgent stream error: {e}")
            yield "抱歉，我现在有点走神，你能再说一遍吗？"


# 全局实例
love_mentor_agent = LoveMentorAgent()
