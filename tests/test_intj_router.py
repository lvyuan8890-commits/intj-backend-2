# -*- coding: utf-8 -*-
"""
INTJ Router Tests
测试 INTJ API 端点
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestINTJRouter:
    """INTJ 路由测试"""
    
    def test_start_training(self):
        """测试开始训练端点"""
        response = client.post(
            "/api/v1/intj/train/start",
            json={"user_id": "test_api_user_1"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "test_api_user_1"
        assert data["step"] == "DIAGNOSIS"
        assert "message" in data
    
    def test_chat(self):
        """测试对话端点"""
        # 先开始训练
        client.post(
            "/api/v1/intj/train/start",
            json={"user_id": "test_api_user_2"}
        )
        
        # 发送消息
        response = client.post(
            "/api/v1/intj/chat",
            json={
                "user_id": "test_api_user_2",
                "message": "我倾向于理解原理",
                "generate_audio": False
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "test_api_user_2"
        assert "text" in data
    
    def test_get_session(self):
        """测试获取会话端点"""
        # 先开始训练
        client.post(
            "/api/v1/intj/train/start",
            json={"user_id": "test_api_user_3"}
        )
        
        # 获取会话
        response = client.get("/api/v1/intj/session/test_api_user_3")
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "test_api_user_3"
        assert "step" in data
    
    def test_get_voices(self):
        """测试获取语音列表端点"""
        response = client.get("/api/v1/intj/voices")
        
        assert response.status_code == 200
        data = response.json()
        assert "voices" in data
        assert len(data["voices"]) > 0
        assert data["voices"][0]["ShortName"] is not None
    
    def test_get_history(self):
        """测试获取历史端点"""
        # 先开始训练并发送消息
        client.post(
            "/api/v1/intj/train/start",
            json={"user_id": "test_api_user_4"}
        )
        client.post(
            "/api/v1/intj/chat",
            json={
                "user_id": "test_api_user_4",
                "message": "测试消息"
            }
        )
        
        # 获取历史
        response = client.get("/api/v1/intj/history/test_api_user_4")
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "test_api_user_4"
        assert "history" in data
    
    def test_reset_session(self):
        """测试重置会话端点"""
        # 先开始训练
        client.post(
            "/api/v1/intj/train/start",
            json={"user_id": "test_api_user_5"}
        )
        
        # 重置会话
        response = client.delete("/api/v1/intj/session/test_api_user_5")
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "test_api_user_5"
        assert data["status"] == "success"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
