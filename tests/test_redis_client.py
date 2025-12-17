# -*- coding: utf-8 -*-
"""
Redis Client Tests
测试 Redis 客户端的缓存功能
"""

import pytest
from app.core.redis_client import RedisClient


class TestRedisClient:
    """Redis 客户端测试"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """每个测试前清空缓存"""
        self.client = RedisClient()
        self.client.clear_all()
        yield
        self.client.clear_all()

    def test_save_and_get_session(self):
        """测试保存和获取会话"""
        user_id = "test_user_123"
        session_data = {
            "current_step": "GOAL_SETTING",
            "goals": ["学习 Python", "健身"],
            "message_count": 5
        }

        # 保存会话
        result = self.client.save_session(user_id, session_data, expire=60)
        assert result is True

        # 获取会话
        retrieved_data = self.client.get_session(user_id)
        assert retrieved_data is not None
        assert retrieved_data["current_step"] == "GOAL_SETTING"
        assert retrieved_data["goals"] == ["学习 Python", "健身"]
        assert retrieved_data["message_count"] == 5

    def test_get_nonexistent_session(self):
        """测试获取不存在的会话"""
        user_id = "nonexistent_user"
        data = self.client.get_session(user_id)
        assert data is None

    def test_delete_session(self):
        """测试删除会话"""
        user_id = "test_user_456"
        session_data = {"step": "COMPLETED"}

        # 保存会话
        self.client.save_session(user_id, session_data)
        assert self.client.get_session(user_id) is not None

        # 删除会话
        result = self.client.delete_session(user_id)
        assert result is True

        # 验证已删除
        assert self.client.get_session(user_id) is None

    def test_overwrite_session(self):
        """测试覆盖已存在的会话"""
        user_id = "test_user_789"

        # 第一次保存
        data1 = {"step": "GOAL_SETTING"}
        self.client.save_session(user_id, data1)

        # 覆盖保存
        data2 = {"step": "ACTION_PLANNING", "updated": True}
        self.client.save_session(user_id, data2)

        # 验证数据已更新
        retrieved = self.client.get_session(user_id)
        assert retrieved["step"] == "ACTION_PLANNING"
        assert retrieved["updated"] is True

    def test_multiple_users_isolation(self):
        """测试多用户会话隔离"""
        user1 = "user_001"
        user2 = "user_002"

        data1 = {"name": "Alice", "step": "GOAL_SETTING"}
        data2 = {"name": "Bob", "step": "COMPLETED"}

        self.client.save_session(user1, data1)
        self.client.save_session(user2, data2)

        # 验证隔离
        retrieved1 = self.client.get_session(user1)
        retrieved2 = self.client.get_session(user2)

        assert retrieved1["name"] == "Alice"
        assert retrieved2["name"] == "Bob"
        assert retrieved1["step"] != retrieved2["step"]

    def test_clear_all_sessions(self):
        """测试清空所有会话"""
        # 创建多个会话
        self.client.save_session("user1", {"data": "test1"})
        self.client.save_session("user2", {"data": "test2"})
        self.client.save_session("user3", {"data": "test3"})

        # 清空所有
        result = self.client.clear_all()
        assert result is True

        # 验证所有会话已清空
        assert self.client.get_session("user1") is None
        assert self.client.get_session("user2") is None
        assert self.client.get_session("user3") is None

    def test_health_check(self):
        """测试健康检查"""
        health = self.client.health_check()

        assert "status" in health
        assert "backend" in health

        # 状态应该是 healthy (Redis) 或 degraded (memory)
        assert health["status"] in ["healthy", "degraded"]
        assert health["backend"] in ["redis", "memory"]

    def test_complex_nested_data(self):
        """测试复杂嵌套数据结构"""
        user_id = "complex_user"
        complex_data = {
            "user_info": {
                "name": "张三",
                "age": 25
            },
            "training": {
                "goals": ["目标1", "目标2"],
                "scores": {
                    "clarity": 8,
                    "realism": 7
                }
            },
            "messages": [
                {"role": "user", "content": "你好"},
                {"role": "assistant", "content": "您好！"}
            ]
        }

        # 保存复杂数据
        self.client.save_session(user_id, complex_data)

        # 获取并验证
        retrieved = self.client.get_session(user_id)
        assert retrieved["user_info"]["name"] == "张三"
        assert retrieved["training"]["scores"]["clarity"] == 8
        assert len(retrieved["messages"]) == 2
        assert retrieved["messages"][0]["role"] == "user"

    def test_unicode_support(self):
        """测试 Unicode 字符支持"""
        user_id = "unicode_user"
        unicode_data = {
            "message": "你好世界！こんにちは！안녕하세요！",
            "emoji": "😀🎉✅",
            "special": "©®™"
        }

        self.client.save_session(user_id, unicode_data)
        retrieved = self.client.get_session(user_id)

        assert retrieved["message"] == "你好世界！こんにちは！안녕하세요！"
        assert retrieved["emoji"] == "😀🎉✅"
        assert retrieved["special"] == "©®™"
