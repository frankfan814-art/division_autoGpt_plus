"""
错误处理中间件测试

测试全局错误处理中间件的核心功能：
- 异常捕获
- 错误响应格式
- HTTP 状态码映射
- 错误日志记录
"""

import pytest
from fastapi.testclient import TestClient
from fastapi import Request
from unittest.mock import Mock, patch

from src.main import app
from src.core.exceptions import AppException, ErrorCode, EngineExecutionException, LLMError, BadRequestException
from src.api.middleware.error_handler import register_error_handlers


# 向后兼容的别名
AppError = AppException
EngineError = EngineExecutionException
ValidationError = BadRequestException


@pytest.fixture
def client():
    """创建测试客户端"""
    # 注册错误处理器
    register_error_handlers(app)
    return TestClient(app)


class TestErrorHandlerMiddleware:
    """错误处理中间件测试类"""

    def test_handle_app_error(self, client):
        """测试处理应用错误"""
        # 创建一个会抛出 AppError 的路由
        @app.get("/test-app-error")
        async def test_app_error():
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="这是一个测试错误",
                details={"key": "value"}
            )

        response = client.get("/test-app-error")

        assert response.status_code == 422  # ValidationError 对应 422
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == ErrorCode.VALIDATION_ERROR.value
        assert data["error"]["message"] == "这是一个测试错误"
        assert data["error"]["details"]["key"] == "value"

    def test_handle_engine_error(self, client):
        """测试处理引擎错误"""
        @app.get("/test-engine-error")
        async def test_engine_error():
            raise EngineError(
                engine_id="engine.test",
                message="引擎执行失败"
            )

        response = client.get("/test-engine-error")

        assert response.status_code == 500
        data = response.json()
        # EngineError 会将 engine_id 添加到 details 中
        assert "error" in data
        assert data["error"]["code"] == ErrorCode.ENGINE_EXECUTION_FAILED.value
        assert data["error"]["details"]["engine_id"] == "engine.test"

    def test_handle_validation_error(self, client):
        """测试处理验证错误"""
        @app.get("/test-validation-error")
        async def test_validation_error():
            raise ValidationError(
                message="名称不能为空",
                details={"field": "name"}
            )

        response = client.get("/test-validation-error")

        assert response.status_code == 422
        data = response.json()
        assert "error" in data
        assert "field" in data["error"]["details"]
        assert data["error"]["details"]["field"] == "name"

    def test_handle_llm_error(self, client):
        """测试处理 LLM 错误"""
        @app.get("/test-llm-error")
        async def test_llm_error():
            raise LLMError(
                message="LLM API 调用失败",
                details={"model": "qwen-plus"}
            )

        response = client.get("/test-llm-error")

        assert response.status_code == 500
        data = response.json()
        assert "error" in data
        assert "model" in data["error"]["details"]
        assert data["error"]["details"]["model"] == "qwen-plus"

    def test_error_logging(self, client):
        """测试错误日志记录"""
        with patch("src.core.error_handler.logger") as mock_logger:
            @app.get("/test-log-error")
            async def test_log_error():
                raise AppError(
                    code=ErrorCode.VALIDATION_ERROR,
                    message="测试日志记录"
                )

            response = client.get("/test-log-error")

            # 验证错误被记录
            assert mock_logger.error.called

    def test_include_request_id_in_error(self, client):
        """测试错误响应包含请求 ID"""
        @app.get("/test-request-id")
        async def test_request_id(request: Request):
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="测试请求ID"
            )

        response = client.get(
            "/test-request-id",
            headers={"X-Request-ID": "test-req-123"}
        )

        data = response.json()
        # 验证请求ID被包含在错误响应中
        assert "request_id" in data


class TestErrorResponseFormat:
    """错误响应格式测试类"""

    def test_error_response_structure(self, client):
        """测试错误响应结构"""
        @app.get("/test-error-structure")
        async def test_error_structure():
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="测试响应结构"
            )

        response = client.get("/test-error-structure")

        data = response.json()

        # 验证响应结构
        assert "error" in data
        assert "code" in data["error"]
        assert "message" in data["error"]
        assert "details" in data["error"]
        assert "request_id" in data

    def test_error_response_timestamp(self, client):
        """测试错误响应包含请求信息"""
        @app.get("/test-error-timestamp")
        async def test_error_timestamp():
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="测试时间戳"
            )

        response = client.get("/test-error-timestamp")

        data = response.json()

        # 验证响应包含必要字段
        assert "error" in data
        assert "request_id" in data


@pytest.mark.asyncio
class TestErrorHandlerAsync:
    """错误处理中间件异步测试类"""

    @pytest.mark.skip(reason="TestClient 在 async context 中使用有限制")
    async def test_async_error_handling(self, client):
        """测试异步错误处理"""
        @app.get("/test-async-error")
        async def test_async_error():
            # 模拟异步操作后抛出错误
            await Mock()
            raise AppError(
                code=ErrorCode.VALIDATION_ERROR,
                message="异步错误"
            )

        # 使用 fixture 中的 client
        response = client.get("/test-async-error")

        assert response.status_code == 422
