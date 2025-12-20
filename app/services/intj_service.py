# -*- coding: utf-8 -*-
"""
INTJ Service Layer
使用 Step-Audio-2 和本地 Agent 的 INTJ 思维训练服务
"""

import os
import sys
from typing import Dict, List, Optional
from enum import Enum
import json
import re
import logging
from sqlalchemy.orm import Session
from datetime import datetime
import random
import numpy as np

from app.core.config import settings
from app.core.redis_client import redis_client
from app.services.conversation_service import conversation_service
from app.services.critic_agent import critic_agent, StrategicAnalysis
from app.services.actor_agent import actor_agent
from app.models.conversation import Conversation, Message
from app.models.user import User
from app.models.analysis_report import AnalysisReport
from app.models.training_modules import DecisionScenario, TrainingResult
# New Architecture Imports
from app.services.cognitive_detector import cognitive_detector, DetectionResult
from app.services.agents.bicameral_agents import AgentFactory

logger = logging.getLogger(__name__)



class TrainingStep(Enum):
    """训练阶段枚举"""
    IDLE = "idle"
    DIAGNOSIS = "diagnosis"
    TRAINING = "training"
    CHALLENGE = "challenge"
    REFLECTION = "reflection"


class TrainingSession:
    """训练会话状态"""
    def __init__(self):
        self.step = TrainingStep.IDLE
        self.diagnosis_data = []
        self.diagnosis_count = 0
        self.max_diagnosis_questions = 3
        self.training_direction = ""
        self.selected_framework = ""
        self.current_challenge = ""
        self.last_ai_question = ""


class INTJService:
    """
    INTJ 思维训练服务

    使用新架构:
    - CriticAgent: 认知分析
    - ActorAgent: INTJ风格响应生成
    - Step-Audio-2: 端到端语音对话
    - Strategic War Room: 战略模拟与蒙特卡洛推演
    """

    def __init__(self):
        """
        初始化服务
        New Architecture V2.0
        """
        self.cognitive_detector = cognitive_detector
        self.agent_factory = AgentFactory()
        
        # Keep specialized services for specific tasks if needed
        # self.critic_agent = CriticAgent() # Moved to phase 3
        # self.actor_agent = ActorAgent()   # Replaced by Bicameral Agents for core chat
        
        # Session storage (In-memory for now, fully replaced by DB later)
        self.sessions: Dict[str, TrainingSession] = {}
        # 对话历史
        self._histories: Dict[str, List[Dict]] = {}
        self.max_history = 10

    def _get_or_create_session(self, user_id: str) -> TrainingSession:
        """获取或创建用户会话"""
        if user_id not in self.sessions:
            self.sessions[user_id] = TrainingSession()
            self._histories[user_id] = []
        return self.sessions[user_id]

    def _get_history(self, user_id: str) -> List[Dict]:
        """获取用户对话历史"""
        if user_id not in self._histories:
            self._histories[user_id] = []
        return self._histories[user_id]

    def _add_to_history(self, user_id: str, role: str, content: str):
        """添加消息到历史"""
        history = self._get_history(user_id)
        history.append({"role": role, "content": content})
        # 限制历史长度
        if len(history) > self.max_history * 2:
            self._histories[user_id] = history[-self.max_history * 2:]

    def _serialize_session(self, user_id: str) -> Dict:
        """序列化会话状态"""
        session = self.sessions.get(user_id, TrainingSession())
        history = self._histories.get(user_id, [])
        return {
            "history": history,
            "max_history": self.max_history,
            "session": {
                "step": session.step.name,
                "diagnosis_data": session.diagnosis_data,
                "diagnosis_count": session.diagnosis_count,
                "max_diagnosis_questions": session.max_diagnosis_questions,
                "training_direction": session.training_direction,
                "selected_framework": session.selected_framework,
                "current_challenge": session.current_challenge,
                "last_ai_question": session.last_ai_question
            }
        }

    def _deserialize_session(self, user_id: str, data: Dict):
        """反序列化会话状态"""
        session = TrainingSession()
        session_data = data.get("session", {})
        
        step_name = session_data.get("step", "IDLE")
        try:
            session.step = TrainingStep[step_name]
        except KeyError:
            session.step = TrainingStep.IDLE
            
        session.diagnosis_data = session_data.get("diagnosis_data", [])
        session.diagnosis_count = session_data.get("diagnosis_count", 0)
        session.max_diagnosis_questions = session_data.get("max_diagnosis_questions", 3)
        session.training_direction = session_data.get("training_direction", "")
        session.selected_framework = session_data.get("selected_framework", "")
        session.current_challenge = session_data.get("current_challenge", "")
        session.last_ai_question = session_data.get("last_ai_question", "")
        
        self.sessions[user_id] = session
        self._histories[user_id] = data.get("history", [])

    async def start_training(
        self,
        user_id: str,
        db: Optional[Session] = None,
        conversation_id: Optional[int] = None
    ) -> Dict:
        """
        开始 INTJ 思维训练
        """
        # 创建新会话
        session = TrainingSession()
        session.step = TrainingStep.DIAGNOSIS
        self.sessions[user_id] = session
        self._histories[user_id] = []

        # 创建数据库会话
        created_conversation_id = conversation_id
        if db and not conversation_id:
            try:
                user_id_int = int(user_id)
                conversation = conversation_service.create_conversation(
                    db,
                    user_id=user_id_int,
                    title="INTJ 思维训练"
                )
                created_conversation_id = conversation.id
                logger.info(f"Created new conversation {created_conversation_id} for user {user_id}")
            except Exception as e:
                logger.error(f"Failed to create conversation: {e}")

        # 获取用户认知画像 (Closed Loop)
        cognitive_profile = None
        if db:
            try:
                # 尝试查找用户
                try:
                    u_id_int = int(user_id)
                    user = db.query(User).filter(User.id == u_id_int).first()
                    if user and user.cognitive_stats:
                        cognitive_profile = user.cognitive_stats
                except ValueError:
                    # user_id might be string for some auth providers
                    pass

                # 获取最近的分析报告
                latest_report = db.query(AnalysisReport).filter(AnalysisReport.user_id == str(user_id)).order_by(AnalysisReport.created_at.desc()).first()
                if latest_report:
                    logger.info(f"Loaded cognitive profile from report {latest_report.id}")
                    # 如果没有 stored stats，使用 report stats
                    if not cognitive_profile:
                        cognitive_profile = {
                            "risk_level": latest_report.risk_level,
                            "emotional_state": latest_report.emotional_state,
                            "dimension_scores": latest_report.dimension_scores
                        }
            except Exception as e:
                logger.error(f"Failed to load cognitive profile: {e}")

        # 初始消息 (基于画像定制)
        welcome_message = """欢迎来到 INTJ 思维训练。
我是你的战略思维教练。"""

        if cognitive_profile:
             risk = cognitive_profile.get("risk_level", "Medium")
             if risk == "High":
                 welcome_message += "\n\n**系统检测：高认知负荷**\n我注意到你最近处于高风险状态。我们将启动【安全模式】，优先建立安全边界。"
             elif risk == "Low":
                 welcome_message += "\n\n**系统检测：状态极佳**\n你的认知状态很稳定。今天我们将挑战高难度的战略模拟。"
        
        welcome_message += "\n\n请告诉我：最近什么事情让你感到困扰或犹豫不决？"

        # 保存历史
        self._add_to_history(user_id, "user", "开始训练")
        self._add_to_history(user_id, "assistant", welcome_message)
        session.last_ai_question = welcome_message

        # 保存到数据库
        if db and created_conversation_id:
            try:
                conversation_service.add_message(db, created_conversation_id, "user", "开始训练")
                conversation_service.add_message(db, created_conversation_id, "assistant", welcome_message)
            except Exception as e:
                logger.error(f"Failed to save messages: {e}")

        # 保存到 Redis
        redis_client.save_session(user_id, self._serialize_session(user_id))

        return {
            "user_id": user_id,
            "text": welcome_message,
            "step": session.step.name,
            "conversation_id": created_conversation_id
        }

    async def process_message(
        self,
        user_id: str,
        message: str,
        generate_audio: bool = False,
        voice: str = "zh-CN-XiaoxiaoNeural",
        db: Optional[Session] = None,
        conversation_id: Optional[int] = None,
        history: Optional[list] = None
    ) -> Dict:
        """
        处理用户消息 (Enhanced Logic)
        1. Cognitive Detection (System 1)
        2. Agent Routing (System 2)
        3. Response Generation
        """
        session = self._get_or_create_session(user_id)
        
        # 0. Add User Message to History
        self._add_to_history(user_id, "user", message)
        
        # 1. Cognitive Diagnosis
        # 使用前端传递的 history 或者内部 history
        if history:
            context_history = [msg.get("content", "") for msg in history[-5:]]
        else:
            context_history = [msg["content"] for msg in self._get_history(user_id)[-3:]]
        diagnosis: DetectionResult = await self.cognitive_detector.detect(message, context_history)
        
        logger.info(f"Diagnosis for {user_id}: {diagnosis.json()}")
        
        # Update Session based on diagnosis
        if diagnosis.primary_deficit == "Ni_Deficit":
             session.step = "DIAGNOSIS_NI" # Custom step
        elif diagnosis.primary_deficit == "Te_Deficit":
             session.step = "DIAGNOSIS_TE"
        
        # 2. Activate Agent (Holistic Logic)
        # Instead of getting different agents, we get the single Holistic Agent
        # and pass the deficit type to adjust its internal strategy.
        target_agent = self.agent_factory.get_agent("Holistic") 
        
        # 3. Process
        # We pass the diagnosis result to the agent to tune weights (Fi/Ni/Te)
        agent_response = await target_agent.process(message, deficit_type=diagnosis.primary_deficit)
        
        # 4. Format Response
        response_text = agent_response.content
        
        # Add AI Message to History
        self._add_to_history(user_id, "assistant", response_text)

        # Generate Audio if requested (Simplified integration)
        audio_url = None
        if generate_audio: 
             # Re-use existing TTS logic if available or placeholder
             pass 

        return {
            "user_id": user_id,
            "text": response_text,
            "step": session.step.name if hasattr(session.step, 'name') else str(session.step),
            "analysis": diagnosis.model_dump(),
            "suggested_actions": agent_response.suggested_actions
        }

    async def stream_chat(self, user_id: str, message: str, history: Optional[list] = None):
        """
        Streaming workflow:
        1. Diagnosis (Fast) -> Yield Meta Data
        2. Holistic Process (Slow) -> Yield Text Chunks
        """
        import json
        
        # 获取或创建会话
        session = self._get_or_create_session(user_id)
        
        # 添加用户消息到历史
        self._add_to_history(user_id, "user", message)
        
        # 1. Cognitive Diagnosis
        # 使用前端传递的 history 或者内部 history
        if history:
            context_history = [msg.get("content", "") for msg in history[-5:]]
        else:
            context_history = [msg["content"] for msg in self._get_history(user_id)[-3:]]
        diagnosis = await self.cognitive_detector.detect(message, context_history)
        
        # Update Session State
        if diagnosis.primary_deficit == "Ni_Deficit":
             session.step = TrainingStep.DIAGNOSIS
        elif diagnosis.primary_deficit == "Te_Deficit":
             session.step = TrainingStep.TRAINING
             
        # Yield Diagnosis Metadata first (as JSON line)
        meta_data = {
            "type": "meta",
            "analysis": diagnosis.model_dump()
        }
        yield json.dumps(meta_data) + "\n"

        # 2. Activate Agent (Holistic Logic)
        target_agent = self.agent_factory.get_agent("Holistic")
        
        # 3. Stream Process
        full_response = ""
        async for chunk in target_agent.stream_process(message, deficit_type=diagnosis.primary_deficit):
            full_response += chunk
            yield chunk
            
        # 添加 AI 响应到历史
        self._add_to_history(user_id, "assistant", full_response)

    async def get_session_info(
        self,
        user_id: str,
        db: Optional[Session] = None,
        conversation_id: Optional[int] = None
    ) -> Dict:
        """获取用户当前训练会话信息"""
        session = self._get_or_create_session(user_id)

        return {
            "user_id": user_id,
            "conversation_id": conversation_id,
            "step": session.step.name,
            "diagnosis_count": session.diagnosis_count,
            "max_diagnosis_questions": session.max_diagnosis_questions,
            "training_direction": session.training_direction,
            "selected_framework": session.selected_framework,
            "current_challenge": session.current_challenge
        }

    async def get_history(self, user_id: str) -> List[Dict]:
        """获取用户对话历史"""
        return self._get_history(user_id)

    async def reset_session(self, user_id: str) -> Dict:
        """重置用户训练会话"""
        if user_id in self._sessions:
            del self._sessions[user_id]
        if user_id in self._histories:
            del self._histories[user_id]

        redis_client.delete_session(user_id)
        logger.info(f"Reset session for user {user_id}")

        return {
            "user_id": user_id,
            "message": "训练会话已重置",
            "status": "success"
        }

    async def speech_to_text(self, audio_file) -> Dict:
        """
        语音转文字 (STT)
        使用 Whisper 进行语音识别
        """
        try:
            from app.services.whisper_stt_service import whisper_stt_service
            
            # 获取原始文件扩展名
            original_filename = audio_file.filename or "audio.mp3"
            file_ext = os.path.splitext(original_filename)[1] or ".mp3"
            
            # Save upload file temporarily with correct extension
            temp_filename = f"temp_stt_{datetime.now().timestamp()}{file_ext}"
            # Ensure safe filename
            temp_filename = "".join([c for c in temp_filename if c.isalnum() or c in "._-"])
            temp_path = os.path.join(settings.AUDIO_CACHE_DIR, temp_filename)
            
            # Ensure dir exists (just in case)
            os.makedirs(settings.AUDIO_CACHE_DIR, exist_ok=True)
            
            logger.info(f"[STT] Saving audio to: {temp_path}")
            
            with open(temp_path, "wb") as buffer:
                content = await audio_file.read()
                buffer.write(content)
                logger.info(f"[STT] Audio file saved, size: {len(content)} bytes")
            
            # Transcribe using Whisper
            logger.info(f"[STT] Starting Whisper transcription...")
            text = await whisper_stt_service.transcribe(temp_path, language="zh")
            logger.info(f"[STT] Transcription result: '{text[:50]}...'" if text else "[STT] Transcription returned empty")
            
            # Cleanup
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except Exception:
                    pass
            
            # 处理空结果
            if not text or text.strip() == "":
                logger.warning("[STT] Empty transcription result")
                return {
                    "text": "",
                    "status": "success",
                    "detail": "No speech detected"
                }
                
            return {
                "text": text,
                "status": "success"
            }
        except Exception as e:
            logger.error(f"STT Error: {e}", exc_info=True)
            return {
                "text": "[语音识别服务未就绪]", 
                "status": "error",
                "detail": str(e)
            }

    async def speech_to_text_from_path(self, audio_path: str) -> Dict:
        """
        语音转文字 (STT) - 从文件路径
        用于 base64 上传场景，音频已解码并保存为临时文件
        """
        try:
            from app.services.whisper_stt_service import whisper_stt_service
            
            logger.info(f"[STT] Processing audio from path: {audio_path}")
            
            # 直接使用 Whisper 进行转录
            text = await whisper_stt_service.transcribe(audio_path, language="zh")
            logger.info(f"[STT] Transcription result: '{text[:50]}...'" if text else "[STT] Empty result")
            
            if not text or text.strip() == "":
                return {
                    "text": "",
                    "status": "success",
                    "detail": "No speech detected"
                }
                
            return {
                "text": text,
                "status": "success"
            }
        except Exception as e:
            logger.error(f"STT from path Error: {e}", exc_info=True)
            return {
                "text": "[语音识别失败]", 
                "status": "error",
                "detail": str(e)
            }

    def clean_text_for_tts(self, text: str) -> str:
        """清理文本用于 TTS（已废弃，保留兼容性）"""
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text = re.sub(r'\*([^*]+)\*', r'\1', text)
        text = re.sub(r'#{1,6}\s*', '', text)
        text = re.sub(r'`[^`]+`', '', text)
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        return text.strip()

    # ==========================================
    # Strategic Evolution Features (New)
    # ==========================================

    async def generate_analysis_report(self, user_id: str, db: Session) -> Dict:
        """
        生成深度认知分析报告
        基于最近的对话历史
        """
        # 1. 获取最近对话
        history = self._get_history(user_id)
        if not history:
            return {"error": "No history found"}
            
        context = "\n".join([f"{msg['role']}: {msg['content']}" for msg in history[-20:]])
        
        # 2. 构建提示词 (模拟)
        # 实际应调用 LLM 生成
        
        # 模拟 LLM 返回
        analysis_data = {
            "emotional_state": "Anxious but Determined",
            "risk_level": "Medium",
            "cognitive_distortions": ["All-or-Nothing Thinking", "Future Telling"],
            "strategic_advice": "## 战略建议\n\n你现在的焦虑来源于对未来的过度预测 (Ni Overload)。\n\n**建议行动**：\n1. **切断信息源**：停止搜集新信息，现在的关键是执行。\n2. **最小可行性行动 (MVP)**：今天只做一件能产生实际结果的事 (Te Activation)。",
            "dimension_scores": {
                "Ni": random.randint(70, 95), 
                "Te": random.randint(50, 80), 
                "Fi": random.randint(40, 70), 
                "Se": random.randint(20, 50)
            }
        }
        
        # 4. 保存到数据库
        report = AnalysisReport(
            user_id=user_id,
            emotional_state=analysis_data["emotional_state"],
            risk_level=analysis_data["risk_level"],
            cognitive_distortions=analysis_data["cognitive_distortions"],
            strategic_advice=analysis_data["strategic_advice"],
            dimension_scores=analysis_data["dimension_scores"]
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        
        return analysis_data

    async def generate_strategic_scenario(self, user_id: str, db: Session) -> Dict:
        """
        生成战略决策场景 (Strategic War Room)
        """
        """
        生成战略决策场景 (Strategic War Room)
        支持多场景随机选择
        """
        scenarios = [
            {
                "title": "技术债务 vs 市场扩张 (The Technical Debt Trap)",
                "context": """
**背景**：你是某 B轮 AI 初创公司的 CTO。

**现状**：
1. 核心系统架构老化，导致每周发生 2 次宕机事故。
2. 竞争对手刚刚发布了类似功能，正在蚕食市场份额。
3. CEO 要求下个月必须发布 "Killer Feature" 以确保存活。

**困境**：
如果重构架构 (Te)，将推迟新功能发布，可能导致市场丢失。
如果强行发布新功能 (Se)，系统崩溃风险将提升至 80%。
""",
                "options": [
                    {"id": "A", "text": "全面重构：暂停新功能，专注稳定性 (Long-term, Ni/Te)", "risk": "High Market Risk"},
                    {"id": "B", "text": "带病冲锋：发布新功能，组建7x24救火队 (Short-term, Se)", "risk": "High Tech Risk"},
                    {"id": "C", "text": "灰度发布：仅对 VIP 开放，限制流量 (Strategic Compromise)", "risk": "Medium Risk"}
                ],
                "cognitive_dimension": "Te (Stability) vs Se (Speed)"
            },
            {
                "title": "职业分岔路 (The Golden Handcuffs)",
                "context": """
**背景**：你在一家大型科技巨头担任高级架构师，薪资优厚但工作内容重复。

**现状**：
1. 猎头提供了一个早期初创公司的合伙人职位，股权诱人但风险极高。
2. 现有公司虽然由于大公司病导致效率低下，但提供了完美的财务安全网。
3. 你感觉到自己的核心竞争力 (Ni) 正在因缺乏挑战而退化。

**困境**：
留在舒适区 (Si) 意味着慢性死亡。
跳入未知领域 (Ne/Se) 可能导致财务崩溃。
""",
                "options": [
                    {"id": "A", "text": "拥抱混乱：接受初创 offer，追求指数级增长 (High Risk)", "risk": "Financial Ruin"},
                    {"id": "B", "text": "稳中求进：留在巨头，利用业余时间开发副业 (Hybrid)", "risk": "Burnout"},
                    {"id": "C", "text": "彻底躺平：利用大公司资源进行内部转岗 (Low Risk)", "risk": "Stagnation"}
                ],
                "cognitive_dimension": "Ni (Growth) vs Si (Security)"
            },
            {
                "title": "人际博弈：真理 vs 和谐 (The Truth Dilemma)",
                "context": """
**背景**：你发现部门总监（你的上司）提出的年度核心战略存在逻辑上的致命缺陷。

**现状**：
1. 如果在高管会议上公开指出，将挽救公司数百万损失，但会彻底得罪总监。
2. 总监是一个极度爱面子且在公司政治斗争中很有手腕的人。
3. 项目如果不纠正，年底必败，到时候这口锅可能会甩给你。

**困境**：
坚持客观真理 (Te) 可能会导致职业自杀。
维护虚假和谐 (Fe) 违背了你的核心价值观。
""",
                "options": [
                    {"id": "A", "text": "直言不讳：在会议上用数据公开证伪 (Te Attack)", "risk": "Political Suicide"},
                    {"id": "B", "text": "私下劝谏：尝试一对一沟通，给足面子 (Strategic Fe)", "risk": "Ignored"},
                    {"id": "C", "text": "匿名举报：通过合规渠道提交风险报告 (Indirect)", "risk": "Trust Crisis"}
                ],
                "cognitive_dimension": "Te (Truth) vs Fe (Harmony)"
            }
        ]
        
        # 随机选择一个场景
        scenario_data = random.choice(scenarios)
        
        scenario = DecisionScenario(
            user_id=user_id,
            title=scenario_data["title"],
            context=scenario_data["context"],
            options=scenario_data["options"],
            cognitive_dimension=scenario_data["cognitive_dimension"]
        )
        db.add(scenario)
        db.commit()
        db.refresh(scenario)
        
        return scenario_data

    async def run_monte_carlo_simulation(self, scenario_id: int, choice_id: str, user_id: str, db: Session) -> Dict:
        """
        运行蒙特卡洛模拟 (10,000 次推演)
        """
        # 1. 定义参数 (基于选择)
        if choice_id == "A": # 重构
            mean = 0.6 # 成功率期望
            std_dev = 0.1 # 波动小
        elif choice_id == "B": # 冲锋
            mean = 0.4 
            std_dev = 0.4 # 波动极大 (黑天鹅风险)
        else: # 灰度
            mean = 0.55
            std_dev = 0.2
            
        # 2. 生成 10,000 个数据点
        simulations = np.random.normal(mean, std_dev, 10000)
        # 截断在 0-1 之间
        simulations = np.clip(simulations, 0, 1)
        
        # 3. 计算统计数据
        success_prob = np.mean(simulations > 0.6)
        black_swan_prob = np.mean(simulations < 0.2)
        
        # 4. 生成直方图数据 (用于前端绘图)
        hist, bin_edges = np.histogram(simulations, bins=50, density=True)
        
        simulation_data = {
            "success_prob": float(success_prob),
            "black_swan_prob": float(black_swan_prob),
            "distribution": {
                "x": bin_edges[:-1].tolist(),
                "y": hist.tolist()
            },
            "analysis": f"选择 {choice_id} 的模拟结果显示：期望收益为 {mean:.2f}，但存在 {black_swan_prob:.1%} 的黑天鹅风险。"
        }
        
        # 5. 保存结果
        result = TrainingResult(
            scenario_id=scenario_id,
            user_id=user_id,
            user_choice=choice_id,
            ai_analysis=simulation_data["analysis"],
            simulation_data=simulation_data,
            score_impact={"Te": 5} if choice_id == "A" else {"Se": 5}
        )
        db.add(result)
        db.commit()
        
        return simulation_data


# 全局服务实例 (单例模式)
intj_service = INTJService()
