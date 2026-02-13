"""监控成本追踪器测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from src.monitoring.cost_tracker import (
    CostTracker,
    CostRecord,
    ModelTier,
    MODEL_PRICING,
    MODEL_TIER_MAPPING,
    get_cost_tracker,
)


@pytest.fixture
def tracker():
    """创建成本追踪器实例。"""
    return CostTracker()


def test_get_model_tier(tracker):
    """测试获取模型层级。"""
    assert tracker._get_model_tier("qwen3-max") == ModelTier.CREATIVE
    assert tracker._get_model_tier("qwen-plus") == ModelTier.STANDARD
    assert tracker._get_model_tier("qwen-flash") == ModelTier.FAST
    assert tracker._get_model_tier("text-embedding-v4") == ModelTier.EMBEDDING
    assert tracker._get_model_tier("unknown") == ModelTier.STANDARD  # 默认


def test_calculate_cost(tracker):
    """测试成本计算。"""
    # qwen-plus (STANDARD)
    cost = tracker._calculate_cost("qwen-plus", 1000, 2000)
    expected = (1000 / 1000) * MODEL_PRICING[ModelTier.STANDARD]["input"] + \
              (2000 / 1000) * MODEL_PRICING[ModelTier.STANDARD]["output"]
    assert abs(cost - expected) < 0.0001

    # qwen-flash (FAST)
    cost = tracker._calculate_cost("qwen-flash", 5000, 5000)
    expected = (5000 / 1000) * MODEL_PRICING[ModelTier.FAST]["input"] + \
              (5000 / 1000) * MODEL_PRICING[ModelTier.FAST]["output"]
    assert abs(cost - expected) < 0.0001


@pytest.mark.asyncio
async def test_track(tracker):
    """测试记录成本。"""
    # 模拟 Redis
    mock_redis = AsyncMock()
    mock_redis.hset = AsyncMock()
    mock_redis.hincrbyfloat = AsyncMock()
    mock_redis.hincrby = AsyncMock()
    mock_redis.expire = AsyncMock()
    tracker._redis = mock_redis

    record = await tracker.track(
        model="qwen-plus",
        prompt_tokens=1000,
        completion_tokens=2000,
        project_id="test_project",
        engine_id="engine.test",
        chapter_number=1,
    )

    assert record.model == "qwen-plus"
    assert record.prompt_tokens == 1000
    assert record.completion_tokens == 2000
    assert record.total_tokens == 3000
    assert record.cost > 0
    assert record.project_id == "test_project"
    assert record.engine_id == "engine.test"
    assert record.chapter_number == 1

    # 检查本地记录
    assert len(tracker._local_records) == 1
    assert tracker._local_records[0] is record


@pytest.mark.asyncio
async def test_get_project_cost(tracker):
    """测试获取项目成本统计。"""
    # 模拟 Redis 返回数据
    mock_redis = AsyncMock()
    mock_redis.hgetall = AsyncMock(return_value={
        "total_cost": "10.5",
        "total_tokens": "50000",
        "total_calls": "10",
    })
    # 模拟按层级统计返回空
    mock_redis_a = AsyncMock()
    mock_redis_a.hgetall = AsyncMock(return_value={})
    tracker._redis = mock_redis

    # 使用 side_effect 模拟不同的返回值
    mock_redis.hgetall = AsyncMock(side_effect=[
        {"total_cost": "10.5", "total_tokens": "50000", "total_calls": "10"},
        {},
        {},
        {},
    ])

    stats = await tracker.get_project_cost("test_project")

    assert stats["projectId"] == "test_project"
    assert stats["total_cost"] == 10.5
    assert stats["total_tokens"] == 50000
    assert stats["total_calls"] == 10


@pytest.mark.asyncio
async def test_check_budget_alert(tracker):
    """测试预算预警检查。"""
    # 设置预算限制
    budget_limit = 100.0

    # 模拟 Redis 返回成本数据
    mock_redis = AsyncMock()
    mock_redis.hgetall = AsyncMock(return_value={
        "total_cost": "85.0",  # 85% 的预算
    })
    tracker._redis = mock_redis

    alert = await tracker.check_budget_alert("test_project", budget_limit)

    assert alert is not None
    assert alert["alert_type"] == "budget_warning"
    assert alert["current_cost"] == 85.0
    assert alert["budget_limit"] == 100.0


@pytest.mark.asyncio
async def test_check_budget_exceeded(tracker):
    """测试预算超支检查。"""
    budget_limit = 100.0

    mock_redis = AsyncMock()
    mock_redis.hgetall = AsyncMock(return_value={
        "total_cost": "120.0",  # 超过预算
    })
    tracker._redis = mock_redis

    alert = await tracker.check_budget_alert("test_project", budget_limit)

    assert alert is not None
    assert alert["alert_type"] == "budget_exceeded"
    assert alert["current_cost"] == 120.0
    assert alert["over_budget"] == 20.0


@pytest.mark.asyncio
async def test_export_cost_report(tracker):
    """测试导出成本报告。"""
    mock_redis = AsyncMock()
    mock_redis.hgetall = AsyncMock(return_value={
        "total_cost": "50.0",
        "total_tokens": "25000",
        "total_calls": "5",
    })
    tracker._redis = mock_redis

    report = await tracker.export_cost_report("test_project")

    assert report["projectId"] == "test_project"
    assert report["summary"]["total_cost"] == 50.0
    assert report["summary"]["total_tokens"] == 25000
    assert report["summary"]["total_calls"] == 5
    assert "avg_cost_per_call" in report["summary"]


def test_get_cost_tracker():
    """测试获取全局成本追踪器实例。"""
    tracker1 = get_cost_tracker()
    tracker2 = get_cost_tracker()

    # 应该返回同一个实例
    assert tracker1 is tracker2
    assert isinstance(tracker1, CostTracker)


@pytest.mark.asyncio
async def test_close(tracker):
    """测试关闭连接。"""
    mock_redis = AsyncMock()
    mock_redis.close = AsyncMock()
    tracker._redis = mock_redis

    await tracker.close()

    assert tracker._redis is None
    mock_redis.close.assert_called_once()
