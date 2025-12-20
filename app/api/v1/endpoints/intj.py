# -*- coding: utf-8 -*-
"""
INTJ Router
INTJ 思维训练相关的 API 端点
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse
import logging
import json
import asyncio
from sqlalchemy.orm import Session

from pydantic import BaseModel as PydanticBaseModel
from app.models.intj_models import (
    StartTrainingRequest,
    ChatRequest,
    ChatResponse,
    SessionInfoResponse,
    HistoryResponse,
    ResetSessionResponse,
    TTSRequest,
    TTSResponse,
    STTResponse,
    STTBase64Request
)
from fastapi import UploadFile, File
from app.services.intj_service import intj_service
from app.core.database import get_db
from app.dependencies.auth_deps import get_current_user
from app.models.user import User

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/train/start", response_model=ChatResponse)
async def start_training(
    request: StartTrainingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    开始 INTJ 思维训练 (需要认证)

    Args:
        request: 包含可选 conversation_id 的请求
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        初始训练消息和状态
    """
    try:
        result = await intj_service.start_training(
            user_id=str(current_user.id),
            db=db,
            conversation_id=request.conversation_id
        )
        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))




@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    # current_user: User = Depends(get_current_user), # Disabled for easier testing/anonymous access
    db: Session = Depends(get_db)
):
    """
    INTJ 对话接口 (V2.0 Core Refactoring)
    Delegates to INTJService which handles:
    1. Cognitive Detection
    2. Bicameral Agent Routing
    3. Response Generation
    """
    try:
        # Use user_id from token if available, else request.user_id
        # current_user is disabled for now
        user_id = request.user_id or "anonymous"
        
        result = await intj_service.process_message(
            user_id=user_id,
            message=request.message,
            generate_audio=request.generate_audio,
            voice=request.voice,
            db=db,
            conversation_id=request.conversation_id,
            history=request.history
        )
        
        return ChatResponse(**result)

    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))





@router.post("/chat/stream")
async def stream_chat(
    request: ChatRequest,
    background_tasks: BackgroundTasks
):
    """
    INTJ 对话流式接口 (SSE) (V2.0)
    
    Streaming workflow:
    1. Call intj_service.stream_chat generator
    2. Wrap in StreamingResponse (text/event-stream)
    """
    try:
        user_id = request.user_id if request.user_id else "anonymous"
        
        async def event_generator():
            async for chunk in intj_service.stream_chat(user_id, request.message, request.history):
                # Check if chunk is JSON (metadata) or Text
                # intj_service yields JSON line for meta, then text chunks
                # We need to format them as SSE "data: ..."
                
                # Heuristic: if starts with "{", assume JSON meta-data
                # But chunks could be text starting with {. 
                # intj_service yields:
                # 1. json.dumps(meta) + "\n"
                # 2. text chunk
                
                # To be safe, usually we wrap everything in JSON for SSE data
                
                if chunk.strip().startswith('{"type": "meta"'): 
                    # It's the meta line
                    yield f"data: {chunk.strip()}\n\n"
                else:
                    # It's a text chunk
                    payload = json.dumps({"type": "text", "content": chunk}, ensure_ascii=True)
                    yield f"data: {payload}\n\n"
                    
            # End signal
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    except Exception as e:
        logger.error(f"Stream Chat error: {e}", exc_info=True)
        # For stream errors, we often can't change status code if headers sent
        # so logging is key.
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/session", response_model=SessionInfoResponse)
async def get_session(
    conversation_id: int = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户当前训练会话信息 (需要认证)

    Args:
        conversation_id: 会话 ID (可选)
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        会话信息
    """
    try:
        result = await intj_service.get_session_info(
            user_id=str(current_user.id),
            db=db,
            conversation_id=conversation_id
        )
        return SessionInfoResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history", response_model=HistoryResponse)
async def get_history(current_user: User = Depends(get_current_user)):
    """
    获取用户对话历史 (需要认证)

    Args:
        current_user: 当前登录用户

    Returns:
        对话历史列表
    """
    try:
        history = await intj_service.get_history(str(current_user.id))
        return HistoryResponse(user_id=str(current_user.id), history=history)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/session", response_model=ResetSessionResponse)
async def reset_session(current_user: User = Depends(get_current_user)):
    """
    重置用户训练会话 (需要认证)

    清空内存和Redis缓存，不会删除数据库历史记录

    Args:
        current_user: 当前登录用户

    Returns:
        重置确认信息
    """
    try:
        result = await intj_service.reset_session(str(current_user.id))
        return ResetSessionResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_training_stats(db: Session = Depends(get_db)):
    """
    获取训练统计数据（匿名访问返回默认值）
    """
    # 简单返回默认值，确保前端不会报错
    return {
        "total_sessions": 0,
        "total_messages": 0,
        "avg_score": 0
    }



@router.post("/stt", response_model=STTResponse)
async def stt(audio_file: UploadFile = File(...)):
    """
    语音转文字接口
    
    Args:
        audio_file: 上传的音频文件
        
    Returns:
        识别的文字
    """
    try:
        result = await intj_service.speech_to_text(audio_file)
        if result["status"] == "error":
             raise HTTPException(status_code=500, detail=result.get("detail", "STT failed"))
        return STTResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))




@router.post("/stt/base64", response_model=STTResponse)
async def stt_base64(request: STTBase64Request):
    """
    语音转文字接口 (Base64 版本)
    接收 base64 编码的音频数据，绕过微信 uploadFile 域名限制
    
    Args:
        request: 包含 base64 编码音频和格式的请求
        
    Returns:
        识别的文字
    """
    import base64
    import tempfile
    import os
    
    try:
        # 解码 base64 音频数据
        audio_data = base64.b64decode(request.audio_base64)
        
        # 创建临时文件
        suffix = f".{request.format}"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            tmp_file.write(audio_data)
            tmp_path = tmp_file.name
        
        try:
            # 调用 STT 服务
            result = await intj_service.speech_to_text_from_path(tmp_path)
            if result.get("status") == "error":
                raise HTTPException(status_code=500, detail=result.get("detail", "STT failed"))
            return STTResponse(**result)
        finally:
            # 清理临时文件
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
                
    except Exception as e:
        logger.error(f"STT Base64 error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tts", response_model=TTSResponse)
async def tts(request: TTSRequest):
    """
    文字转语音接口
    
    Args:
        request: 包含文本和可选语音的请求
        
    Returns:
        音频文件 URL
    """
    from app.services.tts_service import tts_service
    
    try:
        audio_url = await tts_service.generate_audio(request.text, request.voice)
        if not audio_url:
            raise HTTPException(status_code=500, detail="Failed to generate audio")
            
        return TTSResponse(audio_url=audio_url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== 思维工具 API ==========


class ThinkingRequest(PydanticBaseModel):
    """思维工具请求"""
    problem: str
    user_id: str = "anonymous"

class GuideRequest(PydanticBaseModel):
    """引导问题请求"""
    branch_id: str
    context: str
    user_id: str = "anonymous"

class ActionPlanRequest(PydanticBaseModel):
    """行动计划请求"""
    goal: str
    user_id: str = "anonymous"

class PriorityUpdateRequest(PydanticBaseModel):
    """优先级更新请求"""
    item_id: str
    priority: int
    user_id: str = "anonymous"

class StatusUpdateRequest(PydanticBaseModel):
    """状态更新请求"""
    item_id: str
    status: str
    user_id: str = "anonymous"

class FeedbackRequest(PydanticBaseModel):
    """反馈请求"""
    item_id: str
    feedback: str
    user_id: str = "anonymous"


@router.post("/thinking/decompose")
async def decompose_problem(request: ThinkingRequest):
    """
    问题拆解 - 将复杂问题分解为结构化的思维树
    
    返回:
        ThinkingTree 结构，包含 root 和 branches
    """
    from app.services.thinking_tools_service import thinking_tools_service
    
    try:
        tree = await thinking_tools_service.decompose_problem(
            user_id=request.user_id,
            problem=request.problem
        )
        return tree.model_dump()
    except Exception as e:
        logger.error(f"Decompose error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/thinking/guide")
async def get_guide_question(request: GuideRequest):
    """
    获取引导问题 - 根据当前分支引导用户深入思考
    """
    from app.services.thinking_tools_service import thinking_tools_service
    
    try:
        result = await thinking_tools_service.get_guide_question(
            user_id=request.user_id,
            branch_id=request.branch_id,
            context=request.context
        )
        return result
    except Exception as e:
        logger.error(f"Guide question error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/action/plan")
async def generate_action_plan(request: ActionPlanRequest):
    """
    生成行动计划 - 包括障碍识别和行动建议
    """
    from app.services.thinking_tools_service import thinking_tools_service
    
    try:
        plan = await thinking_tools_service.generate_action_plan(
            user_id=request.user_id,
            goal=request.goal
        )
        return plan.model_dump()
    except Exception as e:
        logger.error(f"Action plan error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/action/priority")
async def update_priority(request: PriorityUpdateRequest):
    """
    更新优先级
    """
    from app.services.thinking_tools_service import thinking_tools_service
    
    success = thinking_tools_service.update_priority(
        user_id=request.user_id,
        item_id=request.item_id,
        new_priority=request.priority
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return {"status": "success", "item_id": request.item_id, "priority": request.priority}


@router.put("/action/status")
async def update_status(request: StatusUpdateRequest):
    """
    更新状态
    """
    from app.services.thinking_tools_service import thinking_tools_service
    
    success = thinking_tools_service.update_status(
        user_id=request.user_id,
        item_id=request.item_id,
        new_status=request.status
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return {"status": "success", "item_id": request.item_id, "new_status": request.status}


@router.post("/action/feedback")
async def add_feedback(request: FeedbackRequest):
    """
    添加执行反馈
    """
    from app.services.thinking_tools_service import thinking_tools_service
    
    success = thinking_tools_service.add_feedback(
        user_id=request.user_id,
        item_id=request.item_id,
        feedback=request.feedback
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return {"status": "success", "item_id": request.item_id}


@router.get("/thinking/tree/{user_id}")
async def get_user_tree(user_id: str):
    """
    获取用户的思维树
    """
    from app.services.thinking_tools_service import thinking_tools_service
    
    tree = thinking_tools_service.get_user_tree(user_id)
    if not tree:
        raise HTTPException(status_code=404, detail="No thinking tree found for user")
    
    return tree.model_dump()


@router.get("/action/plan/{user_id}")
async def get_user_plan(user_id: str):
    """
    获取用户的行动计划
    """
    from app.services.thinking_tools_service import thinking_tools_service
    
    plan = thinking_tools_service.get_user_plan(user_id)
    if not plan:
        raise HTTPException(status_code=404, detail="No action plan found for user")
    
    return plan.model_dump()
