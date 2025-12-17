# -*- coding: utf-8 -*-
"""
Authentication Endpoints Tests
测试认证相关的 API 端点
"""

import pytest
from fastapi import status


class TestRegisterEndpoint:
    """用户注册端点测试"""
    
    def test_register_success(self, client, test_user_data):
        """测试注册成功"""
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data
        assert data["user"]["username"] == test_user_data["username"]
        assert data["user"]["email"] == test_user_data["email"]
        assert data["user"]["is_active"] is True
    
    def test_register_duplicate_username(self, client, test_user_data):
        """测试注册重复用户名"""
        # 第一次注册
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # 第二次注册相同用户名
        duplicate_data = test_user_data.copy()
        duplicate_data["email"] = "another@example.com"
        response = client.post("/api/v1/auth/register", json=duplicate_data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "用户名" in response.json()["error"] and "已存在" in response.json()["error"]
    
    def test_register_duplicate_email(self, client, test_user_data):
        """测试注册重复邮箱"""
        # 第一次注册
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # 第二次注册相同邮箱
        duplicate_data = test_user_data.copy()
        duplicate_data["username"] = "anotheruser"
        response = client.post("/api/v1/auth/register", json=duplicate_data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "邮箱" in response.json()["error"] and "已被注册" in response.json()["error"]
    
    def test_register_weak_password(self, client, test_user_data):
        """测试弱密码被拒绝"""
        weak_data = test_user_data.copy()
        weak_data["password"] = "weak"  # 太短且无大写字母数字
        
        response = client.post("/api/v1/auth/register", json=weak_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_register_invalid_email(self, client, test_user_data):
        """测试无效邮箱"""
        invalid_data = test_user_data.copy()
        invalid_data["email"] = "invalid-email"
        
        response = client.post("/api/v1/auth/register", json=invalid_data)
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestLoginEndpoint:
    """用户登录端点测试"""
    
    def test_login_success(self, client, test_user_data):
        """测试登录成功"""
        # 先注册用户
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # 登录
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        response = client.post("/api/v1/auth/login", data=login_data)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "user" in data
        assert data["user"]["username"] == test_user_data["username"]
    
    def test_login_wrong_password(self, client, test_user_data):
        """测试错误密码"""
        # 先注册用户
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # 使用错误密码登录
        login_data = {
            "username": test_user_data["username"],
            "password": "WrongPassword123"
        }
        response = client.post("/api/v1/auth/login", data=login_data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "用户名或密码错误" in response.json()["error"]
    
    def test_login_nonexistent_user(self, client):
        """测试不存在的用户"""
        login_data = {
            "username": "nonexistent",
            "password": "Test1234"
        }
        response = client.post("/api/v1/auth/login", data=login_data)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestGetCurrentUserEndpoint:
    """获取当前用户端点测试"""
    
    def test_get_current_user_success(self, client, test_user_data):
        """测试获取当前用户成功"""
        # 注册并登录获取 Token
        register_response = client.post("/api/v1/auth/register", json=test_user_data)
        access_token = register_response.json()["access_token"]
        
        # 使用 Token 获取用户信息
        headers = {"Authorization": f"Bearer {access_token}"}
        response = client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["username"] == test_user_data["username"]
        assert data["email"] == test_user_data["email"]
        assert data["is_active"] is True
    
    def test_get_current_user_no_token(self, client):
        """测试无 Token"""
        response = client.get("/api/v1/auth/me")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_get_current_user_invalid_token(self, client):
        """测试无效 Token"""
        headers = {"Authorization": "Bearer invalid.token.here"}
        response = client.get("/api/v1/auth/me", headers=headers)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestLogoutEndpoint:
    """登出端点测试"""
    
    def test_logout_success(self, client, test_user_data):
        """测试登出成功"""
        # 注册并登录
        register_response = client.post("/api/v1/auth/register", json=test_user_data)
        access_token = register_response.json()["access_token"]
        
        # 登出
        headers = {"Authorization": f"Bearer {access_token}"}
        response = client.post("/api/v1/auth/logout", headers=headers)
        
        assert response.status_code == status.HTTP_200_OK
        assert "登出成功" in response.json()["message"]
    
    def test_logout_no_token(self, client):
        """测试无 Token 登出"""
        response = client.post("/api/v1/auth/logout")
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
