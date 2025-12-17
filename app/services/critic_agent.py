# -*- coding: utf-8 -*-
"""
Critic Agent - 认知分析代理
使用本地模式进行认知分析（替代 Gemini API）
"""

from typing import List, Optional
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)


# --- Data Models ---

class ThinkingStep(BaseModel):
    """思维步骤"""
    step_number: int = Field(description="步骤编号")
    step_type: str = Field(description="步骤类型: 观察/分析/推断/验证")
    content: str = Field(description="步骤内容")
    confidence: float = Field(default=0.8, description="置信度 0-1")


class ThinkingChain(BaseModel):
    """思维链 - 完整的推理过程"""
    steps: List["ThinkingStep"] = Field(default_factory=list, description="思维步骤列表")
    conclusion: str = Field(default="", description="最终结论")
    key_insight: str = Field(default="", description="关键洞察")
    reasoning_path: str = Field(default="", description="推理路径描述")


class SubProblem(BaseModel):
    """子问题 - 用于问题拆解"""
    id: int = Field(description="子问题编号")
    question: str = Field(description="子问题描述")
    priority: str = Field(default="medium", description="优先级: high/medium/low")
    dependencies: List[int] = Field(default_factory=list, description="依赖的其他子问题ID")


class CognitiveDistortion(BaseModel):
    """认知扭曲"""
    name: str = Field(description="Name of the cognitive distortion (e.g., All-or-Nothing Thinking, Catastrophizing)")
    evidence: str = Field(description="Quote from user input that demonstrates this distortion")
    explanation: str = Field(description="Brief explanation of why this is a distortion")


class StrategicAnalysis(BaseModel):
    """战略分析结果"""
    emotional_state: str = Field(description="Current emotional state of the user")
    distortions: List[CognitiveDistortion] = Field(default_factory=list, description="List of identified cognitive distortions")
    core_belief: Optional[str] = Field(default=None, description="Hypothesized underlying core belief driving these thoughts")
    risk_level: str = Field(default="Low", description="Risk level: Low, Medium, High (Crisis)")
    suggested_strategy: str = Field(default="Neutral listening", description="Suggested approach for the Actor agent")


# --- Critic Agent ---

class CriticAgent:
    """
    认知分析代理
    
    使用基于规则的本地分析替代 LLM API
    后续可以集成 Step-Audio-2 的文本理解能力
    """
    
    def __init__(self):
        """初始化 Critic Agent"""
        # 认知扭曲关键词库
        self.distortion_keywords = {
            "All-or-Nothing Thinking": ["always", "never", "completely", "totally", "永远", "从不", "完全", "绝对"],
            "Catastrophizing": ["disaster", "terrible", "worst", "horrible", "灾难", "可怕", "最糟", "完蛋"],
            "Overgeneralization": ["everyone", "nobody", "everything", "nothing", "所有人", "没人", "一切", "什么都"],
            "Mental Filter": ["only", "just", "merely", "只有", "仅仅", "只是"],
            "Should Statements": ["should", "must", "have to", "ought to", "应该", "必须", "一定要"],
            "Emotional Reasoning": ["feel", "I am", "makes me", "感觉", "我是", "让我"],
            "Labeling": ["idiot", "loser", "failure", "stupid", "笨蛋", "失败者", "废物", "傻瓜"]
        }
        
        # 情绪关键词库
        self.emotion_keywords = {
            "Anxious": ["worried", "anxious", "nervous", "scared", "担心", "焦虑", "紧张", "害怕"],
            "Sad": ["sad", "depressed", "hopeless", "crying", "悲伤", "沮丧", "绝望", "哭"],
            "Angry": ["angry", "frustrated", "annoyed", "mad", "生气", "愤怒", "烦躁", "恼火"],
            "Confused": ["confused", "lost", "uncertain", "don't know", "困惑", "迷茫", "不确定", "不知道"],
            "Neutral": []  # Default
        }
        
        # 高风险关键词
        self.high_risk_keywords = [
            "suicide", "kill myself", "end my life", "want to die", "no point living",
            "自杀", "想死", "活着没意思", "不想活", "结束生命", "死了算了"
        ]
        
        logger.info("CriticAgent initialized with local rule-based analysis")
    
    async def analyze(self, user_input: str) -> StrategicAnalysis:
        """
        分析用户输入并返回结构化的战略分析
        
        Args:
            user_input: 用户输入文本
            
        Returns:
            StrategicAnalysis 对象
        """
        try:
            input_lower = user_input.lower()
            
            # 1. 检测风险级别
            risk_level = self._detect_risk_level(input_lower)
            
            # 2. 识别情绪状态
            emotional_state = self._detect_emotion(input_lower)
            
            # 3. 识别认知扭曲
            distortions = self._detect_distortions(user_input)
            
            # 4. 推断核心信念
            core_belief = self._infer_core_belief(distortions, emotional_state)
            
            # 5. 建议策略
            suggested_strategy = self._suggest_strategy(risk_level, emotional_state, distortions)
            
            analysis = StrategicAnalysis(
                emotional_state=emotional_state,
                distortions=distortions,
                core_belief=core_belief,
                risk_level=risk_level,
                suggested_strategy=suggested_strategy
            )
            
            logger.debug(f"Analysis complete: risk={risk_level}, emotion={emotional_state}, distortions={len(distortions)}")
            return analysis
            
        except Exception as e:
            logger.error(f"Critic Agent Error: {e}")
            # 返回安全默认值
            return StrategicAnalysis(
                emotional_state="Unknown",
                distortions=[],
                risk_level="Low",
                suggested_strategy="Neutral listening"
            )
    
    def _detect_risk_level(self, text: str) -> str:
        """检测风险级别"""
        for keyword in self.high_risk_keywords:
            if keyword in text:
                logger.warning(f"High risk keyword detected: {keyword}")
                return "High"
        return "Low"
    
    def _detect_emotion(self, text: str) -> str:
        """检测情绪状态"""
        for emotion, keywords in self.emotion_keywords.items():
            for keyword in keywords:
                if keyword in text:
                    return emotion
        return "Neutral"
    
    def _detect_distortions(self, text: str) -> List[CognitiveDistortion]:
        """检测认知扭曲"""
        distortions = []
        text_lower = text.lower()
        
        for distortion_name, keywords in self.distortion_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    # 找到关键词在原文中的位置，提取上下文作为证据
                    idx = text_lower.find(keyword)
                    start = max(0, idx - 20)
                    end = min(len(text), idx + len(keyword) + 20)
                    evidence = text[start:end].strip()
                    
                    distortions.append(CognitiveDistortion(
                        name=distortion_name,
                        evidence=f"...{evidence}...",
                        explanation=f"The use of '{keyword}' suggests {distortion_name.lower()}"
                    ))
                    break  # 每种扭曲只记录一次
        
        return distortions[:5]  # 最多返回5个
    
    def _infer_core_belief(self, distortions: List[CognitiveDistortion], emotion: str) -> Optional[str]:
        """推断核心信念"""
        if not distortions:
            return None
        
        # 基于扭曲类型和情绪推断核心信念
        distortion_names = [d.name for d in distortions]
        
        if "All-or-Nothing Thinking" in distortion_names:
            return "Perfectionism or fear of failure"
        elif "Catastrophizing" in distortion_names:
            return "Underlying anxiety about loss of control"
        elif "Labeling" in distortion_names:
            return "Low self-worth or self-esteem issues"
        elif emotion == "Anxious":
            return "Fear of uncertainty or negative outcomes"
        elif emotion == "Sad":
            return "Sense of loss or unmet needs"
        
        return None
    
    def _suggest_strategy(self, risk: str, emotion: str, distortions: List) -> str:
        """建议应对策略"""
        if risk == "High":
            return "SAFETY OVERRIDE: Empathic validation, crisis resources, do not challenge"
        
        if emotion in ["Sad", "Anxious"]:
            return "Gentle Socratic questioning with validation"
        
        if distortions:
            return "Socratic questioning to challenge distortions"
        
        return "Active listening and exploration"
    
    # ========== 思维链增强方法 ==========
    
    async def chain_of_thought(self, user_input: str) -> ThinkingChain:
        """
        多步推理思维链分析
        
        将用户输入通过多个步骤进行深度分析，生成可解释的推理过程
        
        Args:
            user_input: 用户输入文本
            
        Returns:
            ThinkingChain: 包含完整推理过程的结构化对象
        """
        steps = []
        input_lower = user_input.lower()
        
        # Step 1: 观察 - 提取表面信息
        step1 = ThinkingStep(
            step_number=1,
            step_type="观察",
            content=f"用户表达的内容关键词：{self._extract_keywords(user_input)}",
            confidence=0.9
        )
        steps.append(step1)
        
        # Step 2: 分析 - 情绪和认知模式
        emotion = self._detect_emotion(input_lower)
        distortions = self._detect_distortions(user_input)
        distortion_names = [d.name for d in distortions] if distortions else ["无明显扭曲"]
        
        step2 = ThinkingStep(
            step_number=2,
            step_type="分析",
            content=f"情绪状态: {emotion}; 认知模式: {', '.join(distortion_names)}",
            confidence=0.85
        )
        steps.append(step2)
        
        # Step 3: 推断 - 深层需求
        risk = self._detect_risk_level(input_lower)
        core_belief = self._infer_core_belief(distortions, emotion)
        
        step3 = ThinkingStep(
            step_number=3,
            step_type="推断",
            content=f"风险级别: {risk}; 核心信念: {core_belief or '需要进一步探索'}",
            confidence=0.75
        )
        steps.append(step3)
        
        # Step 4: 验证 - 形成策略
        strategy = self._suggest_strategy(risk, emotion, distortions)
        
        step4 = ThinkingStep(
            step_number=4,
            step_type="验证",
            content=f"建议策略: {strategy}",
            confidence=0.8
        )
        steps.append(step4)
        
        # 生成结论和洞察
        conclusion = self._generate_conclusion(emotion, distortions, core_belief)
        key_insight = self._generate_insight(emotion, distortions, risk)
        
        return ThinkingChain(
            steps=steps,
            conclusion=conclusion,
            key_insight=key_insight,
            reasoning_path=f"观察→分析({emotion})→推断({risk})→验证"
        )
    
    async def problem_decomposition(self, user_input: str) -> List[SubProblem]:
        """
        问题拆解 - 将复杂问题分解为多个可处理的子问题
        
        Args:
            user_input: 用户输入文本
            
        Returns:
            List[SubProblem]: 子问题列表
        """
        sub_problems = []
        emotion = self._detect_emotion(user_input.lower())
        distortions = self._detect_distortions(user_input)
        
        # 根据分析结果生成子问题
        problem_id = 1
        
        # 情绪相关子问题
        if emotion != "Neutral":
            sub_problems.append(SubProblem(
                id=problem_id,
                question=f"如何处理当前的{emotion}情绪？",
                priority="high",
                dependencies=[]
            ))
            problem_id += 1
        
        # 认知扭曲相关子问题
        for distortion in distortions[:3]:  # 最多3个
            sub_problems.append(SubProblem(
                id=problem_id,
                question=f"如何纠正'{distortion.name}'的思维模式？",
                priority="medium",
                dependencies=[1] if emotion != "Neutral" else []
            ))
            problem_id += 1
        
        # 行动相关子问题
        sub_problems.append(SubProblem(
            id=problem_id,
            question="下一步具体可以采取什么行动？",
            priority="high",
            dependencies=list(range(1, problem_id))
        ))
        
        return sub_problems
    
    def _extract_keywords(self, text: str) -> str:
        """提取关键词"""
        # 简单的关键词提取：找出名词和动词短语
        words = text.replace("，", " ").replace("。", " ").replace("、", " ").split()
        # 过滤掉太短的词
        keywords = [w for w in words if len(w) >= 2][:5]
        return ", ".join(keywords) if keywords else "需要更多信息"
    
    def _generate_conclusion(self, emotion: str, distortions: list, core_belief: str) -> str:
        """生成结论"""
        if not distortions and emotion == "Neutral":
            return "用户当前状态较为平稳，可以进行深度探索对话。"
        
        parts = []
        if emotion != "Neutral":
            parts.append(f"用户正在经历{emotion}情绪")
        if distortions:
            parts.append(f"存在{len(distortions)}个认知模式需要关注")
        if core_belief:
            parts.append(f"可能的核心信念：{core_belief}")
        
        return "；".join(parts) + "。"
    
    def _generate_insight(self, emotion: str, distortions: list, risk: str) -> str:
        """生成关键洞察"""
        if risk == "High":
            return "⚠️ 需要优先关注用户安全，提供支持性回应。"
        
        if distortions:
            return f"核心洞察：{distortions[0].name}可能是当前困境的关键因素。"
        
        if emotion in ["Anxious", "Sad"]:
            return "用户需要被理解和接纳，在此基础上再引导思考。"
        
        return "可以尝试更深入的探索，帮助用户发现自己的盲点。"


# 全局实例
critic_agent = CriticAgent()

