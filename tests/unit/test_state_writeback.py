"""状态回写服务单元测试。"""

import pytest
import pytest_asyncio
from uuid import uuid4

from src.services.state_writeback import StateWritebackService
from src.schemas.engine_output import (
    TimelineOutput,
    TimelineEventItem,
    VolumeStructureOutput,
    VolumeOutput,
    CharacterStatesOutput,
    CharacterStateOutput,
    CharacterAttribute,
    ForeshadowingSystemOutput,
    ForeshadowingItem,
    EngineOutputValidationResult,
)
from src.core.exceptions import ErrorCode


@pytest.mark.unit
class TestEngineOutputValidation:
    """引擎输出验证测试。"""

    @pytest_asyncio.fixture
    async def service(self, db_session):
        """创建服务实例。"""
        return StateWritebackService(db_session)

    @pytest_asyncio.fixture
    async def sample_project(self, db_session):
        """创建示例项目。"""
        from src.models.project import Project

        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=100,
            target_words_per_chapter=3000,
            status="planning",
        )
        db_session.add(project)
        await db_session.commit()
        return project_id

    @pytest.mark.asyncio
    async def test_validate_valid_timeline_output(self, service):
        """测试验证有效的时间线输出。"""
        raw_output = {
            "timelineId": "tl_001",
            "total_chapters": 100,
            "events": [
                {
                    "chapter": 1,
                    "title": "开篇",
                    "summary": "主角出生",
                    "impact_level": "critical",
                    "participants": ["主角"],
                    "locations": ["青云村"],
                }
            ],
            "main_plot_points": ["点1"],
            "subplot_points": ["支线1"],
        }

        result = await service.validate_engine_output("engine.timeline", raw_output)

        assert result.is_valid is True
        assert result.validated_data is not None
        assert len(result.errors) == 0

    @pytest.mark.asyncio
    async def test_validate_invalid_timeline_output(self, service):
        """测试验证无效的时间线输出。"""
        raw_output = {
            "timelineId": "tl_001",
            "total_chapters": -1,  # 无效值
            "events": [],  # 不能为空
        }

        result = await service.validate_engine_output("engine.timeline", raw_output)

        assert result.is_valid is False
        assert len(result.errors) > 0

    @pytest.mark.asyncio
    async def test_validate_no_schema_engine(self, service):
        """测试没有 Schema 的引擎。"""
        raw_output = {"any": "data"}

        result = await service.validate_engine_output("unknown.engine", raw_output)

        assert result.is_valid is True
        assert len(result.warnings) > 0
        assert result.validated_data == raw_output


@pytest.mark.unit
class TestEngineStatusWriteback:
    """引擎状态回写测试。"""

    @pytest_asyncio.fixture
    async def service(self, db_session):
        """创建服务实例。"""
        return StateWritebackService(db_session)

    @pytest_asyncio.fixture
    async def sample_project(self, db_session):
        """创建示例项目。"""
        from src.models.project import Project

        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=100,
            target_words_per_chapter=3000,
            status="planning",
        )
        db_session.add(project)
        await db_session.commit()
        return project_id

    @pytest.mark.asyncio
    async def test_writeback_status_success(self, service, sample_project):
        """测试成功回写状态。"""
        project = await service.writeback_engine_status(
            project_id=sample_project,
            engine_id="engine.timeline",
            status="completed",
            trace_id="trace_001",
            output_summary={"itemsCount": 10},
            execution_time_ms=5000,
        )

        assert "engine.timeline" in project.engine_status
        status = project.engine_status["engine.timeline"]
        assert status["status"] == "completed"
        assert status["trace_id"] == "trace_001"
        assert status["output_summary"]["itemsCount"] == 10
        assert status["execution_time_ms"] == 5000

    @pytest.mark.asyncio
    async def test_writeback_status_failure(self, service, sample_project):
        """测试失败状态回写。"""
        project = await service.writeback_engine_status(
            project_id=sample_project,
            engine_id="engine.timeline",
            status="failed",
            error_message="执行失败",
        )

        status = project.engine_status["engine.timeline"]
        assert status["status"] == "failed"
        assert status["error_message"] == "执行失败"

    @pytest.mark.asyncio
    async def test_writeback_project_not_found(self, service):
        """测试项目不存在。"""
        with pytest.raises(Exception) as exc_info:
            await service.writeback_engine_status(
                project_id="nonexistent",
                engine_id="engine.timeline",
                status="completed",
            )
        assert "项目不存在" in str(exc_info.value)


@pytest.mark.unit
class TestTimelineEventSave:
    """时间线事件保存测试。"""

    @pytest_asyncio.fixture
    async def service(self, db_session):
        """创建服务实例。"""
        return StateWritebackService(db_session)

    @pytest_asyncio.fixture
    async def sample_project(self, db_session):
        """创建示例项目。"""
        from src.models.project import Project

        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=100,
            target_words_per_chapter=3000,
            status="planning",
        )
        db_session.add(project)
        await db_session.commit()
        return project_id

    @pytest.mark.asyncio
    async def test_save_timeline_events(self, service, sample_project):
        """测试保存时间线事件。"""
        timeline_output = TimelineOutput(
            timeline_id="tl_001",
            total_chapters=100,
            events=[
                TimelineEventItem(
                    chapter=1,
                    title="开篇",
                    summary="主角出生",
                    impact_level="critical",
                    participants=["主角"],
                ),
                TimelineEventItem(
                    chapter=2,
                    title="修炼",
                    summary="开始修炼",
                    impact_level="major",
                ),
            ],
        )

        events = await service.save_timeline_events(sample_project, timeline_output)

        assert len(events) == 2
        assert events[0].chapter == 1
        assert events[0].summary == "主角出生"
        assert events[1].chapter == 2


@pytest.mark.unit
class TestVolumeSave:
    """卷册保存测试。"""

    @pytest_asyncio.fixture
    async def service(self, db_session):
        """创建服务实例。"""
        return StateWritebackService(db_session)

    @pytest_asyncio.fixture
    async def sample_project(self, db_session):
        """创建示例项目。"""
        from src.models.project import Project

        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=100,
            target_words_per_chapter=3000,
            status="planning",
        )
        db_session.add(project)
        await db_session.commit()
        return project_id

    @pytest.mark.asyncio
    async def test_save_volumes(self, service, sample_project):
        """测试保存卷册。"""
        volume_output = VolumeStructureOutput(
            structure_id="vs_001",
            volumes=[
                VolumeOutput(
                    volume_number=1,
                    title="第一卷",
                    start_chapter=1,
                    end_chapter=50,
                    plot_summary="第一卷概要",
                    estimated_words=150000,
                ),
                VolumeOutput(
                    volume_number=2,
                    title="第二卷",
                    start_chapter=51,
                    end_chapter=100,
                    plot_summary="第二卷概要",
                    estimated_words=150000,
                ),
            ],
            total_volumes=2,
            total_estimated_words=300000,
        )

        volumes = await service.save_volumes(sample_project, volume_output)

        assert len(volumes) == 2
        assert volumes[0].volume_number == 1
        assert volumes[0].start_chapter == 1
        assert volumes[1].volume_number == 2
        assert volumes[1].start_chapter == 51


@pytest.mark.unit
class TestProcessEngineOutput:
    """完整处理流程测试。"""

    @pytest_asyncio.fixture
    async def service(self, db_session):
        """创建服务实例。"""
        return StateWritebackService(db_session)

    @pytest_asyncio.fixture
    async def sample_project(self, db_session):
        """创建示例项目。"""
        from src.models.project import Project

        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=100,
            target_words_per_chapter=3000,
            status="planning",
        )
        db_session.add(project)
        await db_session.commit()
        return project_id

    @pytest.mark.asyncio
    async def test_process_valid_output(self, service, sample_project):
        """测试处理有效输出。"""
        raw_output = {
            "timelineId": "tl_001",
            "total_chapters": 100,
            "events": [
                {
                    "chapter": 1,
                    "title": "开篇",
                    "summary": "主角出生",
                    "impact_level": "critical",
                }
            ],
        }

        result = await service.process_engine_output(
            project_id=sample_project,
            engine_id="engine.timeline",
            raw_output=raw_output,
            trace_id="trace_001",
            execution_time_ms=5000,
        )

        assert result["success"] is True
        assert result["saved_items"] == 1

    @pytest.mark.asyncio
    async def test_process_invalid_output(self, service, sample_project):
        """测试处理无效输出。"""
        raw_output = {
            "timelineId": "tl_001",
            "total_chapters": -1,  # 无效
            "events": [],
        }

        result = await service.process_engine_output(
            project_id=sample_project,
            engine_id="engine.timeline",
            raw_output=raw_output,
        )

        assert result["success"] is False
        assert result["saved_items"] == 0
        assert len(result["errors"]) > 0
