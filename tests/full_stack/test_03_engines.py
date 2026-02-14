"""Engine Agent 测试。

此模块测试引擎系统的功能，包括：
- 基础设定引擎（M01-M07）
- 规划引擎（M08-M09）
- 流水线 API

重要说明：
- 此测试需要真实调用 LLM API（阿里云百炼），会产生实际费用
- 确保 .env 中有有效的 DASHSCOPE_API_KEY
- 基础设定引擎测试需要约 5 分钟超时
- 流水线测试需要约 10 分钟超时
"""

import pytest
from uuid import uuid4
from httpx import AsyncClient


# ==================== Fixtures ====================

@pytest.fixture
async def test_project(client: AsyncClient) -> dict:
    """创建测试项目，返回项目 ID 和基本信息。

    Yields:
        包含项目 ID 和基本信息的字典
    """
    unique_id = uuid4().hex[:8]
    response = await client.post(
        "/api/v1/projects",
        json={
            "name": f"Engine Test Project {unique_id}",
            "description": "A project for engine testing",
            "genre": "xuanhuan",
            "targetChapters": 100,
            "targetWordsPerChapter": 3000,
        },
    )

    assert response.status_code == 200, f"创建测试项目失败: {response.text}"
    data = response.json()
    project_id = data["data"]["id"]

    yield {
        "project_id": project_id,
        "name": data["data"]["name"],
        "genre": data["data"]["genre"],
    }

    # 清理：删除项目
    try:
        await client.delete(f"/api/v1/projects/{project_id}")
    except Exception:
        pass  # 忽略清理错误


@pytest.fixture
async def test_project_with_foundation(client: AsyncClient, test_project: dict) -> dict:
    """创建并执行基础设定的测试项目。

    此 fixture 会依次执行 M01-M07 基础设定引擎，
    为后续的规划引擎测试准备数据。

    Yields:
        包含项目 ID 和基本信息的字典
    """
    project_id = test_project["project_id"]

    # 定义基础设定引擎执行顺序
    foundation_engines = [
        ("engine.project-positioning", "M01 项目定位"),
        ("engine.story-theme", "M02 故事母题"),
        ("engine.world-rules", "M03 世界规则"),
        ("engine.cultivation-system", "M04 修炼体系"),
        ("engine.golden-finger", "M05 金手指"),
        ("engine.artifacts", "M06 功法法宝"),
        ("engine.faction", "M07 势力结构"),
    ]

    # 依次执行基础设定引擎
    for engine_id, engine_name in foundation_engines:
        response = await client.post(
            f"/api/v1/engines/{engine_id}/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,  # 单个引擎最多 2 分钟
        )

        # 验证引擎执行成功
        assert response.status_code == 200, (
            f"执行 {engine_name} 失败: {response.text}"
        )

        data = response.json()
        assert data.get("success") is True, f"{engine_name} 执行未返回 success"
        assert "data" in data, f"{engine_name} 执行未返回 data"
        assert "taskId" in data["data"], f"{engine_name} 执行未返回 taskId"

    yield test_project


# ==================== 基础设定引擎测试 (M01-M07) ====================

@pytest.mark.asyncio
@pytest.mark.full_stack
@pytest.mark.timeout(300)  # 5 分钟超时
class TestFoundationEngines:
    """基础设定引擎测试（M01-M07）。

    测试所有基础设定引擎的执行功能。
    每个引擎测试独立运行，使用 test_project fixture。
    """

    async def test_m01_project_positioning(self, client: AsyncClient, test_project: dict):
        """测试 M01 项目定位引擎。

        验证：
        - 引擎执行返回 200 状态码
        - 响应包含 success 字段且为 True
        - 响应包含 taskId
        """
        project_id = test_project["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.project-positioning/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M01 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M01 执行未返回 success"
        assert "data" in data, "M01 执行未返回 data"
        assert "taskId" in data["data"], "M01 执行未返回 taskId"
        assert data["data"]["status"] == "submitted", "M01 任务状态不是 submitted"

    async def test_m02_story_theme(self, client: AsyncClient, test_project: dict):
        """测试 M02 故事母题引擎。"""
        project_id = test_project["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.story-theme/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M02 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M02 执行未返回 success"
        assert "taskId" in data["data"], "M02 执行未返回 taskId"

    async def test_m03_world_rules(self, client: AsyncClient, test_project: dict):
        """测试 M03 世界规则引擎。"""
        project_id = test_project["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.world-rules/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M03 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M03 执行未返回 success"
        assert "taskId" in data["data"], "M03 执行未返回 taskId"

    async def test_m04_cultivation_system(self, client: AsyncClient, test_project: dict):
        """测试 M04 修炼体系引擎。"""
        project_id = test_project["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.cultivation-system/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M04 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M04 执行未返回 success"
        assert "taskId" in data["data"], "M04 执行未返回 taskId"

    async def test_m05_golden_finger(self, client: AsyncClient, test_project: dict):
        """测试 M05 金手指引擎。"""
        project_id = test_project["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.golden-finger/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M05 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M05 执行未返回 success"
        assert "taskId" in data["data"], "M05 执行未返回 taskId"

    async def test_m06_artifacts(self, client: AsyncClient, test_project: dict):
        """测试 M06 功法法宝引擎。"""
        project_id = test_project["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.artifacts/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M06 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M06 执行未返回 success"
        assert "taskId" in data["data"], "M06 执行未返回 taskId"

    async def test_m07_factions(self, client: AsyncClient, test_project: dict):
        """测试 M07 势力结构引擎。"""
        project_id = test_project["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.faction/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M07 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M07 执行未返回 success"
        assert "taskId" in data["data"], "M07 执行未返回 taskId"


# ==================== 规划引擎测试 (M08-M09) ====================

@pytest.mark.asyncio
@pytest.mark.full_stack
@pytest.mark.timeout(600)  # 10 分钟超时（包含基础设定执行）
class TestPlanningEngines:
    """规划引擎测试（M08-M09）。

    测试规划引擎的执行功能。
    这些测试需要先完成基础设定引擎（M01-M07）。
    使用 test_project_with_foundation fixture。
    """

    async def test_m08_timeline(self, client: AsyncClient, test_project_with_foundation: dict):
        """测试 M08 时间轴引擎。

        验证：
        - 引擎执行返回 200 状态码
        - 响应包含 success 字段且为 True
        - 响应包含 taskId
        """
        project_id = test_project_with_foundation["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.timeline/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M08 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M08 执行未返回 success"
        assert "data" in data, "M08 执行未返回 data"
        assert "taskId" in data["data"], "M08 执行未返回 taskId"
        assert data["data"]["status"] == "submitted", "M08 任务状态不是 submitted"

    async def test_m09_volume_structure(self, client: AsyncClient, test_project_with_foundation: dict):
        """测试 M09 分卷结构引擎。"""
        project_id = test_project_with_foundation["project_id"]

        response = await client.post(
            "/api/v1/engines/engine.volume-structure/execute",
            json={
                "projectId": project_id,
                "input": {},
            },
            timeout=120.0,
        )

        assert response.status_code == 200, f"执行 M09 失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "M09 执行未返回 success"
        assert "taskId" in data["data"], "M09 执行未返回 taskId"


# ==================== 流水线 API 测试 ====================

@pytest.mark.asyncio
@pytest.mark.full_stack
@pytest.mark.api
class TestPipelineAPI:
    """流水线 API 测试。

    测试流水线相关的 API 端点。
    """

    async def test_get_pipeline_status(self, client: AsyncClient, test_project: dict):
        """测试获取流水线状态。

        验证：
        - API 返回 200 状态码
        - 响应包含项目状态信息
        - 响应包含引擎状态信息
        """
        project_id = test_project["project_id"]

        response = await client.get(
            f"/api/v1/pipeline/projects/{project_id}/status"
        )

        assert response.status_code == 200, f"获取流水线状态失败: {response.text}"
        data = response.json()
        assert data.get("success") is True, "获取流水线状态未返回 success"
        assert "data" in data, "获取流水线状态未返回 data"

        # 验证响应字段
        pipeline_data = data["data"]
        assert "projectId" in pipeline_data or "project_id" in pipeline_data, \
            "流水线状态未包含项目 ID"
        assert "projectStatus" in pipeline_data or "project_status" in pipeline_data, \
            "流水线状态未包含项目状态"
        assert "engineStatus" in pipeline_data or "engine_status" in pipeline_data, \
            "流水线状态未包含引擎状态"

    @pytest.mark.timeout(600)  # 10 分钟超时
    async def test_execute_foundation_stage(self, client: AsyncClient, test_project: dict):
        """测试执行基础设定阶段。

        此测试会依次执行所有基础设定引擎（M01-M07），
        验证整个基础设定阶段的执行流程。

        注意：此测试会产生实际 LLM API 调用费用。
        """
        project_id = test_project["project_id"]

        # 定义基础设定引擎执行顺序
        foundation_engines = [
            ("engine.project-positioning", "M01 项目定位"),
            ("engine.story-theme", "M02 故事母题"),
            ("engine.world-rules", "M03 世界规则"),
            ("engine.cultivation-system", "M04 修炼体系"),
            ("engine.golden-finger", "M05 金手指"),
            ("engine.artifacts", "M06 功法法宝"),
            ("engine.faction", "M07 势力结构"),
        ]

        executed_tasks = []

        # 依次执行所有基础设定引擎
        for engine_id, engine_name in foundation_engines:
            response = await client.post(
                f"/api/v1/engines/{engine_id}/execute",
                json={
                    "projectId": project_id,
                    "input": {},
                },
                timeout=120.0,
            )

            assert response.status_code == 200, (
                f"执行 {engine_name} 失败: {response.text}"
            )

            data = response.json()
            assert data.get("success") is True, f"{engine_name} 执行未返回 success"
            assert "taskId" in data["data"], f"{engine_name} 执行未返回 taskId"

            executed_tasks.append({
                "engine_id": engine_id,
                "engine_name": engine_name,
                "task_id": data["data"]["taskId"],
            })

        # 验证所有引擎都已提交
        assert len(executed_tasks) == len(foundation_engines), \
            "部分基础设定引擎未成功执行"

        # 获取最终流水线状态
        status_response = await client.get(
            f"/api/v1/pipeline/projects/{project_id}/status"
        )

        assert status_response.status_code == 200
        status_data = status_response.json()

        # 验证引擎状态已更新
        engine_status = status_data["data"].get("engineStatus") or \
                       status_data["data"].get("engine_status") or {}
        assert len(engine_status) > 0, "引擎状态未更新"


# ==================== 引擎列表 API 测试 ====================

@pytest.mark.asyncio
@pytest.mark.full_stack
@pytest.mark.api
class TestEnginesListAPI:
    """引擎列表 API 测试。"""

    async def test_list_engines(self, client: AsyncClient):
        """测试获取引擎列表。

        验证：
        - API 返回 200 状态码
        - 响应包含所有 14 个引擎
        - 每个引擎包含必要的元数据
        """
        response = await client.get("/api/v1/engines")

        assert response.status_code == 200, f"获取引擎列表失败: {response.text}"
        data = response.json()

        # API 直接返回 data 列表
        engines = data.get("data", [])
        assert isinstance(engines, list), "引擎列表不是数组"
        assert len(engines) >= 14, f"引擎数量不足 14 个，当前只有 {len(engines)} 个"

        # 验证引擎元数据
        required_fields = ["id", "name"]
        for engine in engines:
            for field in required_fields:
                assert field in engine, f"引擎缺少字段: {field}"

    async def test_get_engine_info(self, client: AsyncClient):
        """测试获取单个引擎信息。"""
        engine_id = "engine.project-positioning"

        response = await client.get(f"/api/v1/engines/{engine_id}")

        assert response.status_code == 200, f"获取引擎信息失败: {response.text}"
        data = response.json()
        assert data.get("success") is True
        assert "data" in data

        engine_info = data["data"]
        assert "engineId" in engine_info or "engine_id" in engine_info
        assert "engineName" in engine_info or "engine_name" in engine_info


# ==================== 引擎执行摘要测试 ====================

@pytest.mark.asyncio
@pytest.mark.full_stack
@pytest.mark.api
class TestEngineSummaryAPI:
    """引擎执行摘要 API 测试。"""

    async def test_get_engines_summary(self, client: AsyncClient, test_project: dict):
        """测试获取项目引擎执行摘要。"""
        project_id = test_project["project_id"]

        response = await client.get(
            f"/api/v1/engines/projects/{project_id}/summary"
        )

        # 可能返回 200 或 404（如果没有执行记录）
        assert response.status_code in [200, 404], \
            f"获取引擎摘要失败: {response.text}"

        if response.status_code == 200:
            data = response.json()
            assert data.get("success") is True
            assert "data" in data

            summary = data["data"]
            # 验证摘要字段
            assert "projectId" in summary or "project_id" in summary
