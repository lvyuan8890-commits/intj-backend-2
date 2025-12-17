# -*- coding: utf-8 -*-
"""
Global Error Handler Middleware
全局异常处理中间件
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging
import traceback
import uuid
from datetime import datetime


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ErrorHandlerMiddleware:
    """全局错误处理中间件"""

    def __init__(self, app, debug: bool = False):
        self.app = app
        self.debug = debug

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        try:
            await self.app(scope, receive, send)
        except Exception as exc:
            await self.handle_exception(request, exc, send)

    async def handle_exception(self, request: Request, exc: Exception, send):
        """处理异常并返回合适的响应"""

        request_id = getattr(request.state, "request_id", "unknown")

        # 记录错误日志
        error_context = {
            "request_id": request_id,
            "path": request.url.path,
            "method": request.method,
            "client_ip": request.client.host,
            "error_type": type(exc).__name__,
            "error_message": str(exc)
        }

        if isinstance(exc, StarletteHTTPException):
            # HTTP 异常（正常的业务错误）
            logger.warning(f"HTTP Exception: {error_context}")

            response = JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": exc.detail,
                    "request_id": request_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )

        elif isinstance(exc, RequestValidationError):
            # 请求验证错误
            logger.warning(f"Validation Error: {error_context}")

            response = JSONResponse(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                content={
                    "error": "Validation Error",
                    "details": exc.errors(),
                    "request_id": request_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )

        else:
            # 未预期的服务器错误
            logger.error(
                f"Unhandled Exception: {error_context}",
                exc_info=True
            )

            # 开发环境返回详细错误
            if self.debug:
                response = JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={
                        "error": "Internal Server Error",
                        "detail": str(exc),
                        "type": type(exc).__name__,
                        "traceback": traceback.format_exc(),
                        "request_id": request_id,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                )
            else:
                # 生产环境返回通用错误
                response = JSONResponse(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    content={
                        "error": "Internal Server Error",
                        "message": "服务器内部错误，请稍后重试",
                        "request_id": request_id,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                )

        # 发送响应
        await response(request.scope, request.receive, send)


def setup_exception_handlers(app):
    """设置异常处理器"""

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        """HTTP 异常处理"""
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.detail,
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """请求验证错误处理"""
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        logger.warning(f"Validation error: {exc.errors()}")

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "Validation Error",
                "details": exc.errors(),
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat()
            }
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """通用异常处理"""
        request_id = getattr(request.state, "request_id", str(uuid.uuid4()))

        logger.error(
            f"Unhandled exception",
            exc_info=True,
            extra={
                "request_id": request_id,
                "path": request.url.path,
                "method": request.method
            }
        )

        # 检查是否是调试模式
        import os
        debug = os.getenv("DEBUG", "false").lower() == "true"

        if debug:
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "Internal Server Error",
                    "detail": str(exc),
                    "type": type(exc).__name__,
                    "traceback": traceback.format_exc(),
                    "request_id": request_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
        else:
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "Internal Server Error",
                    "message": "服务器内部错误，请稍后重试",
                    "request_id": request_id,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
