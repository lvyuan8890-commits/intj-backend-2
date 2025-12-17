# -*- coding: utf-8 -*-
"""
INTJ Service Tests
测试 INTJ 服务层功能
"""

import pytest
from app.services.intj_service import INTJService


class TestINTJService:
    """INTJ 服务测试"""
    
    @pytest.fixture
    def service(self):
        """创建服务实例"""
        return INTJService()
    
    @pytest.mark.asyncio
    async def test_start_training(self, service):
        """测试开始训练"""
        result = await service.start_training("test_user_1")
        
        assert result["user_id"] == "test_user_1"
        assert result["step"] == "DIAGNOSIS"
        assert "问题 1" in result["message"]
        assert result["session_id"] == "test_user_1"
    
    @pytest.mark.asyncio
    async def test_process_message(self, service):
        """测试处理消息"""
        # 先开始训练
        await service.start_training("test_user_2")
        
        # 回答第一个问题
        result = await service.process_message(
            user_id="test_user_2",
            message="我倾向于理解背后的原理"
        )
        
        assert result["user_id"] == "test_user_2"
        assert result["text"] is not None
        assert result["step"] in ["DIAGNOSIS", "SUMMARY"]
    
    @pytest.mark.asyncio
    async def test_get_session_info(self, service):
        """测试获取会话信息"""
        # 先开始训练
        await service.start_training("test_user_3")
        
        # 获取会话信息
        info = await service.get_session_info("test_user_3")
        
        assert info["user_id"] == "test_user_3"
        assert info["step"] == "DIAGNOSIS"
        assert info["diagnosis_count"] >= 0
    
    @pytest.mark.asyncio
    async def test_get_history(self, service):
        """测试获取历史记录"""
        # 先开始训练
        await service.start_training("test_user_4")
        await service.process_message("test_user_4", "测试消息")
        
        # 获取历史
        history = await service.get_history("test_user_4")
        
        assert isinstance(history, list)
        assert len(history) > 0
    
    @pytest.mark.asyncio
    async def test_reset_session(self, service):
        """测试重置会话"""
        # 先开始训练
        await service.start_training("test_user_5")
        
        # 重置会话
        result = await service.reset_session("test_user_5")
        
        assert result["user_id"] == "test_user_5"
        assert result["status"] == "success"
    
    def test_clean_text_for_tts(self, service):
        """测试 TTS 文本清理"""
        text = "**重点**: 这是一个测试\n1. 第一点\n2. 第二点"
        cleaned = service.clean_text_for_tts(text)
        
        assert "**" not in cleaned
        assert "1." not in cleaned
        assert "," in cleaned  # 换行应该被替换为逗号


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
