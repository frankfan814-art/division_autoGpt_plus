"""Redis 缓存服务。

提供统一的缓存接口，支持 TTL、失效策略、统计等功能。
"""

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import timedelta
from functools import wraps
from typing import Any, Callable, TypeVar, ParamSpec

from redis.asyncio import Redis

from src.db.redis import get_redis

logger = logging.getLogger(__name__)

T = TypeVar("T")
P = ParamSpec("P")


@dataclass
class CacheStats:
    """缓存统计信息。"""

    hits: int = 0
    misses: int = 0
    sets: int = 0
    deletes: int = 0
    errors: int = 0

    @property
    def hit_rate(self) -> float:
        """缓存命中率。"""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0

    def to_dict(self) -> dict[str, int | float]:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "sets": self.sets,
            "deletes": self.deletes,
            "errors": self.errors,
            "hit_rate": self.hit_rate,
        }


class CacheService:
    """
    Redis 缓存服务。

    功能：
    - 基础缓存操作（get/set/delete）
    - TTL 管理
    - 缓存预热
    - 统计信息
    - 命名空间隔离
    """

    # 默认 TTL 配置
    DEFAULT_TTL = timedelta(minutes=5)
    SHORT_TTL = timedelta(minutes=1)
    MEDIUM_TTL = timedelta(hours=1)
    LONG_TTL = timedelta(hours=24)
    VERY_LONG_TTL = timedelta(days=7)

    def __init__(self) -> None:
        """初始化缓存服务。"""
        self._stats = CacheStats()
        self._prefix = "novel_ai"

    def _make_key(self, namespace: str, key: str) -> str:
        """生成缓存键。"""
        return f"{self._prefix}:{namespace}:{key}"

    def _hash_key(self, data: dict[str, Any]) -> str:
        """对数据进行哈希，生成唯一的缓存键。"""
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(json_str.encode()).hexdigest()[:32]

    async def get(
        self,
        namespace: str,
        key: str,
    ) -> str | None:
        """
        获取缓存值。

        Args:
            namespace: 命名空间，如 "projects", "engines"
            key: 缓存键

        Returns:
            缓存值，不存在时返回 None
        """
        try:
            redis = await get_redis()
            cache_key = self._make_key(namespace, key)
            value = await redis.get(cache_key)

            if value is not None:
                self._stats.hits += 1
                logger.debug(f"Cache hit: {cache_key}")
                return value
            else:
                self._stats.misses += 1
                logger.debug(f"Cache miss: {cache_key}")
                return None

        except Exception as e:
            self._stats.errors += 1
            logger.error(f"Cache get error: {e}")
            return None

    async def set(
        self,
        namespace: str,
        key: str,
        value: str | bytes,
        ttl: timedelta | None = None,
    ) -> bool:
        """
        设置缓存值。

        Args:
            namespace: 命名空间
            key: 缓存键
            value: 缓存值
            ttl: 过期时间，默认使用 DEFAULT_TTL

        Returns:
            是否成功
        """
        try:
            redis = await get_redis()
            cache_key = self._make_key(namespace, key)
            ttl_seconds = int(ttl.total_seconds()) if ttl else int(self.DEFAULT_TTL.total_seconds())

            await redis.setex(cache_key, ttl_seconds, value)
            self._stats.sets += 1
            logger.debug(f"Cache set: {cache_key}, TTL: {ttl_seconds}s")
            return True

        except Exception as e:
            self._stats.errors += 1
            logger.error(f"Cache set error: {e}")
            return False

    async def set_json(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl: timedelta | None = None,
    ) -> bool:
        """
        设置 JSON 缓存值。

        Args:
            namespace: 命名空间
            key: 缓存键
            value: 可序列化的 Python 对象
            ttl: 过期时间

        Returns:
            是否成功
        """
        try:
            json_str = json.dumps(value, ensure_ascii=False)
            return await self.set(namespace, key, json_str, ttl)
        except Exception as e:
            self._stats.errors += 1
            logger.error(f"Cache set_json error: {e}")
            return False

    async def get_json(
        self,
        namespace: str,
        key: str,
    ) -> Any | None:
        """
        获取 JSON 缓存值。

        Args:
            namespace: 命名空间
            key: 缓存键

        Returns:
            反序列化后的 Python 对象
        """
        value = await self.get(namespace, key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except json.JSONDecodeError as e:
            logger.error(f"Cache get_json decode error: {e}")
            return None

    async def delete(
        self,
        namespace: str,
        key: str,
    ) -> bool:
        """
        删除缓存值。

        Args:
            namespace: 命名空间
            key: 缓存键

        Returns:
            是否成功
        """
        try:
            redis = await get_redis()
            cache_key = self._make_key(namespace, key)
            result = await redis.delete(cache_key)
            self._stats.deletes += 1
            logger.debug(f"Cache delete: {cache_key}")
            return result > 0
        except Exception as e:
            self._stats.errors += 1
            logger.error(f"Cache delete error: {e}")
            return False

    async def delete_namespace(
        self,
        namespace: str,
    ) -> int:
        """
        删除整个命名空间下的所有缓存。

        Args:
            namespace: 命名空间

        Returns:
            删除的键数量
        """
        try:
            redis = await get_redis()
            pattern = self._make_key(namespace, "*")
            keys = []
            async for key in redis.scan_iter(match=pattern):
                keys.append(key)

            if keys:
                await redis.delete(*keys)
                self._stats.deletes += len(keys)
                logger.info(f"Cache delete_namespace: {namespace}, count: {len(keys)}")
            return len(keys)
        except Exception as e:
            self._stats.errors += 1
            logger.error(f"Cache delete_namespace error: {e}")
            return 0

    async def exists(
        self,
        namespace: str,
        key: str,
    ) -> bool:
        """
        检查缓存是否存在。

        Args:
            namespace: 命名空间
            key: 缓存键

        Returns:
            是否存在
        """
        try:
            redis = await get_redis()
            cache_key = self._make_key(namespace, key)
            return await redis.exists(cache_key) > 0
        except Exception as e:
            logger.error(f"Cache exists error: {e}")
            return False

    async def expire(
        self,
        namespace: str,
        key: str,
        ttl: timedelta,
    ) -> bool:
        """
        设置缓存过期时间。

        Args:
            namespace: 命名空间
            key: 缓存键
            ttl: 过期时间

        Returns:
            是否成功
        """
        try:
            redis = await get_redis()
            cache_key = self._make_key(namespace, key)
            ttl_seconds = int(ttl.total_seconds())
            return await redis.expire(cache_key, ttl_seconds)
        except Exception as e:
            logger.error(f"Cache expire error: {e}")
            return False

    async def ttl(
        self,
        namespace: str,
        key: str,
    ) -> int | None:
        """
        获取缓存剩余时间。

        Args:
            namespace: 命名空间
            key: 缓存键

        Returns:
            剩余秒数，-1 表示永不过期，-2 表示不存在
        """
        try:
            redis = await get_redis()
            cache_key = self._make_key(namespace, key)
            return await redis.ttl(cache_key)
        except Exception as e:
            logger.error(f"Cache ttl error: {e}")
            return None

    async def warm_up(
        self,
        data: dict[str, dict[str, Any]],
        namespace: str,
        ttl: timedelta | None = None,
    ) -> int:
        """
        缓存预热。

        Args:
            data: 预热数据 {key: value}
            namespace: 命名空间
            ttl: 过期时间

        Returns:
            成功设置的数量
        """
        count = 0
        for key, value in data.items():
            if isinstance(value, (str, bytes)):
                success = await self.set(namespace, key, value, ttl)
            else:
                success = await self.set_json(namespace, key, value, ttl)
            if success:
                count += 1
        logger.info(f"Cache warm_up: {namespace}, count: {count}/{len(data)}")
        return count

    def get_stats(self) -> dict[str, int | float]:
        """获取缓存统计信息。"""
        return self._stats.to_dict()

    def reset_stats(self) -> None:
        """重置缓存统计信息。"""
        self._stats = CacheStats()


# 全局缓存服务实例
_cache_service: CacheService | None = None


def get_cache_service() -> CacheService:
    """获取全局缓存服务实例。"""
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service


def cached(
    namespace: str,
    ttl: timedelta | None = None,
    key_func: Callable[..., str] | None = None,
):
    """
    缓存装饰器。

    Args:
        namespace: 缓存命名空间
        ttl: 过期时间
        key_func: 自定义键生成函数，接收函数参数返回缓存键

    用法：
        @cached("projects", ttl=CacheService.MEDIUM_TTL)
        async def get_project(project_id: str):
            ...
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            cache = get_cache_service()

            # 生成缓存键
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                # 默认使用函数名和参数哈希
                key_parts = [func.__name__]
                if args:
                    key_parts.extend(str(a) for a in args)
                if kwargs:
                    key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
                cache_key = ":".join(key_parts)

            # 尝试从缓存获取
            cached_value = await cache.get_json(namespace, cache_key)
            if cached_value is not None:
                return cached_value

            # 执行函数并缓存结果
            result = await func(*args, **kwargs)
            await cache.set_json(namespace, cache_key, result, ttl)
            return result

        return wrapper
    return decorator


def invalidate_cache(
    namespace: str,
    key_func: Callable[..., str] | None = None,
):
    """
    缓存失效装饰器。

    用于在执行写操作后自动失效相关缓存。

    Args:
        namespace: 缓存命名空间
        key_func: 要失效的键生成函数

    用法：
        @invalidate_cache("projects")
        async def update_project(project_id: str, data: dict):
            ...
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            result = await func(*args, **kwargs)

            cache = get_cache_service()

            # 失效特定缓存
            if key_func:
                cache_key = key_func(*args, **kwargs)
                await cache.delete(namespace, cache_key)
            else:
                # 失效整个命名空间
                await cache.delete_namespace(namespace)

            return result

        return wrapper
    return decorator
