"""Tasks API 单元测试。

测试任务管理、查询、重试等 API 端点。
覆盖当前缺失的 121 行代码。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from uuid import uuid4

from src.api.v1.tasks import router as tasks_router
from src.models.batch_task import BatchGenerationTask, TaskStatus


@pytest.fixture
def app():
    """创建测试应用。"""
    app = FastAPI()
    app.include_router(tasks_router, prefix="/api/v1")
    return app


@pytest.fixture
def client(app):
    """创建测试客户端。"""
    return TestClient(app)


@pytest.fixture
def mock_auth():
    """Mock 认证依赖。"""
    with patch('src.api.v1.tasks.get_current_user') as mock:
        mock.return_value = MagicMock(
            id=str(uuid4()),
            username="testuser",
            is_active=True,
        )
        yield mock


@pytest.fixture
def mock_db_session():
    """Mock 数据库会话。"""
    return MagicMock()


@pytest.fixture
def sample_task():
    """创建示例任务。"""
    return BatchGenerationTask(
        id=str(uuid4()),
        project_id=str(uuid4()),
        status=TaskStatus.PENDING,
        chapter_start=1,
        chapter_end=10,
        total_chapters=10,
        completed_chapters=0,
    )


class TestGetTask:
    """获取任务详情 API 测试。"""

    def test_get_task_success(self, client, mock_auth, sample_task):
        """测试获取任务 - 成功。"""
        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/tasks/{sample_task.id}")

                assert response.status_code == 200
                data = response.json()
                assert data["id"] == sample_task.id
                assert data["status"] == "pending"

    def test_get_task_not_found(self, client, mock_auth):
        """测试获取任务 - 任务不存在。"""
        task_id = str(uuid4())

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(side_effect=ValueError("任务不存在"))
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/tasks/{task_id}")

                assert response.status_code == 404


class TestListTasks:
    """列出任务列表 API 测试。"""

    def test_list_tasks_success(self, client, mock_auth, sample_task):
        """测试列出任务 - 成功。"""
        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.list_tasks = AsyncMock(return_value=[sample_task])
                service_instance.count_tasks = AsyncMock(return_value=1)
                mock_service.return_value = service_instance

                response = client.get("/api/v1/tasks")

                assert response.status_code == 200
                data = response.json()
                assert "items" in data
                assert len(data["items"]) == 1
                assert data["total"] == 1

    def test_list_tasks_with_filters(self, client, mock_auth):
        """测试列出任务 - 带筛选条件。"""
        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.list_tasks = AsyncMock(return_value=[])
                service_instance.count_tasks = AsyncMock(return_value=0)
                mock_service.return_value = service_instance

                response = client.get("/api/v1/tasks?status=pending&project_id=proj123")

                assert response.status_code == 200
                # 验证筛选参数被传递
                service_instance.list_tasks.assert_called_once()

    def test_list_tasks_with_pagination(self, client, mock_auth):
        """测试列出任务 - 带分页。"""
        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.list_tasks = AsyncMock(return_value=[])
                service_instance.count_tasks = AsyncMock(return_value=0)
                mock_service.return_value = service_instance

                response = client.get("/api/v1/tasks?page=1&page_size=10")

                assert response.status_code == 200


class TestRetryTask:
    """重试任务 API 测试。"""

    def test_retry_task_success(self, client, mock_auth, sample_task):
        """测试重试任务 - 成功。"""
        sample_task.status = TaskStatus.FAILED

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                service_instance.retry_task = AsyncMock(return_value=sample_task)
                mock_service.return_value = service_instance

                response = client.post(f"/api/v1/tasks/{sample_task.id}/retry")

                assert response.status_code == 200
                service_instance.retry_task.assert_called_once()

    def test_retry_task_not_failed(self, client, mock_auth, sample_task):
        """测试重试任务 - 任务未失败。"""
        sample_task.status = TaskStatus.COMPLETED

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                mock_service.return_value = service_instance

                response = client.post(f"/api/v1/tasks/{sample_task.id}/retry")

                assert response.status_code == 400


class TestCancelTask:
    """取消任务 API 测试。"""

    def test_cancel_task_success(self, client, mock_auth, sample_task):
        """测试取消任务 - 成功。"""
        sample_task.status = TaskStatus.PENDING

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                service_instance.cancel_task = AsyncMock(return_value=sample_task)
                mock_service.return_value = service_instance

                response = client.post(f"/api/v1/tasks/{sample_task.id}/cancel")

                assert response.status_code == 200
                service_instance.cancel_task.assert_called_once()

    def test_cancel_task_already_completed(self, client, mock_auth, sample_task):
        """测试取消任务 - 任务已完成。"""
        sample_task.status = TaskStatus.COMPLETED

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                mock_service.return_value = service_instance

                response = client.post(f"/api/v1/tasks/{sample_task.id}/cancel")

                assert response.status_code == 400


class TestGetTaskLogs:
    """获取任务日志 API 测试。"""

    def test_get_task_logs_success(self, client, mock_auth, sample_task):
        """测试获取任务日志 - 成功。"""
        logs = [
            {"timestamp": "2024-01-01T00:00:00", "level": "INFO", "message": "开始执行"},
            {"timestamp": "2024-01-01T00:01:00", "level": "INFO", "message": "执行完成"},
        ]

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                service_instance.get_task_logs = AsyncMock(return_value=logs)
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/tasks/{sample_task.id}/logs")

                assert response.status_code == 200
                data = response.json()
                assert len(data) == 2
                assert data[0]["message"] == "开始执行"

    def test_get_task_logs_empty(self, client, mock_auth, sample_task):
        """测试获取任务日志 - 无日志。"""
        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                service_instance.get_task_logs = AsyncMock(return_value=[])
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/tasks/{sample_task.id}/logs")

                assert response.status_code == 200
                data = response.json()
                assert len(data) == 0


class TestGetQueueStatus:
    """获取队列状态 API 测试。"""

    def test_get_queue_status_success(self, client, mock_auth):
        """测试获取队列状态 - 成功。"""
        queue_status = {
            "pending_tasks": 5,
            "running_tasks": 2,
            "completed_tasks": 100,
            "failed_tasks": 3,
            "workers": {
                "active": 2,
                "idle": 1,
            },
        }

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_queue_status = AsyncMock(return_value=queue_status)
                mock_service.return_value = service_instance

                response = client.get("/api/v1/tasks/queue/status")

                assert response.status_code == 200
                data = response.json()
                assert data["pending_tasks"] == 5
                assert data["running_tasks"] == 2
                assert data["workers"]["active"] == 2


class TestCreateBatchTask:
    """创建批量任务 API 测试。"""

    def test_create_batch_task_success(self, client, mock_auth):
        """测试创建批量任务 - 成功。"""
        task_data = {
            "project_id": str(uuid4()),
            "chapter_start": 1,
            "chapter_end": 10,
        }

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                new_task = BatchGenerationTask(
                    id=str(uuid4()),
                    project_id=task_data["project_id"],
                    chapter_start=1,
                    chapter_end=10,
                    total_chapters=10,
                    status=TaskStatus.PENDING,
                )
                service_instance.create_batch_task = AsyncMock(return_value=new_task)
                mock_service.return_value = service_instance

                response = client.post("/api/v1/tasks/batch", json=task_data)

                assert response.status_code == 201
                data = response.json()
                assert data["project_id"] == task_data["project_id"]
                assert data["chapter_start"] == 1
                assert data["chapter_end"] == 10

    def test_create_batch_task_invalid_range(self, client, mock_auth):
        """测试创建批量任务 - 无效范围。"""
        task_data = {
            "project_id": str(uuid4()),
            "chapter_start": 10,
            "chapter_end": 1,  # 结束小于开始
        }

        response = client.post("/api/v1/tasks/batch", json=task_data)

        assert response.status_code == 422  # Validation error


class TestTaskProgress:
    """任务进度 API 测试。"""

    def test_get_task_progress(self, client, mock_auth, sample_task):
        """测试获取任务进度。"""
        sample_task.completed_chapters = 5
        sample_task.total_chapters = 10

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/tasks/{sample_task.id}/progress")

                assert response.status_code == 200
                data = response.json()
                assert data["completed_chapters"] == 5
                assert data["total_chapters"] == 10
                assert data["progress_percentage"] == 50.0


class TestTaskEvents:
    """任务事件 API 测试。"""

    def test_get_task_events(self, client, mock_auth, sample_task):
        """测试获取任务事件。"""
        events = [
            {
                "id": str(uuid4()),
                "task_id": sample_task.id,
                "event_type": "chapter_completed",
                "data": {"chapter_number": 1},
                "timestamp": "2024-01-01T00:00:00",
            }
        ]

        with patch('src.api.v1.tasks.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.tasks.BatchGenerationTaskService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_task = AsyncMock(return_value=sample_task)
                service_instance.get_task_events = AsyncMock(return_value=events)
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/tasks/{sample_task.id}/events")

                assert response.status_code == 200
                data = response.json()
                assert len(data) == 1
                assert data[0]["event_type"] == "chapter_completed"
