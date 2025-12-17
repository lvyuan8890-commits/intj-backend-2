# -*- coding: utf-8 -*-
"""
Authentication Service Tests
测试认证服务的核心业务逻辑
"""

import pytest
from jose import jwt
from datetime import datetime, timedelta

from app.services.auth_service import auth_service
from app.core.config import settings


class TestPasswordHashing:
    """密码哈希测试"""
    
    def test_hash_password(self):
        """测试密码哈希"""
        password = "Test1234"
        hashed = auth_service.hash_password(password)
        
        assert hashed != password
        assert hashed.startswith("$2b$")  # bcrypt hash format
    
    def test_verify_password_success(self):
        """测试密码验证成功"""
        password = "Test1234"
        hashed = auth_service.hash_password(password)
        
        assert auth_service.verify_password(password, hashed) is True
    
    def test_verify_password_failure(self):
        """测试密码验证失败"""
        password = "Test1234"
        wrong_password = "Wrong1234"
        hashed = auth_service.hash_password(password)
        
        assert auth_service.verify_password(wrong_password, hashed) is False


class TestJWTTokens:
    """JWT Token 测试"""
    
    def test_create_access_token(self):
        """测试创建 Access Token"""
        user_id = "123"
        token = auth_service.create_access_token(data={"sub": user_id})
        
        assert token is not None
        assert isinstance(token, str)
        
        # 解码验证
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        assert payload["sub"] == user_id
        assert "exp" in payload
    
    def test_verify_token_valid(self):
        """测试验证有效 Token"""
        user_id = "123"
        token = auth_service.create_access_token(data={"sub": user_id})
        
        payload = auth_service.verify_token(token)
        assert payload is not None
        assert payload["sub"] == user_id
    
    def test_verify_token_expired(self):
        """测试验证过期 Token"""
        user_id = "123"
        # 创建已过期的 Token
        token = auth_service.create_access_token(
            data={"sub": user_id},
            expires_delta=timedelta(seconds=-1)
        )
        
        payload = auth_service.verify_token(token)
        assert payload is None
    
    def test_verify_token_invalid(self):
        """测试验证无效 Token"""
        invalid_token = "invalid.token.here"
        
        payload = auth_service.verify_token(invalid_token)
        assert payload is None


class TestUserRegistration:
    """用户注册测试"""
    
    def test_register_user_success(self, db_session):
        """测试用户注册成功"""
        user = auth_service.register_user(
            db=db_session,
            username="testuser",
            email="test@example.com",
            password="Test1234"
        )
        
        assert user.id is not None
        assert user.username == "testuser"
        assert user.email == "test@example.com"
        assert user.is_active is True
        assert user.hashed_password != "Test1234"
    
    def test_register_duplicate_username(self, db_session):
        """测试注册重复用户名"""
        auth_service.register_user(
            db=db_session,
            username="testuser",
            email="test1@example.com",
            password="Test1234"
        )

        with pytest.raises(ValueError, match="用户名.*已存在"):
            auth_service.register_user(
                db=db_session,
                username="testuser",
                email="test2@example.com",
                password="Test1234"
            )
    
    def test_register_duplicate_email(self, db_session):
        """测试注册重复邮箱"""
        auth_service.register_user(
            db=db_session,
            username="testuser1",
            email="test@example.com",
            password="Test1234"
        )

        with pytest.raises(ValueError, match="邮箱.*已被注册"):
            auth_service.register_user(
                db=db_session,
                username="testuser2",
                email="test@example.com",
                password="Test1234"
            )


class TestUserAuthentication:
    """用户认证测试"""
    
    def test_authenticate_user_success(self, db_session):
        """测试用户认证成功"""
        # 先注册用户
        auth_service.register_user(
            db=db_session,
            username="testuser",
            email="test@example.com",
            password="Test1234"
        )
        
        # 认证用户
        user = auth_service.authenticate_user(
            db=db_session,
            username="testuser",
            password="Test1234"
        )
        
        assert user is not None
        assert user.username == "testuser"
    
    def test_authenticate_user_wrong_password(self, db_session):
        """测试错误密码"""
        # 先注册用户
        auth_service.register_user(
            db=db_session,
            username="testuser",
            email="test@example.com",
            password="Test1234"
        )
        
        # 使用错误密码认证
        user = auth_service.authenticate_user(
            db=db_session,
            username="testuser",
            password="Wrong1234"
        )
        
        assert user is None
    
    def test_authenticate_user_not_exists(self, db_session):
        """测试不存在的用户"""
        user = auth_service.authenticate_user(
            db=db_session,
            username="nonexistent",
            password="Test1234"
        )
        
        assert user is None
    
    def test_authenticate_inactive_user(self, db_session):
        """测试禁用用户"""
        # 注册用户
        user = auth_service.register_user(
            db=db_session,
            username="testuser",
            email="test@example.com",
            password="Test1234"
        )
        
        # 禁用用户
        user.is_active = False
        db_session.commit()
        
        # 尝试认证
        result = auth_service.authenticate_user(
            db=db_session,
            username="testuser",
            password="Test1234"
        )
        
        assert result is None
