"""Quality Review API 单元测试。

测试质量审核相关的 API 端点。
覆盖当前缺失的 106 行代码。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from uuid import uuid4
from datetime import datetime

from src.api.v1.quality_review import router as quality_router
from src.models.quality_report import QualityReport, ApprovalStatus


@pytest.fixture
def app():
    """创建测试应用。"""
    app = FastAPI()
    app.include_router(quality_router, prefix="/api/v1")
    return app


@pytest.fixture
def client(app):
    """创建测试客户端。"""
    return TestClient(app)


@pytest.fixture
def mock_auth():
    """Mock 认证依赖。"""
    with patch('src.api.v1.quality_review.get_current_user') as mock:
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
def sample_report():
    """创建示例质量报告。"""
    return QualityReport(
        id=str(uuid4()),
        chapter_id=str(uuid4()),
        project_id=str(uuid4()),
        chapter_number=1,
        overall_score=0.85,
        approval_status=ApprovalStatus.PENDING,
        issues=[],
        suggestions=[],
        metrics={
            "coherence_score": 0.9,
            "character_consistency": 0.8,
            "plot_advancement": 0.85,
        },
        created_at=datetime.now(),
    )


class TestSubmitQualityReview:
    """提交质量审核 API 测试。"""

    def test_submit_quality_review_success(self, client, mock_auth):
        """测试提交质量审核 - 成功。"""
        review_data = {
            "chapter_id": str(uuid4()),
            "project_id": str(uuid4()),
            "chapter_number": 1,
            "overall_score": 0.85,
            "coherence_score": 0.9,
            "character_consistency": 0.8,
            "issues": [],
            "suggestions": ["建议增加更多对话"],
        }

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                new_report = QualityReport(
                    id=str(uuid4()),
                    chapter_id=review_data["chapter_id"],
                    project_id=review_data["project_id"],
                    chapter_number=1,
                    overall_score=0.85,
                    approval_status=ApprovalStatus.PENDING,
                )
                service_instance.create_quality_report = AsyncMock(return_value=new_report)
                mock_service.return_value = service_instance

                response = client.post("/api/v1/quality/reviews", json=review_data)

                assert response.status_code == 201
                data = response.json()
                assert data["chapter_id"] == review_data["chapter_id"]
                assert data["overall_score"] == 0.85

    def test_submit_quality_review_invalid_score(self, client, mock_auth):
        """测试提交质量审核 - 无效分数。"""
        review_data = {
            "chapter_id": str(uuid4()),
            "project_id": str(uuid4()),
            "chapter_number": 1,
            "overall_score": 1.5,  # 超出范围
            "coherence_score": 0.9,
            "character_consistency": 0.8,
        }

        response = client.post("/api/v1/quality/reviews", json=review_data)

        assert response.status_code == 422


class TestGetQualityReport:
    """获取质量报告 API 测试。"""

    def test_get_report_success(self, client, mock_auth, sample_report):
        """测试获取报告 - 成功。"""
        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_report = AsyncMock(return_value=sample_report)
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/quality/reviews/{sample_report.id}")

                assert response.status_code == 200
                data = response.json()
                assert data["id"] == sample_report.id
                assert data["overall_score"] == 0.85

    def test_get_report_not_found(self, client, mock_auth):
        """测试获取报告 - 报告不存在。"""
        report_id = str(uuid4())

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_report = AsyncMock(side_effect=ValueError("报告不存在"))
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/quality/reviews/{report_id}")

                assert response.status_code == 404


class TestListQualityReports:
    """列出质量报告 API 测试。"""

    def test_list_reports_success(self, client, mock_auth, sample_report):
        """测试列出报告 - 成功。"""
        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.list_reports = AsyncMock(return_value=[sample_report])
                service_instance.count_reports = AsyncMock(return_value=1)
                mock_service.return_value = service_instance

                response = client.get("/api/v1/quality/reviews")

                assert response.status_code == 200
                data = response.json()
                assert "items" in data
                assert len(data["items"]) == 1
                assert data["total"] == 1

    def test_list_reports_with_filters(self, client, mock_auth):
        """测试列出报告 - 带筛选条件。"""
        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.list_reports = AsyncMock(return_value=[])
                service_instance.count_reports = AsyncMock(return_value=0)
                mock_service.return_value = service_instance

                response = client.get(
                    "/api/v1/quality/reviews?project_id=proj123&status=pending&min_score=0.7"
                )

                assert response.status_code == 200


class TestApproveQualityReport:
    """审批质量报告 API 测试。"""

    def test_approve_report_success(self, client, mock_auth, sample_report):
        """测试审批报告 - 批准。"""
        sample_report.approval_status = ApprovalStatus.PENDING

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_report = AsyncMock(return_value=sample_report)
                service_instance.approve_report = AsyncMock(return_value=sample_report)
                mock_service.return_value = service_instance

                approval_data = {
                    "action": "approve",
                    "comment": "质量良好，同意发布",
                }

                response = client.post(
                    f"/api/v1/quality/reviews/{sample_report.id}/approval",
                    json=approval_data
                )

                assert response.status_code == 200
                service_instance.approve_report.assert_called_once()

    def test_reject_report_success(self, client, mock_auth, sample_report):
        """测试审批报告 - 拒绝。"""
        sample_report.approval_status = ApprovalStatus.PENDING

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_report = AsyncMock(return_value=sample_report)
                service_instance.reject_report = AsyncMock(return_value=sample_report)
                mock_service.return_value = service_instance

                approval_data = {
                    "action": "reject",
                    "comment": "质量不达标，需要重写",
                }

                response = client.post(
                    f"/api/v1/quality/reviews/{sample_report.id}/approval",
                    json=approval_data
                )

                assert response.status_code == 200
                service_instance.reject_report.assert_called_once()

    def test_approve_already_approved(self, client, mock_auth, sample_report):
        """测试审批报告 - 已审批。"""
        sample_report.approval_status = ApprovalStatus.APPROVED

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_report = AsyncMock(return_value=sample_report)
                mock_service.return_value = service_instance

                approval_data = {
                    "action": "approve",
                    "comment": "重复审批",
                }

                response = client.post(
                    f"/api/v1/quality/reviews/{sample_report.id}/approval",
                    json=approval_data
                )

                assert response.status_code == 400


class TestQualityMetrics:
    """质量指标 API 测试。"""

    def test_get_quality_metrics(self, client, mock_auth):
        """测试获取质量指标。"""
        metrics = {
            "total_reports": 100,
            "average_score": 0.82,
            "approval_rate": 0.95,
            "score_distribution": {
                "excellent": 20,
                "good": 60,
                "fair": 15,
                "poor": 5,
            },
            "common_issues": [
                {"type": "character_consistency", "count": 10},
                {"type": "plot_coherence", "count": 8},
            ],
        }

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_quality_metrics = AsyncMock(return_value=metrics)
                mock_service.return_value = service_instance

                response = client.get("/api/v1/quality/metrics")

                assert response.status_code == 200
                data = response.json()
                assert data["total_reports"] == 100
                assert data["average_score"] == 0.82


class TestQualityTrends:
    """质量趋势 API 测试。"""

    def test_get_quality_trends(self, client, mock_auth):
        """测试获取质量趋势。"""
        trends = {
            "period": "last_30_days",
            "data": [
                {"date": "2024-01-01", "average_score": 0.80, "report_count": 10},
                {"date": "2024-01-02", "average_score": 0.82, "report_count": 12},
                {"date": "2024-01-03", "average_score": 0.85, "report_count": 8},
            ],
        }

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.get_quality_trends = AsyncMock(return_value=trends)
                mock_service.return_value = service_instance

                response = client.get("/api/v1/quality/trends?period=last_30_days")

                assert response.status_code == 200
                data = response.json()
                assert "data" in data
                assert len(data["data"]) == 3


class TestBatchApproval:
    """批量审批 API 测试。"""

    def test_batch_approve_success(self, client, mock_auth):
        """测试批量审批 - 成功。"""
        report_ids = [str(uuid4()), str(uuid4()), str(uuid4())]

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.batch_approve = AsyncMock(return_value={"approved": 3, "failed": 0})
                mock_service.return_value = service_instance

                request_data = {
                    "report_ids": report_ids,
                    "action": "approve",
                    "comment": "批量批准",
                }

                response = client.post("/api/v1/quality/reviews/batch-approval", json=request_data)

                assert response.status_code == 200
                data = response.json()
                assert data["approved"] == 3
                assert data["failed"] == 0

    def test_batch_approve_partial_failure(self, client, mock_auth):
        """测试批量审批 - 部分失败。"""
        report_ids = [str(uuid4()), str(uuid4())]

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.batch_approve = AsyncMock(return_value={"approved": 1, "failed": 1})
                mock_service.return_value = service_instance

                request_data = {
                    "report_ids": report_ids,
                    "action": "approve",
                }

                response = client.post("/api/v1/quality/reviews/batch-approval", json=request_data)

                assert response.status_code == 207  # Multi-status


class TestQualityComparison:
    """质量对比 API 测试。"""

    def test_compare_reports(self, client, mock_auth):
        """测试对比报告。"""
        report_id_1 = str(uuid4())
        report_id_2 = str(uuid4())

        comparison = {
            "report_1": {"id": report_id_1, "score": 0.85},
            "report_2": {"id": report_id_2, "score": 0.78},
            "difference": -0.07,
            "improvements": ["字符一致性提升"],
            "regressions": ["情节连贯性下降"],
        }

        with patch('src.api.v1.quality_review.get_db') as mock_get_db:
            mock_get_db.return_value = MagicMock()

            with patch('src.api.v1.quality_review.QualityService') as mock_service:
                service_instance = MagicMock()
                service_instance.compare_reports = AsyncMock(return_value=comparison)
                mock_service.return_value = service_instance

                response = client.get(f"/api/v1/quality/reviews/compare?report_1={report_id_1}&report_2={report_id_2}")

                assert response.status_code == 200
                data = response.json()
                assert "difference" in data
