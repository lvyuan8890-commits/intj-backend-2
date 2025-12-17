# -*- coding: utf-8 -*-
"""
Authentication Dependencies
认证依赖项 - 用于保护需要认证的 API 端点
"""

from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.auth_service import auth_service
from app.models.user import User


# OAuth2 密码流 (Token URL 指向登录端点)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    验证 JWT Token 并返回当前用户
    
    Args:
        token: JWT Token (从 Authorization Header 自动提取)
        db: 数据库会话
        
    Returns:
        当前用户对象
        
    Raises:
        HTTPException: Token 无效或用户不存在
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # 验证 Token
    payload = auth_service.verify_token(token)
    if payload is None:
        raise credentials_exception
    
    # 从 payload 中提取 user_id
    user_id: int = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    
    # 从数据库获取用户
    user = auth_service.get_user_by_id(db, user_id=int(user_id))
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户账户已被禁用"
        )
    
    return user


# 可选认证方案
oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


async def get_current_user_optional(
    token: str = Depends(oauth2_scheme_optional),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    可选认证 - 不强制要求登录
    
    如果提供了有效 Token，返回用户；否则返回 None
    """
    if not token:
        return None
    
    payload = auth_service.verify_token(token)
    if payload is None:
        return None
    
    user_id = payload.get("sub")
    if user_id is None:
        return None
    
    user = auth_service.get_user_by_id(db, user_id=int(user_id))
    if user is None or not user.is_active:
        return None
    
    return user
