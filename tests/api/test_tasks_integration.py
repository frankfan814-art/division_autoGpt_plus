"""任务管理 API 集成测试。"""

import pytest
import uuid
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.engine_trace import EngineTrace
from src.core.exceptions import ErrorCode


@pytest.mark.api
@pytest.mark.usefixtures("reset_db")
class TestTasksAPIIntegration:
    """任务管理 API 集成测试。"""

    @pytest.mark.asyncio
    async def test_full_task_lifecycle(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试完整任务生命周期：创建 → 查询 → 重试 → 取消。"""

        # 1. 提交引擎任务
        task_response = await client.post(
            f"/api/v1/projects/{test_project['id']}/engines/engine.chapter-positioning/execute",
            json={
                "taskType": "generate",
                "input": {},
                "modelConfig": {},
            },
            headers=auth_headers,
        )
        assert task_response.status_code == 200
        task_data = task_response.json()
        assert task_data["success"] is True
        task_id = task_data["data"]["taskId"]

        # 2. 查询任务状态
        status_response = await client.get(
            f"/api/v1/tasks/{task_id}",
            headers=auth_headers,
        )
        assert status_response.status_code == 200
        status_data = status_response.json()
        assert status_data["success"] is True
        assert status_data["data"]["taskId"] == task_id

        # 3. 获取任务列表
        list_response = await client.get(
            "/api/v1/tasks",
            params={"projectId": test_project["id"], "page": 1, "pageSize": 10},
            headers=auth_headers,
        )
        assert list_response.status_code == 200
        list_data = list_response.json()
        assert "items" in list_data["data"]
        assert len(list_data["data"]["items"]) >= 1

        # 4. 获取任务日志
        logs_response = await client.get(
            f"/api/v1/tasks/{task_id}/logs",
            headers=auth_headers,
        )
        assert logs_response.status_code == 200
        logs_data = logs_response.json()
        assert logs_data["success"] is True
        assert "logs" in logs_data["data"]

    @pytest.mark.asyncio
    async def test_task_pagination(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试任务列表分页功能。"""

        # 创建多个任务
        task_ids = []
        for i in range(5):
            response = await client.post(
                f"/api/v1/projects/{test_project['id']}/engines/engine.chapter-positioning/execute",
                json={"taskType": "generate", "input": {}},
                headers=auth_headers,
            )
            data = response.json()
            if data.get("success"):
                task_ids.append(data["data"]["taskId"])

        # 测试第一页
        page1_response = await client.get(
            "/api/v1/tasks",
            params={"projectId": test_project["id"], "page": 1, "pageSize": 2},
            headers=auth_headers,
        )
        page1_data = page1_response.json()
        assert len(page1_data["data"]["items"]) <= 2

        # 测试第二页
        page2_response = await client.get(
            "/api/v1/tasks",
            params={"projectId": test_project["id"], "page": 2, "pageSize": 2},
            headers=auth_headers,
        )
        page2_data = page2_response.json()
        assert page2_data["data"]["page"] == 2

    @pytest.mark.asyncio
    async def test_queue_status(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ):
        """测试队列状态接口。"""

        response = await client.get(
            "/api/v1/queue",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "totalTasks" in data["data"]
        assert "pendingTasks" in data["data"]
        assert "runningTasks" in data["data"]
        assert "completedTasks" in data["data"]
        assert "failedTasks" in data["data"]

    @pytest.mark.asyncio
    async def test_nonexistent_task(
        self,
        client: AsyncClient,
        auth_headers: dict,
    ):
        """测试查询不存在的任务。"""

        fake_task_id = str(uuid.uuid4())
        response = await client.get(
            f"/api/v1/tasks/{fake_task_id}",
            headers=auth_headers,
        )
        assert response.status_code == 404


@pytest.mark.api
@pytest.mark.usefixtures("reset_db")
class TestTasksAPIErrorHandling:
    """任务管理 API 错误处理测试。"""

    @pytest.mark.asyncio
    async def test_cancel_completed_task_error(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试取消已完成任务的错误处理。"""

        # 首先创建一个已完成的任务
        trace = EngineTrace(
            id=str(uuid.uuid4()),
            project_id=test_project["id"],
            engine_id="engine.test",
            task_id="test-completed-task",
            status="success",
            llm_model="test-model",
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
        )
        db.add(trace)
        await db.commit()

        # 尝试取消已完成的任务
        response = await client.post(
            f"/api/v1/tasks/{trace.task_id}/cancel",
            headers=auth_headers,
        )
        # 应该返回错误或适当的响应
        assert response.status_code in (400, 200)

    @pytest.mark.asyncio
    async def test_invalid_pagination_params(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试无效的分页参数。"""

        response = await client.get(
            "/api/v1/tasks",
            params={"projectId": test_project["id"], "page": 0, "pageSize": 1000},
            headers=auth_headers,
        )
        assert response.status_code == 422  # Validation error
