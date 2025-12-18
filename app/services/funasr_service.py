"""
FunASR STT Service - 语音识别服务（可选）
云托管环境中不可用时会优雅降级
"""

import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# 尝试导入 FunASR（云托管可能不可用）
try:
    from funasr import AutoModel
    FUNASR_AVAILABLE = True
except ImportError:
    FUNASR_AVAILABLE = False
    logger.warning("[FunASR] funasr not installed, STT will be disabled")


class FunASRService:
    """
    FunASR (SenseVoice) 语音识别服务
    云托管环境中不可用时返回提示信息
    """

    def __init__(self):
        self.model = None
        self.model_id = "iic/SenseVoiceSmall"
        self.device = "cuda"
        self.available = FUNASR_AVAILABLE
        
    def _load_model(self):
        if not self.available:
            return
            
        if self.model is not None:
            return

        try:
            logger.info(f"Loading FunASR SenseVoiceSmall model on {self.device}...")
            self.model = AutoModel(
                model=self.model_id,
                vad_model="fsmn-vad",
                punc_model="ct-punc",
                device=self.device
            )
            logger.info("✅ FunASR Model Loaded")
        except Exception as e:
            logger.error(f"Failed to load FunASR model: {e}")
            if self.device == "cuda":
                logger.warning("Retrying on CPU...")
                self.device = "cpu"
                try:
                    self.model = AutoModel(
                        model=self.model_id,
                        vad_model="fsmn-vad",
                        punc_model="ct-punc",
                        device="cpu"
                    )
                    logger.info("✅ FunASR Model Loaded (CPU)")
                except Exception as e2:
                    logger.error(f"CPU Fallback failed: {e2}")
                    self.available = False

    async def transcribe(self, audio_path: str, language: str = "auto") -> str:
        """Transcribe audio file"""
        if not self.available:
            return "[语音识别服务在云端环境不可用，请使用微信同声传译插件]"
            
        self._load_model()
        
        if self.model is None:
            logger.error("[FunASR] Model not loaded!")
            return "[语音识别模型加载失败]"
        
        if not os.path.exists(audio_path):
            logger.error(f"[FunASR] Audio file not found: {audio_path}")
            return ""
        
        file_size = os.path.getsize(audio_path)
        logger.info(f"[FunASR] Processing audio file: {audio_path} ({file_size} bytes)")
        
        try:
            res = self.model.generate(
                input=audio_path,
                cache={},
                language=language,
                use_itn=True,
                batch_size_s=60,
                merge_vad=True, 
                merge_length_s=15
            )
            
            logger.info(f"[FunASR] Raw result: {res}")
            
            if res and isinstance(res, list) and len(res) > 0:
                text = res[0].get("text", "")
                logger.info(f"[FunASR] Extracted text: '{text}'")
                return text
            
            logger.warning(f"[FunASR] Unexpected result format: {type(res)}")
            return ""

        except Exception as e:
            logger.error(f"FunASR Transcription Error: {e}", exc_info=True)
            return ""

# Global Instance
funasr_service = FunASRService()
