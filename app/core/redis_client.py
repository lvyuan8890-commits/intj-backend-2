# -*- coding: utf-8 -*-
"""
Redis Client for Session Caching
提供 Redis 会话缓存，支持优雅降级
"""

import redis
import json
import logging
from typing import Optional, Dict, Any
from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis 客户端，支持优雅降级到内存存储"""

    def __init__(self):
        """初始化 Redis 客户端，自动连接或降级到内存模式"""
        self.redis_client: Optional[redis.Redis] = None
        self.memory_cache: Dict[str, str] = {}  # 降级时使用内存存储
        self.is_redis_available: bool = False
        self._connect()

    def _connect(self) -> None:
        """连接到 Redis 服务器，失败时优雅降级"""
        try:
            self.redis_client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=0,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2
            )
            # 测试连接
            self.redis_client.ping()
            self.is_redis_available = True
            logger.info(f"[OK] Redis connected: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
        except (redis.ConnectionError, redis.TimeoutError) as e:
            logger.warning(
                f"[WARNING] Redis connection failed: {e}. "
                f"Falling back to in-memory cache."
            )
            self.is_redis_available = False
            self.redis_client = None

    def get_session(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        获取用户会话数据

        Args:
            user_id: 用户 ID

        Returns:
            会话数据字典，如果不存在返回 None
        """
        key = f"intj_session:{user_id}"

        try:
            if self.is_redis_available and self.redis_client:
                data = self.redis_client.get(key)
                if data:
                    return json.loads(data)
            else:
                # 使用内存缓存
                data = self.memory_cache.get(key)
                if data:
                    return json.loads(data)
        except Exception as e:
            logger.error(f"[ERROR] Failed to get session for user {user_id}: {e}")

        return None

    def save_session(
        self,
        user_id: str,
        data: Dict[str, Any],
        expire: int = 3600
    ) -> bool:
        """
        保存用户会话数据到 Redis

        Args:
            user_id: 用户 ID
            data: 会话数据字典
            expire: 过期时间（秒），默认 1 小时

        Returns:
            保存是否成功
        """
        key = f"intj_session:{user_id}"

        try:
            json_data = json.dumps(data, ensure_ascii=False)

            if self.is_redis_available and self.redis_client:
                self.redis_client.setex(key, expire, json_data)
                logger.debug(f"[OK] Saved session to Redis for user {user_id}")
            else:
                # 使用内存缓存（注意：内存模式不支持自动过期）
                self.memory_cache[key] = json_data
                logger.debug(f"[OK] Saved session to memory for user {user_id}")

            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to save session for user {user_id}: {e}")
            return False

    def delete_session(self, user_id: str) -> bool:
        """
        删除用户会话数据

        Args:
            user_id: 用户 ID

        Returns:
            删除是否成功
        """
        key = f"intj_session:{user_id}"

        try:
            if self.is_redis_available and self.redis_client:
                self.redis_client.delete(key)
            else:
                self.memory_cache.pop(key, None)

            logger.debug(f"[OK] Deleted session for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to delete session for user {user_id}: {e}")
            return False

    def clear_all(self) -> bool:
        """
        清空所有会话缓存（仅用于测试）

        Returns:
            清空是否成功
        """
        try:
            if self.is_redis_available and self.redis_client:
                # 只删除 intj_session:* 前缀的键
                pattern = "intj_session:*"
                keys = self.redis_client.keys(pattern)
                if keys:
                    self.redis_client.delete(*keys)
                logger.debug(f"[OK] Cleared {len(keys)} session(s) from Redis")
            else:
                self.memory_cache.clear()
                logger.debug("[OK] Cleared all sessions from memory")

            return True
        except Exception as e:
            logger.error(f"[ERROR] Failed to clear sessions: {e}")
            return False

    def health_check(self) -> Dict[str, Any]:
        """
        健康检查

        Returns:
            健康状态信息
        """
        if self.is_redis_available and self.redis_client:
            try:
                self.redis_client.ping()
                return {
                    "status": "healthy",
                    "backend": "redis",
                    "host": settings.REDIS_HOST,
                    "port": settings.REDIS_PORT
                }
            except Exception as e:
                logger.warning(f"[WARNING] Redis health check failed: {e}")
                # Redis 不可用，降级到内存模式
                self.is_redis_available = False
                self.redis_client = None

        return {
            "status": "degraded",
            "backend": "memory",
            "message": "Using in-memory cache (Redis unavailable)"
        }


# 全局单例实例
redis_client = RedisClient()
