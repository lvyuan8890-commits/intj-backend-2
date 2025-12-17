# -*- coding: utf-8 -*-
"""
Subscription Router
订阅和反馈相关的 API 端点

收费模式：
- 免费10次对话
- 每周可提交1次反馈，每次反馈送1周会员
- 最多可领取12周会员
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from datetime import datetime, date, timedelta
from typing import Optional
import logging

from app.core.database import get_db
from app.dependencies.auth_deps import get_current_user_optional
from app.models.user import User
from app.models.subscription import Subscription, DailyFeedback

logger = logging.getLogger(__name__)
router = APIRouter()

# 配置常量
FREE_CHAT_COUNT = 10  # 免费对话次数
MAX_FEEDBACK_WEEKS = 12  # 最多可领取的周数


# ========== 请求/响应模型 ==========

class SubscriptionStatusResponse(BaseModel):
    """订阅状态响应"""
    user_id: int
    free_chats_used: int  # 已使用免费对话次数
    free_chats_remaining: int  # 剩余免费对话次数
    is_member: bool  # 是否会员
    member_expires_at: Optional[datetime] = None  # 会员到期时间
    feedback_weeks_claimed: int  # 已领取反馈周数
    can_claim_feedback: bool  # 本周是否可以提交反馈
    can_use: bool  # 是否可以使用
    message: str


class FeedbackRequest(BaseModel):
    """反馈提交请求"""
    rating: int = Field(..., ge=1, le=5, description="评分 1-5 星")
    content: Optional[str] = Field(None, max_length=500, description="文字反馈")


class FeedbackResponse(BaseModel):
    """反馈提交响应"""
    success: bool
    message: str
    member_expires_at: Optional[datetime] = None


class UseChatResponse(BaseModel):
    """使用对话响应"""
    can_use: bool
    remaining: int
    message: str


# ========== 辅助函数 ==========

def get_week_start(d: date) -> date:
    """获取本周一的日期"""
    return d - timedelta(days=d.weekday())


def get_or_create_subscription(db: Session, user_id: int) -> Subscription:
    """获取或创建订阅记录"""
    subscription = db.query(Subscription).filter(
        Subscription.user_id == user_id
    ).first()
    
    if not subscription:
        subscription = Subscription(user_id=user_id)
        db.add(subscription)
        db.commit()
        db.refresh(subscription)
        logger.info(f"创建订阅记录: user_id={user_id}")
    
    return subscription


# ========== API 端点 ==========

@router.get("/status", response_model=SubscriptionStatusResponse)
async def get_subscription_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional)
):
    """
    获取用户订阅状态
    """
    if not current_user:
        return SubscriptionStatusResponse(
            user_id=0,
            free_chats_used=0,
            free_chats_remaining=FREE_CHAT_COUNT,
            is_member=False,
            feedback_weeks_claimed=0,
            can_claim_feedback=False,
            can_use=True,
            message="未登录，使用本地免费额度"
        )
    
    subscription = get_or_create_subscription(db, current_user.id)
    
    # 计算免费对话
    free_chats_used = subscription.free_chats_used or 0
    free_chats_remaining = max(0, FREE_CHAT_COUNT - free_chats_used)
    
    # 判断会员状态
    now = datetime.now()
    is_member = subscription.is_subscribed and (
        subscription.expires_at is None or subscription.expires_at > now
    )
    
    # 统计已领取的反馈周数
    feedback_count = db.query(DailyFeedback).filter(
        DailyFeedback.user_id == current_user.id
    ).count()
    feedback_weeks_claimed = min(feedback_count, MAX_FEEDBACK_WEEKS)
    
    # 判断本周是否可以提交反馈
    today = date.today()
    week_start = get_week_start(today)
    week_feedback = db.query(DailyFeedback).filter(
        DailyFeedback.user_id == current_user.id,
        DailyFeedback.feedback_date >= week_start
    ).first()
    can_claim_feedback = (
        week_feedback is None and 
        feedback_weeks_claimed < MAX_FEEDBACK_WEEKS
    )
    
    # 判断是否可以使用
    if is_member:
        can_use = True
        days_left = (subscription.expires_at - now).days if subscription.expires_at else 999
        message = f"会员有效，剩余 {days_left} 天"
    elif free_chats_remaining > 0:
        can_use = True
        message = f"剩余 {free_chats_remaining} 次免费对话"
    else:
        can_use = False
        if can_claim_feedback:
            message = "免费额度已用完，提交反馈可获得1周会员"
        else:
            message = "免费额度已用完，请下周再来反馈或订阅"
    
    return SubscriptionStatusResponse(
        user_id=current_user.id,
        free_chats_used=free_chats_used,
        free_chats_remaining=free_chats_remaining,
        is_member=is_member,
        member_expires_at=subscription.expires_at if is_member else None,
        feedback_weeks_claimed=feedback_weeks_claimed,
        can_claim_feedback=can_claim_feedback,
        can_use=can_use,
        message=message
    )


@router.post("/use-chat", response_model=UseChatResponse)
async def use_chat(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional)
):
    """
    消耗一次对话额度
    """
    if not current_user:
        # 未登录用户使用本地计数
        return UseChatResponse(
            can_use=True,
            remaining=FREE_CHAT_COUNT,
            message="请登录以保存对话记录"
        )
    
    subscription = get_or_create_subscription(db, current_user.id)
    
    # 会员不消耗免费次数
    now = datetime.now()
    is_member = subscription.is_subscribed and (
        subscription.expires_at is None or subscription.expires_at > now
    )
    
    if is_member:
        return UseChatResponse(
            can_use=True,
            remaining=999,
            message="会员无限对话"
        )
    
    # 检查免费次数
    free_chats_used = subscription.free_chats_used or 0
    
    if free_chats_used >= FREE_CHAT_COUNT:
        return UseChatResponse(
            can_use=False,
            remaining=0,
            message="免费额度已用完"
        )
    
    # 消耗一次
    subscription.free_chats_used = free_chats_used + 1
    db.commit()
    
    remaining = FREE_CHAT_COUNT - subscription.free_chats_used
    
    return UseChatResponse(
        can_use=True,
        remaining=remaining,
        message=f"剩余 {remaining} 次免费对话"
    )


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional)
):
    """
    提交每周反馈，获得1周会员
    
    规则：
    - 每周只能提交1次
    - 每次反馈送1周会员
    - 最多可领取12周
    """
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="请先登录"
        )
    
    # 检查已领取次数
    feedback_count = db.query(DailyFeedback).filter(
        DailyFeedback.user_id == current_user.id
    ).count()
    
    if feedback_count >= MAX_FEEDBACK_WEEKS:
        return FeedbackResponse(
            success=False,
            message=f"您已领取满 {MAX_FEEDBACK_WEEKS} 周会员，感谢支持！"
        )
    
    # 检查本周是否已反馈
    today = date.today()
    week_start = get_week_start(today)
    
    existing = db.query(DailyFeedback).filter(
        DailyFeedback.user_id == current_user.id,
        DailyFeedback.feedback_date >= week_start
    ).first()
    
    if existing:
        return FeedbackResponse(
            success=False,
            message="本周已反馈，下周再来哦！"
        )
    
    # 创建反馈记录
    feedback = DailyFeedback(
        user_id=current_user.id,
        feedback_date=today,
        rating=request.rating,
        content=request.content
    )
    db.add(feedback)
    
    # 更新会员时间（+1周）
    subscription = get_or_create_subscription(db, current_user.id)
    now = datetime.now()
    
    if subscription.expires_at and subscription.expires_at > now:
        # 已有会员，延长
        new_expires = subscription.expires_at + timedelta(weeks=1)
    else:
        # 新会员或已过期
        new_expires = now + timedelta(weeks=1)
    
    subscription.is_subscribed = True
    subscription.expires_at = new_expires
    
    db.commit()
    
    weeks_claimed = feedback_count + 1
    weeks_remaining = MAX_FEEDBACK_WEEKS - weeks_claimed
    
    logger.info(f"用户 {current_user.id} 提交反馈获得1周会员，到期: {new_expires}")
    
    return FeedbackResponse(
        success=True,
        message=f"🎉 获得1周会员！还可领取 {weeks_remaining} 周",
        member_expires_at=new_expires
    )

