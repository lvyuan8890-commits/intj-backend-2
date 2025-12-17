# -*- coding: utf-8 -*-
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base

class DecisionScenario(Base):
    """
    战略决策场景 (Strategic War Room)
    存储由 AI 生成的高维战略抉择
    """
    __tablename__ = "decision_scenarios"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    
    title = Column(String(200))
    context = Column(Text) # 场景背景 (Markdown)
    
    # 选项列表 (JSON)
    # [{"id": "A", "text": "...", "risk": "High"}, ...]
    options = Column(JSON)
    
    # 考察的认知维度
    cognitive_dimension = Column(String(100)) # e.g., "Long-term vs Short-term", "Te vs Fi"
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<DecisionScenario(id={self.id}, title='{self.title}')>"


class TrainingResult(Base):
    """
    训练结果
    存储用户的决策及其后果推演
    """
    __tablename__ = "training_results"

    id = Column(Integer, primary_key=True, index=True)
    scenario_id = Column(Integer, ForeignKey("decision_scenarios.id"))
    user_id = Column(String, index=True)
    
    user_choice = Column(String(50)) # 用户的选择 ID
    
    # AI 战略复盘
    ai_analysis = Column(Text) # 深度评价
    
    # 蒙特卡洛模拟结果 (JSON)
    # {"success_prob": 0.7, "variance": 0.2, "distribution": [...]}
    simulation_data = Column(JSON)
    
    # 对认知分数的修正
    # {"Te": +2, "Fi": -1}
    score_impact = Column(JSON)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<TrainingResult(id={self.id}, scenario_id={self.scenario_id})>"
