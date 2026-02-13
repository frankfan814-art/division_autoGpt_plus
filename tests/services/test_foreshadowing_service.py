"""伏笔服务测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.foreshadowing_service import (
    ForeshadowingService,
    ForeshadowingStatus,
    ForeshadowingType,
)
from src.models.foreshadowing import Foreshadowing
from src.core.exceptions import AppException, ErrorCode


@pytest.fixture
def mock_db():
    """创建模拟数据库会话。"""
    db = AsyncMock(spec=AsyncSession)
    return db


@pytest.fixture
def service(mock_db):
    """创建伏笔服务实例。"""
    return ForeshadowingService(mock_db)


@pytest.mark.asyncio
async def test_create_foreshadowing(service, mock_db):
    """测试创建伏笔。"""
    project_id = "test_project"
    summary = "测试伏笔"

    # 模拟数据库添加
    mock_db.add = MagicMock()
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    result = await service.create_foreshadowing(
        project_id=project_id,
        summary=summary,
        foreshadowing_type=ForeshadowingType.PLOT,
        related_chapters=[1, 2, 3],
        resolution_chapter=50,
    )

    assert result.summary == summary
    assert result.project_id == project_id
    assert result.status == ForeshadowingStatus.PENDING.value
    mock_db.add.assert_called_once()
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_transition_status(service, mock_db):
    """测试状态转换。"""
    # 创建模拟伏笔
    foreshadowing = Foreshadowing(
        id="test_id",
        project_id="test_project",
        summary="测试伏笔",
        status=ForeshadowingStatus.PENDING.value,
    )

    # 模拟查询结果
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = foreshadowing
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()
    mock_db.refresh = AsyncMock()

    # 执行状态转换
    result = await service.transition_status(
        "test_id",
        ForeshadowingStatus.PLANTED,
        "测试转换",
    )

    assert result.status == ForeshadowingStatus.PLANTED.value


@pytest.mark.asyncio
async def test_invalid_transition(service, mock_db):
    """测试无效的状态转换。"""
    # 创建模拟伏笔
    foreshadowing = Foreshadowing(
        id="test_id",
        project_id="test_project",
        summary="测试伏笔",
        status=ForeshadowingStatus.PENDING.value,
    )

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = foreshadowing
    mock_db.execute = AsyncMock(return_value=mock_result)

    # 尝试无效转换（从 PENDING 直接跳到 RESOLVED 是不允许的）
    with pytest.raises(AppException) as exc_info:
        await service.transition_status(
            "test_id",
            ForeshadowingStatus.RESOLVED,
        )

    assert exc_info.value.code == ErrorCode.INVALID_STATE


@pytest.mark.asyncio
async def test_check_pending_resolutions(service, mock_db):
    """测试检查待回收伏笔。"""
    # 创建模拟伏笔列表
    foreshadowings = [
        Foreshadowing(
            id="f1",
            project_id="test_project",
            summary="伏笔1",
            resolution_chapter=10,
            status=ForeshadowingStatus.ACTIVE.value,
        ),
        Foreshadowing(
            id="f2",
            project_id="test_project",
            summary="伏笔2",
            resolution_chapter=10,
            status=ForeshadowingStatus.PLANTED.value,
        ),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = foreshadowings
    mock_db.execute = AsyncMock(return_value=mock_result)

    result = await service.check_pending_resolutions("test_project", 10)

    assert len(result) == 2
    assert result[0].id == "f1"
    assert result[1].id == "f2"


@pytest.mark.asyncio
async def test_get_foreshadowing_report(service, mock_db):
    """测试获取伏笔统计报告。"""
    # 创建模拟伏笔列表
    foreshadowings = [
        Foreshadowing(
            id="f1",
            project_id="test_project",
            summary="伏笔1",
            status=ForeshadowingStatus.RESOLVED.value,
            resolution_chapter=10,
        ),
        Foreshadowing(
            id="f2",
            project_id="test_project",
            summary="伏笔2",
            status=ForeshadowingStatus.ACTIVE.value,
            resolution_chapter=20,
        ),
    ]

    mock_result = MagicMock()
    mock_result.scalars().all.return_value = foreshadowings
    mock_db.execute = AsyncMock(return_value=mock_result)

    report = await service.get_foreshadowing_report("test_project")

    assert report["projectId"] == "test_project"
    assert report["total_foreshadowings"] == 2
    assert report["by_status"]["resolved"] == 1
    assert report["by_status"]["active"] == 1
    assert report["pending_resolution"] == 1
