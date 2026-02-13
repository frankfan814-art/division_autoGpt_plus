"""核心 Pipeline 服务测试。

测试 GenerationPipeline 的核心功能：
- M12→M13→M14→M10 完整流程
- 重写循环逻辑
- 错误恢复
- 双轨校验
- 状态回写
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.pipeline import (
    GenerationPipeline,
    DualTrackValidationService,
    generate_chapter_pipeline,
    batch_generate_chapters,
)
from src.models.project import Project
from src.models.chapter import Chapter
from src.models.quality_report import QualityReport
from src.core.exceptions import EngineExecutionException


@pytest.fixture
def mock_db():
    """创建模拟数据库会话。"""
    db = AsyncMock(spec=AsyncSession)
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.add = MagicMock()
    db.flush = AsyncMock()
    return db


@pytest.fixture
def sample_project():
    """创建示例项目。"""
    project = MagicMock(spec=Project)
    project.id = str(uuid4())
    project.name = "测试项目"
    project.genre = "东方玄幻"
    project.target_chapters = 2000
    project.target_words_per_chapter = 3000
    project.status = "draft"
    return project


@pytest.fixture
def sample_chapter():
    """创建示例章节。"""
    chapter = MagicMock(spec=Chapter)
    chapter.id = str(uuid4())
    chapter.project_id = str(uuid4())
    chapter.chapter_number = 1
    chapter.title = "第一章：初入仙途"
    chapter.content = "这是第一章的内容..." * 100
    chapter.word_count = 3000
    chapter.status = "completed"
    chapter.skeleton = {
        "title": "第一章",
        "sections": ["开篇", "发展", "高潮"],
    }
    chapter.meta = {}
    chapter.needs_manual_review = 0
    chapter.quality_passed = 1
    chapter.rewrite_count = 0
    return chapter


@pytest.fixture
def pipeline(mock_db):
    """创建流水线实例。"""
    return GenerationPipeline(mock_db, "test-project-id")


class TestGenerationPipelineInit:
    """流水线初始化测试。"""

    def test_pipeline_initialization(self, mock_db):
        """测试流水线初始化。"""
        pipeline = GenerationPipeline(mock_db, "test-project-id")

        assert pipeline.project_id == "test-project-id"
        assert pipeline.db == mock_db
        assert pipeline.registry is not None
        assert pipeline.llm_client is not None

    def test_pipeline_has_dual_track_validator(self, pipeline):
        """测试流水线包含双轨校验器。"""
        assert pipeline.dual_track_validator is not None
        assert isinstance(pipeline.dual_track_validator, DualTrackValidationService)


@pytest.mark.asyncio
class TestM12ChapterSpec:
    """M12 章节规格测试。"""

    async def test_m12_chapter_spec_success(self, pipeline):
        """测试 M12 章节规格生成成功。"""
        context = MagicMock()
        context.get_shared_state = MagicMock(return_value=None)

        # Mock 引擎注册中心
        mock_engine = MagicMock()
        mock_engine.execute = AsyncMock(return_value=MagicMock(
            success=True,
            output={"title": "第一章", "skeleton": ["开篇", "发展", "高潮"]}
        ))

        with patch.object(pipeline.registry, 'get_instance', return_value=mock_engine):
            result = await pipeline._m12_chapter_spec(1, context, {})

            assert "title" in result
            assert result["title"] == "第一章"

    async def test_m12_chapter_spec_engine_failure(self, pipeline):
        """测试 M12 引擎执行失败。"""
        context = MagicMock()
        context.get_shared_state = MagicMock(return_value=None)

        # Mock 失败的引擎
        mock_engine = MagicMock()
        mock_engine.execute = AsyncMock(return_value=MagicMock(
            success=False,
            error="引擎执行失败"
        ))

        with patch.object(pipeline.registry, 'get_instance', return_value=mock_engine):
            with pytest.raises(EngineExecutionException):
                await pipeline._m12_chapter_spec(1, context, {})


@pytest.mark.asyncio
class TestM13GenerateChapter:
    """M13 章节内容生成测试。"""

    async def test_m13_generate_success(self, pipeline):
        """测试 M13 章节生成成功。"""
        context = MagicMock()
        context.get_shared_state = MagicMock(return_value={})

        chapter_spec = {
            "title": "第一章",
            "skeleton": ["开篇", "发展", "高潮"],
            "key_characters": ["李青云"],
        }

        # Mock 引擎
        mock_engine = MagicMock()
        mock_engine.execute = AsyncMock(return_value=MagicMock(
            success=True,
            output={"content": "这是生成的章节内容" * 100}
        ))

        # Mock RAG 检索
        with patch.object(pipeline, '_retrieve_context_for_generation', return_value={}):
            with patch.object(pipeline.registry, 'get_instance', return_value=mock_engine):
                content, trace_id = await pipeline._m13_generate_chapter(
                    1, chapter_spec, context, {}
                )

                assert content is not None
                assert len(content) > 0
                assert trace_id is not None

    async def test_m13_generate_with_rag_context(self, pipeline):
        """测试 M13 生成带 RAG 上下文。"""
        context = MagicMock()
        context.get_shared_state = MagicMock(side_effect=lambda k, d=None: {
            "previous_summary": "前一章摘要",
            "active_characters": ["李青云"],
        }.get(k, d))

        chapter_spec = {"title": "第二章"}

        mock_engine = MagicMock()
        mock_engine.execute = AsyncMock(return_value=MagicMock(
            success=True,
            output={"content": "生成内容"}
        ))

        rag_context = {
            "recent_facts": ["李青云在青云宗"],
            "character_states": [{"name": "李青云", "realm": "练气三层"}],
        }

        with patch.object(pipeline, '_retrieve_context_for_generation', return_value=rag_context):
            with patch.object(pipeline.registry, 'get_instance', return_value=mock_engine):
                content, trace_id = await pipeline._m13_generate_chapter(
                    2, chapter_spec, context, {}
                )

                assert content is not None


@pytest.mark.asyncio
class TestM14QualityCheck:
    """M14 质量审核测试。"""

    async def test_m14_quality_check_pass(self, pipeline, sample_chapter):
        """测试 M14 质量审核通过。"""
        chapter_spec = {"title": "第一章"}
        chapter_content = "内容" * 500

        # 使用 patch 来 mock 在 _m14_quality_check 内部的导入
        mock_service = MagicMock()
        mock_service.calculate_score = AsyncMock(return_value={
            "overall_score": 85,
            "dimension_scores": {"plot": 85, "character": 90},
            "issues": [],
            "violated_rules": [],
            "suggestions": [],
        })

        with patch('src.services.quality_service.QualityScoringService', return_value=mock_service):
            result = await pipeline._m14_quality_check(
                sample_chapter, chapter_spec, chapter_content, {}
            )

            assert result["overall_score"] == 85
            assert result["is_passed"] is True
            assert result["needs_rewrite"] is False

    async def test_m14_quality_check_fail_low_score(self, pipeline, sample_chapter):
        """测试 M14 质量审核失败 - 分数过低。"""
        chapter_spec = {"title": "第一章"}
        chapter_content = "内容" * 100  # 内容太短

        mock_service = MagicMock()
        mock_service.calculate_score = AsyncMock(return_value={
            "overall_score": 40,
            "dimension_scores": {"plot": 40, "character": 45},
            "issues": [{"type": "length", "severity": "high"}],
            "violated_rules": [],
            "suggestions": ["建议增加内容长度"],
        })

        with patch('src.services.quality_service.QualityScoringService', return_value=mock_service):
            result = await pipeline._m14_quality_check(
                sample_chapter, chapter_spec, chapter_content,
                {"min_quality_score": 60}
            )

            assert result["overall_score"] == 40
            assert result["is_passed"] is False
            assert result["needs_rewrite"] is True


@pytest.mark.asyncio
class TestM10CharacterStateUpdate:
    """M10 人物状态更新测试。"""

    async def test_m10_update_character_states(self, pipeline):
        """测试 M10 更新人物状态。"""
        context = MagicMock()
        context.get_shared_state = MagicMock(return_value={})

        chapter_content = "李青云突破了练气三层，达到了练气四层..."

        # Mock 引擎
        mock_engine = MagicMock()
        mock_engine.execute = AsyncMock(return_value=MagicMock(
            success=True,
            output={
                "characters": [
                    {
                        "character_id": "char-1",
                        "name": "李青云",
                        "realm": "练气四层",
                        "location": "青云宗",
                        "last_appeared_chapter": 1,
                    }
                ]
            }
        ))

        with patch.object(pipeline.registry, 'get_instance', return_value=mock_engine):
            with patch.object(pipeline, '_save_character_states', new_callable=AsyncMock):
                result = await pipeline._m10_update_character_states(
                    1, chapter_content, context
                )

                assert len(result) == 1
                assert result[0]["name"] == "李青云"
                assert result[0]["realm"] == "练气四层"


@pytest.mark.asyncio
class TestRewriteLoop:
    """重写循环测试。"""

    async def test_single_rewrite_success(self, pipeline, sample_project, sample_chapter):
        """测试单次重写后成功。"""
        # 模拟 M12
        with patch.object(pipeline, '_get_project', return_value=sample_project):
            with patch.object(pipeline, '_build_context', return_value=MagicMock()):
                with patch.object(pipeline, '_m12_chapter_spec', return_value={"title": "第一章"}):
                    # 模拟第一次 M13 生成
                    m13_call_count = [0]

                    async def mock_m13(*args):
                        m13_call_count[0] += 1
                        return (f"第{m13_call_count[0]}次生成的内容" * 100, "trace-123")

                    with patch.object(pipeline, '_m13_generate_chapter', side_effect=mock_m13):
                        with patch.object(pipeline, '_save_chapter', return_value=sample_chapter):
                            # 第一次审核不通过，第二次通过
                            m14_call_count = [0]

                            async def mock_m14(*args):
                                m14_call_count[0] += 1
                                if m14_call_count[0] == 1:
                                    return {
                                        "overall_score": 50,
                                        "is_passed": False,
                                        "needs_rewrite": True,
                                        "issues": ["质量问题"],
                                        "violated_rules": [],
                                        "suggestions": [],
                                    }
                                return {
                                    "overall_score": 80,
                                    "is_passed": True,
                                    "needs_rewrite": False,
                                    "issues": [],
                                    "violated_rules": [],
                                    "suggestions": [],
                                }

                            with patch.object(pipeline, '_m14_quality_check', side_effect=mock_m14):
                                with patch.object(pipeline, '_save_quality_report_and_version', new_callable=AsyncMock):
                                    # Mock 双轨校验通过
                                    with patch.object(
                                        pipeline.dual_track_validator,
                                        'validate_chapter',
                                        return_value={"overall_passed": True, "track1_coherence": {"passed": True}, "track2_character_consistency": {"passed": True}}
                                    ):
                                        with patch.object(pipeline, '_m10_update_character_states', new_callable=AsyncMock):
                                            with patch.object(pipeline, '_update_project_stats', new_callable=AsyncMock):
                                                with patch.object(pipeline, '_index_chapter_content', new_callable=AsyncMock):
                                                    with patch.object(pipeline, '_index_facts_and_foreshadowings', new_callable=AsyncMock):
                                                        result = await pipeline.generate_chapter(1)

                                                        assert result["is_passed"]
                                                        assert result["quality_score"] == 80
                                                        assert result["rewrite_count"] == 1

    async def test_max_rewrites_exceeded(self, pipeline, sample_project, sample_chapter):
        """测试超过最大重写次数。"""
        sample_chapter.needs_manual_review = 0

        with patch.object(pipeline, '_get_project', return_value=sample_project):
            with patch.object(pipeline, '_build_context', return_value=MagicMock()):
                with patch.object(pipeline, '_m12_chapter_spec', return_value={"title": "第一章"}):
                    with patch.object(pipeline, '_m13_generate_chapter', return_value=("内容" * 100, "trace")):
                        with patch.object(pipeline, '_save_chapter', return_value=sample_chapter):
                            # 始终不通过
                            with patch.object(
                                pipeline,
                                '_m14_quality_check',
                                return_value={
                                    "overall_score": 40,
                                    "is_passed": False,
                                    "needs_rewrite": True,
                                    "issues": [],
                                    "violated_rules": [],
                                    "suggestions": [],
                                }
                            ):
                                with patch.object(pipeline, '_save_quality_report_and_version', new_callable=AsyncMock):
                                    with patch.object(
                                        pipeline.dual_track_validator,
                                        'validate_chapter',
                                        return_value={"overall_passed": False}
                                    ):
                                        with patch.object(pipeline, '_update_project_stats', new_callable=AsyncMock):
                                            with patch.object(pipeline, '_index_chapter_content', new_callable=AsyncMock):
                                                with patch.object(pipeline, '_index_facts_and_foreshadowings', new_callable=AsyncMock):
                                                    result = await pipeline.generate_chapter(
                                                        1,
                                                        config={"max_rewrites": 2}
                                                    )

                                                    assert result["needs_manual_review"] is True
                                                    assert result["rewrite_count"] == 2


@pytest.mark.asyncio
class TestDualTrackValidation:
    """双轨校验测试。"""

    async def test_dual_track_both_pass(self, mock_db, sample_chapter):
        """测试双轨校验全部通过。"""
        validator = DualTrackValidationService(mock_db)

        with patch.object(validator, '_coherence_check', return_value={"passed": True, "issues": []}):
            with patch.object(validator, '_character_consistency_check', return_value={"passed": True, "issues": []}):
                result = await validator.validate_chapter(
                    sample_chapter,
                    "章节内容",
                    {"overall_score": 85}
                )

                assert result["overall_passed"]
                assert result["track1_coherence"]["passed"]
                assert result["track2_character_consistency"]["passed"]

    async def test_dual_track_coherence_fail(self, mock_db, sample_chapter):
        """测试双轨校验 - 连贯性失败。"""
        validator = DualTrackValidationService(mock_db)

        with patch.object(
            validator,
            '_coherence_check',
            return_value={"passed": False, "issues": ["情节不连贯"]}
        ):
            with patch.object(
                validator,
                '_character_consistency_check',
                return_value={"passed": True, "issues": []}
            ):
                result = await validator.validate_chapter(
                    sample_chapter,
                    "章节内容",
                    {"overall_score": 85}
                )

                assert not result["overall_passed"]
                assert not result["track1_coherence"]["passed"]

    async def test_dual_track_character_fail(self, mock_db, sample_chapter):
        """测试双轨校验 - 角色一致性失败。"""
        validator = DualTrackValidationService(mock_db)

        with patch.object(
            validator,
            '_coherence_check',
            return_value={"passed": True, "issues": []}
        ):
            with patch.object(
                validator,
                '_character_consistency_check',
                return_value={"passed": False, "issues": ["角色状态冲突"]}
            ):
                result = await validator.validate_chapter(
                    sample_chapter,
                    "章节内容",
                    {"overall_score": 85}
                )

                assert not result["overall_passed"]
                assert not result["track2_character_consistency"]["passed"]


@pytest.mark.asyncio
class TestSaveChapter:
    """保存章节测试。"""

    async def test_save_new_chapter(self, pipeline, mock_db):
        """测试保存新章节。"""
        chapter_spec = {"title": "第一章：初入仙途"}
        chapter_content = "这是章节内容" * 200

        # Mock 查询返回空（章节不存在）
        mock_result = MagicMock()
        mock_result.scalar_one_or_none = AsyncMock(return_value=None)
        mock_db.execute.return_value = mock_result

        chapter = await pipeline._save_chapter(1, chapter_spec, chapter_content)

        assert chapter is not None
        mock_db.add.assert_called_once()
        mock_db.commit.assert_called()

    async def test_update_existing_chapter(self, pipeline, mock_db, sample_chapter):
        """测试更新已存在的章节。"""
        chapter_spec = {"title": "第一章：修改后"}
        chapter_content = "这是新内容" * 200

        # Mock 查询返回已有章节
        mock_result = MagicMock()
        mock_result.scalar_one_or_none = AsyncMock(return_value=sample_chapter)
        mock_db.execute.return_value = mock_result

        chapter = await pipeline._save_chapter(1, chapter_spec, chapter_content)

        assert chapter is not None
        # 更新时不应该调用 add
        mock_db.add.assert_not_called()


@pytest.mark.asyncio
class TestBatchGeneration:
    """批量生成测试。"""

    async def test_batch_generate_chapters(self, mock_db, sample_project):
        """测试批量生成章节。"""
        with patch('src.services.pipeline.GenerationPipeline') as MockPipeline:
            mock_instance = MagicMock()
            mock_instance.generate_chapter = AsyncMock(side_effect=[
                {"chapter_number": 1, "is_passed": True, "word_count": 3000},
                {"chapter_number": 2, "is_passed": True, "word_count": 3000},
                {"chapter_number": 3, "is_passed": True, "word_count": 3000},
            ])
            MockPipeline.return_value = mock_instance

            results = await batch_generate_chapters(
                db=mock_db,
                project_id="test-project-id",
                start_chapter=1,
                end_chapter=3,
                context={},
                config={},
            )

            assert len(results) == 3
            assert all(r["is_passed"] for r in results)

    async def test_batch_generate_with_failures(self, mock_db):
        """测试批量生成包含失败。"""
        with patch('src.services.pipeline.GenerationPipeline') as MockPipeline:
            mock_instance = MagicMock()
            mock_instance.generate_chapter = AsyncMock(side_effect=[
                {"chapter_number": 1, "is_passed": True},
                Exception("生成失败"),
                {"chapter_number": 3, "is_passed": True},
            ])
            MockPipeline.return_value = mock_instance

            results = await batch_generate_chapters(
                db=mock_db,
                project_id="test-project-id",
                start_chapter=1,
                end_chapter=3,
                context={},
                config={},
            )

            assert len(results) == 3
            # 检查是否有失败记录
            failed = [r for r in results if "error" in r]
            assert len(failed) == 1


@pytest.mark.asyncio
class TestHelperMethods:
    """辅助方法测试。"""

    async def test_get_project_success(self, pipeline, mock_db, sample_project):
        """测试获取项目成功。"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none = AsyncMock(return_value=sample_project)
        mock_db.execute.return_value = mock_result

        project = await pipeline._get_project()

        assert project is not None
        assert project.id == sample_project.id

    async def test_get_project_not_found(self, pipeline, mock_db):
        """测试获取项目不存在。"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none = AsyncMock(return_value=None)
        mock_db.execute.return_value = mock_result

        project = await pipeline._get_project()

        assert project is None

    async def test_get_previous_summary(self, pipeline, mock_db):
        """测试获取前置章节摘要。"""
        prev_chapter = MagicMock()
        prev_chapter.content = "这是前置章节的内容" * 100

        mock_result = MagicMock()
        mock_result.scalar_one_or_none = AsyncMock(return_value=prev_chapter)
        mock_db.execute.return_value = mock_result

        summary = await pipeline._get_previous_summary(1)

        assert summary is not None
        assert len(summary) > 0

    async def test_get_previous_summary_no_chapter(self, pipeline, mock_db):
        """测试获取前置章节摘要 - 无章节。"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none = AsyncMock(return_value=None)
        mock_db.execute.return_value = mock_result

        summary = await pipeline._get_previous_summary(1)

        assert summary == ""


@pytest.mark.asyncio
class TestErrorHandling:
    """错误处理测试。"""

    async def test_project_not_found_error(self, pipeline, mock_db):
        """测试项目不存在错误。"""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none = AsyncMock(return_value=None)
        mock_db.execute.return_value = mock_result

        with pytest.raises(EngineExecutionException) as exc_info:
            await pipeline.generate_chapter(1)

        assert "项目不存在" in str(exc_info.value)

    async def test_engine_failure_recovery(self, pipeline, sample_project):
        """测试引擎失败恢复。"""
        with patch.object(pipeline, '_get_project', return_value=sample_project):
            with patch.object(pipeline, '_build_context', return_value=MagicMock()):
                # M12 失败
                with patch.object(
                    pipeline,
                    '_m12_chapter_spec',
                    side_effect=EngineExecutionException("m12", "M12 执行失败")
                ):
                    with pytest.raises(EngineExecutionException):
                        await pipeline.generate_chapter(1)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
