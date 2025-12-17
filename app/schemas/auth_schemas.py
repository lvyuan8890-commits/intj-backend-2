# -*- coding: utf-8 -*-
"""
Authentication Schemas
认证相关的 Pydantic 模型
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
from datetime import datetime


class UserRegisterRequest(BaseModel):
    """用户注册请求"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱地址")
    password: str = Field(..., min_length=8, description="密码 (最少8位, 包含大写字母和数字)")

    @field_validator('password')
    @classmethod
    def password_strength(cls, v: str) -> str:
        """密码强度验证"""
        if len(v) < 8:
            raise ValueError('密码至少需要8位')
        if not any(c.isupper() for c in v):
            raise ValueError('密码必须包含至少一个大写字母')
        if not any(c.isdigit() for c in v):
            raise ValueError('密码必须包含至少一个数字')
        return v


class UserResponse(BaseModel):
    """用户响应"""
    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """Token 响应 (注册时)"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class LoginResponse(BaseModel):
    """登录响应"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ========== Phase 3: 刷新 Token 相关 ==========

class RefreshTokenRequest(BaseModel):
    """刷新 Token 请求"""
    refresh_token: str = Field(..., description="刷新 Token")


class RefreshTokenResponse(BaseModel):
    """刷新 Token 响应"""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = Field(..., description="过期时间 (秒)")


# ========== Phase 4: 密码重置相关 ==========

class PasswordResetRequest(BaseModel):
    """密码重置请求 (忘记密码)"""
    email: EmailStr = Field(..., description="注册邮箱")


class PasswordResetConfirm(BaseModel):
    """密码重置确认"""
    token: str = Field(..., min_length=6, max_length=6, description="6位验证码")
    new_password: str = Field(..., min_length=8, description="新密码 (最少8位, 包含大写字母和数字)")

    @field_validator('new_password')
    @classmethod
    def password_strength(cls, v: str) -> str:
        """密码强度验证"""
        if len(v) < 8:
            raise ValueError('密码至少需要8位')
        if not any(c.isupper() for c in v):
            raise ValueError('密码必须包含至少一个大写字母')
        if not any(c.isdigit() for c in v):
            raise ValueError('密码必须包含至少一个数字')
        return v
