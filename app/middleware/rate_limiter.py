# -*- coding: utf-8 -*-
"""
Rate Limiting Middleware
API 速率限制中间件
"""

from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Dict, Tuple
import time
from collections import defaultdict
import threading


class InMemoryRateLimiter:
    """内存级速率限制器（生产环境应使用 Redis）"""

    def __init__(self):
        self.requests: Dict[str, list] = defaultdict(list)
        self.lock = threading.Lock()

    def is_allowed(self, key: str, max_requests: int, window_seconds: int) -> Tuple[bool, dict]:
        """
        检查是否允许请求

        Args:
            key: 限流键（通常是 IP 地址）
            max_requests: 时间窗口内最大请求数
            window_seconds: 时间窗口（秒）

        Returns:
            (是否允许, 速率限制信息)
        """
        now = time.time()
        window_start = now - window_seconds

        with self.lock:
            # 清除过期的请求记录
            self.requests[key] = [
                timestamp for timestamp in self.requests[key]
                if timestamp > window_start
            ]

            current_count = len(self.requests[key])

            # 检查是否超过限制
            if current_count >= max_requests:
                oldest_request = min(self.requests[key])
                retry_after = int(oldest_request + window_seconds - now)

                return False, {
                    "limit": max_requests,
                    "remaining": 0,
                    "reset": int(oldest_request + window_seconds),
                    "retry_after": max(retry_after, 1)
                }

            # 记录当前请求
            self.requests[key].append(now)

            return True, {
                "limit": max_requests,
                "remaining": max_requests - current_count - 1,
                "reset": int(now + window_seconds)
            }


class RateLimitMiddleware(BaseHTTPMiddleware):
    """速率限制中间件"""

    def __init__(self, app, limiter: InMemoryRateLimiter = None):
        super().__init__(app)
        self.limiter = limiter or InMemoryRateLimiter()

        # 不同端点的速率限制配置
        self.rate_limits = {
            "/api/v1/auth/login": (5, 60),      # 登录: 每分钟5次
            "/api/v1/auth/register": (3, 300),  # 注册: 每5分钟3次
            "/api/v1/chat/chat": (30, 60),      # 对话: 每分钟30次
            "/api/v1/intj": (20, 60),           # INTJ训练: 每分钟20次
            "default": (60, 60)                 # 默认: 每分钟60次
        }

    def get_client_ip(self, request: Request) -> str:
        """获取客户端 IP 地址"""
        # 优先从 X-Forwarded-For 获取（反向代理场景）
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()

        # 从 X-Real-IP 获取
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # 直接连接
        return request.client.host

    def get_rate_limit(self, path: str) -> Tuple[int, int]:
        """
        获取路径的速率限制配置

        Returns:
            (max_requests, window_seconds)
        """
        # 精确匹配
        if path in self.rate_limits:
            return self.rate_limits[path]

        # 前缀匹配
        for prefix, limits in self.rate_limits.items():
            if path.startswith(prefix):
                return limits

        # 返回默认配置
        return self.rate_limits["default"]

    async def dispatch(self, request: Request, call_next):
        """处理请求"""

        # 跳过健康检查和文档端点
        if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)

        # 获取客户端IP和速率限制配置
        client_ip = self.get_client_ip(request)
        max_requests, window_seconds = self.get_rate_limit(request.url.path)

        # 检查速率限制
        key = f"{client_ip}:{request.url.path}"
        allowed, rate_info = self.limiter.is_allowed(key, max_requests, window_seconds)

        # 添加速率限制响应头
        response = None
        if allowed:
            response = await call_next(request)
            response.headers["X-RateLimit-Limit"] = str(rate_info["limit"])
            response.headers["X-RateLimit-Remaining"] = str(rate_info["remaining"])
            response.headers["X-RateLimit-Reset"] = str(rate_info["reset"])
        else:
            # 请求被限流
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Rate limit exceeded",
                    "message": f"请求过于频繁，请在 {rate_info['retry_after']} 秒后重试",
                    "limit": rate_info["limit"],
                    "retry_after": rate_info["retry_after"]
                },
                headers={
                    "Retry-After": str(rate_info["retry_after"]),
                    "X-RateLimit-Limit": str(rate_info["limit"]),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(rate_info["reset"])
                }
            )

        return response


# 全局速率限制器实例
rate_limiter = InMemoryRateLimiter()
