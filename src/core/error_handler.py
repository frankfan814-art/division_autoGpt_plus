"""全局错误处理中间件。"""

import logging
import traceback
from typing import Any

from fastapi import Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from src.core.exceptions import AppException, ErrorCode

logger = logging.getLogger(__name__)


async def app_exception_handler(
    request: Request, exc: AppException
) -> JSONResponse:
    """
    处理应用异常。

    Args:
        request: 请求对象
        exc: 应用异常

    Returns:
        JSON 响应
    """
    # 确定状态码
    status_code = _get_status_code_for_error(exc.code)

    # 构建错误响应
    error_response = {
        "success": False,
        "error": {
            "code": exc.code.value,
            "message": exc.message,
            "details": exc.details if exc.details else None,
        },
        "request_id": getattr(request.state, "request_id", None),
    }

    # 记录日志
    logger.error(
        f"AppException: {exc.code.value} - {exc.message}",
        extra={
            "error_code": exc.code.value,
            "details": exc.details,
            "path": request.url.path,
            "method": request.method,
        },
    )

    return JSONResponse(
        status_code=status_code,
        content=error_response,
    )


async def validation_exception_handler(
    request: Request, exc: ValidationError
) -> JSONResponse:
    """
    处理 Pydantic 验证异常。

    Args:
        request: 请求对象
        exc: 验证异常

    Returns:
        JSON 响应
    """
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"],
        })

    error_response = {
        "success": False,
        "error": {
            "code": ErrorCode.VALIDATION_ERROR.value,
            "message": "数据验证失败",
            "details": {"validation_errors": errors},
        },
        "request_id": getattr(request.state, "request_id", None),
    }

    logger.warning(
        f"Validation error: {len(errors)} field(s)",
        extra={"validation_errors": errors, "path": request.url.path},
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response,
    )


async def generic_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """
    处理通用异常。

    Args:
        request: 请求对象
        exc: 异常

    Returns:
        JSON 响应
    """
    # 记录完整的错误堆栈
    logger.error(
        f"Unhandled exception: {type(exc).__name__} - {str(exc)}",
        exc_info=True,
        extra={
            "path": request.url.path,
            "method": request.method,
        },
    )

    error_response = {
        "success": False,
        "error": {
            "code": ErrorCode.INTERNAL_ERROR.value,
            "message": "服务器内部错误",
            "details": None if not logger.level <= logging.DEBUG else {
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "traceback": traceback.format_exc(),
            },
        },
        "request_id": getattr(request.state, "request_id", None),
    }

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response,
    )


def _get_status_code_for_error(code: ErrorCode) -> int:
    """
    根据错误码获取 HTTP 状态码。

    Args:
        code: 错误码

    Returns:
        HTTP 状态码
    """
    mapping = {
        # 认证相关
        ErrorCode.UNAUTHORIZED: status.HTTP_401_UNAUTHORIZED,
        ErrorCode.TOKEN_EXPIRED: status.HTTP_401_UNAUTHORIZED,
        ErrorCode.TOKEN_INVALID: status.HTTP_401_UNAUTHORIZED,
        ErrorCode.FORBIDDEN: status.HTTP_403_FORBIDDEN,
        ErrorCode.USER_NOT_FOUND: status.HTTP_404_NOT_FOUND,
        ErrorCode.USER_ALREADY_EXISTS: status.HTTP_409_CONFLICT,
        ErrorCode.INVALID_CREDENTIALS: status.HTTP_401_UNAUTHORIZED,
        ErrorCode.API_KEY_INVALID: status.HTTP_401_UNAUTHORIZED,
        ErrorCode.API_KEY_EXPIRED: status.HTTP_401_UNAUTHORIZED,

        # 项目相关
        ErrorCode.PROJECT_NOT_FOUND: status.HTTP_404_NOT_FOUND,
        ErrorCode.PROJECT_ALREADY_EXISTS: status.HTTP_409_CONFLICT,
        ErrorCode.PROJECT_INVALID_STATUS: status.HTTP_400_BAD_REQUEST,

        # 引擎相关
        ErrorCode.ENGINE_NOT_FOUND: status.HTTP_404_NOT_FOUND,
        ErrorCode.ENGINE_DEPENDENCY_MISSING: status.HTTP_400_BAD_REQUEST,
        ErrorCode.ENGINE_EXECUTION_FAILED: status.HTTP_500_INTERNAL_SERVER_ERROR,
        ErrorCode.ENGINE_INVALID_INPUT: status.HTTP_400_BAD_REQUEST,
        ErrorCode.ENGINE_OUTPUT_INVALID: status.HTTP_422_UNPROCESSABLE_ENTITY,

        # 章节相关
        ErrorCode.CHAPTER_NOT_FOUND: status.HTTP_404_NOT_FOUND,
        ErrorCode.CHAPTER_ALREADY_EXISTS: status.HTTP_409_CONFLICT,
        ErrorCode.CHAPTER_INVALID_NUMBER: status.HTTP_400_BAD_REQUEST,
        ErrorCode.CHAPTER_CONTENT_EMPTY: status.HTTP_400_BAD_REQUEST,

        # 人物相关
        ErrorCode.CHARACTER_NOT_FOUND: status.HTTP_404_NOT_FOUND,
        ErrorCode.CHARACTER_ALREADY_EXISTS: status.HTTP_409_CONFLICT,
        ErrorCode.CHARACTER_INVALID_ROLE: status.HTTP_400_BAD_REQUEST,

        # 质量审核相关
        ErrorCode.QUALITY_CHECK_FAILED: status.HTTP_422_UNPROCESSABLE_ENTITY,
        ErrorCode.QUALITY_RULE_VIOLATED: status.HTTP_422_UNPROCESSABLE_ENTITY,
        ErrorCode.QUALITY_SCORE_TOO_LOW: status.HTTP_422_UNPROCESSABLE_ENTITY,

        # RAG 相关
        ErrorCode.RETRIEVAL_FAILED: status.HTTP_500_INTERNAL_SERVER_ERROR,
        ErrorCode.EMBEDDING_FAILED: status.HTTP_500_INTERNAL_SERVER_ERROR,
        ErrorCode.INDEXING_FAILED: status.HTTP_500_INTERNAL_SERVER_ERROR,

        # 数据库相关
        ErrorCode.DATABASE_ERROR: status.HTTP_500_INTERNAL_SERVER_ERROR,
        ErrorCode.RECORD_NOT_FOUND: status.HTTP_404_NOT_FOUND,
        ErrorCode.RECORD_ALREADY_EXISTS: status.HTTP_409_CONFLICT,

        # 通用错误
        ErrorCode.VALIDATION_ERROR: status.HTTP_422_UNPROCESSABLE_ENTITY,
        ErrorCode.INTERNAL_ERROR: status.HTTP_500_INTERNAL_SERVER_ERROR,
        ErrorCode.NOT_IMPLEMENTED: status.HTTP_501_NOT_IMPLEMENTED,
        ErrorCode.RATE_LIMIT_EXCEEDED: status.HTTP_429_TOO_MANY_REQUESTS,
        ErrorCode.SERVICE_UNAVAILABLE: status.HTTP_503_SERVICE_UNAVAILABLE,
        ErrorCode.NOT_FOUND: status.HTTP_404_NOT_FOUND,
    }

    return mapping.get(code, status.HTTP_500_INTERNAL_SERVER_ERROR)


def setup_error_handlers(app) -> None:
    """
    设置全局错误处理器。

    Args:
        app: FastAPI 应用实例
    """
    from fastapi.exceptions import RequestValidationError

    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
