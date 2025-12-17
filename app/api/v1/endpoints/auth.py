# -*- coding: utf-8 -*-
"""
Authentication Router
认证相关的 API 端点 - 注册、登录、获取当前用户、微信登录
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel
import httpx
import logging

from app.core.database import get_db
from app.core.config import settings
from app.services.auth_service import auth_service
from app.dependencies.auth_deps import get_current_user
from app.models.user import User
from app.schemas.auth_schemas import (
    UserRegisterRequest,
    UserResponse,
    TokenResponse,
    LoginResponse
)

logger = logging.getLogger(__name__)


# 微信登录请求模型
class WxLoginRequest(BaseModel):
    code: str


# 微信登录响应模型
class WxLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    openid: str
    is_new_user: bool


router = APIRouter()


# ========== API 端点 ==========

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    用户注册
    
    Args:
        request: 注册请求 (用户名、邮箱、密码)
        db: 数据库会话
        
    Returns:
        Token 和用户信息
        
    Raises:
        HTTPException: 用户名或邮箱已存在
    """
    try:
        # 注册用户
        user = auth_service.register_user(
            db=db,
            username=request.username,
            email=request.email,
            password=request.password
        )
        
        # 生成 Token
        access_token = auth_service.create_access_token(data={"sub": str(user.id)})
        
        return TokenResponse(
            access_token=access_token,
            user=UserResponse.from_orm(user)
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/login", response_model=LoginResponse)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    用户登录
    
    Args:
        form_data: OAuth2 密码表单 (username, password)
        db: 数据库会话
        
    Returns:
        Token 和用户信息
        
    Raises:
        HTTPException: 用户名或密码错误
    """
    # 验证用户
    user = auth_service.authenticate_user(
        db=db,
        username=form_data.username,
        password=form_data.password
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 生成 Token
    access_token = auth_service.create_access_token(data={"sub": str(user.id)})
    
    return LoginResponse(
        access_token=access_token,
        user=UserResponse.from_orm(user)
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    获取当前用户信息
    
    需要在 Header 中提供有效的 JWT Token:
    Authorization: Bearer <token>
    
    Args:
        current_user: 当前用户 (由依赖项自动注入)
        
    Returns:
        当前用户信息
    """
    return UserResponse.from_orm(current_user)


@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user)
):
    """
    用户登出
    
    注意: JWT 是无状态的,服务端无法主动使 Token 失效
    客户端应删除本地存储的 Token
    
    Args:
        current_user: 当前用户
        
    Returns:
        登出成功消息
    """
    return {
        "message": "登出成功",
        "detail": "请删除客户端存储的 Token"
    }


@router.post("/wx-login", response_model=WxLoginResponse)
async def wx_login(
    request: WxLoginRequest,
    db: Session = Depends(get_db)
):
    """
    微信小程序登录
    
    通过微信 code 换取 openid，然后查找或创建用户
    
    Args:
        request: 包含微信登录 code
        db: 数据库会话
        
    Returns:
        JWT Token 和用户信息
    """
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
        async with httpx.AsyncClient() as client:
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
        # 创建新用户（微信用户不需要密码和邮箱）
        import uuid
        unique_suffix = uuid.uuid4().hex[:8]
        user = User(
            username=f"wx_{unique_suffix}",
            email=f"wx_{unique_suffix}@weixin.user",
            hashed_password="",  # 微信用户不需要密码
            wx_openid=openid,
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        is_new_user = True
        logger.info(f"新微信用户创建: {user.id}")
    else:
        logger.info(f"微信用户登录: {user.id}")
    
    # 生成 JWT Token
    access_token = auth_service.create_access_token(data={"sub": str(user.id)})
    
    return WxLoginResponse(
        access_token=access_token,
        user_id=user.id,
        openid=openid,
        is_new_user=is_new_user
    )

