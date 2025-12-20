# -*- coding: utf-8 -*-
"""
INTJ Pydantic Models
定义 INTJ 相关的请求和响应模型
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class TrainingStepEnum(str, Enum):
    """训练步骤枚举"""
    IDLE = "IDLE"
    DIAGNOSIS = "DIAGNOSIS"
    SUMMARY = "SUMMARY"
    FRAMEWORK = "FRAMEWORK"
    CHALLENGE = "CHALLENGE"
    ANALYSIS = "ANALYSIS"
    EVALUATION = "EVALUATION"
    REPORT = "REPORT"


class StartTrainingRequest(BaseModel):
    """开始训练请求"""
    user_id: Optional[str] = Field(None, description="用户 ID (已弃用，使用认证令牌)")
    conversation_id: Optional[int] = Field(None, description="会话 ID (可选，继续现有会话)")


class ChatRequest(BaseModel):
    """对话请求"""
    user_id: Optional[str] = Field(None, description="用户 ID (已弃用，使用认证令牌)")
    message: str = Field(..., description="用户消息")
    conversation_id: Optional[int] = Field(None, description="会话 ID (可选)")
    voice: Optional[str] = Field("zh-CN-XiaoxiaoNeural", description="语音名称")
    generate_audio: bool = Field(False, description="是否生成音频")
    history: Optional[List[dict]] = Field(None, description="对话历史")


class ChatResponse(BaseModel):
    """对话响应"""
    user_id: str = Field(..., description="用户 ID")
    text: str = Field(..., description="回复文本")
    audio_url: Optional[str] = Field(None, description="音频 URL")
    step: str = Field(..., description="当前训练步骤")
    conversation_id: Optional[int] = Field(None, description="会话 ID")
    analysis: Optional[dict] = Field(None, description="认知分析结果")



class SessionInfoResponse(BaseModel):
    """会话信息响应"""
    user_id: str = Field(..., description="用户 ID")
    conversation_id: Optional[int] = Field(None, description="会话 ID")
    step: str = Field(..., description="当前训练步骤")
    diagnosis_count: int = Field(..., description="诊断问题数量")
    max_diagnosis_questions: int = Field(..., description="最大诊断问题数")
    training_direction: str = Field("", description="训练方向")
    selected_framework: str = Field("", description="选择的框架")
    current_challenge: str = Field("", description="当前挑战")


class VoiceInfo(BaseModel):
    """语音信息"""
    ShortName: str = Field(..., description="语音短名称")
    LocalName: str = Field(..., description="本地化名称")
    Gender: str = Field(..., description="性别")


class VoicesResponse(BaseModel):
    """语音列表响应"""
    voices: List[VoiceInfo] = Field(..., description="语音列表")


class STTResponse(BaseModel):
    """语音转文字响应"""
    text: str = Field(..., description="识别的文字")
    status: str = Field("success", description="状态")


class HistoryResponse(BaseModel):
    """历史记录响应"""
    user_id: str = Field(..., description="用户 ID")
    history: List[dict] = Field(..., description="对话历史")


class ResetSessionResponse(BaseModel):
    """重置会话响应"""
    user_id: str = Field(..., description="用户 ID")
    message: str = Field(..., description="消息")
    status: str = Field(..., description="状态")


class TTSRequest(BaseModel):
    """TTS 请求"""
    text: str = Field(..., description="要朗读的文本")
    voice: Optional[str] = Field(None, description="语音名称")


class TTSResponse(BaseModel):
    """TTS 响应"""
    audio_url: str = Field(..., description="音频 URL")


class STTBase64Request(BaseModel):
    """Base64 编码的音频请求"""
    audio_base64: str = Field(..., description="Base64 编码的音频数据")
    format: str = Field("mp3", description="音频格式")
