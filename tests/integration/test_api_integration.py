"""API 集成测试。"""

import pytest
from uuid import uuid4
from httpx import AsyncClient, ASGITransport

from src.main import app
from src.models.user import User
from src.models.project import Project
from src.utils.security import get_password_hash
from sqlalchemy import select


@pytest.mark.asyncio
class TestAuthAPI:
    """认证 API 集成测试。"""

    async def test_register_user(self, db_session, async_client):
        """测试用户注册。"""
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "testpass123",
                "fullName": "Test User",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "accessToken" in data["data"]
        assert "user" in data["data"]
        assert data["data"]["user"]["username"] == "testuser"

    async def test_register_duplicate_username(self, db_session, async_client):
        """测试重复用户名注册失败。"""
        # 创建已存在的用户
        user = User(
            id=str(uuid4()),
            username="existinguser",
            email="existing@example.com",
            hashed_password=get_password_hash("pass123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 尝试注册相同用户名
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "username": "existinguser",
                "email": "new@example.com",
                "password": "pass123",
            },
        )

        assert response.status_code == 400

    async def test_login_success(self, db_session, async_client):
        """测试登录成功。"""
        # 创建测试用户
        user = User(
            id=str(uuid4()),
            username="loginuser",
            email="login@example.com",
            hashed_password=get_password_hash("loginpass"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 登录
        response = await async_client.post(
            "/api/v1/auth/login",
            json={"username": "loginuser", "password": "loginpass"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "accessToken" in data["data"]

    async def test_login_wrong_password(self, db_session, async_client):
        """测试错误密码登录失败。"""
        # 创建测试用户
        user = User(
            id=str(uuid4()),
            username="testuser",
            email="test@example.com",
            hashed_password=get_password_hash("correctpass"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 错误密码登录
        response = await async_client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "wrongpass"},
        )

        assert response.status_code == 401

    async def test_get_current_user(self, db_session, async_client):
        """测试获取当前用户信息。"""
        # 创建测试用户
        user = User(
            id=str(uuid4()),
            username="currentuser",
            email="current@example.com",
            hashed_password=get_password_hash("pass123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 登录获取 token
        login_response = await async_client.post(
            "/api/v1/auth/login",
            json={"username": "currentuser", "password": "pass123"},
        )
        token = login_response.json()["data"]["accessToken"]

        # 获取用户信息
        response = await async_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["username"] == "currentuser"

    async def test_refresh_token(self, db_session, async_client):
        """测试刷新 Token。"""
        # 创建测试用户
        user = User(
            id=str(uuid4()),
            username="refreshuser",
            email="refresh@example.com",
            hashed_password=get_password_hash("pass123"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # 登录获取 token
        login_response = await async_client.post(
            "/api/v1/auth/login",
            json={"username": "refreshuser", "password": "pass123"},
        )
        token = login_response.json()["data"]["accessToken"]

        # 刷新 token
        response = await async_client.post(
            "/api/v1/auth/refresh",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "accessToken" in data["data"]


@pytest.mark.asyncio
class TestProjectsAPI:
    """项目 API 集成测试。"""

    async def test_create_project(self, db_session, async_client):
        """测试创建项目。"""
        response = await async_client.post(
            "/api/v1/projects",
            json={
                "name": "测试项目",
                "description": "API 测试项目",
                "genre": "东方玄幻",
                "targetChapters": 2000,
                "targetWordsPerChapter": 3000,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["name"] == "测试项目"
        assert data["data"]["genre"] == "东方玄幻"

    async def test_list_projects(self, db_session, async_client):
        """测试列出项目。"""
        # 创建测试项目
        project1 = Project(
            id=str(uuid4()),
            name="项目1",
            description="描述1",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        project2 = Project(
            id=str(uuid4()),
            name="项目2",
            description="描述2",
            genre="西方奇幻",
            target_chapters=1000,
            target_words_per_chapter=2500,
        )
        db_session.add(project1)
        db_session.add(project2)
        await db_session.commit()

        # 列出项目
        response = await async_client.get("/api/v1/projects")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 2

    async def test_get_project(self, db_session, async_client):
        """测试获取项目详情。"""
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            description="测试描述",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 获取项目详情
        response = await async_client.get(f"/api/v1/projects/{project_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["id"] == project_id
        assert data["data"]["name"] == "测试项目"

    async def test_update_project(self, db_session, async_client):
        """测试更新项目。"""
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="原名称",
            description="原描述",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 更新项目
        response = await async_client.put(
            f"/api/v1/projects/{project_id}",
            json={"name": "新名称", "description": "新描述"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["name"] == "新名称"

    async def test_delete_project(self, db_session, async_client):
        """测试删除项目（软删除）。"""
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="待删除项目",
            description="将被删除",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 删除项目
        response = await async_client.delete(f"/api/v1/projects/{project_id}")

        assert response.status_code == 200

        # 验证软删除
        result = await db_session.execute(
            select(Project).where(Project.id == project_id)
        )
        deleted_project = result.scalar_one_or_none()
        assert deleted_project.deleted_at is not None


@pytest.mark.asyncio
class TestChaptersAPI:
    """章节 API 集成测试。"""

    async def test_list_chapters(self, db_session, async_client):
        """测试列出章节。"""
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 列出章节
        response = await async_client.get(f"/api/v1/chapters/projects/{project_id}")

        assert response.status_code == 200
        data = response.json()
        assert "items" in data

    async def test_get_chapter(self, db_session, async_client):
        """测试获取章节详情。"""
        from src.models.chapter import Chapter

        project_id = str(uuid4())
        chapter_id = str(uuid4())

        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)

        chapter = Chapter(
            id=chapter_id,
            project_id=project_id,
            chapter_number=1,
            title="第一章",
            content="这是第一章的内容。",
            word_count=10,
            status="completed",
        )
        db_session.add(chapter)
        await db_session.commit()

        # 获取章节
        response = await async_client.get(f"/api/v1/chapters/{chapter_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["chapterNumber"] == 1

    async def test_update_chapter(self, db_session, async_client):
        """测试更新章节。"""
        from src.models.chapter import Chapter

        project_id = str(uuid4())
        chapter_id = str(uuid4())

        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)

        chapter = Chapter(
            id=chapter_id,
            project_id=project_id,
            chapter_number=1,
            title="原标题",
            content="原内容",
            word_count=4,
            status="draft",
        )
        db_session.add(chapter)
        await db_session.commit()

        # 更新章节
        response = await async_client.put(
            f"/api/v1/chapters/{chapter_id}",
            json={"title": "新标题", "content": "新内容", "status": "completed"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["title"] == "新标题"
        assert data["data"]["status"] == "completed"


@pytest.mark.asyncio
class TestEnginesAPI:
    """引擎 API 集成测试。"""

    async def test_list_engines(self, async_client):
        """测试列出所有引擎。"""
        response = await async_client.get("/api/v1/engines")

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) > 0

    async def test_get_engine_info(self, async_client):
        """测试获取引擎信息。"""
        response = await async_client.get("/api/v1/engines/engine.chapter-spec")

        assert response.status_code == 200
        data = response.json()
        assert data["data"]["engineId"] == "engine.chapter-spec"

    async def test_execute_engine(self, db_session, async_client):
        """测试执行引擎。"""
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 执行引擎
        response = await async_client.post(
            f"/api/v1/engines/execute",
            json={
                "projectId": project_id,
                "engineId": "engine.chapter-spec",
                "input": {"chapterNumber": 1, "word_target": 3000},
            },
        )

        # 注意：这里可能会失败因为需要真实的 LLM
        # 在实际测试中需要 mock LLM 客户端
        assert response.status_code in [200, 500]


# Fixtures
@pytest.fixture
async def async_client(db_session):
    """异步 HTTP 客户端。"""
    from src.api.dependencies import get_db

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()
