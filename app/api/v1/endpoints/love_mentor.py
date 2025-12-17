# -*- coding: utf-8 -*-
"""
Love Mentor API - 恋爱军师接口
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional
import logging
import json

router = APIRouter()
logger = logging.getLogger(__name__)


class LoveChatRequest(BaseModel):
    """恋爱对话请求"""
    message: str
    user_id: str = "anonymous"
    context: Optional[str] = None


class LoveChatResponse(BaseModel):
    """恋爱对话响应"""
    text: str
    mentor_type: str = "love"


@router.post("/chat", response_model=LoveChatResponse)
async def love_chat(request: LoveChatRequest):
    """
    恋爱军师对话接口
    """
    try:
        from app.services.love_mentor_agent import love_mentor_agent
        
        # 构建上下文
        context = request.message
        if request.context:
            context = f"背景信息：{request.context}\n\n用户说：{request.message}"
        
        response = await love_mentor_agent.process(context)
        
        return LoveChatResponse(
            text=response,
            mentor_type="love"
        )
        
    except Exception as e:
        logger.error(f"Love chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream")
async def love_chat_stream(request: LoveChatRequest):
    """
    恋爱军师流式对话接口
    """
    from app.services.love_mentor_agent import love_mentor_agent
    
    context = request.message
    if request.context:
        context = f"背景信息：{request.context}\n\n用户说：{request.message}"
    
    async def generate():
        try:
            async for chunk in love_mentor_agent.stream_process(context):
                yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            logger.error(f"Love stream error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )
