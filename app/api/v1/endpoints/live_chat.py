# -*- coding: utf-8 -*-
"""
Live Chat WebSocket 端点
提供实时语音对话功能

支持：
- WebSocket 连接管理
- PCM 16kHz 音频接收
- 语音识别 (STT)
- AI 对话生成
- 语音合成 (TTS)
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import logging
import json
import asyncio
import os
import uuid
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

router = APIRouter()


class AudioBuffer:
    """音频缓冲区管理"""
    
    def __init__(self):
        self.chunks = []
        self.total_bytes = 0
        
    def append(self, data: bytes):
        self.chunks.append(data)
        self.total_bytes += len(data)
        
    def get_all(self) -> bytes:
        return b"".join(self.chunks)
    
    def clear(self):
        self.chunks = []
        self.total_bytes = 0


class LiveChatSession:
    """实时对话会话管理"""
    
    def __init__(self, websocket: WebSocket, session_id: str):
        self.websocket = websocket
        self.session_id = session_id
        self.audio_buffer = AudioBuffer()
        self.is_recording = False
        self.connected = True
        
    async def send_json(self, data: dict):
        """发送 JSON 消息"""
        if self.connected:
            try:
                await self.websocket.send_json(data)
            except Exception as e:
                logger.error(f"[LiveChat] Failed to send message: {e}")
                self.connected = False
                
    async def send_text(self, text: str, msg_type: str = "text"):
        """发送文本消息"""
        await self.send_json({
            "type": msg_type,
            "content": text,
            "timestamp": datetime.now().isoformat()
        })
        
    async def send_audio(self, audio_data: bytes):
        """发送音频数据"""
        if self.connected:
            try:
                await self.websocket.send_bytes(audio_data)
            except Exception as e:
                logger.error(f"[LiveChat] Failed to send audio: {e}")


@router.websocket("/ws/stepaudio")
async def live_chat_websocket(websocket: WebSocket):
    """
    实时语音对话 WebSocket 端点
    
    消息格式:
    - 文本消息: {"type": "text", "content": "..."}
    - 音频结束: {"type": "input_audio_buffer.commit"}
    - 音频数据: 二进制 PCM 16kHz
    """
    session_id = str(uuid.uuid4())[:8]
    session = None
    
    try:
        await websocket.accept()
        session = LiveChatSession(websocket, session_id)
        
        logger.info(f"[LiveChat] Session {session_id} connected")
        await session.send_json({
            "type": "session.created",
            "session_id": session_id,
            "message": "语音对话已连接"
        })
        
        while True:
            # 接收消息
            message = await websocket.receive()
            
            if message["type"] == "websocket.disconnect":
                break
                
            # 处理二进制音频数据
            if "bytes" in message:
                audio_data = message["bytes"]
                session.audio_buffer.append(audio_data)
                session.is_recording = True
                # 只在首次接收时记录
                if session.audio_buffer.total_bytes == len(audio_data):
                    logger.debug(f"[LiveChat] Session {session_id}: Started receiving audio")
                    
            # 处理文本消息
            elif "text" in message:
                try:
                    data = json.loads(message["text"])
                    msg_type = data.get("type", "")
                    
                    if msg_type == "text":
                        # 处理文本输入
                        user_text = data.get("content", "").strip()
                        if user_text:
                            await process_user_input(session, user_text)
                            
                    elif msg_type == "input_audio_buffer.commit":
                        # 音频缓冲区提交 - 开始处理
                        if session.audio_buffer.total_bytes > 0:
                            await process_audio_input(session)
                            session.audio_buffer.clear()
                        session.is_recording = False
                        
                    elif msg_type == "ping":
                        await session.send_json({"type": "pong"})
                        
                except json.JSONDecodeError:
                    logger.warning(f"[LiveChat] Invalid JSON: {message['text'][:100]}")
                    
    except WebSocketDisconnect:
        logger.info(f"[LiveChat] Session {session_id} disconnected")
    except Exception as e:
        logger.error(f"[LiveChat] Session {session_id} error: {e}", exc_info=True)
    finally:
        if session:
            session.connected = False
        logger.info(f"[LiveChat] Session {session_id} closed")


async def process_user_input(session: LiveChatSession, user_text: str):
    """处理用户文本输入"""
    logger.info(f"[LiveChat] Session {session.session_id}: Processing text: {user_text[:50]}...")
    
    try:
        # 导入必要的服务
        from app.services.actor_agent import actor_agent
        from app.services.enhanced_critic_agent import enhanced_critic_agent
        from app.services.tts_service import tts_service
        
        # 1. 发送确认
        await session.send_json({
            "type": "user_message",
            "content": user_text
        })
        
        # 2. 分析用户输入 (后台运行)
        analysis_task = asyncio.create_task(enhanced_critic_agent.analyze(user_text))
        
        # 3. 使用简化分析生成回复（不阻塞等待完整分析）
        dummy_analysis = {
            "emotional_state": "Neutral",
            "risk_level": "Low",
            "core_need": "",
            "cognitive_pattern": ""
        }
        
        # 4. 生成 AI 回复
        response_parts = []
        async for chunk in actor_agent.generate_response(user_text, dummy_analysis):
            response_parts.append(chunk)
            # 流式发送文本
            await session.send_json({
                "type": "text",
                "content": chunk,
                "role": "assistant"
            })
            
        full_response = "".join(response_parts).strip()
        
        # 5. 生成语音 (可选)
        if full_response:
            await session.send_json({
                "type": "response.done",
                "content": full_response
            })
            
            # 尝试生成 TTS
            try:
                audio_url = await tts_service.generate_audio(full_response)
                if audio_url:
                    await session.send_json({
                        "type": "audio_ready",
                        "audio_url": audio_url
                    })
            except Exception as e:
                logger.warning(f"[LiveChat] TTS generation failed: {e}")
                
    except Exception as e:
        logger.error(f"[LiveChat] Error processing text: {e}", exc_info=True)
        await session.send_json({
            "type": "error",
            "content": f"处理消息时出错: {str(e)}"
        })


async def process_audio_input(session: LiveChatSession):
    """处理音频输入"""
    logger.info(f"[LiveChat] Session {session.session_id}: Processing {session.audio_buffer.total_bytes} bytes of audio")
    
    try:
        from app.services.whisper_stt_service import whisper_stt_service
        from app.core.config import settings
        
        # 1. 保存音频到临时文件
        temp_filename = f"temp_live_{session.session_id}_{datetime.now().timestamp()}.pcm"
        temp_path = os.path.join(settings.AUDIO_CACHE_DIR, temp_filename)
        os.makedirs(settings.AUDIO_CACHE_DIR, exist_ok=True)
        
        audio_data = session.audio_buffer.get_all()
        
        # PCM 数据需要转换为 WAV
        wav_path = temp_path.replace(".pcm", ".wav")
        pcm_to_wav(audio_data, wav_path, sample_rate=16000)
        
        # 2. 语音识别
        await session.send_json({
            "type": "status",
            "content": "正在识别语音..."
        })
        
        text = await whisper_stt_service.transcribe(wav_path, language="zh")
        
        # 清理临时文件
        try:
            if os.path.exists(wav_path):
                os.remove(wav_path)
        except:
            pass
            
        if text and text.strip():
            logger.info(f"[LiveChat] STT result: {text}")
            # 继续处理识别的文本
            await process_user_input(session, text)
        else:
            await session.send_json({
                "type": "status",
                "content": "未检测到语音内容"
            })
            
    except Exception as e:
        logger.error(f"[LiveChat] Audio processing error: {e}", exc_info=True)
        await session.send_json({
            "type": "error",
            "content": f"音频处理失败: {str(e)}"
        })


def pcm_to_wav(pcm_data: bytes, output_path: str, sample_rate: int = 16000, channels: int = 1, sample_width: int = 2):
    """将 PCM 数据转换为 WAV 文件"""
    import struct
    
    # WAV 文件头
    data_size = len(pcm_data)
    file_size = data_size + 36
    
    with open(output_path, "wb") as f:
        # RIFF header
        f.write(b"RIFF")
        f.write(struct.pack("<I", file_size))
        f.write(b"WAVE")
        
        # fmt chunk
        f.write(b"fmt ")
        f.write(struct.pack("<I", 16))  # chunk size
        f.write(struct.pack("<H", 1))   # audio format (PCM)
        f.write(struct.pack("<H", channels))
        f.write(struct.pack("<I", sample_rate))
        f.write(struct.pack("<I", sample_rate * channels * sample_width))  # byte rate
        f.write(struct.pack("<H", channels * sample_width))  # block align
        f.write(struct.pack("<H", sample_width * 8))  # bits per sample
        
        # data chunk
        f.write(b"data")
        f.write(struct.pack("<I", data_size))
        f.write(pcm_data)
