"""任务管理 API 测试。"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.api
class TestTasksAPI:
    """任务管理 API 测试。"""

    @pytest.mark.asyncio
    async def test_get_task(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_task: dict,
    ):
        """测试获取任务详情。"""
        response = await client.get(
            f"/api/v1/tasks/{test_task['id']}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["taskId"] == test_task["id"]

    @pytest.mark.asyncio
    async def test_list_tasks(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试获取任务列表。"""
        response = await client.get(
            "/api/v1/tasks",
            params={"projectId": test_project["id"], "page": 1, "pageSize": 20},
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data["data"]
        assert "total" in data["data"]

    @pytest.mark.asyncio
    async def test_retry_task(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        failed_task: dict,
    ):
        """测试重试失败任务。"""
        response = await client.post(
            f"/api/v1/tasks/{failed_task['id']}/retry",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @pytest.mark.asyncio
    async def test_cancel_task(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        pending_task: dict,
    ):
        """测试取消任务。"""
        response = await client.post(
            f"/api/v1/tasks/{pending_task['id']}/cancel",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    @pytest.mark.asyncio
    async def test_get_task_logs(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_task: dict,
    ):
        """测试获取任务日志。"""
        response = await client.get(
            f"/api/v1/tasks/{test_task['id']}/logs",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True


@pytest.mark.api
class TestQueueAPI:
    """队列状态 API 测试。"""

    @pytest.mark.asyncio
    async def test_get_queue_status(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
    ):
        """测试获取队列状态。"""
        response = await client.get(
            "/api/v1/queue",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "totalTasks" in data["data"]
        assert "pendingTasks" in data["data"]
