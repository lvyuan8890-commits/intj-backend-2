# -*- coding: utf-8 -*-
"""
Conversation Router
对话相关的 API 端点
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.services.conversation_service import conversation_service
from app.dependencies.auth_deps import get_current_user
from app.models.user import User


router = APIRouter()


# ========== Pydantic 模型 ==========

class CreateConversationRequest(BaseModel):
    """创建对话请求"""
    title: Optional[str] = Field(None, description="对话标题 (可选,自动生成)")


class AddMessageRequest(BaseModel):
    """添加消息请求"""
    role: str = Field(..., description="角色: 'user' 或 'assistant'")
    content: str = Field(..., description="消息内容")
    audio_path: Optional[str] = Field(None, description="音频文件路径")


class SaveTrainingSessionRequest(BaseModel):
    """保存训练会话请求"""
    step: str = Field(..., description="训练步骤")
    score: Optional[Dict[str, int]] = Field(None, description="四维评分")
    analysis: Optional[Dict[str, Any]] = Field(None, description="认知分析结果")


class ConversationResponse(BaseModel):
    """对话响应"""
    id: int
    user_id: int
    title: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    """消息响应"""
    id: int
    conversation_id: int
    role: str
    content: str
    audio_path: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationSummaryResponse(BaseModel):
    """对话摘要响应"""
    id: int
    title: str
    message_count: int
    preview: str
    created_at: datetime
    updated_at: datetime


# ========== API 端点 ==========

@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    request: CreateConversationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    创建新对话
    
    需要认证。
    
    Args:
        request: 创建对话请求
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        创建的对话信息
    """
    conversation = conversation_service.create_conversation(
        db=db,
        user_id=current_user.id,
        title=request.title
    )
    
    return ConversationResponse.from_orm(conversation)


@router.post("/conversations/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def add_message(
    conversation_id: int,
    request: AddMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    添加消息到对话
    
    需要认证。只能向自己的对话添加消息。
    
    Args:
        conversation_id: 对话 ID
        request: 添加消息请求
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        创建的消息信息
        
    Raises:
        HTTPException: 对话不存在或无权限
    """
    try:
        # 验证对话所有权
        detail = conversation_service.get_conversation_detail(
            db=db,
            conversation_id=conversation_id,
            user_id=current_user.id
        )
        
        if not detail:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="对话不存在或无权限访问"
            )
        
        message = conversation_service.add_message(
            db=db,
            conversation_id=conversation_id,
            role=request.role,
            content=request.content,
            audio_path=request.audio_path
        )
        
        return MessageResponse.from_orm(message)
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/conversations", response_model=List[ConversationSummaryResponse])
async def get_conversations(
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取当前用户的对话列表
    
    需要认证。
    
    Args:
        limit: 返回数量限制 (默认 20)
        offset: 偏移量 (用于分页)
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        对话摘要列表
    """
    conversations = conversation_service.get_user_conversations(
        db=db,
        user_id=current_user.id,
        limit=limit,
        offset=offset
    )
    
    # 获取每个对话的摘要
    summaries = []
    for conv in conversations:
        summary = conversation_service.get_conversation_summary(db=db, conversation_id=conv.id)
        if summary:
            summaries.append(ConversationSummaryResponse(**summary))
    
    return summaries


@router.get("/conversations/{conversation_id}")
async def get_conversation_detail(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取对话详情 (包含所有消息)
    
    需要认证。只能访问自己的对话。
    
    Args:
        conversation_id: 对话 ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        对话详情 (包含消息列表和训练会话)
        
    Raises:
        HTTPException: 对话不存在或无权限
    """
    detail = conversation_service.get_conversation_detail(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id
    )
    
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在或无权限访问"
        )
    
    return detail


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除对话 (软删除)
    
    需要认证。只能删除自己的对话。
    
    Args:
        conversation_id: 对话 ID
        current_user: 当前用户
        db: 数据库会话
        
    Raises:
        HTTPException: 对话不存在或无权限
    """
    success = conversation_service.delete_conversation(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在或无权限删除"
        )
    
    return None


@router.post("/conversations/{conversation_id}/training-sessions", status_code=status.HTTP_201_CREATED)
async def save_training_session(
    conversation_id: int,
    request: SaveTrainingSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    保存训练会话数据
    
    需要认证。只能向自己的对话保存训练数据。
    
    Args:
        conversation_id: 对话 ID
        request: 训练会话数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        训练会话信息
    """
    # 验证对话所有权
    detail = conversation_service.get_conversation_detail(
        db=db,
        conversation_id=conversation_id,
        user_id=current_user.id
    )
    
    if not detail:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在或无权限访问"
        )
    
    training_session = conversation_service.save_training_session(
        db=db,
        conversation_id=conversation_id,
        step=request.step,
        score=request.score,
        analysis=request.analysis
    )
    
    return {
        "id": training_session.id,
        "conversation_id": training_session.conversation_id,
        "step": training_session.step,
        "score": training_session.score,
        "analysis": training_session.analysis,
        "created_at": training_session.created_at
    }
