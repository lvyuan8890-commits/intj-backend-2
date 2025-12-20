# -*- coding: utf-8 -*-
"""
WeChat Mini Program API Router V2.0
微信小程序专用 API 端点

功能:
- /wx/login - 微信登录，返回完整用户信息
- /wx/check-limit - 检查消息限制（总共15次试用）
- /wx/increment-message - 增加消息计数
- /wx/upgrade-plan - 通过兑换码升级会员

收费方案:
- FREE: 总共15次试用
- PLUS: 9.9元/月 或 99元/年，无限消息
- LIFETIME: 终身会员，无限消息
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import Optional
import httpx
import logging

from app.core.database import get_db
from app.core.config import settings
from app.services.auth_service import auth_service
from app.models.user import User

logger = logging.getLogger(__name__)
router = APIRouter()

# 配置常量
FREE_TRIAL_LIMIT = 15  # 免费用户总试用次数（非每日）
VALID_REDEMPTION_CODES = {
    # 格式: "CODE": ("PLAN", days)
    # 月度会员 9.9元
    "MONTH2024": ("PLUS", 30),
    "PLUSMONTH": ("PLUS", 30),
    # 年度会员 99元
    "YEAR2024": ("PLUS", 365),
    "PLUSYEAR": ("PLUS", 365),
    # 终身会员
    "LIFETIME99": ("LIFETIME", 36500),
}


# ========== 请求/响应模型 ==========

class WxLoginRequest(BaseModel):
    """微信登录请求"""
    code: str = Field(..., description="wx.login() 返回的 code")
    nickname: Optional[str] = Field(None, description="用户昵称")
    avatar_url: Optional[str] = Field(None, description="用户头像URL")


class WxUserInfo(BaseModel):
    """微信用户信息响应"""
    user_id: int
    wx_openid: str
    nickname: Optional[str]
    avatar_url: Optional[str]
    user_plan: str  # 'FREE' | 'PLUS' | 'LIFETIME'
    message_count: int  # 已使用消息总数
    trial_limit: int  # 试用限制 (FREE=15, PLUS/LIFETIME=-1无限)
    is_new_user: bool


class WxLoginResponse(BaseModel):
    """微信登录响应"""
    success: bool
    access_token: str
    token_type: str = "bearer"
    user: WxUserInfo


class CheckLimitResponse(BaseModel):
    """检查消息限制响应"""
    can_send: bool
    remaining: int  # 剩余消息数 (-1 表示无限)
    used_count: int  # 已使用次数
    trial_limit: int  # 试用限制
    user_plan: str
    message: str


class IncrementMessageResponse(BaseModel):
    """增加消息响应"""
    success: bool
    used_count: int  # 已使用次数
    remaining: int
    message: str


class UpgradePlanRequest(BaseModel):
    """升级会员请求"""
    redemption_code: str = Field(..., min_length=4, max_length=20)


class UpgradePlanResponse(BaseModel):
    """升级会员响应"""
    success: bool
    new_plan: Optional[str] = None
    message: str


# ========== 辅助函数 ==========

def get_trial_limit(user_plan: str) -> int:
    """获取用户消息限制"""
    if user_plan in ('PLUS', 'LIFETIME'):
        return -1  # 无限
    return FREE_TRIAL_LIMIT


# ========== API 端点 ==========

from fastapi import Request

@router.post("/login", response_model=WxLoginResponse)
async def wx_login(
    request: WxLoginRequest,
    request_obj: Request,
    db: Session = Depends(get_db)
):
    """
    微信小程序登录 V2.0
    
    1. 用 code 向微信服务器换取 openid
    2. 查找或创建用户
    3. 返回完整用户信息 + JWT Token
    """
    # 0. [云托管优化] 优先从 Header 获取 OpenID
    # 当使用 wx.cloud.callContainer 调用时，微信会注入 X-WX-OPENID 头
    # 这是最安全、最快、最可靠的方式，不需要调用微信 API
    header_openid = None
    if request_obj:  # 确保 request 对象存在
        # 调试：打印所有收到的 headers
        logger.info("VERSION: CHECK_LOGIN_FIX_V3") # 强制更新标识
        all_headers = dict(request_obj.headers)
        logger.info(f"[DEBUG] All headers: {all_headers}")
        
        # 尝试不同的大小写
        header_openid = (
            request_obj.headers.get("x-wx-openid") or
            request_obj.headers.get("X-WX-OPENID") or
            request_obj.headers.get("X-Wx-Openid")
        )
        logger.info(f"[DEBUG] Header OpenID: {header_openid}")
    
    if header_openid:
        openid = header_openid
        logger.info(f"Using OpenID from header: {openid}")
    else:
        # 1. 传统方式：用 code 换取 openid
        # 检查微信配置
        if not settings.WX_APPID or not settings.WX_SECRET:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="微信小程序配置未完成"
            )
        
        # 调用微信 code2Session API
        wx_url = "https://api.weixin.qq.com/sns/jscode2session"
        params = {
            "appid": settings.WX_APPID,
            "secret": settings.WX_SECRET,
            "js_code": request.code,
            "grant_type": "authorization_code"
        }
        
        try:
            # 禁用 SSL 验证（云托管环境证书问题的临时解决方案）
            async with httpx.AsyncClient(verify=False) as client:
                resp = await client.get(wx_url, params=params)
                wx_data = resp.json()
        except Exception as e:
            logger.error(f"微信 API 调用失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="微信登录失败，请重试"
            )
        
        # 检查微信返回结果
        if "errcode" in wx_data and wx_data["errcode"] != 0:
            logger.error(f"微信登录错误: {wx_data}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"微信登录失败: {wx_data.get('errmsg', '未知错误')}"
            )
        
        openid = wx_data.get("openid")
        if not openid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无法获取 openid"
            )
    
    # 查找或创建用户
    user = db.query(User).filter(User.wx_openid == openid).first()
    is_new_user = False
    
    if not user:
        # 创建新用户
        import uuid
        unique_suffix = uuid.uuid4().hex[:8]
        user = User(
            username=f"wx_{unique_suffix}",
            email=f"wx_{unique_suffix}@weixin.user",
            hashed_password="",  # 微信用户不需要密码
            wx_openid=openid,
            nickname=request.nickname,
            avatar_url=request.avatar_url,
            is_active=True,
            user_plan='FREE',
            daily_message_count=0  # 用作总消息计数
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        is_new_user = True
        logger.info(f"新微信用户创建: {user.id}")
    else:
        # 更新用户信息
        if request.nickname:
            user.nickname = request.nickname
        if request.avatar_url:
            user.avatar_url = request.avatar_url
        db.commit()
        logger.info(f"微信用户登录: {user.id}")
    
    # 生成 JWT Token
    access_token = auth_service.create_access_token(data={"sub": str(user.id)})
    
    # 构建用户信息
    trial_limit = get_trial_limit(user.user_plan or 'FREE')
    
    return WxLoginResponse(
        success=True,
        access_token=access_token,
        user=WxUserInfo(
            user_id=user.id,
            wx_openid=openid,
            nickname=user.nickname,
            avatar_url=user.avatar_url,
            user_plan=user.user_plan or 'FREE',
            message_count=user.daily_message_count or 0,
            trial_limit=trial_limit,
            is_new_user=is_new_user
        )
    )


@router.get("/check-limit", response_model=CheckLimitResponse)
async def check_message_limit(
    openid: str,
    db: Session = Depends(get_db)
):
    """
    检查用户消息限制
    
    - FREE 用户: 总共 15 次试用
    - PLUS/LIFETIME 用户: 无限
    """
    user = db.query(User).filter(User.wx_openid == openid).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    user_plan = user.user_plan or 'FREE'
    trial_limit = get_trial_limit(user_plan)
    used_count = user.daily_message_count or 0  # 复用字段作为总计数
    
    if trial_limit == -1:
        # 无限制（会员）
        return CheckLimitResponse(
            can_send=True,
            remaining=-1,
            used_count=used_count,
            trial_limit=-1,
            user_plan=user_plan,
            message="会员无限消息"
        )
    
    remaining = max(0, trial_limit - used_count)
    can_send = remaining > 0
    
    if can_send:
        message = f"剩余 {remaining} 次免费试用"
    else:
        message = "免费试用已用完，升级会员可无限使用"
    
    return CheckLimitResponse(
        can_send=can_send,
        remaining=remaining,
        used_count=used_count,
        trial_limit=trial_limit,
        user_plan=user_plan,
        message=message
    )


@router.post("/increment-message", response_model=IncrementMessageResponse)
async def increment_message_count(
    openid: str,
    db: Session = Depends(get_db)
):
    """
    增加用户消息计数
    
    在发送消息前调用，用于计数
    """
    user = db.query(User).filter(User.wx_openid == openid).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    user_plan = user.user_plan or 'FREE'
    trial_limit = get_trial_limit(user_plan)
    
    # 会员无限制
    if trial_limit == -1:
        user.daily_message_count = (user.daily_message_count or 0) + 1
        db.commit()
        return IncrementMessageResponse(
            success=True,
            used_count=user.daily_message_count,
            remaining=-1,
            message="会员无限消息"
        )
    
    # 检查限制
    used_count = user.daily_message_count or 0
    if used_count >= trial_limit:
        return IncrementMessageResponse(
            success=False,
            used_count=used_count,
            remaining=0,
            message="免费试用已用完"
        )
    
    # 增加计数
    user.daily_message_count = used_count + 1
    db.commit()
    
    remaining = trial_limit - user.daily_message_count
    
    return IncrementMessageResponse(
        success=True,
        used_count=user.daily_message_count,
        remaining=remaining,
        message=f"剩余 {remaining} 次免费试用"
    )


@router.post("/upgrade-plan", response_model=UpgradePlanResponse)
async def upgrade_plan(
    request: UpgradePlanRequest,
    openid: str,
    db: Session = Depends(get_db)
):
    """
    通过兑换码升级会员
    
    iOS 合规方案：不直接支付，使用兑换码升级
    """
    user = db.query(User).filter(User.wx_openid == openid).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="用户不存在"
        )
    
    code = request.redemption_code.upper().strip()
    
    # 验证兑换码
    if code not in VALID_REDEMPTION_CODES:
        return UpgradePlanResponse(
            success=False,
            message="兑换码无效或已过期"
        )
    
    new_plan, days = VALID_REDEMPTION_CODES[code]
    
    # 检查是否已经是更高级别
    if user.user_plan == 'LIFETIME':
        return UpgradePlanResponse(
            success=False,
            message="您已是终身会员，无需升级"
        )
    
    # 升级会员
    user.user_plan = new_plan
    db.commit()
    
    logger.info(f"用户 {user.id} 升级到 {new_plan} (兑换码: {code})")
    
    return UpgradePlanResponse(
        success=True,
        new_plan=new_plan,
        message=f"🎉 升级成功！您已成为 {new_plan} 会员"
    )
