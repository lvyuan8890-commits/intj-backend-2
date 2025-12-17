
import os
import logging
from typing import Dict, Optional
from funasr import AutoModel
# modelscope cache dir usually handles itself, but we can set specific if needed.

logger = logging.getLogger(__name__)

class FunASRService:
    """
    FunASR (SenseVoice) 语音识别服务
    """

    def __init__(self):
        self.model = None
        self.model_id = "iic/SenseVoiceSmall" # Extremely fast and accurate
        self.device = "cuda" # Auto-detect in load? FunASR handles device="cuda" string.
        
    def _load_model(self):
        if self.model is not None:
            return

        try:
            logger.info(f"Loading FunASR SenseVoiceSmall model on {self.device}...")
            # AutoModel will download from ModelScope automatically
            self.model = AutoModel(
                model=self.model_id,
                vad_model="fsmn-vad", # Voice Activity Detection
                punc_model="ct-punc", # Punctuation
                # spk_model="cam++" # Speaker verification (optional, maybe skip for speed)
                device=self.device
            )
            logger.info("✅ FunASR Model Loaded")
        except Exception as e:
            logger.error(f"Failed to load FunASR model: {e}")
            # Fallback to CPU if CUDA fails?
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
                    raise e
            else:
                raise e

    async def transcribe(self, audio_path: str, language: str = "auto") -> str:
        """
        Transcribe audio file
        """
        self._load_model()
        
        if self.model is None:
            logger.error("[FunASR] Model not loaded!")
            return ""
        
        # 检查文件是否存在
        if not os.path.exists(audio_path):
            logger.error(f"[FunASR] Audio file not found: {audio_path}")
            return ""
        
        file_size = os.path.getsize(audio_path)
        logger.info(f"[FunASR] Processing audio file: {audio_path} ({file_size} bytes)")
        
        try:
            # generate(input=...) returns a list of results
            res = self.model.generate(
                input=audio_path,
                cache={},
                language=language, # "zh", "en", "yue", "ja", "ko", "nospeech"
                use_itn=True, # Inverse Text Normalization (Numbers to text)
                batch_size_s=60,
                merge_vad=True, 
                merge_length_s=15
            )
            
            logger.info(f"[FunASR] Raw result: {res}")
            
            # Result structure: [{'key': '...', 'text': '...'}]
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

