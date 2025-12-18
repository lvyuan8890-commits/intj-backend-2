from pydantic_settings import BaseSettings
from typing import Optional, List

class Settings(BaseSettings):
    PROJECT_NAME: str = "INTJ Mentor"
    API_V1_STR: str = "/api/v1"
    
    # CORS 配置
    BACKEND_CORS_ORIGINS: str = "*"

    # Database
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "password"
    POSTGRES_DB: str = "intj_mentor"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379

    # OpenAI (保留用于备用)
    OPENAI_API_KEY: Optional[str] = None

    # Step-Audio-2 配置
    STEP_AUDIO_MODEL_PATH: str = "E:/INTJ人生导师/Step-Audio2/Step-Audio-2-mini"

    # 智谱 GLM-Realtime API
    GLM_API_KEY: Optional[str] = None

    # 微信小程序配置
    WX_APPID: Optional[str] = None
    WX_SECRET: Optional[str] = None

    # JWT Settings - 必须通过环境变量设置
    SECRET_KEY: Optional[str] = None
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS: int = 24
    
    # Audio Cache
    AUDIO_CACHE_DIR: str = "audio_cache"
    
    class Config:
        case_sensitive = True
        env_file = ".env"
        extra = "ignore"
        
    def get_cors_origins(self) -> List[str]:
        """获取 CORS 源列表"""
        if self.BACKEND_CORS_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",")]

settings = Settings()

import os
import secrets
import logging

# 如果没有 SECRET_KEY，自动生成一个（云托管环境或开发时忘记配置）
if not settings.SECRET_KEY:
    generated_key = secrets.token_urlsafe(32)
    settings.SECRET_KEY = generated_key
    logging.warning(
        "⚠️ SECRET_KEY not set, auto-generated. "
        "For production, set SECRET_KEY in environment variables for token persistence."
    )

if settings.SECRET_KEY and len(settings.SECRET_KEY) < 32:
    raise ValueError("🔴 CRITICAL: SECRET_KEY must be at least 32 characters long")

# Warn about insecure CORS in production
if settings.BACKEND_CORS_ORIGINS == "*" and os.getenv("ENVIRONMENT") == "production":
    logging.warning("⚠️ CORS is set to '*' in production. Consider restricting origins.")
