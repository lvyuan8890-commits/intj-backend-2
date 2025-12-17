# -*- coding: utf-8 -*-
"""
Initialize Database
创建所有数据库表
"""

from app.core.database import engine, Base
from app.models.user import User
from app.models.conversation import ConversationLog, Conversation, Message, TrainingSession
from app.models.analysis_report import AnalysisReport
from app.models.training_modules import DecisionScenario, TrainingResult


def init_db():
    """创建所有数据库表"""
    print("🔧 正在创建数据库表...")
    
    try:
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        print("✅ 数据库表创建成功!")
        print("📋 已创建的表:")
        print("  - users")
        print("  - conversations")
        print("  - messages")
        print("  - training_sessions")
        print("  - conversation_logs")
        print("  - analysis_reports")
        print("  - decision_scenarios")
        print("  - training_results")
        
    except Exception as e:
        print(f"❌ 创建表失败: {e}")
        raise


if __name__ == "__main__":
    init_db()
