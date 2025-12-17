# -*- coding: utf-8 -*-
"""
Conversation Models
对话相关的数据模型
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class ConversationLog(Base):
    """对话日志 (原有模型,保留用于详细日志)"""
    __tablename__ = "conversation_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    user_id = Column(String, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    # User Input
    user_audio_path = Column(String, nullable=True)
    user_transcript = Column(Text, nullable=True)
    
    # AI Processing
    cognitive_analysis = Column(JSON, nullable=True)
    thought_process = Column(Text, nullable=True)
    
    # AI Output
    ai_response_text = Column(Text, nullable=True)
    ai_audio_path = Column(String, nullable=True)
    
    # Metadata
    latency_ms = Column(Float, nullable=True)
    tags = Column(JSON, nullable=True)


class Conversation(Base):
    """对话会话"""
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    title = Column(String(200), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, title='{self.title}', user_id={self.user_id})>"


class Message(Base):
    """对话消息"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), index=True)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    audio_path = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<Message(id={self.id}, role='{self.role}', conversation_id={self.conversation_id})>"


class TrainingSession(Base):
    """训练会话数据"""
    __tablename__ = "training_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), index=True)
    step = Column(String(50), nullable=False)  # DIAGNOSIS, SUMMARY, FRAMEWORK, etc.
    score = Column(JSON, nullable=True)  # 四维评分 {"Ni": 7, "Te": 8, "Fi": 6, "Se": 5}
    analysis = Column(JSON, nullable=True)  # 认知分析结果
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<TrainingSession(id={self.id}, step='{self.step}', conversation_id={self.conversation_id})>"
