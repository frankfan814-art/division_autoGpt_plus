# M09a - 整体大纲 - 测试计划

## 1.1 测试策略

### 测试金字塔

```
        /\
       /E2E\        3个端到端测试
      /------\
     /  集成  \      10个集成测试
    /----------\
   /   单元测试  \   20+个单元测试
  /--------------\
```

---

## 1.2 单元测试

### 覆盖目标

| 领域 | 覆盖率目标 | 说明 |
|------|-----------|------|
| 主线阶段划分 | ≥ 90% | book_arcs 生成逻辑 |
| 分卷主题映射 | ≥ 85% | volume_arcs 与主线匹配 |
| 伏笔基线生成 | ≥ 85% | foreshadowing_baseline 布局 |
| 阶段节点快照 | ≥ 80% | stage_nodes 输出正确性 |

### 核心用例

#### test_book_arc_coverage — 主线覆盖全章节范围

```python
def test_book_arc_coverage():
    """验证 book_arcs 首尾覆盖 1-2000 章"""
    outline = generate_outline(total_chapters=2000)
    assert outline.book_arcs[0].chapterRange.startswith("1-")
    assert outline.book_arcs[-1].chapterRange.endswith("2000")
```

#### test_book_arc_no_gap — 主线阶段无缝隙

```python
def test_book_arc_no_gap():
    """验证 book_arcs 之间无跳章"""
    outline = generate_outline(total_chapters=2000)
    for i in range(len(outline.book_arcs) - 1):
        end_cur = int(outline.book_arcs[i].chapterRange.split("-")[1])
        start_next = int(outline.book_arcs[i + 1].chapterRange.split("-")[0])
        assert start_next == end_cur + 1
```

#### test_volume_length_constraint — 分卷跨度约束

```python
def test_volume_length_constraint():
    """验证每卷章节数在 50-150 范围内"""
    outline = generate_outline(total_chapters=2000)
    for arc in outline.volume_arcs:
        start, end = map(int, arc.chapters.split('-'))
        assert 50 <= (end - start + 1) <= 150
```

#### test_volume_theme_not_empty — 分卷主题非空

```python
def test_volume_theme_not_empty():
    """验证每卷都有主题"""
    outline = generate_outline(total_chapters=2000)
    for arc in outline.volume_arcs:
        assert arc.theme and len(arc.theme) > 0
```

#### test_stage_node_density — 阶段节点密度

```python
def test_stage_node_density():
    """验证每 200 章至少有 1 个阶段节点"""
    outline = generate_outline(total_chapters=2000)
    for i in range(0, 2000, 200):
        nodes_in_range = [n for n in outline.stage_nodes if i < n.chapter <= i + 200]
        assert len(nodes_in_range) >= 1
```

#### test_foreshadowing_baseline_valid — 伏笔基线有效

```python
def test_foreshadowing_baseline_valid():
    """验证伏笔基线的 plantChapter < resolveChapter"""
    outline = generate_outline(total_chapters=2000)
    for item in outline.foreshadowing_baseline:
        assert item.plantChapter < item.resolveChapter
        assert item.impact in ('low', 'medium', 'high')
```

#### test_foreshadowing_baseline_count — 伏笔基线数量上限

```python
def test_foreshadowing_baseline_count():
    """验证伏笔基线数量不超过配置上限"""
    config = OutlineConfig(max_foreshadowing_baseline=200)
    outline = generate_outline(total_chapters=2000, config=config)
    assert len(outline.foreshadowing_baseline) <= 200
```

#### test_stage_node_world_state_present — 快照包含世界状态

```python
def test_stage_node_world_state_present():
    """验证阶段节点快照包含 worldState"""
    outline = generate_outline(total_chapters=2000)
    for node in outline.stage_nodes:
        assert node.worldState and len(node.worldState) > 0
```

### 用例清单

| 用例ID | 用例名称 | 优先级 | FR 对应 |
|--------|----------|--------|---------|
| TC01 | book_arc 覆盖1-2000 | P0 | FR-09A-001 |
| TC02 | book_arc 无缝隙 | P0 | FR-09A-001 |
| TC03 | volume_arc 跨度约束 | P0 | FR-09A-001 |
| TC04 | volume_arc 主题非空 | P1 | FR-09A-001 |
| TC05 | stage_node 密度 ≥ 1/200章 | P0 | FR-09A-001 |
| TC06 | foreshadowing plant < resolve | P0 | FR-09A-002 |
| TC07 | foreshadowing 数量上限 | P1 | FR-09A-002 |
| TC08 | stage_node 世界状态非空 | P1 | FR-09A-001 |

---

## 1.3 集成测试

### 场景

| 场景ID | 场景描述 | 前置条件 | 预期结果 | FR 对应 |
|--------|----------|----------|----------|---------|
| IT01 | 从时间轴生成完整大纲 | M08 时间轴已就绪 | stage_nodes ≥ 5, arcs 完整 | FR-09A-001 |
| IT02 | 从分卷计划生成卷大纲 | M09 分卷已就绪 | volume_arcs 数量与分卷一致 | FR-09A-001 |
| IT03 | 大纲生成→伏笔系统基线导入 | M09a 输出 → M11 输入 | 伏笔基线成功导入 | FR-09A-002 |
| IT04 | 大纲更新→快照一致性 | 修改 book_arc 后重新生成 | 快照与新大纲一致 | FR-09A-001 |
| IT05 | 时间轴缺口容错 | M08 输出有缺口 | 返回 warnings，不崩溃 | FR-09A-001 |

### 核心集成用例

```python
def test_outline_generation_with_timeline():
    """验证从真实时间轴生成大纲"""
    timeline = create_master_timeline()
    outline = generate_outline(master_timeline=timeline)
    assert len(outline.stage_nodes) >= 5
    assert len(outline.book_arcs) >= 1
```

```python
def test_outline_feeds_foreshadowing_baseline():
    """验证大纲输出的伏笔基线可被 M11 消费"""
    outline = generate_outline(total_chapters=2000)
    result = import_foreshadowing_baseline(outline.foreshadowing_baseline)
    assert result.imported_count == len(outline.foreshadowing_baseline)
```

```python
def test_outline_with_volume_plan():
    """验证与分卷计划的一致性"""
    volume_plan = create_volume_plan(total_chapters=2000)
    outline = generate_outline(volume_plan=volume_plan)
    assert len(outline.volume_arcs) == len(volume_plan.volumes)
```

---

## 1.4 边界测试

| 场景 | 输入 | 预期 |
|------|------|------|
| 最小章节数 | total_chapters=100 | 正常生成，单卷 |
| 最大章节数 | total_chapters=5000 | 正常生成，卷数增多 |
| 时间轴缺口 | 缺少中间段事件 | 返回 warnings |
| 空分卷计划 | volume_plan=None | 使用默认分卷模板 |
| 无故事母题 | story_core=None | 抛出 OutlineInputError |

```python
def test_timeline_gap_warning():
    """时间轴缺口应产生警告"""
    timeline = create_incomplete_timeline()
    result = generate_outline(master_timeline=timeline)
    assert result.warnings
    assert any("gap" in w.lower() for w in result.warnings)
```

```python
def test_missing_story_core_raises_error():
    """缺失故事母题应抛出错误"""
    with pytest.raises(OutlineInputError):
        generate_outline(story_core=None)
```

```python
def test_minimum_chapters():
    """100章也应正常生成大纲"""
    outline = generate_outline(total_chapters=100)
    assert len(outline.book_arcs) >= 1
    assert len(outline.volume_arcs) >= 1
```

---

## 1.5 E2E 测试

| 场景ID | 场景描述 | 预期结果 |
|--------|----------|----------|
| E2E01 | 创建项目 → M02→M08→M09→M09a → 输出完整大纲 | 大纲覆盖全章节，伏笔基线有效 |
| E2E02 | 修改时间轴 → 重新生成大纲 → 验证快照更新 | 快照与新时间轴一致 |
| E2E03 | 大纲生成后 → M11伏笔导入 → M12章节规格引用 | 伏笔指令与基线对应 |
