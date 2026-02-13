"""测试并行章节生成流水线。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.pipeline_parallel import (
    ParallelGenerationPipeline,
    ChapterTask,
    PipelineStage,
    parallel_generate_chapters,
)


@pytest.fixture
def mock_db():
    """模拟数据库会话。"""
    db = AsyncMock(spec=AsyncSession)
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.refresh = AsyncMock()
    db.add = MagicMock()
    return db


@pytest.fixture
def mock_project():
    """模拟项目。"""
    project = MagicMock()
    project.id = "test-project-id"
    project.target_words_per_chapter = 3000
    project.target_chapters = 100
    return project


@pytest.fixture
def pipeline(mock_db):
    """创建流水线实例。"""
    return ParallelGenerationPipeline(
        db=mock_db,
        project_id="test-project-id",
        pipeline_depth=3,
        max_concurrent_llm=5,
    )


@pytest.mark.asyncio
async def test_pipeline_initialization(pipeline, mock_db):
    """测试流水线初始化。"""
    assert pipeline.project_id == "test-project-id"
    assert pipeline.pipeline_depth == 3
    assert pipeline.max_concurrent_llm == 5
    assert isinstance(pipeline.tasks, dict)
    assert isinstance(pipeline.stats, MagicMock)


@pytest.mark.asyncio
async def test_chapter_task_creation(pipeline):
    """测试章节任务创建。"""
    task = ChapterTask(
        chapter_number=1,
        project_id="test-project-id",
        context={},
        config={},
    )

    assert task.chapter_number == 1
    assert task.status == PipelineStage.M12_SPEC
    assert task.rewrite_count == 0
    assert task.content == ""
    assert isinstance(task.spec, dict)


@pytest.mark.asyncio
async def test_chapter_task_to_dict(pipeline):
    """测试章节任务序列化。"""
    task = ChapterTask(
        chapter_number=5,
        project_id="test-project-id",
        context={"test": "value"},
        config={"max_rewrites": 2},
        content="测试内容",
    )

    result = task.to_dict()

    assert result["chapterNumber"] == 5
    assert result["status"] == PipelineStage.M12_SPEC
    assert result["rewrite_count"] == 0
    assert result["wordCount"] == len("测试内容")


@pytest.mark.asyncio
async def test_wait_for_stage(pipeline):
    """测试等待阶段功能。"""
    task = ChapterTask(
        chapter_number=1,
        project_id="test-project-id",
        context={},
        config={},
        status=PipelineStage.M12_SPEC,
    )

    # 测试等待已达到的阶段
    await pipeline._wait_for_stage(task, PipelineStage.M12_SPEC, timeout=1.0)

    # 测试等待未达到的阶段（应该超时）
    task.status = PipelineStage.M12_SPEC
    with pytest.raises(TimeoutError):
        await pipeline._wait_for_stage(task, PipelineStage.M13_GENERATE, timeout=0.1)


@pytest.mark.asyncio
async def test_run_with_semaphore(pipeline):
    """测试信号量控制的执行。"""
    executed = False

    async def test_func(task, *args):
        nonlocal executed
        executed = True
        await asyncio.sleep(0.1)
        return "result"

    task = ChapterTask(
        chapter_number=1,
        project_id="test-project-id",
        context={},
        config={},
    )

    result = await pipeline._run_with_semaphore(test_func, task)

    assert executed is True
    assert result == "result"


@pytest.mark.asyncio
async def test_generate_batch_basic(pipeline, mock_project):
    """测试批量生成基本流程。"""
    # 模拟项目获取
    with patch.object(pipeline, "_get_project", return_value=mock_project):
        # 模拟章节处理
        with patch.object(
            pipeline, "_process_chapter", return_value={
                "chapterNumber": 1,
                "chapterId": "test-chapter-id",
                "title": "第一章",
                "wordCount": 3000,
                "qualityScore": 80,
                "is_passed": True,
                "rewrite_count": 0,
                "needs_manual_review": False,
            }
        ):
            # 模拟批量任务创建
            with patch.object(pipeline, "_create_batch_task") as mock_create_task:
                mock_batch_task = MagicMock()
                mock_batch_task.status = "running"
                mock_create_task.return_value = mock_batch_task

                # 模拟批量任务完成
                with patch.object(pipeline, "_finalize_batch_task"):
                    results = await pipeline.generate_batch(
                        start_chapter=1,
                        end_chapter=3,
                        context={},
                        config={},
                        include_quality=True,
                    )

                    # 验证结果
                    assert len(results) == 3
                    assert all("chapterNumber" in r for r in results)
                    assert pipeline.stats.total_chapters == 3


@pytest.mark.asyncio
async def test_process_chapter_with_dependencies(pipeline, mock_project):
    """测试章节处理依赖管理。"""
    # 创建前置任务
    prev_task = ChapterTask(
        chapter_number=1,
        project_id="test-project-id",
        context={},
        config={},
        status=PipelineStage.COMPLETE,
        spec={"title": "第一章"},
        content="第一章内容",
    )
    pipeline.tasks[1] = prev_task

    # 创建当前任务
    current_task = ChapterTask(
        chapter_number=2,
        project_id="test-project-id",
        context={},
        config={},
    )
    pipeline.tasks[2] = current_task

    with patch.object(pipeline, "_get_project", return_value=mock_project):
        with patch.object(pipeline, "_build_context") as mock_build_context:
            mock_context = MagicMock()
            mock_context.get_shared_state.return_value = {}
            mock_build_context.return_value = mock_context

            # 模拟 M12
            with patch.object(pipeline, "_m12_chapter_spec") as mock_m12:
                mock_m12.return_value = {"title": "第二章"}

                # 模拟 M13
                with patch.object(pipeline, "_m13_generate_chapter") as mock_m13:
                    mock_m13.return_value = ("第二章内容", "trace-123")

                    # 模拟保存章节
                    with patch.object(pipeline, "_save_chapter") as mock_save:
                        mock_chapter = MagicMock()
                        mock_chapter.id = "chapter-2-id"
                        mock_chapter.needs_manual_review = 0
                        mock_save.return_value = mock_chapter

                        # 不需要质量审核
                        with patch.object(pipeline, "_index_chapter_content"):
                            with patch.object(pipeline, "_index_facts_and_foreshadowings"):
                                with patch.object(pipeline, "_update_batch_progress"):
                                    result = await pipeline._process_chapter(
                                        2, 1, 3
                                    )

                                    # 验证依赖：当前任务应该包含前一章的摘要
                                    assert "previous_summary" in current_task.context


@pytest.mark.asyncio
async def test_concurrent_llm_limit(pipeline):
    """测试并发 LLM 调用限制。"""
    import asyncio

    call_count = 0
    max_concurrent = 0

    async def mock_llm_call(task, *args):
        nonlocal call_count, max_concurrent
        call_count += 1
        current = pipeline.semaphore._value  # 获取当前可用信号量
        used = pipeline.max_concurrent_llm - current
        if used > max_concurrent:
            max_concurrent = used
        await asyncio.sleep(0.1)
        return f"result-{call_count}"

    # 创建多个任务
    tasks = []
    for i in range(10):
        task = ChapterTask(
            chapter_number=i + 1,
            project_id="test-project-id",
            context={},
            config={},
        )
        pipeline.tasks[i + 1] = task
        tasks.append(pipeline._run_with_semaphore(mock_llm_call, task))

    # 并发执行
    results = await asyncio.gather(*tasks)

    # 验证
    assert call_count == 10
    assert max_concurrent <= pipeline.max_concurrent_llm
    assert len(results) == 10


@pytest.mark.asyncio
async def test_error_isolation(pipeline):
    """测试错误隔离：单章节失败不影响其他章节。"""
    async def failing_process(task, *args):
        if task.chapter_number == 2:
            raise ValueError("第二章生成失败")
        return {"chapterNumber": task.chapter_number, "is_passed": True}

    # 创建任务
    for i in range(1, 4):
        pipeline.tasks[i] = ChapterTask(
            chapter_number=i,
            project_id="test-project-id",
            context={},
            config={},
        )

    # 执行
    results = []
    errors = []

    for i in range(1, 4):
        try:
            result = await pipeline._run_with_semaphore(failing_process, pipeline.tasks[i])
            results.append(result)
        except Exception as e:
            errors.append((i, str(e)))

    # 验证错误隔离
    assert len(results) == 2  # 第1章和第3章成功
    assert len(errors) == 1  # 第2章失败
    assert errors[0][0] == 2
    assert "第二章生成失败" in errors[0][1]


@pytest.mark.asyncio
async def test_progress_callback(pipeline):
    """测试进度回调。"""
    callback_calls = []

    def test_callback(chapter_number, task):
        callback_calls.append((chapter_number, task.status))

    pipeline.set_progress_callback(test_callback)

    task = ChapterTask(
        chapter_number=1,
        project_id="test-project-id",
        context={},
        config={},
    )

    # 模拟进度更新
    if pipeline.progress_callback:
        pipeline.progress_callback(1, task)

    assert len(callback_calls) == 1
    assert callback_calls[0][0] == 1
    assert callback_calls[0][1] == PipelineStage.M12_SPEC


@pytest.mark.asyncio
async def test_parallel_generate_chapters_interface(mock_db):
    """测试公共接口函数。"""
    with patch("src.services.pipeline_parallel.ParallelGenerationPipeline") as MockPipeline:
        mock_instance = AsyncMock()
        mock_instance.generate_batch = AsyncMock(return_value=[
            {"chapterNumber": 1, "is_passed": True},
        ])
        mock_instance.set_progress_callback = MagicMock()
        MockPipeline.return_value = mock_instance

        results = await parallel_generate_chapters(
            db=mock_db,
            project_id="test-project-id",
            start_chapter=1,
            end_chapter=10,
            context={},
            config={},
            include_quality=True,
            pipeline_depth=3,
            max_concurrent_llm=5,
        )

        # 验证调用
        MockPipeline.assert_called_once()
        mock_instance.set_progress_callback.assert_not_called()
        mock_instance.generate_batch.assert_called_once()

        assert len(results) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
