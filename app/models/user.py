# -*- coding: utf-8 -*-
"""
User Model
用户数据模型
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base


class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 微信登录字段
    wx_openid = Column(String(100), unique=True, index=True, nullable=True)
    nickname = Column(String(100), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    
    # 会员计划 V2.0
    user_plan = Column(String(20), default='FREE', comment="会员等级: FREE|PLUS|LIFETIME")
    daily_message_count = Column(Integer, default=0, comment="今日已发消息数")
    last_reset_date = Column(String(20), nullable=True, comment="上次重置日期 YYYY-MM-DD")
    
    # Cognitive Profile (Closed Loop)
    cognitive_stats = Column(JSON, nullable=True, comment="Persisted cognitive profile statistics (Ni/Te/Fi/Se scores, historical trends)")
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"
