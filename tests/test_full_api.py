# -*- coding: utf-8 -*-
"""
INTJ 认知导师 - 全链路 API 自动化测试
测试认证、对话、INTJ训练、战略模拟等核心功能
"""

import requests
import json
import time
import random
import string

BASE_URL = "http://localhost:8000/api/v1"

# 生成随机用户名避免冲突
def random_string(length=8):
    return ''.join(random.choices(string.ascii_lowercase, k=length))

class APITester:
    def __init__(self):
        self.token = None
        self.user_id = None
        self.conversation_id = None
        self.username = f"test_{random_string()}"
        self.email = f"{self.username}@test.com"
        self.password = "TestPass123!"
        
    def log(self, emoji, message):
        print(f"{emoji} {message}")
        
    def test_register(self):
        """测试用户注册"""
        self.log("🔐", f"注册新用户: {self.username}")
        
        response = requests.post(f"{BASE_URL}/auth/register", json={
            "username": self.username,
            "email": self.email,
            "password": self.password
        })
        
        if response.status_code in [200, 201]:  # Accept both 200 OK and 201 Created
            data = response.json()
            self.user_id = data.get("id")
            self.token = data.get("access_token")  # Registration returns token
            self.log("✅", f"注册成功! User ID: {self.user_id}")
            return True
        else:
            self.log("❌", f"注册失败: {response.status_code} - {response.text}")
            return False
            
    def test_login(self):
        """测试用户登录"""
        self.log("🔑", "登录获取 Token...")
        
        response = requests.post(f"{BASE_URL}/auth/login", data={
            "username": self.username,
            "password": self.password
        })
        
        if response.status_code == 200:
            data = response.json()
            self.token = data.get("access_token")
            self.log("✅", f"登录成功! Token: {self.token[:20]}...")
            return True
        else:
            self.log("❌", f"登录失败: {response.status_code} - {response.text}")
            return False
            
    def get_headers(self):
        """获取认证头"""
        return {"Authorization": f"Bearer {self.token}"}
        
    def test_get_current_user(self):
        """测试获取当前用户信息"""
        self.log("👤", "获取当前用户信息...")
        
        response = requests.get(f"{BASE_URL}/auth/me", headers=self.get_headers())
        
        if response.status_code == 200:
            data = response.json()
            self.log("✅", f"用户信息: {data.get('username')} ({data.get('email')})")
            return True
        else:
            self.log("❌", f"获取用户失败: {response.status_code}")
            return False
            
    def test_create_conversation(self):
        """测试创建对话"""
        self.log("💬", "创建新对话...")
        
        response = requests.post(f"{BASE_URL}/conversations/", 
            headers=self.get_headers(),
            json={"title": "测试对话 - INTJ训练"}
        )
        
        if response.status_code == 200:
            data = response.json()
            self.conversation_id = data.get("id")
            self.log("✅", f"对话创建成功! ID: {self.conversation_id}")
            return True
        else:
            self.log("❌", f"创建对话失败: {response.status_code} - {response.text}")
            return False
            
    def test_add_message(self):
        """测试添加消息"""
        self.log("📝", "添加测试消息...")
        
        response = requests.post(
            f"{BASE_URL}/conversations/{self.conversation_id}/messages",
            headers=self.get_headers(),
            json={
                "role": "user",
                "content": "我最近在工作中遇到了一些困难，不知道该如何决策。"
            }
        )
        
        if response.status_code == 200:
            self.log("✅", "消息添加成功!")
            return True
        else:
            self.log("❌", f"添加消息失败: {response.status_code} - {response.text}")
            return False
            
    def test_list_conversations(self):
        """测试获取对话列表"""
        self.log("📋", "获取对话列表...")
        
        response = requests.get(f"{BASE_URL}/conversations/", headers=self.get_headers())
        
        if response.status_code == 200:
            data = response.json()
            self.log("✅", f"对话列表: {len(data)} 个对话")
            return True
        else:
            self.log("❌", f"获取对话列表失败: {response.status_code}")
            return False
            
    def test_intj_start_training(self):
        """测试 INTJ 训练开始"""
        self.log("🧠", "开始 INTJ 思维训练...")
        
        response = requests.post(
            f"{BASE_URL}/intj/train/start",
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            data = response.json()
            self.log("✅", f"训练开始! 阶段: {data.get('step')}")
            self.log("💡", f"AI欢迎语: {data.get('text', '')[:100]}...")
            return True
        else:
            self.log("❌", f"开始训练失败: {response.status_code} - {response.text}")
            return False
            
    def test_intj_chat(self):
        """测试 INTJ 对话"""
        self.log("💭", "发送消息到 INTJ...")
        
        response = requests.post(
            f"{BASE_URL}/intj/chat",
            headers=self.get_headers(),
            json={"message": "我不确定是否应该换一份工作，感觉很焦虑。"}
        )
        
        if response.status_code == 200:
            data = response.json()
            self.log("✅", f"INTJ 回复成功!")
            self.log("🎯", f"分析: {data.get('analysis', {})}")
            self.log("💬", f"回复: {data.get('text', '')[:150]}...")
            return True
        else:
            self.log("❌", f"INTJ 对话失败: {response.status_code} - {response.text}")
            return False
            
    def test_generate_analysis(self):
        """测试生成认知分析报告"""
        self.log("📊", "生成认知分析报告...")
        
        response = requests.post(
            f"{BASE_URL}/training/analysis/generate",
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            data = response.json()
            self.log("✅", "分析报告生成成功!")
            self.log("📈", f"情绪状态: {data.get('emotional_state')}")
            self.log("⚠️", f"风险等级: {data.get('risk_level')}")
            self.log("🎯", f"维度分数: {data.get('dimension_scores')}")
            return True
        else:
            self.log("❌", f"生成分析失败: {response.status_code} - {response.text}")
            return False
            
    def test_generate_scenario(self):
        """测试生成战略场景"""
        self.log("⚔️", "生成战略决策场景...")
        
        response = requests.post(
            f"{BASE_URL}/training/scenario/generate",
            headers=self.get_headers()
        )
        
        if response.status_code == 200:
            data = response.json()
            self.log("✅", "战略场景生成成功!")
            self.log("📋", f"场景: {data.get('title')}")
            self.log("🎲", f"选项数: {len(data.get('options', []))}")
            return True
        else:
            self.log("❌", f"生成场景失败: {response.status_code} - {response.text}")
            return False
            
    def test_delete_conversation(self):
        """测试删除对话 (软删除)"""
        self.log("🗑️", f"删除对话 ID: {self.conversation_id}...")
        
        response = requests.delete(
            f"{BASE_URL}/conversations/{self.conversation_id}",
            headers=self.get_headers()
        )
        
        if response.status_code == 204:
            self.log("✅", "对话删除成功 (软删除)!")
            return True
        else:
            self.log("❌", f"删除对话失败: {response.status_code} - {response.text}")
            return False
            
    def run_all_tests(self):
        """运行所有测试"""
        print("\n" + "="*60)
        print("🚀 INTJ 认知导师 - 全链路 API 测试")
        print("="*60 + "\n")
        
        tests = [
            ("用户注册", self.test_register),
            ("用户登录", self.test_login),
            ("获取当前用户", self.test_get_current_user),
            ("创建对话", self.test_create_conversation),
            ("添加消息", self.test_add_message),
            ("获取对话列表", self.test_list_conversations),
            ("INTJ 开始训练", self.test_intj_start_training),
            ("INTJ 对话", self.test_intj_chat),
            ("生成认知分析", self.test_generate_analysis),
            ("生成战略场景", self.test_generate_scenario),
            ("删除对话", self.test_delete_conversation),
        ]
        
        passed = 0
        failed = 0
        
        for name, test_func in tests:
            print(f"\n--- 测试: {name} ---")
            try:
                if test_func():
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                self.log("💥", f"异常: {e}")
                failed += 1
            time.sleep(0.5)  # 避免请求过快
            
        print("\n" + "="*60)
        print(f"📊 测试结果: {passed} 通过 / {failed} 失败")
        print("="*60 + "\n")
        
        return failed == 0

if __name__ == "__main__":
    tester = APITester()
    success = tester.run_all_tests()
    exit(0 if success else 1)
