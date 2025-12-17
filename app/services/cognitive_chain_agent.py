# -*- coding: utf-8 -*-
"""
认知链分析Agent
整合对话历史，识别用户思维模式链条，推演结果
"""
import logging
from typing import List, Dict, Optional
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class CognitiveChainResult(BaseModel):
    """认知链分析结果"""
    # 思维链条总结
    thinking_chain: str
    # 核心问题抽取
    core_problem: str
    # 识别的思维模式
    cognitive_pattern: str
    # 盲点分析
    blind_spot: str
    # 潜力和希望
    potential: str
    # 推演结果/下一步行动
    next_action: str
    # 自动生成的待办事项
    todos: List[str]


class CognitiveChainAgent:
    """
    认知链分析Agent
    通过整合对话上下文，识别用户的思维模式链条
    """
    
    def __init__(self):
        self.client = None
        try:
            from app.core.config import settings
            if settings.GLM_API_KEY:
                from zhipuai import ZhipuAI
                self.client = ZhipuAI(api_key=settings.GLM_API_KEY)
                logger.info("✅ CognitiveChainAgent initialized")
        except Exception as e:
            logger.error(f"❌ CognitiveChainAgent init failed: {e}")
    
    async def analyze(self, conversation_history: List[Dict]) -> CognitiveChainResult:
        """
        分析整个对话历史，识别思维链条
        
        Args:
            conversation_history: 完整的对话历史 [{role: user/assistant, content: str}]
        
        Returns:
            CognitiveChainResult: 认知链分析结果
        """
        if not self.client:
            return self._fallback_analysis(conversation_history)
        
        # 构建对话摘要
        conversation_text = "\n".join([
            f"{'用户' if m['role'] == 'user' else 'AI'}: {m['content'][:200]}"
            for m in conversation_history[-10:]  # 最近10轮
        ])
        
        system_prompt = """你是一个认知分析专家，擅长通过对话识别用户的思维模式链条。

分析以下对话，返回JSON格式的结果：

{
    "thinking_chain": "用户的思维链条总结（从开始到现在的思维演变过程，用箭头连接）",
    "core_problem": "用户的核心问题是什么（一句话）",
    "cognitive_pattern": "思维模式名称（如：决策瘫痪/情绪过载/二元对立/目标驱动/探索状态/执行焦虑等）",
    "blind_spot": "用户可能没有意识到的盲点（要直接点破，但也要有温度）",
    "potential": "用户的潜力和希望（给予正向肯定）",
    "next_action": "最重要的下一步行动（具体可执行）",
    "todos": ["待办1", "待办2", "待办3"]
}

要求：
1. 思维链条要整合整个对话，不是只看最后一条
2. 盲点要直接点破，但语气温和
3. 潜力要给予真诚的希望
4. 下一步行动要具体可执行
5. 待办事项从对话中提取可执行的任务"""

        try:
            import asyncio
            import functools
            import json
            
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                None,
                functools.partial(
                    self.client.chat.completions.create,
                    model="glm-4-flash",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": f"对话历史：\n{conversation_text}"}
                    ],
                    temperature=0.3
                )
            )
            
            content = response.choices[0].message.content
            content = content.replace("```json", "").replace("```", "").strip()
            
            data = json.loads(content)
            
            return CognitiveChainResult(
                thinking_chain=data.get("thinking_chain", "分析中..."),
                core_problem=data.get("core_problem", "待识别"),
                cognitive_pattern=data.get("cognitive_pattern", "探索状态"),
                blind_spot=data.get("blind_spot", "继续对话以深入分析"),
                potential=data.get("potential", "你正在积极寻求改变"),
                next_action=data.get("next_action", "明确一个可执行的目标"),
                todos=data.get("todos", [])
            )
            
        except Exception as e:
            logger.error(f"CognitiveChainAgent analyze error: {e}")
            return self._fallback_analysis(conversation_history)
    
    def _fallback_analysis(self, conversation_history: List[Dict]) -> CognitiveChainResult:
        """基于规则的后备分析"""
        # 提取所有用户消息
        user_msgs = [m['content'] for m in conversation_history if m['role'] == 'user']
        all_text = " ".join(user_msgs)
        
        # 构建思维链
        chain_parts = []
        for i, msg in enumerate(user_msgs[:5], 1):
            short_msg = msg[:30] + "..." if len(msg) > 30 else msg
            chain_parts.append(short_msg)
        thinking_chain = " → ".join(chain_parts) if chain_parts else "等待更多对话"
        
        # 识别模式
        if any(w in all_text for w in ['不知道', '迷茫', '困惑', '怎么办']):
            pattern = '决策瘫痪'
            blind_spot = '⚠️ 你在寻找"完美答案"，但它来自行动后的反馈，不是无限思考。'
            potential = '✨ 你的谨慎是优势，方向一旦确定，你会有很强的执行力。'
            next_action = '选择一个70分的方案，立即开始。'
        elif any(w in all_text for w in ['焦虑', '压力', '担心', '害怕']):
            pattern = '情绪过载'
            blind_spot = '⚠️ 焦虑往往来自"想太多未来、做太少当下"。'
            potential = '✨ 你的敏感是洞察力的来源，关键是如何引导它。'
            next_action = '写下担心的事，标记可控/不可控，只处理可控的。'
        elif any(w in all_text for w in ['选择', '还是', '应该', '或者']):
            pattern = '二元对立'
            blind_spot = '⚠️ 你可能把问题框定成A或B，但现实往往有第三种可能。'
            potential = '✨ 你有清晰的分析能力，只需要跳出当前框架。'
            next_action = '问自己：如果两个都不选，还有什么可能？'
        else:
            pattern = '探索状态'
            blind_spot = '⚠️ 探索是好的，但要警惕"信息成瘾"——收集信息可能是在逃避决策。'
            potential = '✨ 你的好奇心是成长的引擎。'
            next_action = '设定探索终点：再收集3条信息后必须做出判断。'
        
        # 核心问题
        core_problem = user_msgs[-1][:50] + "..." if user_msgs else "等待输入"
        
        return CognitiveChainResult(
            thinking_chain=thinking_chain,
            core_problem=core_problem,
            cognitive_pattern=pattern,
            blind_spot=blind_spot,
            potential=potential,
            next_action=next_action,
            todos=[next_action]
        )


# 全局实例
cognitive_chain_agent = CognitiveChainAgent()
