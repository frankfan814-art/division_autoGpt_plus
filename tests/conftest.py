"""Pytest 配置文件。"""

import pytest
import asyncio
import tempfile
import os
from typing import AsyncGenerator
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.models.base import Base
from src.services.llm_client import LLMClient, LLMResponse
from src.config import settings
from src.db.session import AsyncSessionWrapper


# 全局数据库设置（session 级别共享）
_db_engine = None
_db_session_maker = None


@pytest.fixture(scope="session")
def setup_database():
    """设置全局数据库和表结构。"""
    global _db_engine, _db_session_maker

    # 使用临时文件数据库（确保所有会话共享）
    fd, db_file = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    _db_engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})

    # 创建所有表
    Base.metadata.create_all(_db_engine)

    # 创建 session maker
    _db_session_maker = sessionmaker(_db_engine, expire_on_commit=False)

    yield _db_session_maker

    # 清理
    if _db_engine:
        _db_engine.dispose()
    if os.path.exists(db_file):
        os.remove(db_file)


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环。"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def db_session(setup_database) -> AsyncGenerator[AsyncSessionWrapper, None]:
    """测试数据库会话 - 使用 AsyncSessionWrapper。"""
    # 从全局 session maker 创建新的同步会话
    sync_session = setup_database()

    # 包装为 AsyncSessionWrapper
    async_wrapper = AsyncSessionWrapper(sync_session)

    yield async_wrapper

    # 清理
    await async_wrapper.close()


@pytest.fixture
def mock_llm_client() -> LLMClient:
    """模拟 LLM 客户端。"""

    class MockLLMClient(LLMClient):
        """Mock LLM 客户端。"""

        async def chat(self, messages, **kwargs):
            """模拟聊天响应。"""
            return LLMResponse(
                content='{"chapter_spec": {"title": "第一章", "skeleton": ["开篇"], "estimated_words": 3000}}',
                model="mock-model",
                prompt_tokens=100,
                completion_tokens=200,
                total_tokens=300,
            )

        async def embed(self, texts, **kwargs):
            """模拟向量化。"""
            # 返回固定维度的向量（1024 维）
            return [[0.1] * 1024 for _ in texts]

        async def stream_chat(self, messages, **kwargs):
            """模拟流式聊天。"""
            yield "chunk1"
            yield "chunk2"

    return MockLLMClient()


@pytest.fixture
def sample_project_config() -> dict:
    """示例项目配置。"""
    return {
        "genre": "东方玄幻",
        "target_audience": {"age_range": "18-30", "gender": "男性"},
        "scale": {"total_chapters": 2000, "words_per_chapter": 3000},
    }


@pytest.fixture
def sample_user() -> dict:
    """示例用户数据。"""
    return {
        "id": str(uuid4()),
        "username": "testuser",
        "email": "test@example.com",
        "fullName": "Test User",
    }


@pytest.fixture
def sample_chapter_spec() -> dict:
    """示例章节规格。"""
    return {
        "chapterNumber": 1,
        "title": "第一章：初入仙途",
        "skeleton": [
            {"section": "开篇", "content": "介绍主角背景", "words": 500},
            {"section": "发展", "content": "触发修仙机缘", "words": 1500},
            {"section": "高潮", "content": "踏上修仙之路", "words": 1000},
        ],
        "estimated_words": 3000,
        "key_characters": ["李青云"],
        "key_locations": ["青云村", "青云宗"],
    }


@pytest.fixture
async def authenticated_user(db_session) -> dict:
    """创建已认证的测试用户。"""
    from src.models.user import User
    from src.utils.security import get_password_hash, create_access_token

    user_id = str(uuid4())
    user = User(
        id=user_id,
        username="authuser",
        email="auth@example.com",
        hashed_password=get_password_hash("password123"),
        full_name="Auth User",
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(
        {"sub": user.username, "userId": str(user.id)}
    )

    return {
        "user": user,
        "token": token,
        "userId": str(user.id),
    }


@pytest.fixture
async def sample_project(db_session) -> dict:
    """创建示例项目。"""
    from src.models.project import Project

    project_id = str(uuid4())
    project = Project(
        id=project_id,
        name="测试项目",
        description="这是一个测试项目",
        genre="东方玄幻",
        target_chapters=2000,
        target_words_per_chapter=3000,
        status="draft",
    )
    db_session.add(project)
    await db_session.commit()

    return {
        "project": project,
        "projectId": str(project.id),
    }


@pytest.fixture
async def sample_chapter(db_session, sample_project) -> dict:
    """创建示例章节。"""
    from src.models.chapter import Chapter

    chapter_id = str(uuid4())
    chapter = Chapter(
        id=chapter_id,
        project_id=sample_project["projectId"],
        chapter_number=1,
        title="第一章：初入仙途",
        content="这是第一章的内容。"*100,
        word_count=1000,
        status="completed",
    )
    db_session.add(chapter)
    await db_session.commit()

    return {
        "chapter": chapter,
        "chapterId": str(chapter.id),
    }


@pytest.fixture
def mock_redis(monkeypatch):
    """模拟 Redis 客户端。"""
    import redis.asyncio as redis

    class MockRedis:
        """Mock Redis 客户端。"""

        def __init__(self, *args, **kwargs):
            self._data = {}

        async def hset(self, key, field, value):
            """设置 hash 字段。"""
            if key not in self._data:
                self._data[key] = {}
            self._data[key][field] = value

        async def hgetall(self, key):
            """获取所有 hash 字段。"""
            return self._data.get(key, {})

        async def expire(self, key, seconds):
            """设置过期时间（Mock 不实现）。"""
            pass

        async def delete(self, *keys):
            """删除键。"""
            for key in keys:
                self._data.pop(key, None)

        async def close(self):
            """关闭连接。"""
            self._data.clear()

        @classmethod
        def from_url(cls, url, **kwargs):
            """从 URL 创建客户端。"""
            return cls()

    monkeypatch.setattr(redis, "from_url", MockRedis.from_url)
    return MockRedis()


# pytest 配置
def pytest_configure(config):
    """Pytest 配置。"""
    config.addinivalue_line(
        "markers",
        "asyncio: mark test as async",
    )
    config.addinivalue_line(
        "markers",
        "integration: mark test as integration test",
    )
    config.addinivalue_line(
        "markers",
        "unit: mark test as unit test",
    )
    config.addinivalue_line(
        "markers",
        "e2e: mark test as end-to-end test",
    )
    config.addinivalue_line(
        "markers",
        "api: mark test as API test",
    )


# ========== API 测试专用 Fixtures ==========

@pytest.fixture
async def auth_headers(authenticated_user) -> dict:
    """API 测试用的认证头。"""
    return {"Authorization": f"Bearer {authenticated_user['token']}"}


@pytest.fixture
async def test_project(db_session, authenticated_user) -> dict:
    """API 测试用项目。"""
    from src.models.project import Project

    project_id = str(uuid4())
    project = Project(
        id=project_id,
        name="API测试项目",
        description="用于API测试的项目",
        genre="玄幻",
        target_chapters=100,
        target_words_per_chapter=3000,
        status="draft",
    )
    db_session.add(project)
    await db_session.commit()

    return {
        "id": str(project.id),
        "name": project.name,
        "status": project.status,
        "targetChapters": project.target_chapters,
        "targetWordsPerChapter": project.target_words_per_chapter,
    }


@pytest.fixture
async def test_chapter(db_session, test_project) -> dict:
    """API 测试用章节。"""
    from src.models.chapter import Chapter

    chapter_id = str(uuid4())
    chapter = Chapter(
        id=chapter_id,
        project_id=test_project["id"],
        chapter_number=1,
        title="第一章",
        content="这是测试章节内容。" * 100,
        word_count=1000,
        status="completed",
    )
    db_session.add(chapter)
    await db_session.commit()

    return {
        "id": str(chapter.id),
        "chapterNumber": chapter.chapter_number,
        "title": chapter.title,
        "status": chapter.status,
        "wordCount": chapter.word_count,
    }


@pytest.fixture
async def test_quality_report(db_session, test_project, test_chapter) -> dict:
    """API 测试用质量报告。"""
    from src.models.quality_report import QualityReport

    report_id = str(uuid4())
    report = QualityReport(
        id=report_id,
        project_id=test_project["id"],
        chapter_id=test_chapter["id"],
        chapter_number=test_chapter["chapterNumber"],
        overall_score=85.0,
        dimension_scores={"coherence": 80, "writing": 85},
        consistency_check={},
        issues=[],
        violated_rules=[],
        suggestions=["建议加强环境描写"],
        is_passed=1,
        needs_rewrite=0,
    )
    db_session.add(report)
    await db_session.commit()

    return {
        "id": str(report.id),
        "overallScore": report.overall_score,
        "is_passed": bool(report.is_passed),
        "needs_rewrite": bool(report.needs_rewrite),
    }


@pytest.fixture
async def reset_db(db_session):
    """每个测试后重置数据库。"""
    yield
    # 在测试后清理所有数据（可选，取决于测试需求）
    pass


# ========== API 测试专用 AsyncClient Fixture ==========

@pytest.fixture
async def client(db_session):
    """异步 HTTP 客户端 - 用于 API 测试。"""
    from httpx import AsyncClient, ASGITransport
    from src.main import app
    from src.api.dependencies import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client

    app.dependency_overrides.clear()
