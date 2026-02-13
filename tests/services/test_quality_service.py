"""
QualityService 单元测试

测试质量服务的核心功能：
- 质量评分计算
- 版本管理
- 规则管理
- 重写决策
"""

import pytest
from unittest.mock import Mock, AsyncMock
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.quality_service import QualityService
from src.models.quality_report import QualityReport, QualityRule, ChapterVersion
from src.schemas.quality import QualityReportCreate
from src.models.quality_report import QualityIssue, IssueSeverity, IssueType


@pytest.fixture
def mock_db_session():
    """模拟数据库会话"""
    session = Mock(spec=AsyncSession)
    session.add = Mock()
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.execute = AsyncMock()
    return session


@pytest.fixture
def quality_service(mock_db_session):
    """创建质量服务实例"""
    return QualityService(mock_db_session)


@pytest.fixture
def sample_quality_report():
    """示例质量报告"""
    return QualityReport(
        id="report-123",
        project_id="project-123",
        chapter_id="chapter-123",
        chapter_number=1,
        overall_score=85.0,
        dimension_scores={
            "plot": 85.0,
            "character": 90.0,
            "writing": 80.0,
            "foreshadowing": 85.0,
            "pacing": 85.0,
        },
        issues=[
            {
                "type": "character_inconsistency",
                "severity": "low",
                "description": "角色性格略有波动",
            }
        ],
        is_passed=True,
        needs_rewrite=False,
        version=1,
        created_at=datetime.now()
    )


@pytest.fixture
def sample_quality_rule():
    """示例质量规则"""
    return QualityRule(
        id="rule-123",
        project_id=None,
        rule_id="coherence_min_score",
        name="连贯性最低分",
        category="coherence",
        description="章节内容必须保持逻辑连贯",
        check_type="automated",
        severity="high",
        config={"min_score": 70},
        is_enabled=True,
        weight=2.0
    )


@pytest.mark.asyncio
class TestQualityService:
    """QualityService 测试类"""

    async def test_calculate_score_success(self, quality_service):
        """测试成功计算质量评分"""
        chapter_id = "chapter-123"
        content = "这是测试章节内容..." * 100
        context = {"chapterNumber": 1}

        result = await quality_service.calculate_score(chapter_id, content, context)

        assert "overallScore" in result
        assert "dimension_scores" in result
        assert "issues" in result
        assert "is_passed" in result

    async def test_init_default_rules(self, quality_service, mock_db_session):
        """测试初始化默认规则"""
        # Mock 数据库查询返回空（规则不存在）
        mock_result = Mock()
        mock_result.scalar_one_or_none = AsyncMock(return_value=None)
        mock_db_session.execute.return_value = mock_result

        rules = await quality_service.init_default_rules("project-123")

        assert isinstance(rules, list)

    async def test_create_version(self, quality_service, mock_db_session):
        """测试创建章节版本"""
        # Mock 查询最大版本号
        mock_max_result = Mock()
        mock_max_result.scalar = AsyncMock(return_value=0)
        mock_db_session.execute.return_value = mock_max_result

        version = await quality_service.create_version(
            project_id="project-123",
            chapter_id="chapter-123",
            content="这是章节内容...",
            generation_method="ai_generated",
            trace_id="trace-123"
        )

        assert version is not None
        assert version.version_number == 1

    async def test_should_rewrite_with_critical_issues(self, quality_service):
        """测试需要重写决策 - 有严重问题"""
        quality_result = {
            "overallScore": 70,
            "issues": [
                {"severity": "critical", "description": "严重逻辑错误"}
            ],
            "needs_rewrite": False
        }

        decision = await quality_service.should_rewrite(quality_result, rewrite_count=0)

        assert decision["need_rewrite"] is True

    async def test_should_rewrite_low_score(self, quality_service):
        """测试需要重写决策 - 分数过低"""
        quality_result = {
            "overallScore": 40,
            "issues": [],
            "needs_rewrite": False
        }

        decision = await quality_service.should_rewrite(quality_result, rewrite_count=0)

        assert decision["need_rewrite"] is True

    async def test_should_not_rewrite_good_quality(self, quality_service):
        """测试不需要重写 - 质量良好"""
        quality_result = {
            "overallScore": 85,
            "issues": [],
            "needs_rewrite": False
        }

        decision = await quality_service.should_rewrite(quality_result, rewrite_count=0)

        assert decision["need_rewrite"] is False


@pytest.mark.asyncio
class TestQualityServiceAsync:
    """QualityService 异步方法测试"""

    @pytest.fixture
    def async_quality_service(self, mock_db_session):
        """创建异步质量服务实例"""
        return QualityService(mock_db_session)

    async def test_get_project_metrics(self, async_quality_service, mock_db_session):
        """测试获取项目质量指标"""
        # Mock 统计查询
        mock_result = Mock()
        mock_result.scalar = AsyncMock(return_value=10)
        mock_db_session.execute.return_value = mock_result

        metrics = await async_quality_service.get_project_metrics("project-123")

        assert "projectId" in metrics
        assert "total_chapters" in metrics
        assert "average_score" in metrics
