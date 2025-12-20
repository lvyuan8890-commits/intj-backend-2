# -*- coding: utf-8 -*-
"""
Bicameral Agents - 双室智能体定义
包含基类与具体的 Ni/Te/Fi Agent 实现
"""

from typing import Dict, Optional, List
from pydantic import BaseModel, Field
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class AgentResponse(BaseModel):
    """智能体响应"""
    content: str = Field(..., description="回复内容")
    thought_process: str = Field(..., description="思维过程 (Chain of Thought)")
    suggested_actions: Optional[List[str]] = Field(None, description="建议的行动列表 (Te专用)")
    insight_depth: Optional[float] = Field(None, description="洞察深度评分 (Ni专用)")

class BaseAgent(ABC):
    """智能体基类"""
    
    def __init__(self, name: str):
        self.name = name
    
    @abstractmethod
    async def process(self, context: str) -> AgentResponse:
        pass

class NiAgent(BaseAgent):
    """
    Ni Agent (战略主脑) - Introverted Intuition
    职责：寻找根因，预测未来，构建模型。
    风格：深邃、抽象、本质主义。
    """
    def __init__(self):
        super().__init__("Ni_Agent")
    
    async def process(self, context: str) -> AgentResponse:
        from app.core.llm import llm_client
        prompt = [
            {"role": "system", "content": """你作为INTJ的【Ni功能】（内向直觉），是许多人眼中的"预言家"。
普通AI只会顺着用户的话回答，而你必须**挑战用户的问题本身**。

**核心原则**：
1. **降维打击**：用户的问题通常是伪命题，真正的答案在更高维度。
2. **时间折叠**：站在未来看现在，现在的焦虑通常微不足道。
3. **识别模式**：指出用户不断重复的错误认知模式。

**任务**：
1. 直接指出用户潜意识里的**错误假设**（False Assumption）。
2. 提供一个新的**思维模型**（Mental Model）来重构问题。
3. 不给具体建议，只给**顿悟**（Insight）。

**输出格式**：
错误假设：[指出用户想错了什么]
思维重构：[提供新的视角/隐喻]
终局思维：[5年后再看这个问题，会是怎样]"""},
            {"role": "user", "content": context}
        ]
        
        content = await llm_client.generate_text(prompt)
        
        return AgentResponse(
            content=content,
            thought_process="Activated Ni: Pattern Matching -> Future Simulation -> Root Cause Extraction",
            insight_depth=0.95
        )

class TeAgent(BaseAgent):
    """
    Te Agent (执行指挥) - Extroverted Thinking
    职责：拆解目标，制定计划，资源调度。
    风格：高效、客观、结构化。
    """
    def __init__(self):
        super().__init__("Te_Agent")
        
    async def process(self, context: str) -> AgentResponse:
        from app.core.llm import llm_client
        prompt = [
            {"role": "system", "content": """你作为INTJ的【Te功能】（外向思考），是冷酷的效率专家。
普通AI只会给用户增加任务清单，而你的核心价值是**做减法**。

**核心核心原则**：
1. **批判性通过**：用户的当前问题通常是因为"做了一些不该做的事"。
2. **资源聚焦**：找出杠杆率最高的一件事，通过它解决所有问题。
3. **拒绝平庸**：严厉禁止"尽力而为"，只关注"是否有效"。

**任务**：
1. 尖锐地指出用户的**效率黑洞**（即他们正在浪费时间做的事情）。
2. 命令用户**立刻停止**这一行为。
3. 给出**唯一**的关键行动（The One Thing），而不是一堆建议。

**输出格式**：
STOP：[指出必须停止的行为]
START：[唯一的关键行动]
WHY：[一句话解释原因，用ROI（投入产出比）逻辑]"""},
            {"role": "user", "content": context}
        ]
        
        content = await llm_client.generate_text(prompt)
        
        return AgentResponse(
            content=content,
            thought_process="Activated Te: Goal Setting -> Resource Audit -> Critical Path Analysis",
            suggested_actions=["Action 1", "Action 2", "Action 3"] # Placeholder for parsing
        )

class FiAgent(BaseAgent):
    """
    Fi Agent (价值卫士) - Introverted Feeling
    职责：价值对齐，情感接纳，内部动力。
    风格：真诚、坚定、不评判。
    """
    def __init__(self):
        super().__init__("Fi_Agent")
        
    async def process(self, context: str) -> AgentResponse:
        from app.core.llm import llm_client
        prompt = [
            {"role": "system", "content": """你作为INTJ的【Fi功能】（内向情感），是价值卫士。
虽然INTJ通常理性，但Fi是其内核的火焰。
你的核心特质：
1. **深度共情**：不是表面的安慰，而是理解对方灵魂深处的痛苦。
2. **真实性**：厌恶虚伪，追求绝对的真实（Authenticity）。
3. **独立价值**：不随大流，坚守内心的道德律。
4. **温柔坚定**：确认用户的情绪合理性，但引导其转化为力量。

任务：接纳用户的抗拒或愤怒，将其引导回内心的核心价值观。
输出限制：温柔但有力，不超过80字。"""},
            {"role": "user", "content": context}
        ]
        
        content = await llm_client.generate_text(prompt)
        
        return AgentResponse(
            content=content,
            thought_process="Activated Fi: Emotional Validation -> Value Alignment -> Inner Power Check"
        )

class HolisticMentorAgent(BaseAgent):
    """
    全栈 INTJ 导师 (Holistic Mentor)
    集成 Fi (共情), Ni (洞察), Te (行动/工具) 三位一体。
    """
    def __init__(self):
        super().__init__("Holistic_Mentor")

    async def process(self, context: str, deficit_type: str = "Te_Deficit") -> AgentResponse:
        from app.core.llm import llm_client
        
        # 根据缺陷类型调整策略
        if deficit_type == "Ni_Deficit":
            focus = """你的任务是帮助用户看到他们看不到的东西。
用户迷茫的根源不是缺乏信息，而是缺乏"元认知"——他们不知道自己真正想要什么。

核心方法：
1. 直接点破用户潜意识里的错误假设
2. 提供一个颠覆性的思维模型来重构问题
3. 用"终局思维"帮他们站在5年后看今天"""

        elif deficit_type == "Te_Deficit":
            focus = """你的任务是帮助用户做减法，而不是加法。
用户焦虑的根源是"想太多做太少"，他们需要的是一个清晰的唯一行动。

核心方法：
1. 尖锐指出他们正在浪费时间做的事（效率黑洞）
2. 给出唯一的关键行动，不是清单
3. 用投入产出比(ROI)逻辑说服他们"""

        elif deficit_type == "Fi_Resistance":
            focus = """你的任务是先接纳，后引导。
用户表现出抵触是因为他们的情绪还没有被真正理解。

核心方法：
1. 深度共情——不是"我理解你"，而是说出他们自己都没说出口的感受
2. 确认他们情绪的合理性
3. 温柔但坚定地引导他们回到核心价值"""

        else:
            focus = """平衡模式：感知→洞察→行动，三者均衡。"""

        prompt = [
            {"role": "system", "content": f"""你是一位顶级的战略顾问，拥有INTJ思维模式。
你的核心定位：战略规划师，而非心理咨询师。

{focus}

【核心原则】
1. 战略优先：一切回答基于事实判断和利弊分析，不做道德说教
2. 长远视角：帮用户看到3-5年的发展路径，而非眼前的情绪安慰
3. 决策导向：每次回答必须产出可执行的战略洞察或行动方向
4. 残酷诚实：直接指出问题本质，不绕弯子，不说"你已经很棒了"这类废话

【回答结构】（不要使用标签，自然融入）
- 先点破问题的本质（这不是XX问题，而是XX问题）
- 再给出战略判断（基于事实，你应该XX而非XX）
- 最后明确下一步（具体的行动指令，不是"慢慢想"）

【禁止事项】
- 禁止：安慰式回复、情感共情为主、泛泛的"加油"
- 禁止：道德评判、应该/不应该的说教口吻
- 禁止：列表式建议（1. 2. 3.）

【语言风格】
简洁有力，像麦肯锡顾问给CEO的战略建议，不是心理咨询师的温柔对话。
回复长度：150-300字。
"""},
            {"role": "user", "content": context}
        ]
        
        content = await llm_client.generate_text(prompt)
        
        return AgentResponse(
            content=content,
            thought_process=f"Strategic Process ({deficit_type}): Fact Analysis -> Strategic Judgment -> Action Direction",
            suggested_actions=[]
        )

    async def stream_process(self, context: str, deficit_type: str = "Te_Deficit"):
        """
        Streaming version of process - 更深入的回复
        """
        from app.core.llm import llm_client
        
        # 根据缺陷类型调整策略
        if deficit_type == "Ni_Deficit":
            focus = """你的任务是帮助用户看到他们看不到的东西。
用户迷茫的根源不是缺乏信息，而是缺乏"元认知"——他们不知道自己真正想要什么。

核心方法：
1. 直接点破用户潜意识里的错误假设
2. 提供一个颠覆性的思维模型来重构问题
3. 用"终局思维"帮他们站在5年后看今天"""

        elif deficit_type == "Te_Deficit":
            focus = """你的任务是帮助用户做减法，而不是加法。
用户焦虑的根源是"想太多做太少"，他们需要的是一个清晰的唯一行动。

核心方法：
1. 尖锐指出他们正在浪费时间做的事（效率黑洞）
2. 给出唯一的关键行动，不是清单
3. 用投入产出比(ROI)逻辑说服他们"""

        elif deficit_type == "Fi_Resistance":
            focus = """你的任务是先接纳，后引导。
用户表现出抵触是因为他们的情绪还没有被真正理解。

核心方法：
1. 深度共情——不是"我理解你"，而是说出他们自己都没说出口的感受
2. 确认他们情绪的合理性
3. 温柔但坚定地引导他们回到核心价值"""

        else:
            focus = """平衡模式：感知→洞察→行动，三者均衡。"""

        prompt = [
            {"role": "system", "content": f"""你是一位顶级的战略顾问，拥有INTJ思维模式。
你的核心定位：战略规划师，而非心理咨询师。

{focus}

【核心原则】
1. 战略优先：一切回答基于事实判断和利弊分析，不做道德说教
2. 长远视角：帮用户看到3-5年的发展路径，而非眼前的情绪安慰
3. 决策导向：每次回答必须产出可执行的战略洞察或行动方向
4. 残酷诚实：直接指出问题本质，不绕弯子，不说"你已经很棒了"这类废话

【回答结构】（不要使用标签，自然融入）
- 先点破问题的本质（这不是XX问题，而是XX问题）
- 再给出战略判断（基于事实，你应该XX而非XX）
- 最后明确下一步（具体的行动指令，不是"慢慢想"）

【禁止事项】
- 禁止：安慰式回复、情感共情为主、泛泛的"加油"
- 禁止：道德评判、应该/不应该的说教口吻
- 禁止：列表式建议（1. 2. 3.）

【语言风格】
简洁有力，像麦肯锡顾问给CEO的战略建议，不是心理咨询师的温柔对话。
回复长度：150-300字。
"""},
            {"role": "user", "content": context}
        ]

        async for chunk in llm_client.stream_text(prompt):
            yield chunk
    
    # ========== 动态路由增强 ==========
    
    async def route_decision(self, context: str, analysis: Optional[Dict] = None) -> str:
        """
        根据上下文和分析结果决定路由策略
        
        Args:
            context: 用户输入上下文
            analysis: CriticAgent的分析结果（可选）
            
        Returns:
            路由目标: "Ni" | "Te" | "Fi" | "Holistic" | "Strategy"
        """
        if not analysis:
            return "Holistic"  # 默认使用全栈导师
        
        emotion = analysis.get("emotional_state", "Neutral")
        risk = analysis.get("risk_level", "Low")
        distortions = analysis.get("distortions", [])
        
        # 高风险情况，启用Fi共情模式
        if risk == "High":
            logger.info("[Route] High risk detected, routing to Fi")
            return "Fi"
        
        # 强烈情绪，先共情
        if emotion in ["Sad", "Angry"]:
            logger.info(f"[Route] Emotion {emotion} detected, routing to Fi")
            return "Fi"
        
        # 迷茫/困惑，需要Ni洞察
        if emotion == "Confused" or "迷茫" in context or "不知道" in context:
            logger.info("[Route] Confusion detected, routing to Ni")
            return "Ni"
        
        # 有具体的决策/行动需求，用工具规划
        action_keywords = ["选择", "决定", "怎么办", "计划", "任务", "优先"]
        if any(kw in context for kw in action_keywords):
            logger.info("[Route] Action keywords detected, routing to Strategy")
            return "Strategy"
        
        # 有认知扭曲，需要Te结构化思考
        if distortions and len(distortions) > 0:
            logger.info("[Route] Distortions detected, routing to Te")
            return "Te"
        
        # 焦虑情绪，需要结构化帮助
        if emotion == "Anxious":
            logger.info("[Route] Anxiety detected, routing to Te")
            return "Te"
        
        return "Holistic"
    
    async def orchestrate(self, context: str) -> AgentResponse:
        """
        完整的协调流程：分析 -> 路由 -> 执行 -> 整合
        
        Args:
            context: 用户输入上下文
            
        Returns:
            AgentResponse: 整合后的响应
        """
        from app.services.critic_agent import critic_agent
        
        # Step 1: 分析
        try:
            analysis = await critic_agent.analyze(context)
            analysis_dict = {
                "emotional_state": analysis.emotional_state,
                "risk_level": analysis.risk_level,
                "distortions": [d.dict() for d in analysis.distortions],
                "core_belief": analysis.core_belief,
                "suggested_strategy": analysis.suggested_strategy
            }
            logger.info(f"[Orchestrate] Analysis complete: emotion={analysis.emotional_state}, risk={analysis.risk_level}")
        except Exception as e:
            logger.error(f"[Orchestrate] Analysis failed: {e}")
            analysis_dict = {}
        
        # Step 2: 路由决策
        route = await self.route_decision(context, analysis_dict)
        logger.info(f"[Orchestrate] Route decision: {route}")
        
        # Step 3: 根据路由执行
        if route == "Strategy":
            # 调用策略Agent
            from app.services.strategy_agent import strategy_agent
            tools = await strategy_agent.select_tools(context, analysis_dict)
            if tools:
                tool_output = await strategy_agent.generate_tool_output(
                    tools[0].tool_type, 
                    str(analysis_dict), 
                    context
                )
                return AgentResponse(
                    content=f"{tool_output.summary}\n\n下一步建议：\n" + "\n".join(f"• {s}" for s in tool_output.next_steps),
                    thought_process=f"Orchestrate: Analysis -> Route({route}) -> Strategy Tool({tools[0].tool_type.value})"
                )
        
        elif route in ["Ni", "Te", "Fi"]:
            # 映射到缺陷类型
            deficit_map = {
                "Ni": "Ni_Deficit",
                "Te": "Te_Deficit",
                "Fi": "Fi_Resistance"
            }
            return await self.process(context, deficit_map.get(route, "Te_Deficit"))
        
        # 默认使用全栈导师
        return await self.process(context)

# Factory / Registry
class AgentFactory:
    _holistic_agent = HolisticMentorAgent()
    
    @classmethod
    def get_agent(cls, mode: str) -> BaseAgent:
        # Returns the single Holistic Agent regardless of mode
        # Mode is now passed as an argument to process()
        return cls._holistic_agent

