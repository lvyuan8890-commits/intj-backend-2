# -*- coding: utf-8 -*-
"""
Database Configuration
数据库配置 - 支持 PostgreSQL 和 SQLite
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import chromadb
from chromadb.config import Settings as ChromaSettings
from app.core.config import settings
import os

# 数据库 URL
# 如果 PostgreSQL 不可用,自动切换到 SQLite
try:
    # 尝试 PostgreSQL
    SQLALCHEMY_DATABASE_URL = f"postgresql://{settings.POSTGRES_USER}:{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_SERVER}/{settings.POSTGRES_DB}"
    
    # 测试连接
    test_engine = create_engine(SQLALCHEMY_DATABASE_URL, pool_pre_ping=True)
    test_engine.connect()
    test_engine.dispose()
    
    print("[OK] 使用 PostgreSQL 数据库")
    
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        pool_size=20,
        max_overflow=10,
        pool_pre_ping=True
    )
    
except Exception as e:
    # 使用 SQLite 作为后备
    print(f"[WARNING] PostgreSQL 连接失败 ({str(e).split(']')[0]}...)，自动降级使用 SQLite。")
    
    # SQLite 数据库文件路径
    sqlite_path = os.path.join(os.path.dirname(__file__), "..", "..", "intj_mentor.db")
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{sqlite_path}"
    
    print(f"[OK] 使用 SQLite 数据库: {sqlite_path}")
    
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False}  # SQLite 需要
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ChromaDB - 本地文件模式(无需Docker)
def get_chroma_client():
    chroma_path = os.path.join(os.path.dirname(__file__), "..", "..", "chroma_data")
    return chromadb.PersistentClient(path=chroma_path)
