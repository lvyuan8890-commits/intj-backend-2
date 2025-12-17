# -*- coding: utf-8 -*-
"""
Subscription Models
订阅和反馈相关的数据模型
"""

from sqlalchemy import Column, Integer, String, DateTime, Date, Text, Boolean, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base


class Subscription(Base):
    """用户订阅状态"""
    __tablename__ = "subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, index=True)
    
    # 试用开始时间（首次打开应用的时间）
    trial_started_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 免费对话次数已使用
    free_chats_used = Column(Integer, default=0)
    
    # 付费订阅信息
    subscribed_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    
    # 订阅状态
    is_subscribed = Column(Boolean, default=False)
    
    # 支付信息
    payment_order_id = Column(String(100), nullable=True)
    payment_platform = Column(String(50), nullable=True)  # xorpay, etc.
    
    def __repr__(self):
        return f"<Subscription(user_id={self.user_id}, is_subscribed={self.is_subscribed})>"


class DailyFeedback(Base):
    """每日反馈"""
    __tablename__ = "daily_feedbacks"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    
    # 反馈日期（用于确保每天只需提交一次）
    feedback_date = Column(Date, nullable=False, index=True)
    
    # 反馈内容
    rating = Column(Integer, nullable=False)  # 1-5 星评分
    content = Column(Text, nullable=True)  # 文字反馈（可选）
    
    # 提交时间
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<DailyFeedback(user_id={self.user_id}, date={self.feedback_date}, rating={self.rating})>"
