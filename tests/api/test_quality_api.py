"""质量审核 API 集成测试。"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.api
@pytest.mark.usefixtures("reset_db")
class TestQualityReportAPI:
    """质量报告 API 集成测试。"""

    @pytest.mark.asyncio
    async def test_create_and_get_quality_report(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_project: dict,
        test_chapter: dict,
    ):
        """测试创建和获取质量报告。"""

        # 创建质量报告
        create_response = await client.post(
            f"/api/v1/quality/projects/{test_project['id']}/reports",
            json={
                "chapterNumber": test_chapter["chapterNumber"],
                "overallScore": 85.5,
                "dimension_scores": {
                    "coherence": 80,
                    "character_consistency": 90,
                    "writing_quality": 85,
                },
                "issues": [],
                "violated_rules": [],
                "suggestions": ["建议增加环境描写"],
                "is_passed": True,
                "needs_rewrite": False,
            },
            headers=auth_headers,
        )
        assert create_response.status_code == 200
        create_data = create_response.json()
        assert create_data["success"] is True
        report_id = create_data["data"]["id"]

        # 获取质量报告
        get_response = await client.get(
            f"/api/v1/quality/reports/{report_id}",
            headers=auth_headers,
        )
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert get_data["data"]["overallScore"] == 85.5

    @pytest.mark.asyncio
    async def test_list_quality_reports(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试获取项目质量报告列表。"""

        response = await client.get(
            f"/api/v1/quality/projects/{test_project['id']}/reports",
            params={"page": 1, "pageSize": 20},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data["data"]
        assert "total" in data["data"]

    @pytest.mark.asyncio
    async def test_get_quality_metrics(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试获取项目质量指标。"""

        response = await client.get(
            f"/api/v1/quality/projects/{test_project['id']}/metrics",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "totalChapters" in data["data"]
        assert "averageScore" in data["data"]
        assert "passedRate" in data["data"]


@pytest.mark.api
@pytest.mark.usefixtures("reset_db")
class TestQualityApprovalAPI:
    """质量审批 API 集成测试。"""

    @pytest.mark.asyncio
    async def test_approve_quality_report(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_project: dict,
        test_quality_report: dict,
    ):
        """测试批准质量报告。"""

        response = await client.post(
            f"/api/v1/quality-review/reports/{test_quality_report['id']}/approve",
            params={"notes": "质量符合要求，批准发布"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["approvalStatus"] == "approved"
        assert data["data"]["approvalNotes"] == "质量符合要求，批准发布"

    @pytest.mark.asyncio
    async def test_reject_quality_report(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_project: dict,
        test_quality_report: dict,
    ):
        """测试拒绝质量报告。"""

        response = await client.post(
            f"/api/v1/quality-review/reports/{test_quality_report['id']}/reject",
            params={"reason": "质量评分过低，需要重写"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["approvalStatus"] == "rejected"
        assert data["data"]["rejectionReason"] == "质量评分过低，需要重写"

    @pytest.mark.asyncio
    async def test_export_reports_csv(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试导出质量报告为 CSV。"""

        response = await client.get(
            "/api/v1/quality-review/reports/export",
            params={
                "projectId": test_project["id"],
                "format": "csv",
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"

    @pytest.mark.asyncio
    async def test_export_reports_markdown(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_project: dict,
    ):
        """测试导出质量报告为 Markdown。"""

        response = await client.get(
            "/api/v1/quality-review/reports/export",
            params={
                "projectId": test_project["id"],
                "format": "markdown",
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert "markdown" in response.headers["content-type"]


@pytest.mark.api
@pytest.mark.usefixtures("reset_db")
class TestChapterVersionsAPI:
    """章节版本 API 集成测试（验证章节模块有版本接口）。"""

    @pytest.mark.asyncio
    async def test_get_chapter_versions(
        self,
        client: AsyncClient,
        auth_headers: dict,
        test_chapter: dict,
    ):
        """测试获取章节版本历史。"""

        response = await client.get(
            f"/api/v1/chapters/{test_chapter['id']}/versions",
            params={"page": 1, "pageSize": 10},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data["data"]

    @pytest.mark.asyncio
    async def test_revert_chapter_version(
        self,
        client: AsyncClient,
        db: AsyncSession,
        auth_headers: dict,
        test_chapter: dict,
    ):
        """测试回滚章节版本（如果有多个版本）。"""

        # 首先创建一个新版本
        # 然后测试回滚功能
        # 这个测试需要更复杂的设置
        pass
