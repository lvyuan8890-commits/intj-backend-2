"""
测试 GLM-Realtime WebSocket 连接
"""

import asyncio
import json
import time
import jwt


# 智谱 API Key
API_KEY = "0d5ee3799aad416a831bed8783931c95.sbRA4MZa0abOrF4Y"
WSS_URL = "wss://open.bigmodel.cn/api/paas/v4/realtime"


def generate_jwt_token(api_key: str) -> str:
    """生成 JWT Token"""
    parts = api_key.split(".")
    api_key_id = parts[0]
    api_secret = parts[1]
    
    now = int(time.time())
    exp = now + 3600  # 1小时过期
    
    # JWT Header (智谱要求的格式)
    header = {
        "alg": "HS256",
        "sign_type": "SIGN"
    }
    
    # JWT Payload
    payload = {
        "api_key": api_key_id,
        "exp": exp,
        "timestamp": now * 1000
    }
    
    return jwt.encode(payload, api_secret, algorithm="HS256", headers=header)


async def test_glm_connection():
    """测试 GLM-Realtime WebSocket 连接"""
    import websockets
    
    print("=" * 50)
    print("GLM-Realtime API 连接测试")
    print("=" * 50)
    
    # 生成 Token
    token = generate_jwt_token(API_KEY)
    print(f"✅ JWT Token 生成成功: {token[:20]}...")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        print(f"\n🔗 连接到: {WSS_URL}")
        async with websockets.connect(WSS_URL, additional_headers=headers) as ws:
            print("✅ WebSocket 连接成功!")
            
            # 发送会话配置
            session_config = {
                "type": "session.update",
                "session": {
                    "modalities": ["audio", "text"],
                    "instructions": "你是一个测试助手，请简短回复。",
                    "voice": "male-xiaoming",
                    "input_audio_format": "pcm16",
                    "output_audio_format": "pcm16",
                    "turn_detection": {
                         "type": "server_vad",
                         "threshold": 0.5,
                         "prefix_padding_ms": 200,
                         "silence_duration_ms": 500
                    },
                    "temperature": 0.7
                }
            }
            await ws.send(json.dumps(session_config))
            print("📤 已发送会话配置")
            
            # 等待响应
            response_count = 0
            async for message in ws:
                try:
                    data = json.loads(message)
                    event_type = data.get("type", "")
                    print(f"📥 收到事件: {event_type}")
                    
                    if event_type == "session.created":
                        print("✅ 会话创建成功!")
                        
                    elif event_type == "session.updated":
                        print("✅ 会话配置已更新!")
                        # 成功连接，退出测试
                        break
                        
                    elif event_type == "error":
                        error_msg = data.get("error", {}).get("message", "Unknown")
                        print(f"❌ 错误: {error_msg}")
                        break
                    
                    response_count += 1
                    if response_count > 5:  # 防止无限循环
                        break
                        
                except json.JSONDecodeError:
                    print(f"⚠️ 无法解析消息")
            
            print("\n" + "=" * 50)
            print("🎉 GLM-Realtime API 连接测试完成!")
            print("=" * 50)
            
    except Exception as e:
        print(f"\n❌ 连接失败: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(test_glm_connection())
