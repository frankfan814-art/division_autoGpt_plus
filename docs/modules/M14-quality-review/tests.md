# M14 - 质量审核与迭代修正系统 - 测试计划

## 1.1 测试策略

### 测试金字塔

```
        /\
       /E2E\        5个端到端测试
      /------\
     /  集成  \      20个集成测试
    /----------\
   /   单元测试  \   100+个单元测试
  /--------------\
```

### 测试分层说明

| 层级 | 测试内容 | 数量 | 责任人 |
|------|----------|------|--------|
| 单元测试 | 评分逻辑、一致性检查、决策规则 | 100+ | 开发 |
| 集成测试 | 与M12/M13集成、LLM调用 | 20 | 开发 |
| E2E测试 | 完整审核重写流程 | 5 | QA |

---

## 1.2 单元测试

### 测试覆盖目标

| 模块 | 覆盖率目标 | 测试数量 |
|------|-----------|----------|
| 核心逻辑（评分器） | ≥ 90% | 40 |
| 一致性检查 | ≥ 90% | 30 |
| 决策规则 | ≥ 95% | 15 |
| 重写建议生成 | ≥ 85% | 15 |
| 版本管理 | ≥ 85% | 10 |

### 核心测试用例

#### test_review_chapter_approve

```python
async def test_review_chapter_approve(
    quality_review_service,
    sample_chapter_content,
    sample_chapter_spec,
    sample_fact_store
):
    """测试审核通过场景"""
    # Given - 高质量章节
    sample_chapter_content["content"] = "高质量内容..." * 100

    # When
    report = await quality_review_service.review_chapter(
        chapter_content=sample_chapter_content,
        chapter_spec=sample_chapter_spec,
        fact_store=sample_fact_store
    )

    # Then
    assert report["totalScore"] >= 75
    assert report["decision"] == "approve"
    assert not report["consistencyCheck"]["hasCriticalConflict"]
```

#### test_review_chapter_rewrite

```python
async def test_review_chapter_rewrite(
    quality_review_service,
    sample_chapter_content,
    sample_chapter_spec,
    sample_fact_store
):
    """测试需要重写场景"""
    # Given - 低质量章节
    sample_chapter_content["content"] = "短内容"  # 字数不足

    # When
    report = await quality_review_service.review_chapter(
        chapter_content=sample_chapter_content,
        chapter_spec=sample_chapter_spec,
        fact_store=sample_fact_store
    )

    # Then
    assert report["totalScore"] < 75
    assert report["decision"] == "rewrite"
    assert len(report["rewriteSuggestions"]) > 0
```

#### test_consistency_check_no_conflicts

```python
async def test_consistency_check_no_conflicts(
    quality_review_service,
    sample_chapter_content,
    clean_fact_store
):
    """测试无冲突场景"""
    # When
    result = await quality_review_service.check_consistency(
        chapter_content=sample_chapter_content,
        fact_store=clean_fact_store
    )

    # Then
    assert result["conflictRate"] == 0
    assert len(result["conflicts"]) == 0
    assert not result["hasCriticalConflict"]
```

#### test_consistency_check_with_conflicts

```python
async def test_consistency_check_with_conflicts(
    quality_review_service,
    sample_chapter_content,
    fact_store_with_conflicts
):
    """测试有冲突场景"""
    # Given - 事实库包含冲突信息
    fact_store_with_conflicts["facts"] = [
        {
            "id": "fact-001",
            "content": "主角是练气期三层",
            "source": "chapter-99"
        }
    ]
    sample_chapter_content["content"] = "主角已经突破筑基期"

    # When
    result = await quality_review_service.check_consistency(
        chapter_content=sample_chapter_content,
        fact_store=fact_store_with_conflicts
    )

    # Then
    assert result["conflictRate"] > 0
    assert len(result["conflicts"]) > 0
```

#### test_critical_conflict_detection

```python
async def test_critical_conflict_detection(
    quality_review_service,
    sample_chapter_content
):
    """测试致命冲突检测"""
    # Given - 章节内容与设定冲突
    sample_chapter_content["content"] = "主角使用了禁术血祭大法"
    sample_chapter_content["citations"] = []

    # When
    result = await quality_review_service.check_consistency(
        chapter_content=sample_chapter_content,
        fact_store={"prohibitedItems": ["血祭大法"]}
    )

    # Then
    assert result["hasCriticalConflict"] == True
    assert any(c["severity"] == "critical" for c in result["conflicts"])
```

#### test_score_calculation

```python
async def test_score_calculation(quality_review_service):
    """测试评分计算"""
    # Given
    scores = {
        "plot": {"score": 25, "weight": 0.3},
        "character": {"score": 20, "weight": 0.25},
        "writing": {"score": 16, "weight": 0.2},
        "foreshadowing": {"score": 12, "weight": 0.15},
        "pacing": {"score": 8, "weight": 0.1}
    }

    # When
    total = quality_review_service._calculate_total_score(scores)

    # Then
    expected_total = (
        25 * 0.3 + 20 * 0.25 + 16 * 0.2 +
        12 * 0.15 + 8 * 0.1
    )
    assert total == pytest.approx(expected_total, 0.1)
```

#### test_decision_threshold

```python
async def test_decision_threshold(quality_review_service):
    """测试决策阈值"""
    # Given - 边界分数
    test_cases = [
        (75, 0.01, False, "approve"),
        (74, 0.01, False, "rewrite"),
        (80, 0.02, False, "rewrite"),  # 冲突率过高
        (60, 0, True, "rewrite")  # 有致命冲突
    ]

    for total_score, conflict_rate, has_critical, expected in test_cases:
        # When
        decision = await quality_review_service.make_decision(
            total_score=total_score,
            conflict_rate=conflict_rate,
            has_critical_conflict=has_critical
        )

        # Then
        assert decision == expected
```

#### test_max_rewrite_exceeded

```python
async def test_max_rewrite_exceeded(
    quality_review_service,
    chapter_with_3_rewrites
):
    """测试超过最大重写次数"""
    # Given - 已重写3次的章节
    report = {
        "chapterId": chapter_with_3_rewrites["id"],
        "rewriteCount": 3,
        "totalScore": 60,
        "decision": "rewrite"
    }

    # When & Then
    with pytest.raises(MaxRewriteExceededError):
        await quality_review_service._validate_rewrite_count(
            rewrite_count=report["rewriteCount"]
        )
```

#### test_manual_approval

```python
async def test_manual_approval(
    quality_review_service,
    rewrite_report
):
    """测试人工批准"""
    # Given
    report_id = rewrite_report["id"]
    reason = "内容实际质量良好，可以接受"
    reviewer = "admin"

    # When
    result = await quality_review_service.approve_manually(
        report_id=report_id,
        reason=reason,
        reviewer=reviewer
    )

    # Then
    assert result["decision"] == "approve"
    assert result["manualApproval"] == True
    assert result["manualReviewer"] == reviewer
```

#### test_version_history

```python
async def test_version_history(
    quality_review_service,
    chapter_with_versions
):
    """测试版本历史"""
    # Given
    chapter_id = chapter_with_versions["id"]

    # When
    versions = await quality_review_service.get_chapter_versions(
        chapter_id=chapter_id,
        limit=5
    )

    # Then
    assert len(versions) <= 5
    for i, version in enumerate(versions):
        assert version["version"] == i + 1
        assert "createdAt" in version
```

#### test_export_reports_job

```python
async def test_export_reports_job(quality_review_service):
    """测试导出质量报告"""
    job = await quality_review_service.export_reports(
        project_id="proj-123",
        format="csv",
        range={"startChapter": 1, "endChapter": 100}
    )
    assert job["status"] in ["pending", "running", "completed"]
```

#### test_submit_reader_feedback

```python
async def test_submit_reader_feedback(quality_review_service):
    """测试读者反馈提交"""
    feedback = await quality_review_service.submit_reader_feedback(
        project_id="proj-123",
        chapter_id="ch-001",
        score=8.5,
        comment="剧情紧凑，节奏很好"
    )
    assert feedback["score"] == 8.5
```

#### test_get_system_metrics

```python
async def test_get_system_metrics(quality_review_service):
    """测试系统指标查询"""
    metrics = await quality_review_service.get_system_metrics()
    assert "generation" in metrics
    assert "review" in metrics
```

### 单元测试用例清单

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC01 | 审核通过场景 | P0 | ✅ |
| TC02 | 审核失败-重写 | P0 | ✅ |
| TC03 | 审核失败-人工审核 | P1 | ✅ |
| TC04 | 无冲突一致性检查 | P0 | ✅ |
| TC05 | 有冲突一致性检查 | P0 | ✅ |
| TC06 | 致命冲突检测 | P0 | ✅ |
| TC07 | 主要冲突检测 | P1 | ✅ |
| TC08 | 次要冲突检测 | P1 | ✅ |
| TC09 | 评分计算 | P0 | ✅ |
| TC10 | 决策阈值测试 | P0 | ✅ |
| TC11 | 超过最大重写次数 | P0 | ✅ |
| TC12 | 人工批准 | P1 | ✅ |
| TC13 | 版本历史管理 | P1 | ✅ |
| TC14 | 重写建议生成 | P1 | ✅ |
| TC15 | 批量审核 | P2 | ✅ |
| TC16 | 导出质量报告 | P1 | ✅ |
| TC17 | 读者反馈提交 | P1 | ✅ |
| TC18 | 系统指标查询 | P2 | ✅ |

---

## 1.3 集成测试

### 与其他引擎的集成

| 依赖引擎 | 测试场景 | 预期结果 |
|----------|----------|----------|
| M13 章节生成 | 审核生成的章节 | 报告正确生成 |
| M02-M07 设定库 | 检测设定冲突 | 冲突正确识别 |

### 集成测试用例

#### test_integration_with_chapter_generation

```python
async def test_integration_with_chapter_generation(
    chapter_generation_service,
    quality_review_service
):
    """测试与M13章节生成集成"""
    # Given - 生成章节
    chapter = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=sample_spec
    )

    # When - 自动审核
    report = await quality_review_service.review_chapter(
        chapter_content=chapter,
        chapter_spec=sample_spec,
        fact_store={}
    )

    # Then
    assert report["chapterId"] == chapter["id"]
    assert 0 <= report["totalScore"] <= 100
    assert report["decision"] in ["approve", "rewrite", "manual_review"]
```

#### test_integration_with_fact_store

```python
async def test_integration_with_fact_store(
    quality_review_service,
    fact_store_service
):
    """测试与设定库集成"""
    # Given
    fact_store = await fact_store_service.get_fact_store(
        project_id="proj-123"
    )

    # When
    result = await quality_review_service.check_consistency(
        chapter_content=sample_chapter,
        fact_store=fact_store
    )

    # Then
    assert "conflicts" in result
    assert "conflictRate" in result
```

### 集成测试用例清单

| 用例ID | 用例名称 | 涉及模块 | 状态 |
|--------|----------|----------|------|
| IT01 | 与M13章节生成集成 | M13 | ✅ |
| IT02 | 与M02-M07设定库集成 | M02-M07 | ✅ |
| IT03 | 与数据库集成 | DB | ✅ |
| IT04 | 与LLM服务集成 | LLM | ✅ |
| IT05 | 自动审核触发 | EventBus | ✅ |
| IT06 | 重写流程集成 | M13 | ✅ |
| IT07 | 版本存储集成 | DB | ✅ |
| IT08 | 事件发布集成 | EventBus | ✅ |

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 步骤 | 预期结果 |
|--------|----------|------|----------|
| E2E01 | 完整审核流程 | 生成章节 → 审核 → 决策 | 正确决策 |
| E2E02 | 重写流程 | 审核失败 → 重写 → 再审核 | 质量提升 |
| E2E03 | 人工介入流程 | 连续失败 → 人工审核 | 人工决策 |
| E2E04 | 批量审核 | 批量生成 → 批量审核 | 全部审核完成 |
| E2E05 | 版本回退 | 重写多次 → 回退版本 | 版本正确回退 |

### 端到端测试用例

#### test_e2e_review_approve_flow

```python
async def test_e2e_review_approve_flow(
    chapter_generation_service,
    quality_review_service
):
    """测试完整审核批准流程"""
    # Given - 生成高质量章节
    chapter = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=high_quality_spec
    )

    # When - 审核
    report = await quality_review_service.review_chapter(
        chapter_content=chapter,
        chapter_spec=high_quality_spec,
        fact_store={}
    )

    # Then - 验证
    assert report["decision"] == "approve"
    assert report["totalScore"] >= 75
    # 验证报告已保存
    saved_report = await quality_review_service.get_report(
        report_id=report["id"]
    )
    assert saved_report["id"] == report["id"]
```

#### test_e2e_rewrite_flow

```python
async def test_e2e_rewrite_flow(
    chapter_generation_service,
    quality_review_service
):
    """测试重写流程"""
    # Given - 生成低质量章节
    chapter = await chapter_generation_service.generate_chapter(
        project_id="proj-123",
        chapter_spec=low_quality_spec
    )

    # When - 审核（应失败）
    report1 = await quality_review_service.review_chapter(
        chapter_content=chapter,
        chapter_spec=low_quality_spec,
        fact_store={}
    )

    assert report1["decision"] == "rewrite"

    # 重写
    rewritten_chapter = await chapter_generation_service.regenerate_chapter(
        chapter_id=chapter["id"],
        reason="质量审核不通过"
    )

    # 再次审核
    report2 = await quality_review_service.review_chapter(
        chapter_content=rewritten_chapter,
        chapter_spec=low_quality_spec,
        fact_store={}
    )

    # Then - 质量应该提升
    assert report2["totalScore"] >= report1["totalScore"]
```

---

## 1.5 性能测试

### 性能指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 审核单个章节 | < 30s | 基准测试 |
| 一致性检查 | < 10s | 基准测试 |
| 批量审核10个章节 | < 5min | 负载测试 |
| 获取报告 | < 100ms | 基准测试 |

---

## 1.6 Mock 数据

### 数据生成器

```python
import pytest
from faker import Faker

fake = Faker('zh_CN')

@pytest.fixture
def sample_chapter_content():
    """生成示例章节内容"""
    return {
        "id": "ch-" + fake.uuid4(),
        "projectId": "proj-123",
        "chapterNumber": 100,
        "title": "突破筑基",
        "content": "炼心塔内，灵气缭绕..." + "\n" * 100,
        "metadata": {
            "emotions": ["紧张"],
            "conflicts": ["内心挣扎"],
            "wordCount": 2987
        },
        "citations": ["setting-001", "fact-123"]
    }

@pytest.fixture
def sample_chapter_spec():
    """生成示例章节规格"""
    return {
        "id": "spec-" + fake.uuid4(),
        "chapterNumber": 100,
        "title": "突破筑基",
        "plotGoals": ["主角突破境界"],
        "mainConflict": "主角与心魔的斗争",
        "contentRequirements": {
            "wordCount": {"target": 3000, "min": 2700, "max": 3300}
        },
        "foreshadowingInstructions": []
    }

@pytest.fixture
def clean_fact_store():
    """生成无冲突事实库"""
    return {
        "facts": [],
        "prohibitedItems": []
    }

@pytest.fixture
def fact_store_with_conflicts():
    """生成有冲突事实库"""
    return {
        "facts": [
            {
                "id": "fact-001",
                "content": "主角是练气期三层",
                "source": "chapter-99"
            }
        ],
        "prohibitedItems": ["血祭大法"]
    }

@pytest.fixture
def rewrite_report():
    """生成需要重写的报告"""
    return {
        "id": "qr-" + fake.uuid4(),
        "chapterId": "ch-" + fake.uuid4(),
        "totalScore": 60,
        "decision": "rewrite",
        "rewriteCount": 1,
        "rewriteSuggestions": [
            {
                "category": "字数不足",
                "issue": "当前字数2500，低于最低要求2700",
                "suggestion": "增加场景描写或心理描写",
                "priority": "high"
            }
        ]
    }
}
```

---

## 1.7 测试执行

```bash
# 运行所有测试
pytest tests/modules/quality_review/

# 运行单元测试
pytest tests/modules/quality_review/unit/

# 运行集成测试
pytest tests/modules/quality_review/integration/

# 运行E2E测试
pytest tests/modules/quality_review/e2e/

# 生成覆盖率报告
pytest tests/modules/quality_review/ --cov=src/modules/quality_review --cov-report=html
```

---

## 1.8 测试报告

### 预期测试结果

| 项目 | 目标结果 | 实际结果 | 状态 |
|------|----------|----------|------|
| 单元测试 | 通过率 ≥ 95% | _____ | ⏳ |
| 集成测试 | 通过率 ≥ 90% | _____ | ⏳ |
| E2E测试 | 通过率 = 100% | _____ | ⏳ |
| 代码覆盖率 | ≥ 85% | _____ | ⏳ |
| 性能测试 | 所有指标达标 | _____ | ⏳ |
