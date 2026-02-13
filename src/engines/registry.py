"""引擎注册中心 - 管理所有引擎的注册、发现和生命周期。

安全修复:
- 全局单例使用线程锁保护，防止竞态条件
- 使用双重检查锁模式提高性能
"""

import inspect
import logging
import threading
from collections import OrderedDict
from typing import Any

from src.engines.base import BaseEngine
from src.engines.task import EngineCategory
from src.services.llm_client import LLMClient
from src.prompts.builder import PromptBuilder

logger = logging.getLogger(__name__)


class EngineRegistry:
    """
    引擎注册中心。

    功能：
    - 引擎注册与发现
    - 引擎依赖管理
    - 引擎健康检查
    - 引擎实例管理
    """

    def __init__(self) -> None:
        """初始化引擎注册中心。"""
        # 按注册顺序存储引擎（保证依赖顺序）
        self._engines: OrderedDict[str, type[BaseEngine]] = OrderedDict()
        # 引擎实例缓存
        self._instances: dict[str, BaseEngine] = {}
        # 引擎元信息缓存
        self._metadata: dict[str, dict[str, Any]] = {}

    def register(self, engine_class: type[BaseEngine]) -> None:
        """
        注册引擎类。

        Args:
            engine_class: 引擎类（必须是 BaseEngine 的子类）

        Raises:
            ValueError: 引擎类不合法或引擎 ID 已存在
        """
        # 验证引擎类
        if not inspect.isclass(engine_class):
            raise ValueError(f"{engine_class} 不是类")

        if not issubclass(engine_class, BaseEngine):
            raise ValueError(f"{engine_class.__name__} 必须继承 BaseEngine")

        # 获取引擎 ID
        engine_id = getattr(engine_class, "engine_id", None)
        if not engine_id:
            raise ValueError(f"{engine_class.__name__} 必须定义 engine_id")

        # 检查重复注册
        if engine_id in self._engines:
            logger.warning(f"引擎 {engine_id} 已存在，将被覆盖")

        # 注册引擎
        self._engines[engine_id] = engine_class
        logger.info(f"引擎注册成功: {engine_id} ({engine_class.__name__})")

    def register_multiple(self, engine_classes: list[type[BaseEngine]]) -> None:
        """
        批量注册引擎。

        Args:
            engine_classes: 引擎类列表
        """
        for engine_class in engine_classes:
            self.register(engine_class)

    def unregister(self, engine_id: str) -> None:
        """
        注销引擎。

        Args:
            engine_id: 引擎 ID
        """
        if engine_id in self._engines:
            del self._engines[engine_id]
            # 清理实例缓存
            if engine_id in self._instances:
                del self._instances[engine_id]
            if engine_id in self._metadata:
                del self._metadata[engine_id]
            logger.info(f"引擎注销成功: {engine_id}")

    def get_engine_class(self, engine_id: str) -> type[BaseEngine] | None:
        """
        获取引擎类。

        Args:
            engine_id: 引擎 ID

        Returns:
            引擎类，不存在返回 None
        """
        return self._engines.get(engine_id)

    def get_instance(
        self,
        engine_id: str,
        llm_client: LLMClient | None = None,
        prompt_builder: PromptBuilder | None = None,
    ) -> BaseEngine | None:
        """
        获取引擎实例（单例模式）。

        Args:
            engine_id: 引擎 ID
            llm_client: LLM 客户端
            prompt_builder: Prompt 构建器

        Returns:
            引擎实例，不存在返回 None
        """
        # 检查缓存
        if engine_id in self._instances:
            return self._instances[engine_id]

        # 创建新实例
        engine_class = self.get_engine_class(engine_id)
        if not engine_class:
            logger.warning(f"引擎不存在: {engine_id}")
            return None

        instance = engine_class(llm_client=llm_client, prompt_builder=prompt_builder)
        self._instances[engine_id] = instance
        return instance

    def get_metadata(self, engine_id: str) -> dict[str, Any] | None:
        """
        获取引擎元信息。

        Args:
            engine_id: 引擎 ID

        Returns:
            引擎元信息，不存在返回 None
        """
        # 检查缓存
        if engine_id in self._metadata:
            return self._metadata[engine_id]

        # 获取引擎类
        engine_class = self.get_engine_class(engine_id)
        if not engine_class:
            return None

        # 创建临时实例获取元信息
        instance = engine_class()
        metadata = instance.get_metadata()
        self._metadata[engine_id] = metadata
        return metadata

    def list_engines(
        self,
        category: EngineCategory | None = None,
    ) -> list[dict[str, Any]]:
        """
        列出所有引擎。

        Args:
            category: 过滤指定分类的引擎

        Returns:
            引擎元信息列表
        """
        engines = []
        for engine_id in self._engines:
            metadata = self.get_metadata(engine_id)
            if metadata and (category is None or metadata.get("category") == category):
                engines.append(metadata)
        return engines

    def get_engine_ids(self) -> list[str]:
        """获取所有已注册的引擎 ID。"""
        return list(self._engines.keys())

    def exists(self, engine_id: str) -> bool:
        """检查引擎是否存在。"""
        return engine_id in self._engines

    def get_dependencies(self, engine_id: str) -> list[str]:
        """
        获取引擎的依赖列表。

        Args:
            engine_id: 引擎 ID

        Returns:
            依赖的引擎 ID 列表
        """
        metadata = self.get_metadata(engine_id)
        return metadata.get("dependencies", []) if metadata else []

    def validate_dependencies(self, engine_id: str) -> bool:
        """
        验证引擎的所有依赖是否已注册。

        Args:
            engine_id: 引擎 ID

        Returns:
            所有依赖都已注册返回 True
        """
        dependencies = self.get_dependencies(engine_id)
        for dep_id in dependencies:
            if not self.exists(dep_id):
                logger.error(f"引擎 {engine_id} 的依赖 {dep_id} 未注册")
                return False
        return True

    def get_execution_order(self, engine_id: str) -> list[str]:
        """
        获取引擎的执行顺序（包括所有依赖）。

        使用拓扑排序确保依赖引擎先执行。

        Args:
            engine_id: 引擎 ID

        Returns:
            按执行顺序排列的引擎 ID 列表
        """
        visited: set[str] = set()
        order: list[str] = []

        def visit(eid: str) -> None:
            if eid in visited:
                return
            visited.add(eid)

            # 先访问依赖
            for dep_id in self.get_dependencies(eid):
                visit(dep_id)

            order.append(eid)

        visit(engine_id)
        return order

    def clear_instances(self) -> None:
        """清理所有引擎实例缓存。"""
        self._instances.clear()
        self._metadata.clear()
        logger.debug("引擎实例缓存已清理")

    def health_check(self, engine_id: str) -> bool:
        """
        引擎健康检查。

        Args:
            engine_id: 引擎 ID

        Returns:
            引擎健康返回 True
        """
        return self.exists(engine_id) and self.validate_dependencies(engine_id)

    def get_stats(self) -> dict[str, Any]:
        """
        获取注册中心统计信息。

        Returns:
            统计信息字典
        """
        return {
            "total_engines": len(self._engines),
            "cached_instances": len(self._instances),
            "engine_ids": list(self._engines.keys()),
        }


# 全局单例实例
# 安全修复: 使用线程锁保护单例初始化，防止竞态条件
_registry: EngineRegistry | None = None
_registry_lock = threading.Lock()


def get_registry() -> EngineRegistry:
    """
    获取全局引擎注册中心实例（线程安全）。

    使用双重检查锁模式确保:
    1. 线程安全: 多线程并发时只有一个实例被创建
    2. 性能优化: 实例创建后不再获取锁
    """
    global _registry
    if _registry is None:
        with _registry_lock:
            # 双重检查: 再次确认实例未被其他线程创建
            if _registry is None:
                _registry = EngineRegistry()
    return _registry


def register_engine(engine_class: type[BaseEngine]) -> type[BaseEngine]:
    """
    引擎注册装饰器。

    使用方式：
    ```python
    @register_engine
    class M01ProjectPositioning(BaseEngine):
        engine_id = "engine.project-position"
        ...
    ```

    Args:
        engine_class: 引擎类

    Returns:
        原引擎类
    """
    get_registry().register(engine_class)
    return engine_class
