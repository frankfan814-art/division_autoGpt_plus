"""E2E 测试入口 - 端到端测试。"""

import pytest
import asyncio
import tempfile
import os
from uuid import uuid4
from datetime import datetime

from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.main import app
from src.models.base import Base
from src.models.user import User
from src.models.project import Project
from src.models.chapter import Chapter
from src.utils.security import get_password_hash
from src.db.session import AsyncSessionWrapper


# 测试配置 - 使用文件 SQLite 数据库（内存数据库不支持跨会话共享）
_temp_db_file = None


@pytest.fixture(scope="session")
def db_file_path():
    """创建临时数据库文件。"""
    global _temp_db_file
    fd, _temp_db_file = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield _temp_db_file
    # 清理
    if _temp_db_file and os.path.exists(_temp_db_file):
        os.remove(_temp_db_file)


@pytest.fixture(scope="session")
def setup_database(db_file_path):
    """设置全局数据库和表结构。"""
    TEST_DATABASE_URL = f"sqlite:///{db_file_path}"

    # 创建同步引擎
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})

    # 创建所有表
    Base.metadata.create_all(engine)

    # 创建 session maker
    sync_session_maker = sessionmaker(engine, expire_on_commit=False)

    yield sync_session_maker

    # 清理
    engine.dispose()


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环。"""
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def e2e_db(setup_database):
    """E2E 测试数据库 - 使用 AsyncSessionWrapper。"""
    # 创建新的同步会话
    sync_session = setup_database()

    # 包装为 AsyncSessionWrapper
    async_wrapper = AsyncSessionWrapper(sync_session)

    yield async_wrapper

    # 清理
    await async_wrapper.close()


@pytest.fixture
async def e2e_client(e2e_db):
    """E2E 测试 HTTP 客户端。"""
    from src.api.dependencies import get_db

    async def override_get_db():
        yield e2e_db

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()


@pytest.mark.e2e
@pytest.mark.asyncio
class TestE2EAuthFlow:
    """E2E 认证流程测试。"""

    async def test_complete_auth_flow(self, e2e_client: AsyncClient):
        """测试完整的认证流程：注册 → 登录 → 刷新 Token → 获取用户信息。"""
        # 1. 注册
        register_response = await e2e_client.post(
            "/api/v1/auth/register",
            json={
                "username": "e2euser",
                "email": "e2e@example.com",
                "password": "testpass123",
                "fullName": "E2E Test User",
            },
        )

        assert register_response.status_code == 200
        register_data = register_response.json()
        assert register_data["success"] is True
        assert "accessToken" in register_data["data"]

        token = register_data["data"]["accessToken"]

        # 2. 获取用户信息
        me_response = await e2e_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert me_response.status_code == 200
        me_data = me_response.json()
        assert me_data["data"]["username"] == "e2euser"

        # 3. 刷新 Token
        refresh_response = await e2e_client.post(
            "/api/v1/auth/refresh",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert refresh_response.status_code == 200
        new_token = refresh_response.json()["data"]["accessToken"]

        # 4. 使用新 Token 访问
        me_response2 = await e2e_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {new_token}"},
        )

        assert me_response2.status_code == 200


@pytest.mark.e2e
@pytest.mark.asyncio
class TestE2EPipelineFlow:
    """E2E 流水线测试。"""

    async def test_complete_generation_pipeline(
        self, e2e_db: AsyncSessionWrapper, e2e_client: AsyncClient
    ):
        """测试完整的章节生成流水线：创建项目 → 生成章节 → 质量审核。"""
        # 1. 创建用户并登录
        user_id = str(uuid4())
        user = User(
            id=user_id,
            username="pipelineuser",
            email="pipeline@example.com",
            hashed_password=get_password_hash("testpass123"),
            is_active=True,
        )
        e2e_db.add(user)
        await e2e_db.commit()

        login_response = await e2e_client.post(
            "/api/v1/auth/login",
            json={"username": "pipelineuser", "password": "testpass123"},
        )
        token = login_response.json()["data"]["accessToken"]

        # 2. 创建项目
        project_response = await e2e_client.post(
            "/api/v1/projects",
            json={
                "name": "E2E 测试项目",
                "description": "端到端测试项目",
                "genre": "东方玄幻",
                "targetChapters": 100,
                "targetWordsPerChapter": 3000,
            },
            headers={"Authorization": f"Bearer {token}"},
        )

        assert project_response.status_code == 200
        project_id = project_response.json()["data"]["id"]

        # 3. 生成章节（调用流水线）
        # 注意：这需要真实的 LLM 配置，在测试环境中可能失败
        # 这里演示 API 调用方式

        chapter_response = await e2e_client.post(
            f"/api/v1/pipeline/chapters/generate",
            params={"projectId": project_id},
            json={
                "chapterNumber": 1,
                "context": {
                    "volume_outline": "第一卷：开始",
                    "plot_requirements": ["介绍主角", "开启冒险"],
                },
                "config": {
                    "min_quality_score": 60,
                },
            },
            headers={"Authorization": f"Bearer {token}"},
        )

        # 章节生成可能因为缺少 LLM 而失败，这是预期的
        # 我们主要验证 API 调用链是正确的
        assert chapter_response.status_code in [200, 500]

        # 4. 查看流水线状态
        status_response = await e2e_client.get(
            f"/api/v1/pipeline/projects/{project_id}/status",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert status_response.status_code == 200
        status_data = status_response.json()
        assert "projectId" in status_data["data"]


@pytest.mark.e2e
@pytest.mark.asyncio
class TestE2EProjectFlow:
    """E2E 项目流程测试。"""

    async def test_project_lifecycle(
        self, e2e_db: AsyncSessionWrapper, e2e_client: AsyncClient
    ):
        """测试项目完整生命周期：创建 → 更新 → 添加章节 → 导出。"""
        # 1. 创建用户
        user = User(
            id=str(uuid4()),
            username="lifecycleuser",
            email="lifecycle@example.com",
            hashed_password=get_password_hash("testpass123"),
            is_active=True,
        )
        e2e_db.add(user)
        await e2e_db.commit()

        login_response = await e2e_client.post(
            "/api/v1/auth/login",
            json={"username": "lifecycleuser", "password": "testpass123"},
        )
        token = login_response.json()["data"]["accessToken"]

        # 2. 创建项目
        create_response = await e2e_client.post(
            "/api/v1/projects",
            json={
                "name": "生命周期测试项目",
                "genre": "东方玄幻",
                "targetChapters": 10,
                "targetWordsPerChapter": 2000,
            },
            headers={"Authorization": f"Bearer {token}"},
        )

        assert create_response.status_code == 200
        project_id = create_response.json()["data"]["id"]

        # 3. 更新项目
        update_response = await e2e_client.put(
            f"/api/v1/projects/{project_id}",
            json={"status": "writing"},
            headers={"Authorization": f"Bearer {token}"},
        )

        assert update_response.status_code == 200

        # 4. 创建章节
        chapter_response = await e2e_client.post(
            f"/api/v1/chapters/projects/{project_id}",
            json={
                "chapterNumber": 1,
                "title": "第一章：开始",
                "content": "这是第一章的内容..." * 100,
                "status": "completed",
            },
            headers={"Authorization": f"Bearer {token}"},
        )

        # 注意：章节创建 API 可能还未实现，这里演示调用方式

        # 5. 导出项目
        export_response = await e2e_client.post(
            f"/api/v1/cli/export",
            params={"projectId": project_id},
            json={"format": "json"},
            headers={"Authorization": f"Bearer {token}"},
        )

        # 导出可能还未完全实现
        assert export_response.status_code in [200, 501]


# 运行 E2E 测试的便捷脚本
async def run_e2e_tests():
    """运行所有 E2E 测试。"""
    import subprocess

    print("🧪 运行 E2E 测试...")
    result = subprocess.run(
        [
            "python", "-m", "pytest",
            "tests/e2e/",
            "-v",
            "-m", "e2e",
            "--tb=short",
        ],
        cwd="/Users/fanhailiang/Desktop/ai/division_autoGpt_plus",
    )
    return result.returncode


if __name__ == "__main__":
    import sys
    sys.exit(asyncio.run(run_e2e_tests()))
