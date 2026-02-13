"""RAG 事实衰减管理器测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from src.rag.fact_decay import (
    FactDecayManager,
    DecayConfig,
    DecayReason,
    get_fact_decay_manager,
)
from src.models.fact import Fact


@pytest.fixture
def manager():
    """创建事实衰减管理器实例。"""
    config = DecayConfig(
        distance_threshold=100,
        distance_decay_factor=0.01,
        min_weight=0.1,
        archive_threshold=0.2,
        preserve_recent_chapters=10,
    )
    return FactDecayManager(config)


@pytest.fixture
def mock_fact():
    """创建模拟事实对象。"""
    fact = MagicMock(spec=Fact)
    fact.id = "test_fact_id"
    fact.chapter = 50
    fact.is_active = True
    fact.weight = 1.0
    fact.metadata = {}
    return fact


def test_calculate_decay_score_preserve_recent(manager, mock_fact):
    """测试保留最近章节的事实不衰减。"""
    mock_fact.chapter = 50
    current_chapter = 55  # 距离为5，在保留范围内

    score = manager.calculate_decay_score(mock_fact, current_chapter)

    assert score == 1.0  # 最近章节不衰减


def test_calculate_decay_score_under_threshold(manager, mock_fact):
    """测试未超过阈值时不衰减。"""
    mock_fact.chapter = 50
    current_chapter = 140  # 距离为90，未超过阈值100

    score = manager.calculate_decay_score(mock_fact, current_chapter)

    assert score == 1.0  # 未超过阈值不衰减


def test_calculate_decay_score_over_threshold(manager, mock_fact):
    """测试超过阈值时线性衰减。"""
    mock_fact.chapter = 50
    current_chapter = 200  # 距离为150，超过阈值100

    score = manager.calculate_decay_score(mock_fact, current_chapter)

    # 超出距离 = 150 - 100 = 50
    # 衰减 = 50 * 0.01 = 0.5
    # 权重 = 1.0 - 0.5 = 0.5
    assert score == 0.5


def test_calculate_decay_score_min_weight(manager, mock_fact):
    """测试权重不会低于最小值。"""
    mock_fact.chapter = 1
    current_chapter = 5000  # 极大距离

    score = manager.calculate_decay_score(mock_fact, current_chapter)

    assert score == manager.config.min_weight  # 应该等于最小权重


@pytest.mark.asyncio
async def test_decay_facts_for_chapter(manager):
    """测试章节事实衰减。"""
    # 创建模拟事实
    fact1 = MagicMock(spec=Fact)
    fact1.id = "f1"
    fact1.chapter = 50
    fact1.is_active = True
    fact1.weight = 1.0
    fact1.metadata = {}

    fact2 = MagicMock(spec=Fact)
    fact2.id = "f2"
    fact2.chapter = 1
    fact2.is_active = True
    fact2.weight = 1.0
    fact2.metadata = {}

    # 创建模拟数据库会话
    mock_db = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [fact1, fact2]
    mock_db.execute = AsyncMock(return_value=mock_result)
    mock_db.commit = AsyncMock()

    current_chapter = 200
    stats = await manager.decay_facts_for_chapter("test_project", current_chapter, mock_db)

    assert stats["total_facts"] == 2
    assert stats["decayed"] >= 0
    assert stats["archived"] >= 0


@pytest.mark.asyncio
async def test_manually_archive_fact(manager):
    """测试手动归档事实。"""
    fact = MagicMock(spec=Fact)
    fact.id = "test_id"
    fact.is_active = True
    fact.metadata = {}

    mock_db = AsyncMock()
    mock_db.commit = AsyncMock()

    # Mock execute 返回结果
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = fact
    mock_db.execute.return_value = mock_result

    result = await manager.manually_archive_fact("test_id", "测试归档", mock_db)

    assert result is True
    assert fact.is_active is False
    assert "archive_history" in fact.metadata
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_restore_archived_fact(manager):
    """测试恢复已归档事实。"""
    fact = MagicMock(spec=Fact)
    fact.id = "test_id"
    fact.is_active = False
    fact.weight = 0.5
    fact.metadata = {}

    mock_db = AsyncMock()
    mock_db.commit = AsyncMock()

    # Mock execute 返回结果
    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = fact
    mock_db.execute.return_value = mock_result

    result = await manager.restore_archived_fact("test_id", mock_db)

    assert result is True
    assert fact.is_active is True
    assert fact.weight == 1.0
    mock_db.commit.assert_called_once()


def test_get_fact_decay_manager():
    """测试获取全局事实衰减管理器实例。"""
    manager1 = get_fact_decay_manager()
    manager2 = get_fact_decay_manager()

    # 应该返回同一个实例
    assert manager1 is manager2
    assert isinstance(manager1, FactDecayManager)
