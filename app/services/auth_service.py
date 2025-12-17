# -*- coding: utf-8 -*-
"""
Authentication Service
认证服务层 - 处理用户注册、登录和 JWT Token 管理
"""

from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.models.user import User
from app.core.config import settings


# 密码加密上下文 (bcrypt)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    """认证服务"""
    
    @staticmethod
    def hash_password(password: str) -> str:
        """
        使用 bcrypt 加密密码
        
        Args:
            password: 明文密码
            
        Returns:
            加密后的密码哈希
        """
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        验证密码
        
        Args:
            plain_password: 明文密码
            hashed_password: 密码哈希
            
        Returns:
            密码是否匹配
        """
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """
        创建 JWT Access Token
        
        Args:
            data: 要编码的数据 (通常包含 user_id)
            expires_delta: 过期时间增量,默认 24 小时
            
        Returns:
            JWT Token 字符串
        """
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(hours=settings.ACCESS_TOKEN_EXPIRE_HOURS)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> Optional[dict]:
        """
        验证 JWT Token
        
        Args:
            token: JWT Token 字符串
            
        Returns:
            解码后的数据,验证失败返回 None
        """
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            return payload
        except JWTError:
            return None
    
    @staticmethod
    def register_user(db: Session, username: str, email: str, password: str) -> User:
        """
        注册新用户
        
        Args:
            db: 数据库会话
            username: 用户名
            email: 邮箱
            password: 明文密码
            
        Returns:
            创建的用户对象
            
        Raises:
            ValueError: 用户名或邮箱已存在
        """
        # 检查用户名是否已存在
        existing_user = db.query(User).filter(User.username == username).first()
        if existing_user:
            raise ValueError(f"用户名 '{username}' 已存在")
        
        # 检查邮箱是否已存在
        existing_email = db.query(User).filter(User.email == email).first()
        if existing_email:
            raise ValueError(f"邮箱 '{email}' 已被注册")
        
        # 创建新用户
        hashed_password = AuthService.hash_password(password)
        new_user = User(
            username=username,
            email=email,
            hashed_password=hashed_password
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        
        return new_user
    
    @staticmethod
    def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
        """
        验证用户登录
        
        Args:
            db: 数据库会话
            username: 用户名
            password: 明文密码
            
        Returns:
            验证成功返回用户对象,失败返回 None
        """
        user = db.query(User).filter(User.username == username).first()
        
        if not user:
            return None
        
        if not AuthService.verify_password(password, user.hashed_password):
            return None
        
        if not user.is_active:
            return None
        
        return user
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
        """
        根据 ID 获取用户
        
        Args:
            db: 数据库会话
            user_id: 用户 ID
            
        Returns:
            用户对象,不存在返回 None
        """
        return db.query(User).filter(User.id == user_id).first()


# 全局服务实例
auth_service = AuthService()
