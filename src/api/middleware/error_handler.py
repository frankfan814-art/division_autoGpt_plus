"""全局异常处理和中间件。"""

import logging
import uuid
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from src.core.exceptions import AppException, ErrorCode
from src.core.error_handler import (
    app_exception_handler,
    validation_exception_handler,
    generic_exception_handler,
)

logger = logging.getLogger(__name__)


async def request_id_middleware(request: Request, call_next):
    """
    请求 ID 中间件 - 为每个请求生成唯一 ID。

    Args:
        request: 请求对象
        call_next: 下一个中间件/路由处理器

    Returns:
        响应对象
    """
    # 生成或获取请求 ID
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())

    # 存储到请求状态
    request.state.request_id = request_id

    # 处理请求
    response = await call_next(request)

    # 添加请求 ID 到响应头
    response.headers["X-Request-ID"] = request_id

    return response


async def logging_middleware(request: Request, call_next):
    """
    日志记录中间件。

    Args:
        request: 请求对象
        call_next: 下一个中间件/路由处理器

    Returns:
        响应对象
    """
    request_id = getattr(request.state, "request_id", "unknown")

    logger.info(
        f"Request: {request.method} {request.url.path}",
        extra={
            "request_id": request_id,
            "trace_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "query_params": str(request.query_params),
            "client": request.client.host if request.client else None,
        },
    )

    response = await call_next(request)

    logger.info(
        f"Response: {response.status_code}",
        extra={
            "request_id": request_id,
            "trace_id": request_id,
            "status_code": response.status_code,
        },
    )

    return response


# 兼容旧的错误类（用于平滑迁移）
# 这些类已弃用，请使用 src.core.exceptions 中的 AppException
class AppError(Exception):
    """旧的 AppError 类，已弃用。"""

    def __init__(
        self,
        code: int,
        message: str,
        details: dict[str, Any] | None = None,
    ):
        self.code = code
        self.message = message
        self.details = details or {}
        logger.warning(
            f"Using deprecated AppError, please use AppException from src.core.exceptions"
        )


class EngineError(AppError):
    """旧的 EngineError 类，已弃用。请使用 AppException。"""
    ...


class LegacyValidationError(AppError):
    """旧的 ValidationError 类，已弃用。请使用 AppException。"""
    ...


class AuthError(AppError):
    """旧的 AuthError 类，已弃用。请使用 AppException。"""
    ...


class NotFoundError(AppError):
    """旧的 NotFoundError 类，已弃用。请使用 AppException。"""
    ...


def setup_error_handlers(app: FastAPI) -> None:
    """
    设置全局错误处理器。

    Args:
        app: FastAPI 应用实例
    """
    # 新的错误处理器（使用 AppException）
    handler_app_exception = app_exception_handler  # type: ignore
    handler_validation_exception = validation_exception_handler  # type: ignore
    handler_generic_exception = generic_exception_handler  # type: ignore

    app.add_exception_handler(AppException, handler_app_exception)  # type: ignore
    app.add_exception_handler(RequestValidationError, handler_validation_exception)  # type: ignore
    app.add_exception_handler(Exception, handler_generic_exception)  # type: ignore

    # 旧的错误处理器（兼容性）
    @app.exception_handler(AppError)
    async def legacy_app_error_handler(
        _: Request, exc: AppError
    ) -> JSONResponse:
        """处理旧的 AppError（兼容性）。"""
        status_code = (exc.code // 1000) * 100
        request_id = getattr(_.state, "request_id", None)

        return JSONResponse(
            status_code=status_code,
            content={
                "success": False,
                "error": {
                    "code": str(exc.code),
                    "message": exc.message,
                    "details": exc.details,
                },
                "request_id": request_id,
            },
        )


def setup_middleware(app: FastAPI) -> None:
    """
    设置所有中间件。

    Args:
        app: FastAPI 应用实例
    """
    # 中间件顺序很重要！
    # 1. 请求 ID（最外层）
    app.middleware("http")(request_id_middleware)

    # 2. 日志记录
    app.middleware("http")(logging_middleware)


# ========== 别名函数（用于向后兼容和测试） ==========

def register_error_handlers(app: FastAPI) -> None:
    """
    注册错误处理器（别名函数，向后兼容）。

    Args:
        app: FastAPI 应用实例
    """
    setup_error_handlers(app)
