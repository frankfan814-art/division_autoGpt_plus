"""RAG 检索层 - 三级记忆架构。

功能模块：
- RetrievalCoordinator: 三级记忆检索协调器
- IndexManager: 向量索引管理器
- FactDecayManager: 事实衰减管理器
- FactMerger: 事实合并管理器
- MilestoneChecker: 里程碑校验器
"""

import logging
import json
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
from datetime import datetime, timedelta

import redis.asyncio as redis
from sqlalchemy import select, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from pgvector.sqlalchemy import Vector

from src.config import settings
from src.db.session import get_session
from src.models.vector_chunk import VectorChunk
from src.models.project_setting import ProjectSetting
from src.models.fact import Fact
from src.models.chapter import Chapter
from src.models.foreshadowing import Foreshadowing
from src.services.llm_client import LLMClient
from src.services import get_llm_client

logger = logging.getLogger(__name__)


class MemoryLevel(str, Enum):
    """记忆层级。"""

    L1 = "l1"  # 热记忆：当前生成流水线状态（Redis）
    L2 = "l2"  # 温记忆：最近 N 章的事实与伏笔（PostgreSQL + pgvector）
    L3 = "l3"  # 冷记忆：全书设定与历史章节（PostgreSQL + pgvector）


@dataclass
class Chunk:
    """文本分块。"""

    id: str
    content: str
    level: MemoryLevel
    metadata: dict[str, Any] = field(default_factory=dict)
    embedding: list[float] | None = None
    chapter_number: int | None = None
    source_type: str | None = None  # setting/fact/chapter/foreshadowing


@dataclass
class RetrievalResult:
    """检索结果。"""

    chunks: list[Chunk]
    query: str
    total_count: int
    level: MemoryLevel
    fallback_used: bool = False
    fallback_level: MemoryLevel | None = None
    latency_ms: float | None = None


@dataclass
class RetrievalOptions:
    """检索选项。"""

    top_k: int = 5
    level: MemoryLevel = MemoryLevel.L2
    min_score: float = 0.5
    include_metadata: bool = True
    chapter_range: tuple[int, int] | None = None  # (start, end) 章节范围


class BaseChunker:
    """文本分块基类。"""

    def __init__(self, chunk_size: int = 500, overlap: int = 50) -> None:
        """
        初始化分块器。

        Args:
            chunk_size: 每块大小（字符数）
            overlap: 重叠大小（字符数）
        """
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str, metadata: dict[str, Any] | None = None) -> list[Chunk]:
        """
        分割文本为块。

        Args:
            text: 待分割的文本
            metadata: 元数据

        Returns:
            文本块列表
        """
        chunks = []
        start = 0
        chunk_id = 0

        while start < len(text):
            end = start + self.chunk_size
            chunk_text = text[start:end]

            chunks.append(
                Chunk(
                    id=str(uuid.uuid4()),
                    content=chunk_text,
                    level=MemoryLevel.L3,
                    metadata=metadata or {},
                )
            )

            chunk_id += 1
            start = end - self.overlap

        return chunks


class SettingChunker(BaseChunker):
    """设定文本分块器。"""

    def chunk_setting(
        self,
        setting_type: str,
        content: str,
        project_id: str,
    ) -> list[Chunk]:
        """
        分割设定文本。

        Args:
            setting_type: 设定类型（world/cultivation/faction等）
            content: 设定内容
            project_id: 项目 ID

        Returns:
            设定文本块列表
        """
        metadata = {
            "type": "setting",
            "setting_type": setting_type,
            "project_id": project_id,
        }
        chunks = self.chunk(content, metadata)
        for c in chunks:
            c.source_type = setting_type
            c.level = MemoryLevel.L3  # 设定属于冷记忆
        return chunks


class FactChunker(BaseChunker):
    """事实文本分块器。"""

    def chunk_fact(
        self,
        fact_type: str,
        content: str,
        project_id: str,
        chapter_number: int | None = None,
    ) -> list[Chunk]:
        """
        分割事实文本。

        Args:
            fact_type: 事实类型（character/state/event等）
            content: 事实内容
            project_id: 项目 ID
            chapter_number: 章节号

        Returns:
            事实文本块列表
        """
        metadata = {
            "type": "fact",
            "fact_type": fact_type,
            "project_id": project_id,
            "chapter_number": chapter_number,
        }
        chunks = self.chunk(content, metadata)
        for c in chunks:
            c.chapter_number = chapter_number
            c.source_type = fact_type
            c.level = MemoryLevel.L2  # 事实属于温记忆
        return chunks


class ChapterChunker(BaseChunker):
    """章节文本分块器。"""

    def __init__(self, chunk_size: int = 1000, overlap: int = 100) -> None:
        """章节使用更大的分块。"""
        super().__init__(chunk_size, overlap)

    def chunk_chapter(
        self,
        content: str,
        project_id: str,
        chapter_number: int,
    ) -> list[Chunk]:
        """
        分割章节文本。

        Args:
            content: 章节内容
            project_id: 项目 ID
            chapter_number: 章节号

        Returns:
            章节文本块列表
        """
        metadata = {
            "type": "chapter",
            "project_id": project_id,
            "chapter_number": chapter_number,
        }
        chunks = self.chunk(content, metadata)
        for c in chunks:
            c.chapter_number = chapter_number
            c.source_type = "chapter"
            c.level = MemoryLevel.L3  # 历史章节属于冷记忆
        return chunks


class ForeshadowingChunker(BaseChunker):
    """伏笔文本分块器。"""

    def chunk_foreshadowing(
        self,
        summary: str,
        project_id: str,
        related_chapters: list[int] | None = None,
        resolution_chapter: int | None = None,
        status: str | None = None,
    ) -> list[Chunk]:
        """
        分割伏笔文本。

        Args:
            summary: 伏笔摘要
            project_id: 项目 ID
            related_chapters: 关联章节
            resolution_chapter: 回收章节
            status: 伏笔状态
        """
        metadata = {
            "type": "foreshadowing",
            "project_id": project_id,
            "related_chapters": related_chapters or [],
            "resolution_chapter": resolution_chapter,
            "status": status,
        }
        chunks = self.chunk(summary, metadata)
        for c in chunks:
            c.source_type = "foreshadowing"
            c.level = MemoryLevel.L2  # 伏笔通常属于温记忆
            c.chapter_number = resolution_chapter
        return chunks


class EmbeddingService:
    """向量化服务。"""

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        """
        初始化向量化服务。

        Args:
            llm_client: LLM 客户端
        """
        self.llm = llm_client or get_llm_client()

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        批量文本向量化。

        Args:
            texts: 文本列表

        Returns:
            向量列表
        """
        if not texts:
            return []

        vectors = await self.llm.embed(texts)
        return vectors

    async def embed_chunk(self, chunk: Chunk) -> list[float]:
        """
        文本块向量化。

        Args:
            chunk: 文本块

        Returns:
            向量
        """
        vectors = await self.embed_texts([chunk.content])
        return vectors[0] if vectors else []

    async def embed_chunks(self, chunks: list[Chunk]) -> list[Chunk]:
        """
        批量文本块向量化。

        Args:
            chunks: 文本块列表

        Returns:
            带向量的文本块列表
        """
        if not chunks:
            return []

        texts = [c.content for c in chunks]
        vectors = await self.embed_texts(texts)

        for chunk, vector in zip(chunks, vectors):
            chunk.embedding = vector

        return chunks


class RetrievalCoordinator:
    """
    检索协调器 - 协调三级记忆的检索。

    三级记忆架构：
    - L1 (热): Redis 缓存的当前流水线状态
    - L2 (温): 最近 N 章的事实与伏笔（高频访问）
    - L3 (冷): 全书设定与历史章节（低频访问）
    """

    # Redis 键前缀
    REDIS_L1_PREFIX = "l1:project:"
    REDIS_METRICS_PREFIX = "rag:metrics:"

    # L2 默认章节数（最近多少章）
    L2_DEFAULT_CHAPTER_RANGE = 10

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        llm_client: LLMClient | None = None,
    ) -> None:
        """
        初始化检索协调器。

        Args:
            embedding_service: 向量化服务
            llm_client: LLM 客户端
        """
        self.embedding = embedding_service or EmbeddingService(llm_client)
        self.llm = llm_client
        self._redis: redis.Redis | None = None

        # 分块器
        self.setting_chunker = SettingChunker()
        self.fact_chunker = FactChunker()
        self.chapter_chunker = ChapterChunker()
        self.foreshadowing_chunker = ForeshadowingChunker()

    async def _get_redis(self) -> redis.Redis:
        """获取 Redis 连接。"""
        if self._redis is None:
            self._redis = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._redis

    async def retrieve(
        self,
        query: str,
        project_id: str,
        options: RetrievalOptions | None = None,
    ) -> RetrievalResult:
        """
        执行检索（根据级别自动选择策略）。

        Args:
            query: 检索查询
            project_id: 项目 ID
            options: 检索选项

        Returns:
            检索结果
        """
        import time

        options = options or RetrievalOptions()
        start_time = time.time()

        fallback_used = False
        fallback_level: MemoryLevel | None = None

        try:
            # 根据级别选择检索策略
            if options.level == MemoryLevel.L1:
                chunks = await self._retrieve_l1(query, project_id, options)
            elif options.level == MemoryLevel.L2:
                chunks = await self._retrieve_l2(query, project_id, options)
                if not chunks:
                    # L2 为空则回退到 L3
                    chunks = await self._retrieve_l3(query, project_id, options)
                    fallback_used = True
                    fallback_level = MemoryLevel.L3
            else:
                chunks = await self._retrieve_l3(query, project_id, options)

            latency_ms = (time.time() - start_time) * 1000
            await self._record_metrics(
                project_id=project_id,
                level=options.level,
                latency_ms=latency_ms,
                success=True,
                empty=(len(chunks) == 0),
                fallback_used=fallback_used,
            )

            return RetrievalResult(
                chunks=chunks[: options.top_k],
                query=query,
                total_count=len(chunks),
                level=options.level,
                fallback_used=fallback_used,
                fallback_level=fallback_level,
                latency_ms=latency_ms,
            )
        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000
            await self._record_metrics(
                project_id=project_id,
                level=options.level,
                latency_ms=latency_ms,
                success=False,
                empty=True,
                fallback_used=False,
            )
            logger.error(f"RAG 检索异常: {e}")
            return RetrievalResult(
                chunks=[],
                query=query,
                total_count=0,
                level=options.level,
                fallback_used=False,
                fallback_level=None,
                latency_ms=latency_ms,
            )

    async def _record_metrics(
        self,
        project_id: str,
        level: MemoryLevel,
        latency_ms: float,
        success: bool,
        empty: bool,
        fallback_used: bool,
    ) -> None:
        """记录检索指标到 Redis。"""
        try:
            r = await self._get_redis()
            key = f"{self.REDIS_METRICS_PREFIX}{project_id}"

            await r.hincrby(key, "request_count", 1)
            await r.hincrbyfloat(key, "total_latency_ms", float(latency_ms))
            await r.hset(key, "last_latency_ms", float(latency_ms))
            await r.hincrby(key, f"level_{level.value}_count", 1)

            if not success:
                await r.hincrby(key, "error_count", 1)
            if empty:
                await r.hincrby(key, "empty_count", 1)
            if fallback_used:
                await r.hincrby(key, "fallback_count", 1)

            await self._check_alerts(project_id)
        except Exception as e:
            logger.warning(f"记录 RAG 指标失败: {e}")

    async def _check_alerts(self, project_id: str) -> None:
        """简单阈值告警（基于聚合指标）。"""
        metrics = await self.get_metrics(project_id)
        request_count = metrics.get("request_count", 0)
        if request_count < settings.RAG_ALERT_MIN_REQUESTS:
            return

        error_rate = (
            metrics.get("error_count", 0) / request_count if request_count > 0 else 0
        )
        empty_rate = (
            metrics.get("empty_count", 0) / request_count if request_count > 0 else 0
        )
        fallback_rate = (
            metrics.get("fallback_count", 0) / request_count if request_count > 0 else 0
        )
        avg_latency = metrics.get("avg_latency_ms", 0.0)

        if error_rate >= settings.RAG_ALERT_ERROR_RATE:
            logger.warning(
                f"RAG 告警: error_rate={error_rate:.2%}, project_id={project_id}"
            )
        if empty_rate >= settings.RAG_ALERT_EMPTY_RATE:
            logger.warning(
                f"RAG 告警: empty_rate={empty_rate:.2%}, project_id={project_id}"
            )
        if fallback_rate >= settings.RAG_ALERT_FALLBACK_RATE:
            logger.warning(
                f"RAG 告警: fallback_rate={fallback_rate:.2%}, project_id={project_id}"
            )
        if avg_latency >= settings.RAG_ALERT_AVG_LATENCY_MS:
            logger.warning(
                f"RAG 告警: avg_latency_ms={avg_latency:.1f}, project_id={project_id}"
            )

    async def get_metrics(self, project_id: str) -> dict[str, Any]:
        """获取检索指标。"""
        try:
            r = await self._get_redis()
            key = f"{self.REDIS_METRICS_PREFIX}{project_id}"
            data = await r.hgetall(key)

            def _to_int(value: str | None) -> int:
                try:
                    return int(float(value or 0))
                except Exception:
                    return 0

            def _to_float(value: str | None) -> float:
                try:
                    return float(value or 0)
                except Exception:
                    return 0.0

            request_count = _to_int(data.get("request_count"))
            total_latency_ms = _to_float(data.get("total_latency_ms"))
            avg_latency_ms = total_latency_ms / request_count if request_count > 0 else 0.0

            return {
                "project_id": project_id,
                "request_count": request_count,
                "error_count": _to_int(data.get("error_count")),
                "empty_count": _to_int(data.get("empty_count")),
                "fallback_count": _to_int(data.get("fallback_count")),
                "last_latency_ms": _to_float(data.get("last_latency_ms")),
                "avg_latency_ms": round(avg_latency_ms, 2),
                "level_counts": {
                    "l1": _to_int(data.get("level_l1_count")),
                    "l2": _to_int(data.get("level_l2_count")),
                    "l3": _to_int(data.get("level_l3_count")),
                },
            }
        except Exception as e:
            logger.warning(f"获取 RAG 指标失败: {e}")
            return {
                "project_id": project_id,
                "request_count": 0,
                "error_count": 0,
                "empty_count": 0,
                "fallback_count": 0,
                "last_latency_ms": 0.0,
                "avg_latency_ms": 0.0,
                "level_counts": {"l1": 0, "l2": 0, "l3": 0},
            }

    async def _retrieve_l1(
        self,
        query: str,
        project_id: str,
        options: RetrievalOptions,
    ) -> list[Chunk]:
        """
        L1 热记忆检索（Redis）。

        从 Redis 获取当前流水线状态的缓存数据。
        """
        logger.debug(f"L1 检索: query={query[:50]}...")
        chunks = []

        try:
            r = await self._get_redis()
            key = f"{self.REDIS_L1_PREFIX}{project_id}"

            # 获取 L1 缓存的所有数据
            data = await r.hgetall(key)

            # 简单的关键词匹配
            query_lower = query.lower()
            for field, value in data.items():
                if query_lower in value.lower():
                    chunks.append(
                        Chunk(
                            id=field,
                            content=value,
                            level=MemoryLevel.L1,
                            metadata={"source": "redis_l1"},
                        )
                    )
        except Exception as e:
            logger.error(f"L1 检索失败: {e}")

        return chunks

    async def _retrieve_l2(
        self,
        query: str,
        project_id: str,
        options: RetrievalOptions,
    ) -> list[Chunk]:
        """
        L2 温记忆检索（最近 N 章）。

        使用 pgvector 检索最近 N 章的事实、伏笔和人物状态。
        """
        logger.debug(f"L2 检索: query={query[:50]}...")
        chunks = []

        try:
            # 生成查询向量
            query_vector = await self.embedding.embed_texts([query])
            if not query_vector:
                return chunks
            query_vec = query_vector[0]

            # 确定章节范围
            chapter_range = options.chapter_range
            if chapter_range is None:
                # 默认最近 N 章
                chapter_range = (1, self.L2_DEFAULT_CHAPTER_RANGE)

            # 查询数据库
            async with get_session() as db:
                # 构建向量相似度查询
                stmt = (
                    select(VectorChunk)
                    .where(VectorChunk.project_id == project_id)
                    .where(VectorChunk.memory_level == MemoryLevel.L2)
                    .where(VectorChunk.chapter_number.between(
                        chapter_range[0], chapter_range[1]
                    ))
                    .order_by(VectorChunk.embedding.cosine_distance(query_vec))
                    .limit(options.top_k * 2)  # 多取一些，后续过滤
                )

                result = await db.execute(stmt)
                scalars_result = await result.scalars()
                vector_chunks = await scalars_result.all()

                # 转换为 Chunk 对象
                for vc in vector_chunks:
                    # 计算相似度分数（简化版）
                    score = self._cosine_similarity(query_vec, vc.embedding)
                    if score >= options.min_score:
                        chunks.append(
                            Chunk(
                                id=vc.id,
                                content=vc.content,
                                level=MemoryLevel.L2,
                                metadata=vc.metadata or {},
                                chapter_number=vc.chapter_number,
                                source_type=vc.source_type,
                            )
                        )

        except Exception as e:
            logger.error(f"L2 检索失败: {e}")

        return chunks

    async def _retrieve_l3(
        self,
        query: str,
        project_id: str,
        options: RetrievalOptions,
    ) -> list[Chunk]:
        """
        L3 冷记忆检索（全书设定）。

        使用 pgvector 检索所有设定和历史章节。
        """
        logger.debug(f"L3 检索: query={query[:50]}...")
        chunks = []

        try:
            # 生成查询向量
            query_vector = await self.embedding.embed_texts([query])
            if not query_vector:
                return chunks
            query_vec = query_vector[0]

            # 查询数据库
            async with get_session() as db:
                # 构建向量相似度查询
                stmt = (
                    select(VectorChunk)
                    .where(VectorChunk.project_id == project_id)
                    .where(VectorChunk.memory_level == MemoryLevel.L3)
                    .order_by(VectorChunk.embedding.cosine_distance(query_vec))
                    .limit(options.top_k * 2)
                )

                result = await db.execute(stmt)
                scalars_result = await result.scalars()
                vector_chunks = await scalars_result.all()

                # 转换为 Chunk 对象
                for vc in vector_chunks:
                    score = self._cosine_similarity(query_vec, vc.embedding)
                    if score >= options.min_score:
                        chunks.append(
                            Chunk(
                                id=vc.id,
                                content=vc.content,
                                level=MemoryLevel.L3,
                                metadata=vc.metadata or {},
                                chapter_number=vc.chapter_number,
                                source_type=vc.source_type,
                            )
                        )

        except Exception as e:
            logger.error(f"L3 检索失败: {e}")

        return chunks

    def _cosine_similarity(
        self, vec1: list[float], vec2: list[float]
    ) -> float:
        """
        计算余弦相似度。

        Args:
            vec1: 向量1
            vec2: 向量2

        Returns:
            相似度分数 [0, 1]
        """
        import math

        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    async def index_chunk(self, chunk: Chunk, project_id: str) -> None:
        """
        索引文本块。

        Args:
            chunk: 文本块
            project_id: 项目 ID
        """
        # 生成向量
        if not chunk.embedding:
            chunk.embedding = await self.embedding.embed_chunk(chunk)

        # 根据级别选择索引策略
        if chunk.level == MemoryLevel.L1:
            await self._index_l1(chunk, project_id)
        elif chunk.level == MemoryLevel.L2:
            await self._index_l2(chunk, project_id)
        else:
            await self._index_l3(chunk, project_id)

    async def _index_l1(self, chunk: Chunk, project_id: str) -> None:
        """L1 索引（Redis）。"""
        try:
            r = await self._get_redis()
            key = f"{self.REDIS_L1_PREFIX}{project_id}"

            # 存储到 Redis Hash（带过期时间）
            await r.hset(
                key,
                chunk.id,
                json.dumps({"content": chunk.content, "metadata": chunk.metadata}),
            )
            await r.expire(key, 3600)  # 1 小时过期
        except Exception as e:
            logger.error(f"L1 索引失败: {e}")

    async def _index_l2(self, chunk: Chunk, project_id: str) -> None:
        """L2 索引（PostgreSQL + pgvector）。"""
        try:
            async with get_session() as db:
                vector_chunk = VectorChunk(
                    id=chunk.id,
                    project_id=project_id,
                    content=chunk.content,
                    chunk_type=chunk.metadata.get("type", "unknown"),
                    embedding=chunk.embedding or [],
                    metadata=chunk.metadata,
                    chapter_number=chunk.chapter_number,
                    source_type=chunk.source_type,
                    memory_level=MemoryLevel.L2,
                )
                db.add(vector_chunk)
                await db.commit()
        except Exception as e:
            logger.error(f"L2 索引失败: {e}")

    async def _index_l3(self, chunk: Chunk, project_id: str) -> None:
        """L3 索引（PostgreSQL + pgvector）。"""
        try:
            async with get_session() as db:
                vector_chunk = VectorChunk(
                    id=chunk.id,
                    project_id=project_id,
                    content=chunk.content,
                    chunk_type=chunk.metadata.get("type", "unknown"),
                    embedding=chunk.embedding or [],
                    metadata=chunk.metadata,
                    chapter_number=chunk.chapter_number,
                    source_type=chunk.source_type,
                    memory_level=MemoryLevel.L3,
                )
                db.add(vector_chunk)
                await db.commit()
        except Exception as e:
            logger.error(f"L3 索引失败: {e}")

    async def search_by_metadata(
        self,
        project_id: str,
        filters: dict[str, Any],
    ) -> list[Chunk]:
        """
        按元数据搜索。

        Args:
            project_id: 项目 ID
            filters: 元数据过滤条件

        Returns:
            匹配的文本块列表
        """
        logger.debug(f"元数据搜索: project_id={project_id}, filters={filters}")
        chunks = []

        try:
            async with get_session() as db:
                stmt = select(VectorChunk).where(
                    VectorChunk.project_id == project_id
                )

                # 应用过滤条件
                if "chunk_type" in filters:
                    stmt = stmt.where(VectorChunk.chunk_type == filters["chunk_type"])
                if "source_type" in filters:
                    stmt = stmt.where(VectorChunk.source_type == filters["source_type"])
                if "chapter_number" in filters:
                    stmt = stmt.where(VectorChunk.chapter_number == filters["chapter_number"])
                if "memory_level" in filters:
                    stmt = stmt.where(VectorChunk.memory_level == filters["memory_level"])

                result = await db.execute(stmt)
                scalars_result = await result.scalars()
                vector_chunks = await scalars_result.all()

                for vc in vector_chunks:
                    chunks.append(
                        Chunk(
                            id=vc.id,
                            content=vc.content,
                            level=MemoryLevel(vc.memory_level),
                            metadata=vc.metadata or {},
                            chapter_number=vc.chapter_number,
                            source_type=vc.source_type,
                            embedding=vc.embedding,
                        )
                    )

        except Exception as e:
            logger.error(f"元数据搜索失败: {e}")

        return chunks

    async def clear_l1_cache(self, project_id: str) -> None:
        """
        清除项目的 L1 缓存。

        Args:
            project_id: 项目 ID
        """
        try:
            r = await self._get_redis()
            key = f"{self.REDIS_L1_PREFIX}{project_id}"
            await r.delete(key)
            logger.debug(f"清除 L1 缓存: project_id={project_id}")
        except Exception as e:
            logger.error(f"清除 L1 缓存失败: {e}")

    async def close(self) -> None:
        """关闭连接。"""
        if self._redis:
            await self._redis.close()
            self._redis = None


# 全局单例
_retrieval_coordinator: RetrievalCoordinator | None = None


def get_retrieval_coordinator() -> RetrievalCoordinator:
    """获取全局检索协调器实例。"""
    global _retrieval_coordinator
    if _retrieval_coordinator is None:
        _retrieval_coordinator = RetrievalCoordinator()
    return _retrieval_coordinator


class IndexManager:
    """
    RAG 索引管理器 - 负责将设定/事实/章节内容写入向量库。

    使用 Chunker 拆分文本，EmbeddingService 生成向量，
    然后通过 RetrievalCoordinator 写入 L2/L3 向量存储。
    """

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        retrieval_coordinator: RetrievalCoordinator | None = None,
        db: AsyncSession | None = None,
    ) -> None:
        self.embedding = embedding_service or EmbeddingService()
        self.retrieval = retrieval_coordinator or get_retrieval_coordinator()
        self.db = db

        self.setting_chunker = SettingChunker()
        self.fact_chunker = FactChunker()
        self.chapter_chunker = ChapterChunker()

    @staticmethod
    def _serialize_content(content: dict | list | str) -> str:
        if isinstance(content, str):
            return content
        return json.dumps(content, ensure_ascii=False)

    async def index_project_settings(self, project_id: str) -> int:
        """
        索引项目设定（M01-M07）。

        Returns:
            索引的 chunk 数量
        """
        async with get_session() as db:
            result = await db.execute(
                select(ProjectSetting).where(ProjectSetting.project_id == project_id)
            )
            scalars_result = await result.scalars()

            settings = await scalars_result.all()

            chunks: list[Chunk] = []
            for setting in settings:
                text = self._serialize_content(setting.content)
                chunks.extend(
                    self.setting_chunker.chunk_setting(
                        setting_type=setting.setting_type,
                        content=text,
                        project_id=project_id,
                    )
                )

            if not chunks:
                return 0

            await self.embedding.embed_chunks(chunks)
            for chunk in chunks:
                await self.retrieval.index_chunk(chunk, project_id)

            return len(chunks)

    async def index_facts(
        self,
        project_id: str,
        chapter_number: int | None = None,
    ) -> int:
        """
        索引事实库（Fact）。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号（可选）

        Returns:
            索引的 chunk 数量
        """
        async with get_session() as db:
            query = select(Fact).where(Fact.project_id == project_id).where(Fact.is_active == True)
            if chapter_number is not None:
                query = query.where(Fact.chapter == chapter_number)

            result = await db.execute(query)
            scalars_result = await result.scalars()

            facts = await scalars_result.all()

            chunks: list[Chunk] = []
            for fact in facts:
                chunks.extend(
                    self.fact_chunker.chunk_fact(
                        fact_type=fact.fact_type,
                        content=fact.content,
                        project_id=project_id,
                        chapter_number=fact.chapter,
                    )
                )

            if not chunks:
                return 0

            await self.embedding.embed_chunks(chunks)
            for chunk in chunks:
                await self.retrieval.index_chunk(chunk, project_id)

            return len(chunks)

    async def index_chapter_content(
        self,
        project_id: str,
        chapter_number: int,
    ) -> int:
        """
        索引章节正文。

        Returns:
            索引的 chunk 数量
        """
        async with get_session() as db:
            result = await db.execute(
                select(Chapter).where(
                    Chapter.project_id == project_id,
                    Chapter.chapter_number == chapter_number,
                )
            )
            chapter = await result.scalar_one_or_none()
            if not chapter or not chapter.content:
                return 0

            chunks = self.chapter_chunker.chunk_chapter(
                content=chapter.content,
                project_id=project_id,
                chapter_number=chapter_number,
            )
            if not chunks:
                return 0

            await self.embedding.embed_chunks(chunks)
            for chunk in chunks:
                await self.retrieval.index_chunk(chunk, project_id)

            return len(chunks)

    async def index_foreshadowings(
        self,
        project_id: str,
        chapter_number: int | None = None,
    ) -> int:
        """
        索引伏笔数据。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号（可选，按回收章节过滤）
        """
        async with get_session() as db:
            query = select(Foreshadowing).where(Foreshadowing.project_id == project_id)
            if chapter_number is not None:
                query = query.where(Foreshadowing.resolution_chapter == chapter_number)

            result = await db.execute(query)
            scalars_result = await result.scalars()

            foreshadowings = await scalars_result.all()

            chunks: list[Chunk] = []
            for fs in foreshadowings:
                chunks.extend(
                    self.foreshadowing_chunker.chunk_foreshadowing(
                        summary=fs.summary,
                        project_id=project_id,
                        related_chapters=fs.related_chapters,
                        resolution_chapter=fs.resolution_chapter,
                        status=fs.status,
                    )
                )

            if not chunks:
                return 0

            await self.embedding.embed_chunks(chunks)
            for chunk in chunks:
                await self.retrieval.index_chunk(chunk, project_id)

            return len(chunks)

    async def clear_project_index(self, project_id: str) -> int:
        """
        清除项目的向量索引（L2/L3）。

        Returns:
            删除的记录数
        """
        async with get_session() as db:
            result = await db.execute(
                select(VectorChunk).where(VectorChunk.project_id == project_id)
            )
            scalars_result = await result.scalars()

            chunks = await scalars_result.all()
            for chunk in chunks:
                await db.delete(chunk)
            await db.commit()
            return len(chunks)


# ========== RAG 高级功能导出 ==========

def get_fact_decay_manager():
    """获取事实衰减管理器。"""
    from src.rag.fact_decay import get_fact_decay_manager as _gfdm
    return _gfdm()


def get_fact_merger():
    """获取事实合并管理器。"""
    from src.rag.fact_merger import get_fact_merger as _gfm
    return _gfm()


def get_milestone_checker():
    """获取里程碑校验器。"""
    from src.rag.milestone_checker import get_milestone_checker as _gmc
    return _gmc()


# 便捷函数：自动应用 RAG 维护

async def maintain_rag_for_chapter(
    project_id: str,
    chapter_number: int,
    db: AsyncSession,
) -> dict[str, Any]:
    """
    为新章节执行 RAG 维护任务。

    包括：
    - 事实衰减
    - 重复事实检测与合并
    - 里程碑校验（如适用）
    - 索引更新

    Args:
        project_id: 项目 ID
        chapter_number: 章节号
        db: 数据库会话

    Returns:
        维护结果摘要
    """
    results = {
        "project_id": project_id,
        "chapter_number": chapter_number,
        "fact_decay": None,
        "fact_merge": None,
        "milestone_check": None,
    }

    # 1. 事实衰减
    try:
        decay_manager = get_fact_decay_manager()
        decay_result = await decay_manager.decay_facts_for_chapter(
            project_id, chapter_number, db
        )
        results["fact_decay"] = decay_result
        logger.info(f"事实衰减完成: {decay_result}")
    except Exception as e:
        logger.warning(f"事实衰减失败: {e}")
        results["fact_decay"] = {"error": str(e)}

    # 2. 重复事实合并（每10章执行一次）
    if chapter_number % 10 == 0:
        try:
            merger = get_fact_merger()
            merge_result = await merger.merge_all_duplicates(project_id, db)
            results["fact_merge"] = merge_result
            logger.info(f"事实合并完成: {merge_result}")
        except Exception as e:
            logger.warning(f"事实合并失败: {e}")
            results["fact_merge"] = {"error": str(e)}

    # 3. 里程碑校验
    try:
        checker = get_milestone_checker()
        milestone_report = await checker.check_milestone(
            project_id, chapter_number, db
        )
        if milestone_report:
            results["milestone_check"] = milestone_report.to_dict()
            logger.info(
                f"里程碑检查完成: 第 {chapter_number} 章，"
                f"{milestone_report.total_conflicts} 个冲突"
            )
    except Exception as e:
        logger.warning(f"里程碑检查失败: {e}")
        results["milestone_check"] = {"error": str(e)}

    return results


__all__ = [
    # 基础类型
    "MemoryLevel",
    "Chunk",
    "RetrievalResult",
    "RetrievalOptions",
    # 分块器
    "BaseChunker",
    "SettingChunker",
    "FactChunker",
    "ChapterChunker",
    "ForeshadowingChunker",
    # 向量化服务
    "EmbeddingService",
    # 检索协调器
    "RetrievalCoordinator",
    "get_retrieval_coordinator",
    # 索引管理器
    "IndexManager",
    # 高级功能
    "get_fact_decay_manager",
    "get_fact_merger",
    "get_milestone_checker",
    "maintain_rag_for_chapter",
]
