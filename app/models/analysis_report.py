# -*- coding: utf-8 -*-
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base

class AnalysisReport(Base):
    """
    认知分析报告
    存储基于对话历史生成的深度思维分析
    """
    __tablename__ = "analysis_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True) # 关联到 User
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=True)
    
    # 核心分析数据
    emotional_state = Column(String(100)) # 情绪状态
    risk_level = Column(String(50)) # 风险等级
    
    # 详细分析 (JSON)
    cognitive_distortions = Column(JSON) # 认知扭曲列表
    strategic_advice = Column(Text) # 战略建议 (Markdown)
    
    # 思维维度评分 (0-100)
    # 用于生成"认知星图"
    dimension_scores = Column(JSON) 
    # 格式: {"Ni": 85, "Te": 70, "Fi": 40, "Se": 30}
    
    # Feedback (Closed Loop)
    feedback_score = Column(Float, nullable=True, comment="User rating (1-5)")
    feedback_comment = Column(Text, nullable=True, comment="User feedback text")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<AnalysisReport(id={self.id}, user_id='{self.user_id}')>"
