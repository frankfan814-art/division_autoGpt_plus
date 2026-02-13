"""
速率限制中间件测试

测试速率限制中间件的核心功能：
- 请求速率限制
- 滑动窗口算法
- 限制 exceeded 响应
- 不同用户独立计数
"""

import pytest
import time
import asyncio
from fastapi.testclient import TestClient
from unittest.mock import Mock, AsyncMock, patch

from src.main import app
from src.api.middleware.rate_limit import RateLimiter, RateLimitConfig, RateLimitMiddleware


@pytest.fixture
def rate_limit_config():
    """速率限制配置"""
    return RateLimitConfig(
        rate=10,  # 每分钟请求数
        burst=20,  # 突发容量
    )


class TestRateLimiter:
    """速率限制器测试类"""

    def test_rate_limiter_initialization(self):
        """测试速率限制器初始化"""
        limiter = RateLimiter(rate=100, burst=200)
        assert limiter.rate == 100
        assert limiter.burst == 200

    @pytest.mark.asyncio
    async def test_is_allowed_under_limit(self):
        """测试检查速率限制 - 未超限"""
        limiter = RateLimiter(rate=10, burst=20)

        # 前几个请求应该被允许
        for i in range(5):
            is_allowed = await limiter.is_allowed(f"user-{i}")
            assert is_allowed is True

    @pytest.mark.asyncio
    async def test_is_allowed_over_limit(self):
        """测试检查速率限制 - 超限"""
        limiter = RateLimiter(rate=5, burst=10)
        key = "test-user-123"

        # 消耗所有令牌
        for _ in range(10):
            await limiter.is_allowed(key)

        # 下一个请求应该被拒绝
        is_allowed = await limiter.is_allowed(key)
        assert is_allowed is False

    @pytest.mark.asyncio
    async def test_different_keys_independent(self):
        """测试不同键独立计数"""
        limiter = RateLimiter(rate=5, burst=10)

        # 用户1的请求
        for _ in range(10):
            await limiter.is_allowed("user-1")

        # 用户1应该被限流
        assert await limiter.is_allowed("user-1") is False

        # 用户2应该仍然被允许
        assert await limiter.is_allowed("user-2") is True

    @pytest.mark.asyncio
    async def test_token_replenishment(self):
        """测试令牌补充"""
        limiter = RateLimiter(rate=60, burst=10)  # 每秒1个令牌
        key = "test-user-replenish"

        # 消耗所有令牌
        for _ in range(10):
            await limiter.is_allowed(key)

        # 应该被限流
        assert await limiter.is_allowed(key) is False

        # 等待令牌补充
        await asyncio.sleep(1.1)

        # 应该有新令牌可用
        assert await limiter.is_allowed(key) is True

    def test_get_reset_time(self):
        """测试获取重置时间"""
        limiter = RateLimiter(rate=60, burst=10)
        key = "test-user-reset"

        reset_time = limiter.get_reset_time(key)
        assert isinstance(reset_time, float)
        assert reset_time >= 0


class TestRateLimitConfig:
    """速率限制配置测试类"""

    def test_default_config(self):
        """测试默认配置"""
        config = RateLimitConfig()
        assert config.rate == 100
        assert config.burst == 200
        assert "/health" in config.exclude_paths
        assert "/docs" in config.exclude_paths

    def test_custom_config(self):
        """测试自定义配置"""
        config = RateLimitConfig(
            rate=50,
            burst=100,
            exclude_paths=["/custom-path"]
        )
        assert config.rate == 50
        assert config.burst == 100
        assert "/custom-path" in config.exclude_paths


class TestRateLimitMiddleware:
    """速率限制中间件测试类"""

    def test_middleware_initialization(self):
        """测试中间件初始化"""
        middleware = RateLimitMiddleware(
            app=app,
            default_rate=50,
            default_burst=100,
            exclude_paths=["/test-exclude"]
        )
        assert middleware.rate_limiter.rate == 50
        assert middleware.rate_limiter.burst == 100
        assert "/test-exclude" in middleware.exclude_paths

    def test_get_rate_limit_key_with_ip(self):
        """测试基于 IP 的限流键生成"""
        middleware = RateLimitMiddleware(app=app)

        # 创建 mock request
        mock_request = Mock()
        mock_request.url = Mock()
        mock_request.url.path = "/api/test"
        mock_request.headers = {}
        # 确保 state.user 不存在
        mock_request.state = Mock()
        mock_request.state.user = None

        # Mock client attribute
        mock_request.client = Mock()
        mock_request.client.host = "192.168.1.1"

        key = middleware._get_rate_limit_key(mock_request)
        assert key.startswith("ip:")
        assert "192.168.1.1" in key

    def test_get_rate_limit_key_with_forwarded_header(self):
        """测试基于 X-Forwarded-For 的限流键生成"""
        middleware = RateLimitMiddleware(app=app)

        # 创建 mock request
        mock_request = Mock()
        mock_request.url = Mock()
        mock_request.url.path = "/api/test"
        mock_request.headers = {"X-Forwarded-For": "10.0.0.1, 10.0.0.2"}
        # 确保 state.user 不存在
        mock_request.state = Mock()
        mock_request.state.user = None
        mock_request.client = Mock()

        key = middleware._get_rate_limit_key(mock_request)
        assert key == "ip:10.0.0.1"

    def test_exclude_paths(self):
        """测试排除路径"""
        middleware = RateLimitMiddleware(
            app=app,
            exclude_paths=["/health", "/metrics"]
        )

        assert "/health" in middleware.exclude_paths
        assert "/metrics" in middleware.exclude_paths
        assert "/api/test" not in middleware.exclude_paths


@pytest.mark.asyncio
class TestRateLimitIntegration:
    """速率限制集成测试类"""

    async def test_concurrent_requests(self):
        """测试并发请求"""
        limiter = RateLimiter(rate=100, burst=50)
        key = "concurrent-test"

        # 模拟并发请求
        tasks = [limiter.is_allowed(key) for _ in range(50)]
        results = await asyncio.gather(*tasks)

        # 所有请求都应该成功（在限制内）
        assert all(results)

    async def test_burst_capacity(self):
        """测试突发容量"""
        limiter = RateLimiter(rate=10, burst=20)  # 每分钟10个，突发20个
        key = "burst-test"

        # 发送20个突发请求应该全部成功
        for _ in range(20):
            assert await limiter.is_allowed(key) is True

        # 第21个请求应该失败
        assert await limiter.is_allowed(key) is False

    @pytest.mark.skip(reason="需要真实 Redis 连接或 fakeredis")
    async def test_redis_integration(self):
        """测试 Redis 集成（需要 Redis 环境）"""
        # 此测试需要真实的 Redis 连接或 fakeredis
        pass
