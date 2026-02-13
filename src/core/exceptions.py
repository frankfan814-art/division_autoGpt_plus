"""全局异常定义。"""

from typing import Any
from enum import Enum


class ErrorCode(str, Enum):
    """统一错误码。"""

    # 认证相关 (1xxx)
    UNAUTHORIZED = "1001"
    TOKEN_EXPIRED = "1002"
    TOKEN_INVALID = "1003"
    FORBIDDEN = "1004"
    USER_NOT_FOUND = "1005"
    USER_ALREADY_EXISTS = "1006"
    INVALID_CREDENTIALS = "1007"
    API_KEY_INVALID = "1008"
    API_KEY_EXPIRED = "1009"

    # 项目相关 (2xxx)
    PROJECT_NOT_FOUND = "2001"
    PROJECT_ALREADY_EXISTS = "2002"
    PROJECT_INVALID_STATUS = "2003"
    PROJECT_DELETE_FAILED = "2004"

    # 引擎相关 (3xxx)
    ENGINE_NOT_FOUND = "3001"
    ENGINE_DEPENDENCY_MISSING = "3002"
    ENGINE_EXECUTION_FAILED = "3003"
    ENGINE_INVALID_INPUT = "3004"
    ENGINE_OUTPUT_INVALID = "3005"

    # 章节相关 (4xxx)
    CHAPTER_NOT_FOUND = "4001"
    CHAPTER_ALREADY_EXISTS = "4002"
    CHAPTER_INVALID_NUMBER = "4003"
    CHAPTER_CONTENT_EMPTY = "4004"

    # 人物相关 (5xxx)
    CHARACTER_NOT_FOUND = "5001"
    CHARACTER_ALREADY_EXISTS = "5002"
    CHARACTER_INVALID_ROLE = "5003"

    # 质量审核相关 (6xxx)
    QUALITY_CHECK_FAILED = "6001"
    QUALITY_RULE_VIOLATED = "6002"
    QUALITY_SCORE_TOO_LOW = "6003"

    # RAG 相关 (7xxx)
    RETRIEVAL_FAILED = "7001"
    EMBEDDING_FAILED = "7002"
    INDEXING_FAILED = "7003"

    # 数据库相关 (8xxx)
    DATABASE_ERROR = "8001"
    RECORD_NOT_FOUND = "8002"
    RECORD_ALREADY_EXISTS = "8003"

    # 通用错误 (9xxx)
    VALIDATION_ERROR = "9001"
    INTERNAL_ERROR = "9002"
    NOT_IMPLEMENTED = "9003"
    RATE_LIMIT_EXCEEDED = "9004"
    SERVICE_UNAVAILABLE = "9005"
    NOT_FOUND = "9006"
    INVALID_STATE = "9007"
    INVALID_TRANSITION = "9008"


ERROR_MESSAGES: dict[ErrorCode, str] = {
    # 认证相关
    ErrorCode.UNAUTHORIZED: "未授权，请先登录",
    ErrorCode.TOKEN_EXPIRED: "Token 已过期",
    ErrorCode.TOKEN_INVALID: "Token 无效",
    ErrorCode.FORBIDDEN: "无权限访问此资源",
    ErrorCode.USER_NOT_FOUND: "用户不存在",
    ErrorCode.USER_ALREADY_EXISTS: "用户已存在",
    ErrorCode.INVALID_CREDENTIALS: "用户名或密码错误",
    ErrorCode.API_KEY_INVALID: "API Key 无效",
    ErrorCode.API_KEY_EXPIRED: "API Key 已过期",

    # 项目相关
    ErrorCode.PROJECT_NOT_FOUND: "项目不存在",
    ErrorCode.PROJECT_ALREADY_EXISTS: "项目已存在",
    ErrorCode.PROJECT_INVALID_STATUS: "项目状态无效",
    ErrorCode.PROJECT_DELETE_FAILED: "项目删除失败",

    # 引擎相关
    ErrorCode.ENGINE_NOT_FOUND: "引擎不存在",
    ErrorCode.ENGINE_DEPENDENCY_MISSING: "缺少依赖引擎",
    ErrorCode.ENGINE_EXECUTION_FAILED: "引擎执行失败",
    ErrorCode.ENGINE_INVALID_INPUT: "引擎输入无效",
    ErrorCode.ENGINE_OUTPUT_INVALID: "引擎输出格式无效",

    # 章节相关
    ErrorCode.CHAPTER_NOT_FOUND: "章节不存在",
    ErrorCode.CHAPTER_ALREADY_EXISTS: "章节已存在",
    ErrorCode.CHAPTER_INVALID_NUMBER: "章节号无效",
    ErrorCode.CHAPTER_CONTENT_EMPTY: "章节内容为空",

    # 人物相关
    ErrorCode.CHARACTER_NOT_FOUND: "人物不存在",
    ErrorCode.CHARACTER_ALREADY_EXISTS: "人物已存在",
    ErrorCode.CHARACTER_INVALID_ROLE: "人物角色无效",

    # 质量审核相关
    ErrorCode.QUALITY_CHECK_FAILED: "质量检查失败",
    ErrorCode.QUALITY_RULE_VIOLATED: "违反质量规则",
    ErrorCode.QUALITY_SCORE_TOO_LOW: "质量评分过低",

    # RAG 相关
    ErrorCode.RETRIEVAL_FAILED: "检索失败",
    ErrorCode.EMBEDDING_FAILED: "向量化失败",
    ErrorCode.INDEXING_FAILED: "索引失败",

    # 数据库相关
    ErrorCode.DATABASE_ERROR: "数据库错误",
    ErrorCode.RECORD_NOT_FOUND: "记录不存在",
    ErrorCode.RECORD_ALREADY_EXISTS: "记录已存在",

    # 通用错误
    ErrorCode.VALIDATION_ERROR: "数据验证失败",
    ErrorCode.INTERNAL_ERROR: "内部服务器错误",
    ErrorCode.NOT_IMPLEMENTED: "功能未实现",
    ErrorCode.RATE_LIMIT_EXCEEDED: "请求频率超限",
    ErrorCode.SERVICE_UNAVAILABLE: "服务暂时不可用",
    ErrorCode.NOT_FOUND: "资源不存在",
}


class AppException(Exception):
    """应用异常基类。"""

    def __init__(
        self,
        code: ErrorCode,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """
        初始化异常。

        Args:
            code: 错误码
            message: 错误消息（可选，默认使用预定义消息）
            details: 错误详情（可选）
        """
        self.code = code
        self.message = message or ERROR_MESSAGES.get(code, "未知错误")
        self.details = details or {}
        super().__init__(self.message)


class UnauthorizedException(AppException):
    """未授权异常。"""

    def __init__(self, message: str | None = None, details: dict | None = None) -> None:
        super().__init__(ErrorCode.UNAUTHORIZED, message, details)


class ForbiddenException(AppException):
    """禁止访问异常。"""

    def __init__(self, message: str | None = None, details: dict | None = None) -> None:
        super().__init__(ErrorCode.FORBIDDEN, message, details)


class NotFoundException(AppException):
    """资源不存在异常。"""

    def __init__(
        self,
        resource: str = "资源",
        message: str | None = None,
        details: dict | None = None,
    ) -> None:
        msg = message or f"{resource}不存在"
        super().__init__(ErrorCode.RECORD_NOT_FOUND, msg, details)


class BadRequestException(AppException):
    """错误请求异常。"""

    def __init__(
        self,
        message: str = "请求参数错误",
        details: dict | None = None,
    ) -> None:
        super().__init__(ErrorCode.VALIDATION_ERROR, message, details)


class EngineExecutionException(AppException):
    """引擎执行异常。"""

    def __init__(
        self,
        engine_id: str,
        message: str | None = None,
        details: dict | None = None,
    ) -> None:
        msg = message or f"引擎 {engine_id} 执行失败"
        if details is None:
            details = {}
        details["engine_id"] = engine_id
        super().__init__(ErrorCode.ENGINE_EXECUTION_FAILED, msg, details)


class QualityCheckException(AppException):
    """质量检查异常。"""

    def __init__(
        self,
        message: str = "质量检查未通过",
        details: dict | None = None,
    ) -> None:
        super().__init__(ErrorCode.QUALITY_CHECK_FAILED, message, details)


# ========== 别名类（用于向后兼容和测试） ==========

class AppError(AppException):
    """应用异常基类别名（向后兼容）。"""
    pass


class EngineError(EngineExecutionException):
    """引擎执行异常别名（向后兼容）。"""
    pass


class ValidationError(BadRequestException):
    """验证错误异常别名（向后兼容）。"""

    def __init__(
        self,
        message: str = "数据验证失败",
        details: dict | None = None,
    ) -> None:
        super().__init__(message, details)


class LLMError(AppException):
    """LLM 调用异常。"""

    def __init__(
        self,
        message: str = "LLM 调用失败",
        details: dict | None = None,
    ) -> None:
        super().__init__(ErrorCode.EMBEDDING_FAILED, message, details)


class RAGError(AppException):
    """RAG 检索异常。"""

    def __init__(
        self,
        message: str = "RAG 检索失败",
        details: dict | None = None,
    ) -> None:
        super().__init__(ErrorCode.RETRIEVAL_FAILED, message, details)


class BudgetExceededError(AppException):
    """预算超限异常。"""

    def __init__(
        self,
        message: str = "超出预算限制",
        current_cost: float = 0,
        budget_limit: float = 0,
        details: dict | None = None,
    ) -> None:
        if details is None:
            details = {}
        details.update({
            "current_cost": current_cost,
            "budget_limit": budget_limit,
            "over_budget": current_cost - budget_limit,
        })
        super().__init__(ErrorCode.RATE_LIMIT_EXCEEDED, message, details)
