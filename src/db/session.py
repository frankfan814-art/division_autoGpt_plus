"""数据库会话管理。

使用同步 SQLAlchemy 引擎 + run_in_executor 模式，
避免 greenlet_spawn 与 uvicorn 事件循环的兼容性问题。
"""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any, Callable, TypeVar

from sqlalchemy import create_engine, orm
from sqlalchemy.engine import Engine, URL
from sqlalchemy.orm import Session, sessionmaker

from src.config import settings

# 全局变量，延迟初始化
_engine: Engine | None = None
_session_factory: orm.sessionmaker | None = None

T = TypeVar("T")


def get_engine() -> Engine:
    """获取数据库引擎（单例模式，延迟初始化）。"""
    global _engine, _session_factory
    if _engine is None:
        # 构建连接 URL - 使用同步驱动
        db_url = URL.create(
            "postgresql",  # 同步驱动
            username=settings.DB_USER,
            password=settings.DB_PASSWORD,
            host="127.0.0.1" if settings.DB_HOST == "localhost" else settings.DB_HOST,
            port=settings.DB_PORT,
            database=settings.DB_NAME,
        )

        # 使用同步引擎，配置连接池
        _engine = create_engine(
            db_url,
            echo=False,
            pool_size=5,
            max_overflow=10,
            pool_pre_ping=True,  # 检查连接有效性
            pool_recycle=3600,   # 1小时回收连接
        )
        _session_factory = sessionmaker(bind=_engine, autocommit=False, autoflush=False)
    return _engine


def get_session_factory() -> orm.sessionmaker:
    """获取会话工厂（单例模式，延迟初始化）。"""
    if _session_factory is None:
        get_engine()  # 确保引擎已初始化
    return _session_factory


async def _run_in_threadpool(func: Callable[..., T], *args, **kwargs) -> T:
    """在线程池中运行同步函数。

    Args:
        func: 要执行的同步函数
        *args: 位置参数
        **kwargs: 关键字参数

    Returns:
        函数执行结果
    """
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: func(*args, **kwargs))


class AsyncSessionWrapper:
    """异步会话包装器，将同步会话操作转为异步。"""

    def __init__(self, sync_session: Session):
        self._sync_session = sync_session

    async def execute(self, statement, *args, **kwargs):
        """异步执行语句。"""
        sync_result = await _run_in_threadpool(self._sync_session.execute, statement, *args, **kwargs)
        return AsyncResultProxy(sync_result)

    async def scalar(self, *args, **kwargs):
        """异步获取标量值。"""
        return await _run_in_threadpool(self._sync_session.scalar, *args, **kwargs)

    async def scalar_one(self, *args, **kwargs):
        """异步获取标量值（必须返回一行）。"""
        return await _run_in_threadpool(self._sync_session.scalar_one, *args, **kwargs)

    async def scalar_one_or_none(self, *args, **kwargs):
        """异步获取标量值（可能为 None）。"""
        return await _run_in_threadpool(self._sync_session.scalar_one_or_none, *args, **kwargs)

    async def fetchall(self, *args, **kwargs):
        """异步获取所有结果。"""
        return await _run_in_threadpool(self._sync_session.fetchall, *args, **kwargs)

    async def fetchone(self, *args, **kwargs):
        """异步获取一行结果。"""
        return await _run_in_threadpool(self._sync_session.fetchone, *args, **kwargs)

    async def fetchmany(self, *args, **kwargs):
        """异步获取多行结果。"""
        return await _run_in_threadpool(self._sync_session.fetchmany, *args, **kwargs)

    async def commit(self):
        """异步提交事务。"""
        await _run_in_threadpool(self._sync_session.commit)

    async def rollback(self):
        """异步回滚事务。"""
        await _run_in_threadpool(self._sync_session.rollback)

    async def close(self):
        """异步关闭会话。"""
        await _run_in_threadpool(self._sync_session.close)

    def add(self, instance, _warn=True):
        """添加实例到会话（同步操作，无需包装）。"""
        self._sync_session.add(instance, _warn)

    async def delete(self, instance):
        """删除实例。"""
        return await _run_in_threadpool(self._sync_session.delete, instance)

    def merge(self, instance, load=True):
        """合并实例到会话（同步操作，无需包装）。"""
        return self._sync_session.merge(instance, load)

    async def refresh(self, instance, attribute_names=None, with_forced_value=False):
        """刷新实例。"""
        await _run_in_threadpool(
            self._sync_session.refresh, instance, attribute_names, with_forced_value
        )

    def expunge(self, instance):
        """移除实例（同步操作，无需包装）。"""
        self._sync_session.expunge(instance)

    def __getattr__(self, name):
        """代理其他属性到同步会话。"""
        attr = getattr(self._sync_session, name)
        if callable(attr):
            # 如果是可调用对象，包装为异步
            async def wrapped(*args, **kwargs):
                return await _run_in_threadpool(attr, *args, **kwargs)
            return wrapped
        return attr

    async def __aenter__(self):
        """异步上下文管理器入口。"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口。"""
        if exc_type is None:
            await self.commit()
        else:
            await self.rollback()
        await self.close()


class AsyncResultProxy:
    """异步 Result 代理，包装同步 Result 并提供异步方法。"""

    # 显式定义的方法列表，避免 __getattr__ 代理
    _ASYNC_METHODS = frozenset({
        'scalar', 'scalar_one', 'scalar_one_or_none', 'fetchall', 'fetchone',
        'fetchmany', 'all', 'first', 'one', 'one_or_none', 'partitions', 'scalars',
        'close', 'columns', 'mappings'
    })

    def __init__(self, sync_result):
        self._sync_result = sync_result

    async def scalar(self):
        """异步获取标量值。"""
        return await _run_in_threadpool(self._sync_result.scalar)

    async def scalar_one(self):
        """异步获取标量值（必须返回一行）。"""
        return await _run_in_threadpool(self._sync_result.scalar_one)

    async def scalar_one_or_none(self):
        """异步获取标量值（可能为 None）。"""
        return await _run_in_threadpool(self._sync_result.scalar_one_or_none)

    async def fetchall(self):
        """异步获取所有结果。"""
        return await _run_in_threadpool(self._sync_result.fetchall)

    async def fetchone(self):
        """异步获取一行结果。"""
        return await _run_in_threadpool(self._sync_result.fetchone)

    async def fetchmany(self, size=None):
        """异步获取多行结果。"""
        return await _run_in_threadpool(self._sync_result.fetchmany, size)

    async def all(self):
        """异步获取所有结果（作为列表）。"""
        return await _run_in_threadpool(self._sync_result.all)

    async def first(self):
        """异步获取第一行结果。"""
        return await _run_in_threadpool(self._sync_result.first)

    async def one(self):
        """异步获取唯一行结果。"""
        return await _run_in_threadpool(self._sync_result.one)

    async def one_or_none(self):
        """异步获取唯一行结果（可能为 None）。"""
        return await _run_in_threadpool(self._sync_result.one_or_none)

    async def partitions(self, size=None):
        """异步获取分区结果。"""
        return await _run_in_threadpool(self._sync_result.partitions, size)

    async def scalars(self, index=0):
        """异步获取 ScalarResult 并返回 AsyncScalarResultProxy。"""
        sync_scalar_result = await _run_in_threadpool(self._sync_result.scalars, index)
        return AsyncScalarResultProxy(sync_scalar_result)

    async def __aiter__(self):
        """异步迭代器支持。"""
        rows = await _run_in_threadpool(self._sync_result.all)
        return _AsyncIteratorWrapper(iter(rows))

    def __getattr__(self, name):
        """代理其他属性到同步 Result。

        注意：不会覆盖显式定义的异步方法。
        """
        # 避免代理已显式定义的异步方法
        if name in self._ASYNC_METHODS:
            raise AttributeError(f"'{type(self).__name__}' has no attribute '{name}'")

        attr = getattr(self._sync_result, name)
        if callable(attr):
            async def wrapped(*args, **kwargs):
                return await _run_in_threadpool(attr, *args, **kwargs)
            return wrapped
        return attr


class _AsyncIteratorWrapper:
    """异步迭代器包装器。"""

    def __init__(self, sync_iterator):
        self._sync_iterator = sync_iterator

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self._sync_iterator)
        except StopIteration:
            raise StopAsyncIteration


class AsyncScalarResultProxy:
    """异步 ScalarResult 代理，包装同步 ScalarResult 并提供异步方法。"""

    def __init__(self, sync_scalar_result):
        self._sync_scalar_result = sync_scalar_result

    async def all(self):
        """异步获取所有结果（作为列表）。"""
        return await _run_in_threadpool(self._sync_scalar_result.all)

    async def first(self):
        """异步获取第一行结果。"""
        return await _run_in_threadpool(self._sync_scalar_result.first)

    async def one(self):
        """异步获取唯一行结果。"""
        return await _run_in_threadpool(self._sync_scalar_result.one)

    async def one_or_none(self):
        """异步获取唯一行结果（可能为 None）。"""
        return await _run_in_threadpool(self._sync_scalar_result.one_or_none)

    async def __aiter__(self):
        """异步迭代器支持。"""
        rows = await _run_in_threadpool(self._sync_scalar_result.all)
        return _AsyncIteratorWrapper(iter(rows))

    def __getattr__(self, name):
        """代理其他属性到同步 ScalarResult。"""
        attr = getattr(self._sync_scalar_result, name)
        if callable(attr):
            async def wrapped(*args, **kwargs):
                return await _run_in_threadpool(attr, *args, **kwargs)
            return wrapped
        return attr


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSessionWrapper, None]:
    """获取数据库会话（异步接口）。

    在后台线程中执行同步数据库操作，避免事件循环问题。
    """
    session_factory = get_session_factory()
    sync_session = session_factory()

    try:
        async_wrapper = AsyncSessionWrapper(sync_session)
        yield async_wrapper
    finally:
        # 确保事务被提交后再关闭会话
        # 这样可以避免未提交的数据在会话关闭时被回滚
        try:
            await async_wrapper.commit()
        except Exception:
            # 如果提交失败，回滚事务
            await async_wrapper.rollback()
        finally:
            await async_wrapper.close()


# 向后兼容：SessionLocal 返回一个函数，该函数创建 AsyncSessionWrapper
def SessionLocal() -> AsyncSessionWrapper:
    """创建异步会话包装器（向后兼容接口）。"""
    session_factory = get_session_factory()
    sync_session = session_factory()
    return AsyncSessionWrapper(sync_session)


async def init_db() -> None:
    """初始化数据库连接。"""
    try:
        engine = get_engine()
        # 在线程池中测试连接
        await _run_in_threadpool(engine.connect)
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"Database connection check failed: {e}")
        logger.warning("Application will start but database operations may fail")


async def close_db() -> None:
    """关闭数据库连接。"""
    global _engine, _session_factory
    if _engine is not None:
        # 在线程池中关闭引擎
        await _run_in_threadpool(_engine.dispose)
        _engine = None
        _session_factory = None
