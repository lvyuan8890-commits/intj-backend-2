# -*- coding: utf-8 -*-
"""
TTS Service - 语音合成服务
主用：edge-tts (Microsoft Edge Online TTS)
备用：pyttsx3 (本地离线 TTS)

增强版：添加重试机制、超时处理、自动降级
"""

import os
import uuid
import logging
import asyncio
import edge_tts
from app.core.config import settings
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

# 线程池用于运行同步的 pyttsx3
_executor = ThreadPoolExecutor(max_workers=2)


class TTSService:
    """
    语音合成服务 (增强版)
    支持重试、超时、自动降级到本地 TTS
    """
    
    def __init__(self):
        # 确保音频缓存目录存在
        self.output_dir = os.path.join("static", "audio_cache")
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 默认声音 (云希 - 沉稳男声，适合 INTJ)
        self.default_voice = "zh-CN-YunxiNeural"
        
        # 重试配置
        self.max_retries = 2  # 减少重试次数以加快降级
        self.retry_delay = 0.5  # 秒
        self.timeout = 15.0  # 超时时间 (秒)
        
        # pyttsx3 初始化标记
        self._pyttsx3_available = None
        
        logger.info(f"TTS Service initialized. Cache dir: {self.output_dir}")

    async def generate_audio(self, text: str, voice: str = None) -> str:
        """
        生成语音文件
        
        优先使用 edge-tts，失败后自动降级到 pyttsx3
        
        Args:
            text: 要朗读的文本
            voice: 声音 ID (可选，仅 edge-tts 使用)
            
        Returns:
            生成的音频文件相对路径 (用于 URL 访问)，失败返回 None
        """
        if not text:
            logger.warning("[TTS] Empty text provided")
            return None
        
        # 1. 尝试 edge-tts (在线高质量)
        result = await self._try_edge_tts(text, voice)
        if result:
            return result
            
        # 2. 降级到 pyttsx3 (本地离线)
        logger.info("[TTS] 🔄 Falling back to local pyttsx3...")
        result = await self._try_pyttsx3(text)
        if result:
            return result
            
        logger.error("[TTS] ❌ All TTS methods failed")
        return None

    async def _try_edge_tts(self, text: str, voice: str = None) -> str:
        """尝试使用 edge-tts 生成音频"""
        voice = voice or self.default_voice
        filename = f"{uuid.uuid4()}.mp3"
        file_path = os.path.join(self.output_dir, filename)
        
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"[TTS/EdgeTTS] Attempt {attempt}/{self.max_retries}: '{text[:30]}...'")
                
                communicate = edge_tts.Communicate(text, voice)
                
                await asyncio.wait_for(
                    communicate.save(file_path),
                    timeout=self.timeout
                )
                
                if os.path.exists(file_path):
                    file_size = os.path.getsize(file_path)
                    if file_size > 0:
                        logger.info(f"[TTS/EdgeTTS] ✅ Success! {filename} ({file_size} bytes)")
                        return f"/static/audio_cache/{filename}"
                    else:
                        try:
                            os.remove(file_path)
                        except:
                            pass
                        raise Exception("Empty audio file")
                        
            except asyncio.TimeoutError:
                logger.warning(f"[TTS/EdgeTTS] ⏱️ Attempt {attempt} timed out")
            except Exception as e:
                logger.warning(f"[TTS/EdgeTTS] ❌ Attempt {attempt}: {type(e).__name__}")
            
            if attempt < self.max_retries:
                await asyncio.sleep(self.retry_delay * attempt)
        
        return None

    async def _try_pyttsx3(self, text: str) -> str:
        """使用 pyttsx3 生成音频（本地离线）"""
        try:
            # 检查 pyttsx3 是否可用
            if self._pyttsx3_available is None:
                try:
                    import pyttsx3
                    self._pyttsx3_available = True
                except ImportError:
                    self._pyttsx3_available = False
                    logger.warning("[TTS/pyttsx3] pyttsx3 not installed")
            
            if not self._pyttsx3_available:
                return None
            
            filename = f"{uuid.uuid4()}.mp3"
            file_path = os.path.join(self.output_dir, filename)
            
            # pyttsx3 是同步的，在线程池中运行
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(_executor, self._pyttsx3_save, text, file_path)
            
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                if file_size > 0:
                    logger.info(f"[TTS/pyttsx3] ✅ Success! {filename} ({file_size} bytes)")
                    return f"/static/audio_cache/{filename}"
                    
        except Exception as e:
            logger.error(f"[TTS/pyttsx3] ❌ Failed: {e}")
        
        return None

    def _pyttsx3_save(self, text: str, file_path: str):
        """pyttsx3 同步保存方法"""
        import pyttsx3
        engine = pyttsx3.init()
        
        # 设置中文语音（如果可用）
        voices = engine.getProperty('voices')
        for voice in voices:
            if 'chinese' in voice.name.lower() or 'zh' in voice.id.lower():
                engine.setProperty('voice', voice.id)
                break
        
        # 调整语速
        engine.setProperty('rate', 150)
        
        # 保存到文件
        engine.save_to_file(text, file_path)
        engine.runAndWait()

    async def get_voices(self):
        """获取可用声音列表"""
        try:
            voices = await edge_tts.list_voices()
            cn_voices = [v for v in voices if "zh-CN" in v.get("ShortName", "")]
            return cn_voices
        except Exception as e:
            logger.error(f"Failed to list voices: {e}")
            return []


# 全局实例
tts_service = TTSService()


