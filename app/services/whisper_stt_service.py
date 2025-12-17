"""
Whisper STT Service - 语音识别服务
使用 faster-whisper 进行本地语音识别
"""

import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class WhisperSTTService:
    """
    基于 Faster-Whisper 的语音识别服务
    """

    def __init__(self, preload: bool = False):
        self.model = None
        self.model_size = "tiny"  # tiny 更快，base 更准
        self.device = "cuda"  # GPU 加速
        self.compute_type = "float16"  # GPU 使用 float16
        self._loading = False
        
        if preload:
            # 后台线程加载，不阻塞服务启动
            import threading
            def load_in_background():
                self._loading = True
                try:
                    self._load_model()
                finally:
                    self._loading = False
            
            thread = threading.Thread(target=load_in_background, daemon=True)
            thread.start()
            logger.info("[Whisper] Model loading started in background thread")
        
    def _load_model(self):
        if self.model is not None:
            return

        try:
            from faster_whisper import WhisperModel
            
            logger.info(f"Loading Whisper {self.model_size} model on {self.device}...")
            
            # 尝试 GPU，失败则回退到 CPU
            try:
                self.model = WhisperModel(
                    self.model_size, 
                    device=self.device, 
                    compute_type=self.compute_type
                )
                logger.info(f"✅ Whisper Model Loaded (GPU, {self.compute_type})")
            except Exception as gpu_error:
                logger.warning(f"GPU loading failed: {gpu_error}, falling back to CPU")
                self.device = "cpu"
                self.compute_type = "int8"
                self.model = WhisperModel(
                    self.model_size, 
                    device="cpu", 
                    compute_type="int8"
                )
                logger.info("✅ Whisper Model Loaded (CPU, int8)")
                
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}", exc_info=True)
            raise e

    async def transcribe(self, audio_path: str, language: str = "zh") -> str:
        """
        Transcribe audio file to text (non-blocking)
        
        Args:
            audio_path: Path to audio file
            language: Language code (zh, en, etc.)
            
        Returns:
            Transcribed text
        """
        import asyncio
        
        # Run the blocking Whisper operation in a thread pool
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._transcribe_sync, audio_path, language)
    
    def _transcribe_sync(self, audio_path: str, language: str = "zh") -> str:
        """Synchronous transcription (runs in thread pool)"""
        
        # 如果模型正在加载，返回提示
        if self._loading:
            logger.warning("[Whisper] Model is still loading, please wait...")
            return "[语音识别模型正在加载，请稍后再试]"
        
        # 如果模型未加载，尝试加载
        if self.model is None:
            self._load_model()
        
        if self.model is None:
            logger.error("[Whisper] Model not loaded!")
            return "[语音识别模型加载失败]"
        
        # 检查文件是否存在
        if not os.path.exists(audio_path):
            logger.error(f"[Whisper] Audio file not found: {audio_path}")
            return ""
        
        file_size = os.path.getsize(audio_path)
        logger.info(f"[Whisper] Processing audio file: {audio_path} ({file_size} bytes)")
        
        try:
            # Transcribe
            segments, info = self.model.transcribe(
                audio_path, 
                language=language,
                beam_size=5,
                vad_filter=True,  # 过滤静音部分
                vad_parameters=dict(
                    min_silence_duration_ms=500
                )
            )
            
            # 合并所有 segments
            text_parts = []
            for segment in segments:
                text_parts.append(segment.text)
                logger.debug(f"[Whisper] Segment: [{segment.start:.2f}s - {segment.end:.2f}s] {segment.text}")
            
            full_text = "".join(text_parts).strip()
            logger.info(f"[Whisper] Transcription result: '{full_text}'")
            
            return full_text
            
        except Exception as e:
            logger.error(f"[Whisper] Transcription Error: {e}", exc_info=True)
            return ""


# Global Instance - preload=True enables loading at startup
whisper_stt_service = WhisperSTTService(preload=True)

