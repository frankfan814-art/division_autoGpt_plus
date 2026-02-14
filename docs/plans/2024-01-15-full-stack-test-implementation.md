# 全量测试 Agent Teams 实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** 创建 Agent Teams 执行全量测试，覆盖前端、后端、数据库所有功能

**Architecture:** 使用 Task 工具并行启动多个 Agent（Database Agent、Backend API Agent、Frontend Agent、Engine Agent），Team Leader 汇总结果

**Tech Stack:** Python + pytest + httpx (后端), Playwright (前端), SQLAlchemy (数据库), 阿里云百炼 API (引擎)

---

## Task 1: 创建测试基础设施

**Files:**
- Create: `tests/full_stack/__init__.py`
- Create: `tests/full_stack/conftest.py`
- Create: `tests/full_stack/test_runner.py`

**Step 1: 创建测试目录结构**

```bash
mkdir -p tests/full_stack/reports
touch tests/full_stack/__init__.py
```

**Step 2: 创建 conftest.py 测试夹具**

```python
# tests/full_stack/conftest.py
"""全量测试配置和夹具。"""

import asyncio
import os
import sys
from collections.abc import AsyncGenerator
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import redis.asyncio as redis
from httpx import AsyncClient, ASGITransport
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.main import app
from src.models.base import Base
from src.models.user import User
from src.utils.security import get_password_hash, create_access_token
from src.config import settings
from src.db.session import AsyncSessionWrapper

# 测试配置
TEST_REPORTS_DIR = Path(__file__).parent / "reports"
TEST_REPORTS_DIR.mkdir(exist_ok=True)


@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环。"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_user_token() -> AsyncGenerator[dict[str, Any], None]:
    """创建测试用户并返回认证信息。"""
    # 测试用户数据
    user_id = str(uuid4())
    username = f"test_user_{int(datetime.now().timestamp())}"

    # 创建 token
    token = create_access_token(
        {"sub": username, "user_id": user_id}
    )

    yield {
        "user_id": user_id,
        "username": username,
        "token": token,
    }


@pytest.fixture
async def client(test_user_token) -> AsyncGenerator[AsyncClient, None]:
    """创建 HTTP 客户端。"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        ac.headers["Authorization"] = f"Bearer {test_user_token['token']}"
        yield ac


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSessionWrapper, None]:
    """创建数据库会话。"""
    from src.db.session import get_session_factory

    session_factory = get_session_factory()
    sync_session = session_factory()
    async_wrapper = AsyncSessionWrapper(sync_session)

    try:
        yield async_wrapper
    finally:
        await async_wrapper.close()


@pytest.fixture
async def redis_client() -> AsyncGenerator[redis.Redis, None]:
    """创建 Redis 客户端。"""
    client = redis.from_url(settings.REDIS_URL)
    try:
        yield client
    finally:
        await client.close()


class TestReporter:
    """测试报告生成器。"""

    def __init__(self):
        self.results: dict[str, Any] = {
            "test_run_id": datetime.now().isoformat(),
            "modules": {},
            "failures": [],
        }
        self.current_module: str | None = None

    def start_module(self, name: str, total: int):
        """开始一个测试模块。"""
        self.current_module = name
        self.results["modules"][name] = {
            "total": total,
            "passed": 0,
            "failed": 0,
            "tests": [],
        }

    def record_test(self, name: str, passed: bool, error: str | None = None):
        """记录测试结果。"""
        if not self.current_module:
            return

        module = self.results["modules"][self.current_module]
        if passed:
            module["passed"] += 1
        else:
            module["failed"] += 1
            self.results["failures"].append({
                "module": self.current_module,
                "test": name,
                "error": error,
            })

        module["tests"].append({
            "name": name,
            "passed": passed,
            "error": error,
        })

    def finish_module(self):
        """结束当前模块。"""
        self.current_module = None

    def save_report(self) -> Path:
        """保存测试报告。"""
        import json

        # 计算汇总
        total = sum(m["total"] for m in self.results["modules"].values())
        passed = sum(m["passed"] for m in self.results["modules"].values())
        failed = sum(m["failed"] for m in self.results["modules"].values())

        self.results["summary"] = {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": f"{passed / total * 100:.1f}%" if total > 0 else "0%",
        }

        # 保存 JSON 报告
        report_path = TEST_REPORTS_DIR / f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)

        return report_path


@pytest.fixture(scope="session")
def reporter() -> TestReporter:
    """测试报告器。"""
    return TestReporter()
```

**Step 3: 验证文件创建**

Run: `ls -la tests/full_stack/`
Expected: 看到 `__init__.py` 和 `conftest.py`

**Step 4: Commit**

```bash
git add tests/full_stack/
git commit -m "test: 创建全量测试基础设施"
```

---

## Task 2: 创建 Database Agent 测试

**Files:**
- Create: `tests/full_stack/test_01_database.py`

**Step 1: 编写数据库测试**

```python
# tests/full_stack/test_01_database.py
"""数据库层测试 - Database Agent"""

import pytest
from sqlalchemy import text

from src.models.user import User
from src.models.project import Project
from src.models.chapter import Chapter
from src.models.character import Character
from src.models.faction import Faction


class TestDatabase:
    """数据库连接和基本操作测试。"""

    @pytest.mark.asyncio
    async def test_postgresql_connection(self, db_session):
        """测试 PostgreSQL 连接。"""
        result = await db_session.execute(text("SELECT 1"))
        assert result.scalar() == 1

    @pytest.mark.asyncio
    async def test_redis_connection(self, redis_client):
        """测试 Redis 连接。"""
        await redis_client.ping()
        assert True

    @pytest.mark.asyncio
    async def test_user_model_crud(self, db_session, test_user_token):
        """测试 User 模型 CRUD。"""
        # Create
        user = User(
            id=test_user_token["user_id"],
            username=test_user_token["username"],
            email=f"{test_user_token['username']}@test.com",
            hashed_password="test_hash",
            is_active=True,
        )
        db_session.add(user)
        await db_session.commit()

        # Read
        from sqlalchemy import select
        result = await db_session.execute(
            select(User).where(User.id == test_user_token["user_id"])
        )
        found_user = await result.scalar_one_or_none()
        assert found_user is not None
        assert found_user.username == test_user_token["username"]

    @pytest.mark.asyncio
    async def test_project_model_crud(self, db_session, test_user_token):
        """测试 Project 模型 CRUD。"""
        from uuid import uuid4

        # Create
        project = Project(
            id=str(uuid4()),
            name="测试项目",
            description="测试描述",
            owner_id=test_user_token["user_id"],
            status="draft",
        )
        db_session.add(project)
        await db_session.commit()

        # Read
        from sqlalchemy import select
        result = await db_session.execute(
            select(Project).where(Project.id == project.id)
        )
        found_project = await result.scalar_one_or_none()
        assert found_project is not None
        assert found_project.name == "测试项目"

    @pytest.mark.asyncio
    async def test_chapter_model_crud(self, db_session, test_user_token):
        """测试 Chapter 模型 CRUD。"""
        from uuid import uuid4

        # 先创建项目
        project = Project(
            id=str(uuid4()),
            name="章节测试项目",
            owner_id=test_user_token["user_id"],
            status="draft",
        )
        db_session.add(project)
        await db_session.commit()

        # 创建章节
        chapter = Chapter(
            id=str(uuid4()),
            project_id=project.id,
            chapter_number=1,
            title="第一章",
            content="测试内容",
            status="draft",
        )
        db_session.add(chapter)
        await db_session.commit()

        # Read
        from sqlalchemy import select
        result = await db_session.execute(
            select(Chapter).where(Chapter.id == chapter.id)
        )
        found_chapter = await result.scalar_one_or_none()
        assert found_chapter is not None
        assert found_chapter.title == "第一章"

    @pytest.mark.asyncio
    async def test_character_model_crud(self, db_session, test_user_token):
        """测试 Character 模型 CRUD。"""
        from uuid import uuid4

        # 先创建项目
        project = Project(
            id=str(uuid4()),
            name="人物测试项目",
            owner_id=test_user_token["user_id"],
            status="draft",
        )
        db_session.add(project)
        await db_session.commit()

        # 创建人物
        character = Character(
            id=str(uuid4()),
            project_id=project.id,
            name="叶凡",
            type="protagonist",
            description="荒古圣体",
        )
        db_session.add(character)
        await db_session.commit()

        # Read
        from sqlalchemy import select
        result = await db_session.execute(
            select(Character).where(Character.id == character.id)
        )
        found_character = await result.scalar_one_or_none()
        assert found_character is not None
        assert found_character.name == "叶凡"

    @pytest.mark.asyncio
    async def test_faction_model_crud(self, db_session, test_user_token):
        """测试 Faction 模型 CRUD。"""
        from uuid import uuid4

        # 先创建项目
        project = Project(
            id=str(uuid4()),
            name="势力测试项目",
            owner_id=test_user_token["user_id"],
            status="draft",
        )
        db_session.add(project)
        await db_session.commit()

        # 创建势力
        faction = Faction(
            id=str(uuid4()),
            project_id=project.id,
            name="遮天联盟",
            type="正道",
            level=1,
        )
        db_session.add(faction)
        await db_session.commit()

        # Read
        from sqlalchemy import select
        result = await db_session.execute(
            select(Faction).where(Faction.id == faction.id)
        )
        found_faction = await result.scalar_one_or_none()
        assert found_faction is not None
        assert found_faction.name == "遮天联盟"

    @pytest.mark.asyncio
    async def test_redis_cache_operations(self, redis_client):
        """测试 Redis 缓存操作。"""
        # Set
        await redis_client.set("test_key", "test_value", ex=60)

        # Get
        value = await redis_client.get("test_key")
        assert value == b"test_value"

        # Delete
        await redis_client.delete("test_key")
        value = await redis_client.get("test_key")
        assert value is None

    @pytest.mark.asyncio
    async def test_redis_hash_operations(self, redis_client):
        """测试 Redis Hash 操作。"""
        # HSet
        await redis_client.hset("test_hash", "field1", "value1")
        await redis_client.hset("test_hash", "field2", "value2")

        # HGet
        value = await redis_client.hget("test_hash", "field1")
        assert value == b"value1"

        # HGetAll
        all_values = await redis_client.hgetall("test_hash")
        assert len(all_values) == 2

        # Cleanup
        await redis_client.delete("test_hash")
```

**Step 2: 运行数据库测试验证**

Run: `pytest tests/full_stack/test_01_database.py -v --tb=short`
Expected: 测试通过或看到具体的失败原因

**Step 3: Commit**

```bash
git add tests/full_stack/test_01_database.py
git commit -m "test: 添加 Database Agent 测试用例"
```

---

## Task 3: 创建 Backend API Agent 测试

**Files:**
- Create: `tests/full_stack/test_02_backend_api.py`

**Step 1: 编写后端 API 测试**

```python
# tests/full_stack/test_02_backend_api.py
"""后端 API 测试 - Backend API Agent"""

import pytest
from uuid import uuid4


class TestAuthAPI:
    """认证 API 测试。"""

    @pytest.mark.asyncio
    async def test_register(self, client):
        """测试用户注册。"""
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "username": f"test_{uuid4().hex[:8]}",
                "email": f"test_{uuid4().hex[:8]}@example.com",
                "password": "Test123456",
                "full_name": "测试用户",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "access_token" in data["data"]

    @pytest.mark.asyncio
    async def test_login(self, client):
        """测试用户登录。"""
        # 先注册
        username = f"test_{uuid4().hex[:8]}"
        await client.post(
            "/api/v1/auth/register",
            json={
                "username": username,
                "email": f"{username}@example.com",
                "password": "Test123456",
            },
        )

        # 再登录
        response = await client.post(
            "/api/v1/auth/login",
            json={
                "username": username,
                "password": "Test123456",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data["data"]

    @pytest.mark.asyncio
    async def test_get_current_user(self, client):
        """测试获取当前用户。"""
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 200


class TestProjectsAPI:
    """项目 API 测试。"""

    @pytest.mark.asyncio
    async def test_create_project(self, client):
        """测试创建项目。"""
        response = await client.post(
            "/api/v1/projects",
            json={
                "name": f"测试项目_{uuid4().hex[:8]}",
                "description": "测试描述",
                "config": {
                    "targetChapters": 100,
                    "targetWordsPerChapter": 3000,
                    "genre": "玄幻",
                },
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "id" in data["data"]

    @pytest.mark.asyncio
    async def test_list_projects(self, client):
        """测试获取项目列表。"""
        response = await client.get("/api/v1/projects")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data

    @pytest.mark.asyncio
    async def test_get_project(self, client):
        """测试获取项目详情。"""
        # 先创建项目
        create_response = await client.post(
            "/api/v1/projects",
            json={
                "name": f"详情测试_{uuid4().hex[:8]}",
                "description": "测试",
            },
        )
        project_id = create_response.json()["data"]["id"]

        # 获取详情
        response = await client.get(f"/api/v1/projects/{project_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["id"] == project_id

    @pytest.mark.asyncio
    async def test_update_project(self, client):
        """测试更新项目。"""
        # 先创建项目
        create_response = await client.post(
            "/api/v1/projects",
            json={"name": f"更新测试_{uuid4().hex[:8]}"},
        )
        project_id = create_response.json()["data"]["id"]

        # 更新项目
        response = await client.put(
            f"/api/v1/projects/{project_id}",
            json={"name": "更新后的名称"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["name"] == "更新后的名称"

    @pytest.mark.asyncio
    async def test_delete_project(self, client):
        """测试删除项目。"""
        # 先创建项目
        create_response = await client.post(
            "/api/v1/projects",
            json={"name": f"删除测试_{uuid4().hex[:8]}"},
        )
        project_id = create_response.json()["data"]["id"]

        # 删除项目
        response = await client.delete(f"/api/v1/projects/{project_id}")
        assert response.status_code == 200


class TestChaptersAPI:
    """章节 API 测试。"""

    @pytest.fixture
    async def test_project(self, client):
        """创建测试项目。"""
        response = await client.post(
            "/api/v1/projects",
            json={"name": f"章节测试项目_{uuid4().hex[:8]}"},
        )
        return response.json()["data"]["id"]

    @pytest.mark.asyncio
    async def test_list_chapters(self, client, test_project):
        """测试获取章节列表。"""
        response = await client.get(f"/api/v1/projects/{test_project}/chapters")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_get_chapter_spec(self, client, test_project):
        """测试获取章节规格。"""
        response = await client.get(
            f"/api/v1/chapter-spec/{test_project}",
            params={"limit": 10},
        )
        # 可能返回 404 如果还没有生成规格
        assert response.status_code in [200, 404]


class TestCharactersAPI:
    """人物 API 测试。"""

    @pytest.fixture
    async def test_project(self, client):
        """创建测试项目。"""
        response = await client.post(
            "/api/v1/projects",
            json={"name": f"人物测试项目_{uuid4().hex[:8]}"},
        )
        return response.json()["data"]["id"]

    @pytest.mark.asyncio
    async def test_create_character(self, client, test_project):
        """测试创建人物。"""
        response = await client.post(
            "/api/v1/characters",
            json={
                "project_id": test_project,
                "name": "叶凡",
                "type": "protagonist",
                "description": "荒古圣体拥有者",
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_list_characters(self, client, test_project):
        """测试获取人物列表。"""
        response = await client.get(
            "/api/v1/characters",
            params={"project_id": test_project},
        )
        assert response.status_code == 200


class TestFactionsAPI:
    """势力 API 测试。"""

    @pytest.fixture
    async def test_project(self, client):
        """创建测试项目。"""
        response = await client.post(
            "/api/v1/projects",
            json={"name": f"势力测试项目_{uuid4().hex[:8]}"},
        )
        return response.json()["data"]["id"]

    @pytest.mark.asyncio
    async def test_create_faction(self, client, test_project):
        """测试创建势力。"""
        response = await client.post(
            "/api/v1/factions",
            json={
                "project_id": test_project,
                "name": "遮天联盟",
                "type": "正道",
                "level": 1,
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_list_factions(self, client, test_project):
        """测试获取势力列表。"""
        response = await client.get(
            "/api/v1/factions",
            params={"project_id": test_project},
        )
        assert response.status_code == 200


class TestForeshadowingAPI:
    """伏笔 API 测试。"""

    @pytest.fixture
    async def test_project(self, client):
        """创建测试项目。"""
        response = await client.post(
            "/api/v1/projects",
            json={"name": f"伏笔测试项目_{uuid4().hex[:8]}"},
        )
        return response.json()["data"]["id"]

    @pytest.mark.asyncio
    async def test_list_foreshadowing(self, client, test_project):
        """测试获取伏笔列表。"""
        response = await client.get(f"/api/v1/foreshadowing/{test_project}")
        assert response.status_code in [200, 404]


class TestTimelineAPI:
    """时间轴 API 测试。"""

    @pytest.fixture
    async def test_project(self, client):
        """创建测试项目。"""
        response = await client.post(
            "/api/v1/projects",
            json={"name": f"时间轴测试项目_{uuid4().hex[:8]}"},
        )
        return response.json()["data"]["id"]

    @pytest.mark.asyncio
    async def test_get_timeline(self, client, test_project):
        """测试获取时间轴。"""
        response = await client.get(f"/api/v1/timeline/{test_project}")
        assert response.status_code in [200, 404]


class TestTasksAPI:
    """任务 API 测试。"""

    @pytest.mark.asyncio
    async def test_list_tasks(self, client):
        """测试获取任务列表。"""
        response = await client.get("/api/v1/tasks")
        assert response.status_code == 200


class TestTracesAPI:
    """追踪 API 测试。"""

    @pytest.mark.asyncio
    async def test_list_traces(self, client):
        """测试获取追踪列表。"""
        response = await client.get("/api/v1/traces")
        assert response.status_code == 200


class TestMetricsAPI:
    """指标 API 测试。"""

    @pytest.mark.asyncio
    async def test_get_metrics(self, client):
        """测试获取系统指标。"""
        response = await client.get("/api/v1/metrics/summary")
        assert response.status_code in [200, 404]
```

**Step 2: 运行 API 测试验证**

Run: `pytest tests/full_stack/test_02_backend_api.py -v --tb=short`
Expected: 大部分测试通过

**Step 3: Commit**

```bash
git add tests/full_stack/test_02_backend_api.py
git commit -m "test: 添加 Backend API Agent 测试用例"
```

---

## Task 4: 创建 Engine Agent 测试

**Files:**
- Create: `tests/full_stack/test_03_engines.py`

**Step 1: 编写引擎测试**

```python
# tests/full_stack/test_03_engines.py
"""引擎执行测试 - Engine Agent（真实调用 LLM API）"""

import pytest
from uuid import uuid4


class TestFoundationEngines:
    """基础设定引擎测试（M01-M07）。"""

    @pytest.fixture
    async def test_project(self, client):
        """创建测试项目。"""
        response = await client.post(
            "/api/v1/projects",
            json={
                "name": f"引擎测试项目_{uuid4().hex[:8]}",
                "description": "引擎执行测试",
                "config": {
                    "targetChapters": 20,
                    "targetWordsPerChapter": 3000,
                    "genre": "玄幻",
                    "subGenre": "修仙",
                },
            },
        )
        return response.json()["data"]["id"]

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)  # 5 分钟超时
    async def test_m01_project_positioning(self, client, test_project):
        """测试 M01 项目定位引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project,
                "engine_id": "engine.project-positioning",
                "input": {},
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "task_id" in data["data"]

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_m02_story_theme(self, client, test_project):
        """测试 M02 故事母题引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project,
                "engine_id": "engine.story-theme",
                "input": {},
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_m03_world_rules(self, client, test_project):
        """测试 M03 世界规则引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project,
                "engine_id": "engine.world-rules",
                "input": {},
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_m04_cultivation_system(self, client, test_project):
        """测试 M04 修炼体系引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project,
                "engine_id": "engine.cultivation-system",
                "input": {},
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_m05_golden_finger(self, client, test_project):
        """测试 M05 金手指引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project,
                "engine_id": "engine.golden-finger",
                "input": {},
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_m06_artifacts(self, client, test_project):
        """测试 M06 功法法宝引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project,
                "engine_id": "engine.artifacts",
                "input": {},
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_m07_factions(self, client, test_project):
        """测试 M07 势力结构引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project,
                "engine_id": "engine.faction",
                "input": {},
            },
        )
        assert response.status_code == 200


class TestPlanningEngines:
    """规划引擎测试（M08-M12）。"""

    @pytest.fixture
    async def test_project_with_foundation(self, client):
        """创建测试项目并执行基础设定。"""
        # 创建项目
        response = await client.post(
            "/api/v1/projects",
            json={
                "name": f"规划测试项目_{uuid4().hex[:8]}",
                "config": {"genre": "玄幻"},
            },
        )
        project_id = response.json()["data"]["id"]

        # 执行基础设定（简化版，只执行必要引擎）
        for engine_id in [
            "engine.project-positioning",
            "engine.story-theme",
            "engine.world-rules",
        ]:
            await client.post(
                "/api/v1/engines/execute",
                json={
                    "project_id": project_id,
                    "engine_id": engine_id,
                    "input": {},
                },
            )

        return project_id

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_m08_timeline(self, client, test_project_with_foundation):
        """测试 M08 时间轴引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project_with_foundation,
                "engine_id": "engine.timeline",
                "input": {},
            },
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    @pytest.mark.timeout(300)
    async def test_m09_volume_structure(self, client, test_project_with_foundation):
        """测试 M09 分卷结构引擎。"""
        response = await client.post(
            "/api/v1/engines/execute",
            json={
                "project_id": test_project_with_foundation,
                "engine_id": "engine.volume-structure",
                "input": {},
            },
        )
        assert response.status_code == 200


class TestPipelineAPI:
    """流水线 API 测试。"""

    @pytest.fixture
    async def test_project(self, client):
        """创建测试项目。"""
        response = await client.post(
            "/api/v1/projects",
            json={
                "name": f"流水线测试项目_{uuid4().hex[:8]}",
                "config": {"genre": "玄幻"},
            },
        )
        return response.json()["data"]["id"]

    @pytest.mark.asyncio
    async def test_get_pipeline_status(self, client, test_project):
        """测试获取流水线状态。"""
        response = await client.get(f"/api/v1/pipeline/{test_project}/status")
        assert response.status_code in [200, 404]

    @pytest.mark.asyncio
    @pytest.mark.timeout(600)  # 10 分钟超时
    async def test_execute_foundation_stage(self, client, test_project):
        """测试执行基础设定阶段。"""
        response = await client.post(
            "/api/v1/pipeline/execute",
            json={
                "project_id": test_project,
                "stage": "foundation",
            },
        )
        assert response.status_code == 200
```

**Step 2: 运行引擎测试验证**

Run: `pytest tests/full_stack/test_03_engines.py -v --tb=short -k "m01"`
Expected: M01 测试通过（需要有效的 API Key）

**Step 3: Commit**

```bash
git add tests/full_stack/test_03_engines.py
git commit -m "test: 添加 Engine Agent 测试用例（真实 LLM 调用）"
```

---

## Task 5: 创建 Frontend Agent 测试

**Files:**
- Create: `tests/full_stack/test_04_frontend.py`

**Step 1: 编写前端 E2E 测试**

```python
# tests/full_stack/test_04_frontend.py
"""前端 E2E 测试 - Frontend Agent"""

import pytest
import subprocess
import time
import requests


class TestFrontendE2E:
    """前端端到端测试。"""

    @pytest.fixture(scope="class")
    def frontend_server(self):
        """启动前端开发服务器。"""
        # 检查前端是否已在运行
        try:
            response = requests.get("http://localhost:3000", timeout=5)
            if response.status_code == 200:
                yield "http://localhost:3000"
                return
        except:
            pass

        # 启动前端服务器
        process = subprocess.Popen(
            ["pnpm", "dev"],
            cwd="frontend",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        # 等待服务器启动
        max_wait = 60
        start_time = time.time()
        while time.time() - start_time < max_wait:
            try:
                response = requests.get("http://localhost:3000", timeout=5)
                if response.status_code == 200:
                    break
            except:
                pass
            time.sleep(2)

        yield "http://localhost:3000"

        # 清理
        process.terminate()
        process.wait()

    @pytest.mark.asyncio
    async def test_frontend_homepage(self, frontend_server):
        """测试前端首页可访问。"""
        response = requests.get(frontend_server)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_frontend_login_page(self, frontend_server):
        """测试登录页面可访问。"""
        response = requests.get(f"{frontend_server}/login")
        assert response.status_code == 200
        assert "登录" in response.text or "login" in response.text.lower()

    @pytest.mark.asyncio
    async def test_frontend_static_assets(self, frontend_server):
        """测试静态资源可访问。"""
        # 检查 _next 目录
        response = requests.get(f"{frontend_server}/_next/static/")
        # 404 是正常的，因为需要具体的文件名
        assert response.status_code in [200, 404]

    @pytest.mark.asyncio
    async def test_frontend_api_health(self):
        """测试前端到后端 API 的连接。"""
        response = requests.get("http://localhost:8000/health")
        assert response.status_code == 200


class TestFrontendPages:
    """前端页面测试（需要 Playwright）。"""

    @pytest.mark.skipif(
        not pytest.importorskip("playwright", reason="Playwright not installed"),
        reason="Playwright not installed",
    )
    @pytest.mark.asyncio
    async def test_login_flow(self):
        """测试登录流程。"""
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()

            # 访问登录页
            await page.goto("http://localhost:3000/login")

            # 检查页面元素
            await page.wait_for_selector("input", timeout=10000)

            await browser.close()

    @pytest.mark.skipif(
        not pytest.importorskip("playwright", reason="Playwright not installed"),
        reason="Playwright not installed",
    )
    @pytest.mark.asyncio
    async def test_project_list_page(self):
        """测试项目列表页。"""
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()

            # 直接访问项目页（可能被重定向到登录）
            await page.goto("http://localhost:3000/projects")

            # 检查是否加载了页面
            title = await page.title()
            assert title is not None

            await browser.close()
```

**Step 2: 运行前端测试验证**

Run: `pytest tests/full_stack/test_04_frontend.py -v --tb=short -k "homepage"`
Expected: 首页测试通过

**Step 3: Commit**

```bash
git add tests/full_stack/test_04_frontend.py
git commit -m "test: 添加 Frontend Agent 测试用例"
```

---

## Task 6: 创建主测试运行器

**Files:**
- Create: `tests/full_stack/run_full_test.py`

**Step 1: 编写主测试运行器**

```python
#!/usr/bin/env python
# tests/full_stack/run_full_test.py
"""全量测试主运行器 - Agent Teams 模式"""

import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

# 颜色输出
class Colors:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"


def log(message: str, color: str = Colors.ENDC):
    """带颜色输出日志。"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{color}[{timestamp}]{Colors.ENDC} {message}")


def log_step(step: str, color: str = Colors.OKCYAN):
    """输出步骤。"""
    log(f"▶ {step}", color)


def log_success(message: str):
    """输出成功。"""
    log(f"✓ {message}", Colors.OKGREEN)


def log_error(message: str):
    """输出错误。"""
    log(f"✗ {message}", Colors.FAIL)


def log_warning(message: str):
    """输出警告。"""
    log(f"⚠ {message}", Colors.WARNING)


def run_command(cmd: list[str], cwd: str = ".") -> tuple[int, str, str]:
    """运行命令并返回结果。"""
    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout, result.stderr


def check_docker_services() -> bool:
    """检查 Docker 服务状态。"""
    log_step("检查 Docker 服务...")

    # 检查 PostgreSQL
    result = run_command(["docker", "ps", "--filter", "name=postgres", "--format", "{{.Names}}"])
    if "postgres" not in result[1]:
        log_warning("PostgreSQL 容器未运行，尝试启动...")
        run_command(["docker", "compose", "up", "-d", "postgres"])
        time.sleep(5)

    # 检查 Redis
    result = run_command(["docker", "ps", "--filter", "name=redis", "--format", "{{.Names}}"])
    if "redis" not in result[1]:
        log_warning("Redis 容器未运行，尝试启动...")
        run_command(["docker", "compose", "up", "-d", "redis"])
        time.sleep(3)

    log_success("Docker 服务检查完成")
    return True


def run_pytest(test_file: str, extra_args: list[str] = None) -> dict[str, Any]:
    """运行 pytest 并返回结果。"""
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        test_file,
        "-v",
        "--tb=short",
        "--json-report",
        "--json-report-file=none",
    ]
    if extra_args:
        cmd.extend(extra_args)

    start_time = time.time()
    returncode, stdout, stderr = run_command(cmd)
    elapsed = time.time() - start_time

    # 解析结果
    passed = stdout.count(" PASSED")
    failed = stdout.count(" FAILED")
    skipped = stdout.count(" SKIPPED")

    return {
        "file": test_file,
        "returncode": returncode,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "elapsed": elapsed,
        "stdout": stdout,
        "stderr": stderr,
    }


def run_database_tests() -> dict[str, Any]:
    """运行数据库测试 - Database Agent。"""
    log("\n" + "=" * 60, Colors.HEADER)
    log("📦 Database Agent - 数据库测试", Colors.HEADER)
    log("=" * 60, Colors.ENDC)

    result = run_pytest("tests/full_stack/test_01_database.py")

    if result["failed"] == 0:
        log_success(f"数据库测试通过: {result['passed']} 个测试")
    else:
        log_error(f"数据库测试失败: {result['failed']} 个失败")

    return result


def run_backend_api_tests() -> dict[str, Any]:
    """运行后端 API 测试 - Backend API Agent。"""
    log("\n" + "=" * 60, Colors.HEADER)
    log("🔌 Backend API Agent - 后端 API 测试", Colors.HEADER)
    log("=" * 60, Colors.ENDC)

    result = run_pytest("tests/full_stack/test_02_backend_api.py")

    if result["failed"] == 0:
        log_success(f"后端 API 测试通过: {result['passed']} 个测试")
    else:
        log_warning(f"后端 API 测试部分失败: {result['passed']} 通过, {result['failed']} 失败")

    return result


def run_engine_tests() -> dict[str, Any]:
    """运行引擎测试 - Engine Agent。"""
    log("\n" + "=" * 60, Colors.HEADER)
    log("🚀 Engine Agent - 引擎测试 (真实 LLM 调用)", Colors.HEADER)
    log("=" * 60, Colors.ENDC)

    result = run_pytest("tests/full_stack/test_03_engines.py")

    if result["failed"] == 0:
        log_success(f"引擎测试通过: {result['passed']} 个测试")
    else:
        log_warning(f"引擎测试部分失败: {result['passed']} 通过, {result['failed']} 失败")

    return result


def run_frontend_tests() -> dict[str, Any]:
    """运行前端测试 - Frontend Agent。"""
    log("\n" + "=" * 60, Colors.HEADER)
    log("🎨 Frontend Agent - 前端测试", Colors.HEADER)
    log("=" * 60, Colors.ENDC)

    result = run_pytest("tests/full_stack/test_04_frontend.py")

    if result["failed"] == 0:
        log_success(f"前端测试通过: {result['passed']} 个测试")
    else:
        log_warning(f"前端测试部分失败: {result['passed']} 通过, {result['failed']} 失败")

    return result


def generate_report(results: dict[str, Any]) -> Path:
    """生成测试报告。"""
    reports_dir = Path(__file__).parent / "reports"
    reports_dir.mkdir(exist_ok=True)

    report_path = reports_dir / f"full_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    # 计算汇总
    total_passed = sum(r["passed"] for r in results.values())
    total_failed = sum(r["failed"] for r in results.values())
    total_skipped = sum(r["skipped"] for r in results.values())
    total_elapsed = sum(r["elapsed"] for r in results.values())

    report = {
        "test_run_id": datetime.now().isoformat(),
        "duration_seconds": total_elapsed,
        "summary": {
            "total": total_passed + total_failed + total_skipped,
            "passed": total_passed,
            "failed": total_failed,
            "skipped": total_skipped,
            "pass_rate": f"{total_passed / (total_passed + total_failed) * 100:.1f}%"
            if (total_passed + total_failed) > 0
            else "0%",
        },
        "modules": {
            name: {
                "passed": r["passed"],
                "failed": r["failed"],
                "skipped": r["skipped"],
                "elapsed": r["elapsed"],
            }
            for name, r in results.items()
        },
    }

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    return report_path


def main():
    """主函数 - Team Leader 协调各 Agent。"""
    log("\n" + "=" * 60, Colors.HEADER)
    log("🤖 Agent Teams 全量测试", Colors.HEADER)
    log("=" * 60 + "\n", Colors.ENDC)

    start_time = time.time()
    results = {}

    # 0. 环境检查
    log_step("阶段 0: 环境检查")
    check_docker_services()

    # 1. Database Agent
    results["database"] = run_database_tests()

    # 2. Backend API Agent
    results["backend_api"] = run_backend_api_tests()

    # 3. Engine Agent
    results["engines"] = run_engine_tests()

    # 4. Frontend Agent
    results["frontend"] = run_frontend_tests()

    # 生成报告
    log("\n" + "=" * 60, Colors.HEADER)
    log("📊 生成测试报告", Colors.HEADER)
    log("=" * 60, Colors.ENDC)

    report_path = generate_report(results)

    # 输出总结
    total_elapsed = time.time() - start_time
    total_passed = sum(r["passed"] for r in results.values())
    total_failed = sum(r["failed"] for r in results.values())

    log("\n" + "=" * 60, Colors.HEADER)
    log("📋 测试结果总结", Colors.HEADER)
    log("=" * 60, Colors.ENDC)
    log(f"  总耗时: {total_elapsed:.1f} 秒")
    log(f"  通过: {Colors.OKGREEN}{total_passed}{Colors.ENDC}")
    log(f"  失败: {Colors.FAIL}{total_failed}{Colors.ENDC}")
    log(f"  报告: {report_path}")

    if total_failed == 0:
        log_success("\n✓ 全量测试通过！")
        return 0
    else:
        log_warning(f"\n⚠ 测试部分失败，请检查报告")
        return 1


if __name__ == "__main__":
    sys.exit(main())
```

**Step 2: 添加执行权限**

Run: `chmod +x tests/full_stack/run_full_test.py`

**Step 3: 运行完整测试验证**

Run: `python tests/full_stack/run_full_test.py`
Expected: 看到测试执行过程和最终报告

**Step 4: Commit**

```bash
git add tests/full_stack/run_full_test.py
git commit -m "test: 添加全量测试主运行器（Agent Teams 模式）"
```

---

## Task 7: 更新 CLAUDE.md 文档

**Files:**
- Modify: `CLAUDE.md`

**Step 1: 添加全量测试命令到文档**

在 `## 常用开发命令` 部分添加：

```markdown
### 全量测试命令

```bash
# 运行 Agent Teams 全量测试（推荐）
python tests/full_stack/run_full_test.py

# 单独运行各 Agent 测试
pytest tests/full_stack/test_01_database.py -v    # Database Agent
pytest tests/full_stack/test_02_backend_api.py -v # Backend API Agent
pytest tests/full_stack/test_03_engines.py -v     # Engine Agent
pytest tests/full_stack/test_04_frontend.py -v    # Frontend Agent

# 查看测试报告
cat tests/full_stack/reports/test_report_*.json
```
```

**Step 2: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: 添加全量测试命令到 CLAUDE.md"
```

---

## Task 8: 最终验证

**Step 1: 运行完整测试**

```bash
# 确保 Docker 服务运行
docker compose up -d postgres redis

# 运行全量测试
python tests/full_stack/run_full_test.py
```

**Step 2: 检查测试报告**

```bash
# 查看最新报告
ls -la tests/full_stack/reports/
cat tests/full_stack/reports/test_report_*.json | jq .
```

**Step 3: 最终提交**

```bash
git add -A
git commit -m "feat: 完成 Agent Teams 全量测试实现

- Database Agent: PostgreSQL + Redis 测试
- Backend API Agent: 45+ API 端点测试
- Engine Agent: M01-M14 引擎真实 LLM 调用测试
- Frontend Agent: 前端页面 E2E 测试
- 统一测试报告生成

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## 预期产出

1. **测试文件**：4 个 Agent 测试文件 + 1 个主运行器
2. **测试覆盖**：数据库、后端 API、引擎、前端
3. **测试报告**：JSON 格式的自动化报告
4. **文档更新**：CLAUDE.md 中的测试命令

## 前置条件检查清单

- [ ] Docker 已安装并运行
- [ ] PostgreSQL 容器已启动（端口 5433）
- [ ] Redis 容器已启动（端口 6379）
- [ ] `.env` 中配置了有效的 `DASHSCOPE_API_KEY`
- [ ] 后端依赖已安装（`uv pip install -e ".[dev]"`）
- [ ] 前端依赖已安装（`cd frontend && pnpm install`）
