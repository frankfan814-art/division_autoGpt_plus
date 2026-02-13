"""API 限流中间件。

使用令牌桶算法实现接口限流。

安全修复:
- 使用线程安全的字典替代 defaultdict
- 使用 asyncio.Lock 保护并发访问
"""

import time
import asyncio
from dataclasses import dataclass
from typing import Callable
from fastapi import Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

import logging

logger = logging.getLogger(__name__)


@dataclass
class RateLimitConfig:
    """限流配置。"""

    rate: int = 100  # 每分钟请求数
    burst: int = 200  # 突发容量
    exclude_paths: list[str] | None = None

    def __post_init__(self):
        if self.exclude_paths is None:
            self.exclude_paths = ["/health", "/metrics", "/docs", "/redoc", "/openapi.json"]


class RateLimiter:
    """令牌桶限流器（线程安全）。"""

    def __init__(
        self,
        rate: int = 100,  # 每分钟请求数
        burst: int = 200,  # 突发容量
    ) -> None:
        """
        初始化限流器。

        Args:
            rate: 每分钟请求数
            burst: 突发容量（桶大小）
        """
        self.rate = rate  # 令牌/分钟
        self.burst = burst  # 桶容量
        # 安全修复: 使用普通 dict 替代 defaultdict，避免竞态条件
        # 所有访问都在 _lock 保护下进行
        self._tokens: dict[str, float] = {}
        self._last_update: dict[str, float] = {}
        self._lock = asyncio.Lock()

    async def is_allowed(
        self,
        key: str,
        tokens: int = 1,
    ) -> bool:
        """
        检查是否允许请求（线程安全）。

        Args:
            key: 限流键（如 user_id、ip_address）
            tokens: 需要的令牌数

        Returns:
            是否允许请求
        """
        async with self._lock:
            now = time.time()
            # 安全修复: 使用 dict.get() 替代 defaultdict 自动创建
            elapsed = now - self._last_update.get(key, now)

            # 补充令牌
            current_tokens = self._tokens.get(key, float(self.burst))
            self._tokens[key] = min(
                self.burst,
                current_tokens + elapsed * (self.rate / 60),
            )
            self._last_update[key] = now

            # 检查令牌是否足够
            if self._tokens[key] >= tokens:
                self._tokens[key] -= tokens
                return True

            return False

    def get_reset_time(self, key: str) -> float:
        """
        获取令牌重置时间。

        注意: 此方法应在持有锁时调用，或用于只读展示。
        """
        tokens = self._tokens.get(key, float(self.burst))
        if tokens >= self.burst:
            return 0
        # 计算需要等待多久才能获得足够的令牌
        return (1 - tokens / self.burst) * (60 / self.rate)

    def get_tokens(self, key: str) -> float:
        """
        获取当前令牌数（线程安全读取）。

        注意: 这是一个近似值，实际令牌数可能在读取后立即改变。
        """
        return self._tokens.get(key, float(self.burst))


class RateLimitMiddleware(BaseHTTPMiddleware):
    """限流中间件。"""

    def __init__(
        self,
        app: ASGIApp,
        rate_limiter: RateLimiter | None = None,
        default_rate: int = 100,
        default_burst: int = 200,
        exclude_paths: list[str] | None = None,
    ) -> None:
        """
        初始化限流中间件。

        Args:
            app: ASGI 应用
            rate_limiter: 自定义限流器（可选）
            default_rate: 默认每分钟请求数
            default_burst: 默认突发容量
            exclude_paths: 排除的路径（不限流）
        """
        super().__init__(app)
        self.rate_limiter = rate_limiter or RateLimiter(default_rate, default_burst)
        self.exclude_paths = set(exclude_paths or ["/health", "/metrics", "/docs", "/redoc", "/openapi.json"])

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """
        处理请求，应用限流。

        Args:
            request: 请求对象
            call_next: 下一个中间件/路由处理器

        Returns:
            响应对象
        """
        # 跳过排除的路径
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        # 获取限流键
        rate_limit_key = self._get_rate_limit_key(request)

        # 检查是否超过限流
        if not await self.rate_limiter.is_allowed(rate_limit_key):
            reset_time = self.rate_limiter.get_reset_time(rate_limit_key)

            logger.warning(
                f"Rate limit exceeded: key={rate_limit_key}, "
                f"path={request.url.path}"
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Rate limit exceeded",
                    "retry_after": int(reset_time),
                },
                headers={
                    "Retry-After": str(int(reset_time)),
                    "X-RateLimit-Limit": str(self.rate_limiter.rate),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time() + reset_time)),
                },
            )

        # 添加限流信息到响应头
        response = await call_next(request)

        # 安全修复: 使用 get_tokens() 方法获取令牌数
        tokens_remaining = int(self.rate_limiter.get_tokens(rate_limit_key))
        response.headers["X-RateLimit-Limit"] = str(self.rate_limiter.rate)
        response.headers["X-RateLimit-Remaining"] = str(tokens_remaining)

        return response

    def _get_rate_limit_key(self, request: Request) -> str:
        """
        获取限流键。

        优先级：
        1. 用户 ID（如果已认证）
        2. API Key（如果使用）
        3. IP 地址

        Args:
            request: 请求对象

        Returns:
            限流键
        """
        # 尝试从请求状态中获取用户信息
        if hasattr(request.state, "user") and request.state.user:
            return f"user:{request.state.user.id}"

        # 尝试从 header 获取 API Key
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"apikey:{api_key[:8]}"  # 只使用前8个字符

        # 使用 IP 地址
        # 从 X-Forwarded-For 或 X-Real-IP 获取真实 IP
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        else:
            ip = request.headers.get("X-Real-IP", "")
            if not ip:
                # 从客户端地址获取
                ip = request.client.host if request.client else "unknown"

        return f"ip:{ip}"


class ScopedRateLimiter:
    """带作用域的限流器（不同端点不同限流策略）。"""

    def __init__(self) -> None:
        """初始化作用域限流器。"""
        self.scopes: dict[str, RateLimiter] = {
            # 默认限流
            "default": RateLimiter(rate=100, burst=200),

            # 引擎执行（更严格）
            "/api/v1/engines/execute": RateLimiter(rate=20, burst=40),

            # 批量操作
            "/batch": RateLimiter(rate=10, burst=20),

            # 质量审核
            "/api/v1/quality": RateLimiter(rate=30, burst=60),
        }

    def get_limiter(self, path: str) -> RateLimiter:
        """根据路径获取对应的限流器。"""
        # 精确匹配
        if path in self.scopes:
            return self.scopes[path]

        # 前缀匹配
        for scope_path, limiter in self.scopes.items():
            if path.startswith(scope_path):
                return limiter

        # 默认限流器
        return self.scopes["default"]


class ScopedRateLimitMiddleware(RateLimitMiddleware):
    """作用域限流中间件。"""

    def __init__(
        self,
        app: ASGIApp,
        scoped_limiter: ScopedRateLimiter | None = None,
        exclude_paths: list[str] | None = None,
    ) -> None:
        """
        初始化作用域限流中间件。

        Args:
            app: ASGI 应用
            scoped_limiter: 作用域限流器
            exclude_paths: 排除的路径
        """
        super().__init__(
            app,
            rate_limiter=None,  # 稍后设置
            exclude_paths=exclude_paths,
        )
        self.scoped_limiter = scoped_limiter or ScopedRateLimiter()

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """处理请求，应用作用域限流。"""
        # 跳过排除的路径
        if request.url.path in self.exclude_paths:
            return await call_next(request)

        # 获取该路径的限流器
        limiter = self.scoped_limiter.get_limiter(request.url.path)

        # 临时替换 rate_limiter
        original_limiter = self.rate_limiter
        self.rate_limiter = limiter

        try:
            return await super().dispatch(request, call_next)
        finally:
            self.rate_limiter = original_limiter
