# -*- coding: utf-8 -*-
"""
Conversation Service
对话服务层 - 处理对话创建、消息管理和历史查询
"""

from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime

from app.models.conversation import Conversation, Message, TrainingSession
from app.models.user import User


class ConversationService:
    """对话服务"""
    
    @staticmethod
    def create_conversation(
        db: Session,
        user_id: int,
        title: Optional[str] = None
    ) -> Conversation:
        """
        创建新对话
        
        Args:
            db: 数据库会话
            user_id: 用户 ID
            title: 对话标题 (可选,默认自动生成)
            
        Returns:
            创建的对话对象
        """
        # 如果没有提供标题,自动生成
        if not title:
            # 获取用户今天的对话数量
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            count = db.query(Conversation).filter(
                Conversation.user_id == user_id,
                Conversation.created_at >= today_start
            ).count()
            title = f"对话 {count + 1} - {datetime.now().strftime('%Y-%m-%d')}"
        
        conversation = Conversation(
            user_id=user_id,
            title=title
        )
        
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        
        return conversation
    
    @staticmethod
    def add_message(
        db: Session,
        conversation_id: int,
        role: str,
        content: str,
        audio_path: Optional[str] = None
    ) -> Message:
        """
        添加消息到对话
        
        Args:
            db: 数据库会话
            conversation_id: 对话 ID
            role: 角色 ('user' 或 'assistant')
            content: 消息内容
            audio_path: 音频文件路径 (可选)
            
        Returns:
            创建的消息对象
            
        Raises:
            ValueError: 对话不存在或角色无效
        """
        # 验证对话存在
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        
        if not conversation:
            raise ValueError(f"对话 ID {conversation_id} 不存在")
        
        # 验证角色
        if role not in ['user', 'assistant']:
            raise ValueError(f"无效的角色: {role}")
        
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            audio_path=audio_path
        )
        
        db.add(message)
        
        # 更新对话的 updated_at
        conversation.updated_at = datetime.now()
        
        db.commit()
        db.refresh(message)
        
        return message
    
    @staticmethod
    def get_user_conversations(
        db: Session,
        user_id: int,
        limit: int = 20,
        offset: int = 0
    ) -> List[Conversation]:
        """
        获取用户的对话列表
        
        Args:
            db: 数据库会话
            user_id: 用户 ID
            limit: 返回数量限制
            offset: 偏移量 (用于分页)
            
        Returns:
            对话列表 (按更新时间倒序)
        """
        conversations = db.query(Conversation).filter(
            Conversation.user_id == user_id,
            Conversation.is_active == True
        ).order_by(
            desc(Conversation.updated_at)
        ).limit(limit).offset(offset).all()
        
        return conversations
    
    @staticmethod
    def get_conversation_detail(
        db: Session,
        conversation_id: int,
        user_id: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        获取对话详情 (包含所有消息)
        
        Args:
            db: 数据库会话
            conversation_id: 对话 ID
            user_id: 用户 ID (可选,用于权限验证)
            
        Returns:
            对话详情字典,包含消息列表,不存在返回 None
        """
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        
        if not conversation:
            return None
        
        # 权限验证
        if user_id is not None and conversation.user_id != user_id:
            return None
        
        # 获取消息
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at).all()
        
        # 获取训练会话
        training_sessions = db.query(TrainingSession).filter(
            TrainingSession.conversation_id == conversation_id
        ).order_by(TrainingSession.created_at).all()
        
        return {
            "id": conversation.id,
            "user_id": conversation.user_id,
            "title": conversation.title,
            "created_at": conversation.created_at,
            "updated_at": conversation.updated_at,
            "message_count": len(messages),
            "messages": [
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "audio_path": msg.audio_path,
                    "created_at": msg.created_at
                }
                for msg in messages
            ],
            "training_sessions": [
                {
                    "id": ts.id,
                    "step": ts.step,
                    "score": ts.score,
                    "analysis": ts.analysis,
                    "created_at": ts.created_at
                }
                for ts in training_sessions
            ]
        }
    
    @staticmethod
    def save_training_session(
        db: Session,
        conversation_id: int,
        step: str,
        score: Optional[Dict[str, int]] = None,
        analysis: Optional[Dict[str, Any]] = None
    ) -> TrainingSession:
        """
        保存训练会话数据
        
        Args:
            db: 数据库会话
            conversation_id: 对话 ID
            step: 训练步骤 (DIAGNOSIS, SUMMARY, etc.)
            score: 四维评分 (可选)
            analysis: 认知分析结果 (可选)
            
        Returns:
            创建的训练会话对象
        """
        training_session = TrainingSession(
            conversation_id=conversation_id,
            step=step,
            score=score,
            analysis=analysis
        )
        
        db.add(training_session)
        db.commit()
        db.refresh(training_session)
        
        return training_session
    
    @staticmethod
    def delete_conversation(
        db: Session,
        conversation_id: int,
        user_id: int
    ) -> bool:
        """
        删除对话 (软删除)
        
        Args:
            db: 数据库会话
            conversation_id: 对话 ID
            user_id: 用户 ID (用于权限验证)
            
        Returns:
            是否删除成功
        """
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        ).first()
        
        if not conversation:
            return False
        
        # 软删除
        conversation.is_active = False
        db.commit()
        
        return True
    
    @staticmethod
    def get_conversation_summary(
        db: Session,
        conversation_id: int
    ) -> Optional[Dict[str, Any]]:
        """
        获取对话摘要 (不包含完整消息内容)
        
        Args:
            db: 数据库会话
            conversation_id: 对话 ID
            
        Returns:
            对话摘要字典
        """
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()
        
        if not conversation:
            return None
        
        # 获取消息数量
        message_count = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).count()
        
        # 获取第一条用户消息作为预览
        first_message = db.query(Message).filter(
            Message.conversation_id == conversation_id,
            Message.role == 'user'
        ).order_by(Message.created_at).first()
        
        preview = first_message.content[:50] + "..." if first_message else "无消息"
        
        return {
            "id": conversation.id,
            "title": conversation.title,
            "message_count": message_count,
            "preview": preview,
            "created_at": conversation.created_at,
            "updated_at": conversation.updated_at
        }


# 全局服务实例
conversation_service = ConversationService()
