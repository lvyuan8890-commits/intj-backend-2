# -*- coding: utf-8 -*-
"""
对话功能验证脚本
快速验证后端对话 API 是否正常工作
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_health():
    """测试健康检查端点"""
    print("=" * 50)
    print("1. 测试健康检查端点")
    r = requests.get(f"{BASE_URL}/health")
    if r.status_code == 200:
        print(f"   ✅ 状态: {r.json()}")
        return True
    else:
        print(f"   ❌ 失败: {r.status_code}")
        return False

def test_chat_api():
    """测试对话 API"""
    print("=" * 50)
    print("2. 测试对话 API /api/v1/intj/chat")
    
    test_messages = [
        "你好",
        "我最近工作压力很大",
        "我总觉得自己做什么都不对"
    ]
    
    for msg in test_messages:
        print(f"\n   用户: {msg}")
        r = requests.post(
            f"{BASE_URL}/api/v1/intj/chat",
            json={"message": msg}
        )
        if r.status_code == 200:
            data = r.json()
            ai_text = data.get("text", "")[:200]  # 截取前200字符
            print(f"   AI: {ai_text}...")
            print(f"   分析: {data.get('analysis', {})}")
        else:
            print(f"   ❌ 失败: {r.status_code} - {r.text}")
            return False
    
    return True

def test_streaming_chat():
    """测试流式对话 API"""
    print("=" * 50)
    print("3. 测试流式对话 API /api/v1/chat/chat")
    
    r = requests.post(
        f"{BASE_URL}/api/v1/chat/chat",
        json={"message": "帮我分析一下当前的形势", "user_id": "test"},
        stream=True
    )
    
    if r.status_code == 200:
        print("   ✅ 流式响应:")
        for line in r.iter_lines():
            if line:
                data = json.loads(line)
                if data.get("type") == "text":
                    print(f"      {data.get('content', '')}", end="")
        print()
        return True
    else:
        print(f"   ❌ 失败: {r.status_code}")
        return False

if __name__ == "__main__":
    print("\n🔍 INTJ 对话功能验证")
    print("=" * 50)
    
    results = {
        "健康检查": test_health(),
        "对话API": test_chat_api(),
        "流式对话": test_streaming_chat()
    }
    
    print("\n" + "=" * 50)
    print("📊 验证结果汇总")
    print("=" * 50)
    
    all_pass = True
    for name, passed in results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"   {name}: {status}")
        if not passed:
            all_pass = False
    
    if all_pass:
        print("\n🎉 所有测试通过！对话功能正常工作。")
    else:
        print("\n⚠️ 部分测试失败，请检查后端服务。")
