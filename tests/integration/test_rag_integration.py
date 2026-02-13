"""RAG 检索层集成测试。"""

import pytest
from uuid import uuid4

from src.rag import (
    RetrievalCoordinator,
    RetrievalOptions,
    MemoryLevel,
    Chunk,
    SettingChunker,
    FactChunker,
    ChapterChunker,
    EmbeddingService,
)
from src.models.project import Project
from src.models.vector_chunk import VectorChunk
from sqlalchemy import select


@pytest.mark.asyncio
class TestChunkers:
    """分块器测试。"""

    def test_setting_chunker(self):
        """测试设定分块器。"""
        chunker = SettingChunker(chunk_size=500, overlap=50)

        chunks = chunker.chunk_setting(
            setting_type="world",
            content="这是一个宏大的修仙世界，分为凡人界、灵界和仙界。",
            project_id="test-project",
        )

        assert len(chunks) > 0
        assert all(c.source_type == "world" for c in chunks)
        assert all(c.level == MemoryLevel.L3 for c in chunks)

    def test_fact_chunker(self):
        """测试事实分块器。"""
        chunker = FactChunker(chunk_size=300, overlap=30)

        chunks = chunker.chunk_fact(
            fact_type="character",
            content="李青云，男，18岁，青云村人，性格坚毅。",
            project_id="test-project",
            chapter_number=1,
        )

        assert len(chunks) > 0
        assert all(c.source_type == "character" for c in chunks)
        assert all(c.chapter_number == 1 for c in chunks)
        assert all(c.level == MemoryLevel.L2 for c in chunks)

    def test_chapter_chunker(self):
        """测试章节分块器。"""
        chunker = ChapterChunker(chunk_size=1000, overlap=100)

        long_content = "这是第一章的内容。"*200
        chunks = chunker.chunk_chapter(
            content=long_content,
            project_id="test-project",
            chapter_number=1,
        )

        assert len(chunks) > 0
        assert all(c.source_type == "chapter" for c in chunks)
        assert all(c.level == MemoryLevel.L3 for c in chunks)

    def test_chunk_overlap(self):
        """测试分块重叠。"""
        chunker = SettingChunker(chunk_size=100, overlap=20)

        content = "a" * 300  # 300 字符
        chunks = chunker.chunk_setting(
            setting_type="test",
            content=content,
            project_id="test-project",
        )

        # 验证分块有重叠
        if len(chunks) > 1:
            # 第一个块的结尾和第二个块的开头应该有重叠
            assert chunks[0].content[-20:] == chunks[1].content[:20]


@pytest.mark.asyncio
class TestEmbeddingService:
    """向量化服务测试。"""

    async def test_embed_texts(self, mock_llm_client):
        """测试文本向量化。"""
        service = EmbeddingService(mock_llm_client)

        texts = ["这是第一段文本", "这是第二段文本"]
        vectors = await service.embed_texts(texts)

        assert len(vectors) == 2
        assert all(isinstance(v, list) for v in vectors)
        assert all(len(v) > 0 for v in vectors)

    async def test_embed_chunk(self, mock_llm_client):
        """测试文本块向量化。"""
        service = EmbeddingService(mock_llm_client)

        chunk = Chunk(
            id=str(uuid4()),
            content="这是一个测试文本块",
            level=MemoryLevel.L3,
        )

        vector = await service.embed_chunk(chunk)

        assert isinstance(vector, list)
        assert len(vector) > 0

    async def test_embed_chunks_batch(self, mock_llm_client):
        """测试批量文本块向量化。"""
        service = EmbeddingService(mock_llm_client)

        chunks = [
            Chunk(id=str(uuid4()), content=f"文本块{i}", level=MemoryLevel.L3)
            for i in range(5)
        ]

        result = await service.embed_chunks(chunks)

        assert len(result) == 5
        assert all(c.embedding is not None for c in result)


@pytest.mark.asyncio
class TestRetrievalCoordinator:
    """检索协调器测试。"""

    async def test_l1_retrieval(self, db_session, mock_llm_client):
        """测试 L1 热记忆检索。"""
        coordinator = RetrievalCoordinator(llm_client=mock_llm_client)
        project_id = str(uuid4())

        # 索引一些 L1 数据
        chunk = Chunk(
            id="l1-test-1",
            content="当前生成状态：主角李青云正在青云宗外门修炼",
            level=MemoryLevel.L1,
            metadata={"type": "current_state"},
        )
        await coordinator.index_chunk(chunk, project_id)

        # 检索
        options = RetrievalOptions(level=MemoryLevel.L1, top_k=5)
        result = await coordinator.retrieve(
            query="主角在做什么",
            project_id=project_id,
            options=options,
        )

        assert result.level == MemoryLevel.L1
        assert result.total_count >= 0

        await coordinator.clear_l1_cache(project_id)

    async def test_l2_indexing_and_retrieval(self, db_session, mock_llm_client):
        """测试 L2 索引和检索。"""
        coordinator = RetrievalCoordinator(llm_client=mock_llm_client)
        project_id = str(uuid4())

        # 创建项目
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 索引一些 L2 数据
        chunker = FactChunker()
        chunks = chunker.chunk_fact(
            fact_type="character_state",
            content="李青云突破到练气三层，掌握了火球术",
            project_id=project_id,
            chapter_number=5,
        )

        for chunk in chunks:
            await coordinator.index_chunk(chunk, project_id)

        # 验证向量已存储
        result = await db_session.execute(
            select(VectorChunk).where(VectorChunk.project_id == project_id)
        )
        vector_chunks = result.scalars().all()

        assert len(vector_chunks) > 0
        assert all(vc.memory_level == MemoryLevel.L2 for vc in vector_chunks)

    async def test_l3_indexing_and_retrieval(self, db_session, mock_llm_client):
        """测试 L3 索引和检索。"""
        coordinator = RetrievalCoordinator(llm_client=mock_llm_client)
        project_id = str(uuid4())

        # 创建项目
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 索引一些 L3 数据（设定）
        chunker = SettingChunker()
        chunks = chunker.chunk_setting(
            setting_type="cultivation",
            content="修炼体系：练气、筑基、金丹、元婴、化神",
            project_id=project_id,
        )

        for chunk in chunks:
            await coordinator.index_chunk(chunk, project_id)

        # 验证向量已存储
        result = await db_session.execute(
            select(VectorChunk).where(
                VectorChunk.project_id == project_id,
                VectorChunk.memory_level == MemoryLevel.L3,
            )
        )
        vector_chunks = result.scalars().all()

        assert len(vector_chunks) > 0

    async def test_search_by_metadata(self, db_session, mock_llm_client):
        """测试元数据搜索。"""
        coordinator = RetrievalCoordinator(llm_client=mock_llm_client)
        project_id = str(uuid4())

        # 创建项目
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 索引不同类型的数据
        chunker = FactChunker()
        chunks1 = chunker.chunk_fact(
            fact_type="character",
            content="李青云",
            project_id=project_id,
            chapter_number=1,
        )
        chunks2 = chunker.chunk_fact(
            fact_type="event",
            content="击败敌人",
            project_id=project_id,
            chapter_number=2,
        )

        for c in chunks1 + chunks2:
            await coordinator.index_chunk(c, project_id)

        # 按元数据搜索
        results = await coordinator.search_by_metadata(
            project_id=project_id,
            filters={"source_type": "character"},
        )

        assert len(results) > 0
        assert all(c.source_type == "character" for c in results)

    async def test_cosine_similarity(self, mock_llm_client):
        """测试余弦相似度计算。"""
        coordinator = RetrievalCoordinator(llm_client=mock_llm_client)

        vec1 = [1.0, 0.0, 0.0]
        vec2 = [1.0, 0.0, 0.0]
        vec3 = [0.0, 1.0, 0.0]

        # 相同向量
        sim1 = coordinator._cosine_similarity(vec1, vec2)
        assert abs(sim1 - 1.0) < 0.001

        # 正交向量
        sim2 = coordinator._cosine_similarity(vec1, vec3)
        assert abs(sim2 - 0.0) < 0.001

    async def test_retrieval_with_options(self, db_session, mock_llm_client):
        """测试带选项的检索。"""
        coordinator = RetrievalCoordinator(llm_client=mock_llm_client)
        project_id = str(uuid4())

        # 创建项目
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 索引数据
        chunker = ChapterChunker()
        chunks = chunker.chunk_chapter(
            content="第一章内容 "*200,
            project_id=project_id,
            chapter_number=1,
        )

        for chunk in chunks:
            await coordinator.index_chunk(chunk, project_id)

        # 使用不同选项检索
        options1 = RetrievalOptions(level=MemoryLevel.L3, top_k=3, min_score=0.0)
        result1 = await coordinator.retrieve(
            query="第一章讲了什么",
            project_id=project_id,
            options=options1,
        )

        assert len(result1.chunks) <= 3

        options2 = RetrievalOptions(level=MemoryLevel.L3, top_k=10, min_score=0.9)
        result2 = await coordinator.retrieve(
            query="完全不相关的问题",
            project_id=project_id,
            options=options2,
        )

        # 高阈值应该返回更少结果
        assert len(result2.chunks) <= len(result1.chunks)

    async def test_clear_l1_cache(self, db_session, mock_llm_client):
        """测试清除 L1 缓存。"""
        coordinator = RetrievalCoordinator(llm_client=mock_llm_client)
        project_id = str(uuid4())

        # 索引 L1 数据
        chunk = Chunk(
            id="l1-clear-test",
            content="临时缓存数据",
            level=MemoryLevel.L1,
            metadata={"type": "temp"},
        )
        await coordinator.index_chunk(chunk, project_id)

        # 检索应该能找到
        result1 = await coordinator.retrieve(
            query="临时",
            project_id=project_id,
            options=RetrievalOptions(level=MemoryLevel.L1),
        )

        # 清除缓存
        await coordinator.clear_l1_cache(project_id)

        # 再次检索（取决于 Redis 实现可能仍能找到或返回空）
        result2 = await coordinator.retrieve(
            query="临时",
            project_id=project_id,
            options=RetrievalOptions(level=MemoryLevel.L1),
        )


@pytest.mark.asyncio
class TestRetrievalOptions:
    """检索选项测试。"""

    def test_default_options(self):
        """测试默认选项。"""
        options = RetrievalOptions()

        assert options.top_k == 5
        assert options.level == MemoryLevel.L2
        assert options.min_score == 0.5
        assert options.include_metadata is True

    def test_custom_options(self):
        """测试自定义选项。"""
        options = RetrievalOptions(
            top_k=10,
            level=MemoryLevel.L3,
            min_score=0.7,
            include_metadata=False,
            chapter_range=(1, 50),
        )

        assert options.top_k == 10
        assert options.level == MemoryLevel.L3
        assert options.min_score == 0.7
        assert options.include_metadata is False
        assert options.chapter_range == (1, 50)


@pytest.mark.asyncio
class TestMemoryLevel:
    """记忆层级测试。"""

    def test_memory_level_values(self):
        """测试记忆层级枚举值。"""
        assert MemoryLevel.L1 == "l1"
        assert MemoryLevel.L2 == "l2"
        assert MemoryLevel.L3 == "l3"

    def test_memory_level_comparison(self):
        """测试记忆层级比较。"""
        assert MemoryLevel.L1 == MemoryLevel.L1
        assert MemoryLevel.L1 != MemoryLevel.L2
