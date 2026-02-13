# M09 - 分卷结构规划器 - 测试用例

## 1.1 测试策略

### 测试金字塔

```
        /\
       /E2E\        8个端到端测试
      /------\
     /  集成  \      30个集成测试
    /----------\
   /   单元测试  \   150+个单元测试
  /--------------\
```

### 测试分层说明

| 测试层级 | 覆盖范围 | 用例数 | 覆盖率目标 |
|----------|----------|--------|-----------|
| 单元测试 | 独立函数/类方法 | 150+ | ≥ 90% |
| 集成测试 | 模块间协作 | 30 | ≥ 85% |
| E2E测试 | 完整业务流程 | 8 | 核心场景100% |

---

## 1.2 单元测试

### 测试覆盖目标

| 模块 | 覆盖率目标 | 说明 |
|------|-----------|------|
| VolumePlanner | ≥ 90% | 核心分卷规划逻辑 |
| VolumeSplitter | ≥ 90% | 分卷拆分逻辑 |
| ThemeGenerator | ≥ 85% | 主题生成（含LLM调用） |
| ClimaxDesigner | ≥ 85% | 高潮设计（含LLM调用） |
| TransitionHook | ≥ 90% | 过渡钩子生成 |
| BalanceChecker | ≥ 90% | 平衡度检查 |
| VolumeRepository | ≥ 80% | 数据访问层 |
| API层 | ≥ 75% | 路由和控制器 |

### VolumePlanner 测试用例

#### TC-VP-001: 正常生成分卷计划

```python
@pytest.mark.asyncio
async def test_generate_volume_plan_success(
    volume_planner: VolumePlanner,
    sample_master_timeline: MasterTimeline,
    sample_story_core: StoryCore
):
    # Given - 准备输入数据
    input_data = VolumePlanInput(
        projectId="proj-001",
        masterTimeline=sample_master_timeline,
        storyCore=sample_story_core,
        totalChapters=2000,
        preferredVolumes=12
    )

    # When - 执行分卷计划生成
    result = await volume_planner.generate_volume_plan(input_data)

    # Then - 验证结果
    assert result.id is not None
    assert len(result.volumes) > 0
    assert len(result.transitions) == len(result.volumes) - 1
    assert result.metadata.totalVolumes == len(result.volumes)
    assert result.metadata.totalChapters == 2000
    assert result.metadata.balanceScore >= 0.7

    # 验证分卷连续性
    for i, volume in enumerate(result.volumes):
        if i > 0:
            prev_volume = result.volumes[i - 1]
            assert volume.chapterRange[0] == prev_volume.chapterRange[1] + 1
```

#### TC-VP-002: 自动确定卷数

```python
@pytest.mark.asyncio
async def test_generate_volume_plan_auto_volumes(
    volume_planner: VolumePlanner,
    sample_master_timeline: MasterTimeline,
    sample_story_core: StoryCore
):
    # Given - 不指定期望卷数
    input_data = VolumePlanInput(
        projectId="proj-001",
        masterTimeline=sample_master_timeline,
        storyCore=sample_story_core,
        totalChapters=2000,
        preferredVolumes=None  # 自动确定
    )

    # When
    result = await volume_planner.generate_volume_plan(input_data)

    # Then - 应根据事件密度自动确定
    assert len(result.volumes) >= 8  # 至少8卷
    assert len(result.volumes) <= 20  # 最多20卷
```

#### TC-VP-003: 每卷章节数合理范围

```python
@pytest.mark.asyncio
async def test_generate_volume_plan_chapter_range(
    volume_planner: VolumePlanner,
    sample_master_timeline: MasterTimeline,
    sample_story_core: StoryCore
):
    # Given
    input_data = VolumePlanInput(
        projectId="proj-001",
        masterTimeline=sample_master_timeline,
        storyCore=sample_story_core,
        totalChapters=2000,
        preferredVolumes=12
    )

    # When
    result = await volume_planner.generate_volume_plan(input_data)

    # Then - 每卷章节数应在合理范围内
    for volume in result.volumes:
        assert volume.chapterCount >= 50  # 最少50章
        assert volume.chapterCount <= 300  # 最多300章
```

#### TC-VP-004: 事件密度分析

```python
@pytest.mark.asyncio
async def test_analyze_event_density(
    volume_planner: VolumePlanner,
    sample_master_timeline: MasterTimeline
):
    # Given - 创建不同事件密度的时间轴
    events = [
        TimelineEvent(id="E-001", type="breakthrough", chapter=50, importance="critical"),
        TimelineEvent(id="E-002", type="battle", chapter=51, importance="major"),
        TimelineEvent(id="E-003", type="discovery", chapter=52, importance="minor"),
    ]
    sample_master_timeline.events = events

    # When
    density_map = await volume_planner._analyze_event_density(sample_master_timeline, 2000)

    # Then
    assert 50 in density_map
    assert density_map[50] == 3  # 第50章有3个事件
```

#### TC-VP-005: 分卷边界确定

```python
@pytest.mark.asyncio
async def test_determine_volume_boundaries(
    volume_planner: VolumePlanner,
    sample_master_timeline: MasterTimeline
):
    # Given
    density_map = {i: 10 + i % 20 for i in range(1, 2001)}  # 模拟事件密度
    preferred_volumes = 10

    # When
    boundaries = await volume_planner._determine_volume_boundaries(
        density_map, 2000, preferred_volumes
    )

    # Then
    assert len(boundaries) == preferred_volumes + 1  # n卷有n+1个边界
    assert boundaries[0] == 1  # 起始边界
    assert boundaries[-1] == 2000  # 结束边界
    assert all(boundaries[i] < boundaries[i+1] for i in range(len(boundaries) - 1))
```

### VolumeSplitter 测试用例

#### TC-VS-001: 正常拆分分卷

```python
@pytest.mark.asyncio
async def test_split_volume_success(
    volume_splitter: VolumeSplitter,
    sample_volume_plan: VolumePlan
):
    # Given
    volume_id = "vol-001"
    split_chapter = 90
    original_volume = next(v for v in sample_volume_plan.volumes if v.id == volume_id)

    # When
    result = await volume_splitter.split_volume(
        sample_volume_plan, volume_id, split_chapter
    )

    # Then
    assert len(result.volumes) == len(sample_volume_plan.volumes) + 1

    # 验证拆分后的两个分卷
    new_volumes = [v for v in result.volumes if v.id.startswith("vol-001")]
    assert len(new_volumes) == 2

    vol_a, vol_b = new_volumes
    assert vol_a.chapterRange == [1, 90]
    assert vol_b.chapterRange == [91, 180]
    assert vol_a.chapterCount == 90
    assert vol_b.chapterCount == 90
```

#### TC-VS-002: 拆分点不在范围内

```python
@pytest.mark.asyncio
async def test_split_volume_invalid_split_point(
    volume_splitter: VolumeSplitter,
    sample_volume_plan: VolumePlan
):
    # Given - 拆分点超出分卷范围
    volume_id = "vol-001"  # 章节范围 [1, 180]
    split_chapter = 250  # 超出范围

    # When & Then
    with pytest.raises(VolumeSplitError) as exc_info:
        await volume_splitter.split_volume(
            sample_volume_plan, volume_id, split_chapter
        )

    assert "拆分点不在分卷范围内" in str(exc_info.value)
```

#### TC-VS-003: 拆分点在边界

```python
@pytest.mark.asyncio
async def test_split_volume_at_boundary(
    volume_splitter: VolumeSplitter,
    sample_volume_plan: VolumePlan
):
    # Given - 在起始位置拆分
    volume_id = "vol-001"
    split_chapter = 1

    # When & Then
    with pytest.raises(VolumeSplitError) as exc_info:
        await volume_splitter.split_volume(
            sample_volume_plan, volume_id, split_chapter
        )

    assert "拆分点不能在分卷边界" in str(exc_info.value)
```

#### TC-VS-004: 拆分后主题调整

```python
@pytest.mark.asyncio
async def test_split_volume_theme_adjustment(
    volume_splitter: VolumeSplitter,
    sample_volume_plan: VolumePlan
):
    # Given
    volume_id = "vol-001"
    original_theme = sample_volume_plan.volumes[0].theme
    split_chapter = 90

    # When
    result = await volume_splitter.split_volume(
        sample_volume_plan, volume_id, split_chapter
    )

    # Then - 主题应继承并添加后缀
    vol_a = next(v for v in result.volumes if v.id == "vol-001a")
    vol_b = next(v for v in result.volumes if v.id == "vol-001b")

    assert "（上）" in vol_a.theme or "Part 1" in vol_a.theme
    assert "（下）" in vol_b.theme or "Part 2" in vol_b.theme
```

### VolumeMerger 测试用例

#### TC-VM-001: 正常合并相邻分卷

```python
@pytest.mark.asyncio
async def test_merge_volumes_success(
    volume_merger: VolumeMerger,
    sample_volume_plan: VolumePlan
):
    # Given - 合并前两个分卷
    volume_ids = ["vol-001", "vol-002"]

    # When
    result = await volume_merger.merge_volumes(sample_volume_plan, volume_ids)

    # Then
    merged_volume = next(v for v in result.volumes if v.id == "vol-001")
    assert merged_volume.chapterRange == [1, 360]  # [1,180] + [181,360]
    assert merged_volume.chapterCount == 360

    # 验证卷号调整
    assert len(result.volumes) == len(sample_volume_plan.volumes) - 1
```

#### TC-VM-002: 合并不相邻的分卷

```python
@pytest.mark.asyncio
async def test_merge_volumes_not_adjacent(
    volume_merger: VolumeMerger,
    sample_volume_plan: VolumePlan
):
    # Given - 不相邻的分卷
    volume_ids = ["vol-001", "vol-003"]

    # When & Then
    with pytest.raises(VolumeMergeError) as exc_info:
        await volume_merger.merge_volumes(sample_volume_plan, volume_ids)

    assert "分卷不相邻" in str(exc_info.value)
```

#### TC-VM-003: 合并单个分卷

```python
@pytest.mark.asyncio
async def test_merge_single_volume(
    volume_merger: VolumeMerger,
    sample_volume_plan: VolumePlan
):
    # Given
    volume_ids = ["vol-001"]

    # When & Then
    with pytest.raises(VolumeMergeError) as exc_info:
        await volume_merger.merge_volumes(sample_volume_plan, volume_ids)

    assert "至少需要两个分卷" in str(exc_info.value)
```

### ThemeGenerator 测试用例

#### TC-TG-001: 生成崛起篇主题

```python
@pytest.mark.asyncio
async def test_generate_rising_theme(theme_generator: ThemeGenerator):
    # Given
    phase_info = PhaseInfo(
        phaseName="练气期",
        phaseIndex=0,
        totalPhases=6,
        isFirstPhase=True
    )

    # When
    theme = await theme_generator.generate_theme(phase_info)

    # Then
    assert theme.name is not None
    assert len(theme.name) > 0
    assert "崛起" in theme.theme or "初入" in theme.theme or "踏入" in theme.theme
    assert theme.mainConflict is not None
    assert len(theme.mainConflict) > 0
```

#### TC-TG-002: 生成终局篇主题

```python
@pytest.mark.asyncio
async def test_generate_finale_theme(theme_generator: ThemeGenerator):
    # Given
    phase_info = PhaseInfo(
        phaseName="化神期",
        phaseIndex=5,
        totalPhases=6,
        isLastPhase=True
    )

    # When
    theme = await theme_generator.generate_theme(phase_info)

    # Then
    assert "终局" in theme.theme or "飞升" in theme.theme or "巅峰" in theme.theme
    assert "最终" in theme.mainConflict or "决战" in theme.mainConflict
```

#### TC-TG-003: 主题与事件一致性

```python
@pytest.mark.asyncio
async def test_theme_consistency_with_events(
    theme_generator: ThemeGenerator,
    sample_master_timeline: MasterTimeline
):
    # Given - 练气期阶段的事件
    phase_events = [e for e in sample_master_timeline.events if 50 <= e.chapter <= 350]

    # When
    theme = await theme_generator.generate_theme_for_events(phase_events, "练气期")

    # Then - 主题应反映事件内容
    assert theme.theme is not None
    # 如果有突破事件，主题应体现成长
    has_breakthrough = any(e.type == "breakthrough" for e in phase_events)
    if has_breakthrough:
        assert any(keyword in theme.theme for keyword in ["突破", "成长", "进阶"])
```

### ClimaxDesigner 测试用例

#### TC-CD-001: 设计境界突破高潮

```python
@pytest.mark.asyncio
async def test_design_realm_breakthrough_climax(climax_designer: ClimaxDesigner):
    # Given
    volume_events = [
        TimelineEvent(id="E-001", type="breakthrough", chapter=170, importance="critical", name="突破金丹期"),
        TimelineEvent(id="E-002", type="battle", chapter=160, importance="major", name="击败拦路者"),
    ]

    # When
    climax = await climax_designer.design_climax(
        volume_events, climax_type="realm_breakthrough"
    )

    # Then
    assert climax.eventId == "E-001"
    assert climax.buildupChapters is not None
    assert len(climax.buildupChapters) > 0
    assert climax.foreshadowingElements is not None
    assert len(climax.foreshadowingElements) > 0
```

#### TC-CD-002: 设计剧情转折高潮

```python
@pytest.mark.asyncio
async def test_design_plot_twist_climax(climax_designer: ClimaxDesigner):
    # Given
    volume_events = [
        TimelineEvent(id="E-010", type="discovery", chapter=250, importance="critical", name="发现身世真相"),
    ]

    # When
    climax = await climax_designer.design_climax(
        volume_events, climax_type="plot_twist"
    )

    # Then
    assert climax.twistHint is not None
    assert climax.revealStrategy is not None
    assert climax.emotionalImpact in ["high", "extreme"]
```

#### TC-CD-003: 高潮位置验证

```python
@pytest.mark.asyncio
async def test_climax_position_validation(climax_designer: ClimaxDesigner):
    # Given
    volume_chapter_count = 180
    volume_events = [
        TimelineEvent(id="E-001", type="breakthrough", chapter=150, importance="critical"),
    ]

    # When
    climax = await climax_designer.design_climax(
        volume_events, volume_chapter_count=volume_chapter_count
    )

    # Then - 高潮应在后20%位置
    climax_chapter = int(climax.eventId.split("-")[1])
    climax_position = climax_chapter / volume_chapter_count
    assert climax_position >= 0.8
```

### TransitionHook 测试用例

#### TC-TH-001: 生成悬念型过渡

```python
@pytest.mark.asyncio
async def test_generate_cliffhanger_transition(transition_hook: TransitionHook):
    # Given
    from_volume = Volume(
        id="vol-001", volumeNumber=1, chapterRange=[1, 180],
        theme="崛起篇", climaxEvent="E-015"
    )
    to_volume = Volume(
        id="vol-002", volumeNumber=2, chapterRange=[181, 360],
        theme="探索篇"
    )

    # When
    transition = await transition_hook.generate_transition(
        from_volume, to_volume, transition_type="cliffhanger"
    )

    # Then
    assert transition.type == "cliffhanger"
    assert transition.hook is not None
    assert len(transition.hook) > 0
    assert transition.chapter == 180
    assert "..." in transition.hook or "悬念" in transition.description
```

#### TC-TH-002: 生成总结型过渡

```python
@pytest.mark.asyncio
async def test_generate_summary_transition(transition_hook: TransitionHook):
    # Given
    from_volume = Volume(
        id="vol-001", volumeNumber=1, chapterRange=[1, 180],
        theme="崛起篇", resolutionEvent="E-020"
    )
    to_volume = Volume(
        id="vol-002", volumeNumber=2, chapterRange=[181, 360],
        theme="探索篇"
    )

    # When
    transition = await transition_hook.generate_transition(
        from_volume, to_volume, transition_type="summary"
    )

    # Then
    assert transition.type == "summary"
    assert "总结" in transition.description or "回顾" in transition.description
```

#### TC-TH-003: 过渡钩子长度控制

```python
@pytest.mark.asyncio
async def test_transition_hook_length(transition_hook: TransitionHook):
    # Given
    from_volume = Volume(
        id="vol-001", volumeNumber=1, chapterRange=[1, 180], theme="崛起篇"
    )
    to_volume = Volume(
        id="vol-002", volumeNumber=2, chapterRange=[181, 360], theme="探索篇"
    )

    # When
    transition = await transition_hook.generate_transition(
        from_volume, to_volume
    )

    # Then - hook长度应适中
    assert len(transition.hook) >= 10
    assert len(transition.hook) <= 100
```

### BalanceChecker 测试用例

#### TC-BC-001: 完美平衡的分卷计划

```python
@pytest.mark.asyncio
async def test_check_balance_perfect(balance_checker: BalanceChecker):
    # Given - 创建完美平衡的分卷计划
    volumes = [
        Volume(id=f"vol-{i:03d}", volumeNumber=i, chapterRange=[(i-1)*100+1, i*100], chapterCount=100)
        for i in range(1, 11)
    ]
    plan = VolumePlan(id="vp-001", volumes=volumes)

    # When
    result = await balance_checker.check_balance(plan)

    # Then
    assert result.isValid is True
    assert result.balanceScore >= 0.95
    assert len(result.issues) == 0
```

#### TC-BC-002: 章节数不均衡

```python
@pytest.mark.asyncio
async def test_check_balance_imbalanced(balance_checker: BalanceChecker):
    # Given - 创建不均衡的分卷计划
    volumes = [
        Volume(id="vol-001", volumeNumber=1, chapterRange=[1, 50], chapterCount=50),   # 太少
        Volume(id="vol-002", volumeNumber=2, chapterRange=[51, 350], chapterCount=300), # 太多
    ]
    plan = VolumePlan(id="vp-001", volumes=volumes)

    # When
    result = await balance_checker.check_balance(plan)

    # Then
    assert result.isValid is False
    assert result.balanceScore < 0.8
    assert any("章节数不均衡" in issue.description for issue in result.issues)
```

#### TC-BC-003: 自动重新平衡

```python
@pytest.mark.asyncio
async def test_auto_rebalance(balance_checker: BalanceChecker):
    # Given
    volumes = [
        Volume(id="vol-001", volumeNumber=1, chapterRange=[1, 50], chapterCount=50),
        Volume(id="vol-002", volumeNumber=2, chapterRange=[51, 350], chapterCount=300),
    ]
    plan = VolumePlan(id="vp-001", volumes=volumes)

    # When
    result = await balance_checker.check_balance(plan, auto_rebalance=True)

    # Then
    assert result.isValid is True
    assert result.balanceScore >= 0.85
    assert len(result.adjustedVolumes) > 0
```

#### TC-BC-004: 事件密度分布检查

```python
@pytest.mark.asyncio
async def test_check_event_density_distribution(balance_checker: BalanceChecker):
    # Given
    volumes = [
        Volume(id="vol-001", volumeNumber=1, chapterRange=[1, 100], chapterCount=100),
        Volume(id="vol-002", volumeNumber=2, chapterRange=[101, 200], chapterCount=100),
    ]
    plan = VolumePlan(id="vp-001", volumes=volumes)

    # 模拟事件密度不均
    density_map = {i: 5 if i <= 100 else 25 for i in range(1, 201)}

    # When
    result = await balance_checker.check_balance(plan, event_density_map=density_map)

    # Then
    assert result.balanceScore < 0.8
    assert any("事件密度" in issue.description for issue in result.issues)
```

### 单元测试用例清单

| 用例ID | 用例名称 | 测试类 | 优先级 | 状态 |
|--------|----------|--------|--------|------|
| TC-VP-001 | 正常生成分卷计划 | VolumePlanner | P0 | ⏳ |
| TC-VP-002 | 自动确定卷数 | VolumePlanner | P1 | ⏳ |
| TC-VP-003 | 每卷章节数合理范围 | VolumePlanner | P0 | ⏳ |
| TC-VP-004 | 事件密度分析 | VolumePlanner | P1 | ⏳ |
| TC-VP-005 | 分卷边界确定 | VolumePlanner | P1 | ⏳ |
| TC-VP-006 | 角色弧线生成 | VolumePlanner | P1 | ⏳ |
| TC-VP-007 | 空时间轴处理 | VolumePlanner | P1 | ⏳ |
| TC-VP-008 | 极短章节处理 | VolumePlanner | P2 | ⏳ |
| TC-VS-001 | 正常拆分分卷 | VolumeSplitter | P0 | ⏳ |
| TC-VS-002 | 拆分点不在范围内 | VolumeSplitter | P0 | ⏳ |
| TC-VS-003 | 拆分点在边界 | VolumeSplitter | P1 | ⏳ |
| TC-VS-004 | 拆分后主题调整 | VolumeSplitter | P1 | ⏳ |
| TC-VS-005 | 拆分后高潮重新分配 | VolumeSplitter | P1 | ⏳ |
| TC-VS-006 | 连续拆分 | VolumeSplitter | P2 | ⏳ |
| TC-VM-001 | 正常合并相邻分卷 | VolumeMerger | P0 | ⏳ |
| TC-VM-002 | 合并不相邻的分卷 | VolumeMerger | P0 | ⏳ |
| TC-VM-003 | 合并单个分卷 | VolumeMerger | P1 | ⏳ |
| TC-VM-004 | 合并后主题整合 | VolumeMerger | P1 | ⏳ |
| TC-VM-005 | 批量合并 | VolumeMerger | P2 | ⏳ |
| TC-TG-001 | 生成崛起篇主题 | ThemeGenerator | P0 | ⏳ |
| TC-TG-002 | 生成终局篇主题 | ThemeGenerator | P0 | ⏳ |
| TC-TG-003 | 主题与事件一致性 | ThemeGenerator | P1 | ⏳ |
| TC-TG-004 | 五种主题模板 | ThemeGenerator | P1 | ⏳ |
| TC-TG-005 | 主题名称生成 | ThemeGenerator | P2 | ⏳ |
| TC-CD-001 | 设计境界突破高潮 | ClimaxDesigner | P0 | ⏳ |
| TC-CD-002 | 设计剧情转折高潮 | ClimaxDesigner | P0 | ⏳ |
| TC-CD-003 | 高潮位置验证 | ClimaxDesigner | P1 | ⏳ |
| TC-CD-004 | 伏笔元素生成 | ClimaxDesigner | P1 | ⏳ |
| TC-CD-005 | 情感强度评估 | ClimaxDesigner | P2 | ⏳ |
| TC-TH-001 | 生成悬念型过渡 | TransitionHook | P0 | ⏳ |
| TC-TH-002 | 生成总结型过渡 | TransitionHook | P1 | ⏳ |
| TC-TH-003 | 过渡钩子长度控制 | TransitionHook | P1 | ⏳ |
| TC-TH-004 | 四种过渡类型 | TransitionHook | P1 | ⏳ |
| TC-TH-005 | 过渡描述生成 | TransitionHook | P2 | ⏳ |
| TC-BC-001 | 完美平衡的分卷计划 | BalanceChecker | P0 | ⏳ |
| TC-BC-002 | 章节数不均衡 | BalanceChecker | P0 | ⏳ |
| TC-BC-003 | 自动重新平衡 | BalanceChecker | P1 | ⏳ |
| TC-BC-004 | 事件密度分布检查 | BalanceChecker | P1 | ⏳ |
| TC-BC-005 | 平衡度评分算法 | BalanceChecker | P1 | ⏳ |

---

## 1.3 集成测试

### 与其他模块的集成

| 依赖模块 | 测试场景 | 预期结果 |
|----------|----------|----------|
| M08-timeline | 基于时间轴生成分卷 | 成功解析时间轴事件，正确分卷 |
| M02-story-core | 基于故事核心生成主题 | 主题与核心冲突一致 |
| M10-character-state | 同步角色弧线 | 角色状态与分卷对应 |

### 集成测试用例

#### TC-INT-001: 端到端分卷规划流程

```python
@pytest.mark.asyncio
async def test_end_to_end_volume_planning(
    volume_service: VolumeService,
    timeline_service: TimelineService,
    story_core_service: StoryCoreService
):
    # Given - 创建完整的项目数据
    project = await create_test_project()
    story_core = await story_core_service.create(project.id)
    timeline = await timeline_service.generate(story_core.id)

    # When - 生成分卷计划
    volume_plan = await volume_service.generate_plan(
        project_id=project.id,
        timeline_id=timeline.id,
        preferred_volumes=12
    )

    # Then
    assert volume_plan is not None
    assert len(volume_plan.volumes) == 12
    assert volume_plan.metadata.balanceScore >= 0.7

    # 验证与时间轴的一致性
    for volume in volume_plan.volumes:
        volume_events = [e for e in timeline.events
                        if volume.chapterRange[0] <= e.chapter <= volume.chapterRange[1]]
        assert len(volume_events) > 0
```

#### TC-INT-002: 与时间轴模块集成

```python
@pytest.mark.asyncio
async def test_integration_with_timeline_module(
    volume_service: VolumeService,
    sample_timeline: MasterTimeline
):
    # Given
    timeline_id = sample_timeline.id
    preferred_volumes = 10

    # When
    volume_plan = await volume_service.generate_from_timeline(
        timeline_id, preferred_volumes
    )

    # Then - 验证分卷边界与时间轴事件对应
    for volume in volume_plan.volumes:
        climax_event = next(
            (e for e in sample_timeline.events if e.id == volume.climaxEvent),
            None
        )
        assert climax_event is not None
        assert volume.chapterRange[0] <= climax_event.chapter <= volume.chapterRange[1]
```

#### TC-INT-003: 与故事核心模块集成

```python
@pytest.mark.asyncio
async def test_integration_with_story_core(
    volume_service: VolumeService,
    sample_story_core: StoryCore,
    sample_timeline: MasterTimeline
):
    # Given
    input_data = VolumePlanInput(
        projectId="proj-001",
        masterTimeline=sample_timeline,
        storyCore=sample_story_core,
        totalChapters=2000
    )

    # When
    volume_plan = await volume_service.generate_volume_plan(input_data)

    # Then - 验证主题与核心冲突相关
    first_volume = volume_plan.volumes[0]
    assert any(keyword in first_volume.theme for keyword in
              ["初", "始", "入", "起"])

    # 验证主角成长弧线
    protagonist_arcs = [arc for arc in first_volume.characterArcs
                       if arc.characterId == sample_story_core.protagonist.id]
    assert len(protagonist_arcs) > 0
```

#### TC-INT-004: 拆分后过渡更新

```python
@pytest.mark.asyncio
async def test_split_updates_transitions(
    volume_service: VolumeService,
    sample_volume_plan: VolumePlan
):
    # Given
    original_transitions = len(sample_volume_plan.transitions)
    volume_id = "vol-001"
    split_chapter = 90

    # When
    updated_plan = await volume_service.split_volume(
        sample_volume_plan.id, volume_id, split_chapter
    )

    # Then - 过渡应更新
    assert len(updated_plan.transitions) == original_transitions + 1

    # 验证新过渡存在
    new_transition = next(
        (t for t in updated_plan.transitions
         if t.fromVolume == "1" and t.chapter == 90),
        None
    )
    assert new_transition is not None
```

#### TC-INT-005: 合并后过渡更新

```python
@pytest.mark.asyncio
async def test_merge_updates_transitions(
    volume_service: VolumeService,
    sample_volume_plan: VolumePlan
):
    # Given
    volume_ids = ["vol-001", "vol-002"]

    # When
    updated_plan = await volume_service.merge_volumes(
        sample_volume_plan.id, volume_ids
    )

    # Then - 中间的过渡应被移除
    transition_between = next(
        (t for t in updated_plan.transitions
         if t.fromVolume == "1" and t.toVolume == "2"),
        None
    )
    assert transition_between is None
```

#### TC-INT-006: 数据持久化集成

```python
@pytest.mark.asyncio
async def test_persistence_integration(
    volume_service: VolumeService,
    volume_repository: VolumeRepository
):
    # Given
    input_data = create_test_volume_plan_input()

    # When
    created_plan = await volume_service.generate_volume_plan(input_data)

    # Then - 验证持久化
    saved_plan = await volume_repository.get(created_plan.id)
    assert saved_plan is not None
    assert saved_plan.id == created_plan.id
    assert len(saved_plan.volumes) == len(created_plan.volumes)
```

#### TC-INT-007: WebSocket 事件推送

```python
@pytest.mark.asyncio
async def test_websocket_events(
    volume_service: VolumeService,
    websocket_client: WebSocketTestClient
):
    # Given
    await websocket_client.connect(f"/api/v1/volume/plan/{TEST_PLAN_ID}/stream")

    # When
    await volume_service.split_volume(TEST_PLAN_ID, "vol-001", 90)

    # Then
    event = await websocket_client.receive_event(timeout=5)
    assert event["type"] == "volume.split"
    assert event["data"]["originalVolumeId"] == "vol-001"
```

### 集成测试用例清单

| 用例ID | 用例名称 | 优先级 | 状态 |
|--------|----------|--------|------|
| TC-INT-001 | 端到端分卷规划流程 | P0 | ⏳ |
| TC-INT-002 | 与时间轴模块集成 | P0 | ⏳ |
| TC-INT-003 | 与故事核心模块集成 | P0 | ⏳ |
| TC-INT-004 | 拆分后过渡更新 | P1 | ⏳ |
| TC-INT-005 | 合并后过渡更新 | P1 | ⏳ |
| TC-INT-006 | 数据持久化集成 | P1 | ⏳ |
| TC-INT-007 | WebSocket 事件推送 | P1 | ⏳ |
| TC-INT-008 | 错误处理与回滚 | P1 | ⏳ |
| TC-INT-009 | 并发操作处理 | P2 | ⏳ |
| TC-INT-010 | 大规模数据处理 | P2 | ⏳ |

---

## 1.4 端到端测试

### 用户场景

| 场景ID | 场景描述 | 验证点 |
|--------|----------|--------|
| E2E-001 | 新项目完整分卷流程 | 从创建项目到生成分卷计划 |
| E2E-002 | 分卷调整工作流 | 拆分、合并、更新 |
| E2E-003 | 平衡度检查与修复 | 验证、自动修复 |
| E2E-004 | 实时协作场景 | WebSocket 更新 |

### E2E测试用例

#### E2E-001: 新项目完整分卷流程

```python
@pytest.mark.e2e
async def test_e2e_new_project_volume_planning():
    """
    场景：用户创建新项目并生成分卷计划
    步骤：
    1. 创建项目
    2. 生成故事核心
    3. 生成时间轴
    4. 生成分卷计划
    5. 验证平衡度
    6. 导出计划
    """

    # Step 1: 创建项目
    project_response = await api_client.post("/api/v1/projects", json={
        "name": "仙途漫漫",
        "totalChapters": 2000
    })
    project_id = project_response.data["id"]

    # Step 2: 生成故事核心
    story_core_response = await api_client.post(f"/api/v1/story-core/{project_id}/generate")
    story_core_id = story_core_response.data["id"]

    # Step 3: 生成时间轴
    timeline_response = await api_client.post("/api/v1/timeline/generate", json={
        "projectId": project_id,
        "storyCoreId": story_core_id
    })
    timeline_id = timeline_response.data["id"]

    # Step 4: 生成分卷计划
    volume_plan_response = await api_client.post("/api/v1/volume/plan/generate", json={
        "projectId": project_id,
        "masterTimeline": timeline_response.data,
        "storyCore": story_core_response.data,
        "totalChapters": 2000,
        "preferredVolumes": 12
    })
    assert volume_plan_response.success is True
    volume_plan = volume_plan_response.data

    # Step 5: 验证平衡度
    validate_response = await api_client.post(
        f"/api/v1/volume/plan/{volume_plan['id']}/validate",
        json={"autoRebalance": False}
    )
    assert validate_response.data["isValid"] is True

    # Step 6: 导出计划
    export_response = await api_client.get(f"/api/v1/volume/plan/{volume_plan['id']}/export")
    assert export_response.status_code == 200
```

#### E2E-002: 分卷调整工作流

```python
@pytest.mark.e2e
async def test_e2e_volume_adjustment_workflow():
    """
    场景：用户调整分卷结构
    步骤：
    1. 加载现有分卷计划
    2. 拆分第一个分卷
    3. 合并中间两个分卷
    4. 更新分卷名称
    5. 验证最终结构
    """

    # Step 1: 加载计划
    plan = await api_client.get(f"/api/v1/volume/plan/{TEST_PLAN_ID}")
    original_volume_count = len(plan.data["volumes"])

    # Step 2: 拆分第一卷
    split_response = await api_client.post(
        f"/api/v1/volume/vol-001/split",
        json={"splitChapter": 90}
    )
    assert split_response.data["metadata"]["totalVolumes"] == original_volume_count + 1

    # Step 3: 合并第3、4卷
    merge_response = await api_client.post("/api/v1/volume/merge", json={
        "volumeIds": ["vol-003", "vol-004"]
    })
    assert merge_response.data["metadata"]["totalVolumes"] == original_volume_count

    # Step 4: 更新第一卷名称
    update_response = await api_client.put(f"/api/v1/volume/vol-001a", json={
        "name": "崛起篇·初入仙途（上·修订）"
    })
    assert "修订" in update_response.data["name"]

    # Step 5: 验证结构
    final_plan = await api_client.get(f"/api/v1/volume/plan/{TEST_PLAN_ID}")
    assert len(final_plan.data["volumes"]) == original_volume_count
```

#### E2E-003: 平衡度检查与修复

```python
@pytest.mark.e2e
async def test_e2e_balance_check_and_fix():
    """
    场景：用户检查并修复分卷平衡问题
    步骤：
    1. 创建不均衡的分卷计划
    2. 执行平衡度检查
    3. 应用自动修复
    4. 验证修复结果
    """

    # Step 1: 创建不均衡计划
    unbalanced_plan = await create_unbalanced_volume_plan()
    plan_id = unbalanced_plan.id

    # Step 2: 检查平衡度
    check_response = await api_client.post(
        f"/api/v1/volume/plan/{plan_id}/validate",
        json={"autoRebalance": False}
    )
    assert check_response.data["isValid"] is False
    assert len(check_response.data["issues"]) > 0

    # Step 3: 应用自动修复
    fix_response = await api_client.post(
        f"/api/v1/volume/plan/{plan_id}/validate",
        json={"autoRebalance": True}
    )
    assert fix_response.data["isValid"] is True

    # Step 4: 验证修复结果
    final_check = await api_client.post(
        f"/api/v1/volume/plan/{plan_id}/validate",
        json={"autoRebalance": False}
    )
    assert final_check.data["balanceScore"] >= 0.85
```

#### E2E-004: 实时协作场景

```python
@pytest.mark.e2e
async def test_e2e_realtime_collaboration():
    """
    场景：多用户实时协作编辑分卷计划
    步骤：
    1. 用户A和B同时连接WebSocket
    2. 用户A拆分分卷
    3. 用户B收到实时更新
    4. 用户B合并分卷
    5. 用户A收到实时更新
    """

    # Step 1: 建立连接
    ws_a = await websocket_connect(f"/api/v1/volume/plan/{TEST_PLAN_ID}/stream?token={TOKEN_A}")
    ws_b = await websocket_connect(f"/api/v1/volume/plan/{TEST_PLAN_ID}/stream?token={TOKEN_B}")

    # Step 2: 用户A拆分
    await api_client.post(f"/api/v1/volume/vol-001/split", json={"splitChapter": 90})

    # Step 3: 用户B收到事件
    event_b = await ws_b.receive_event(timeout=5)
    assert event_b["type"] == "volume.split"
    assert event_b["data"]["originalVolumeId"] == "vol-001"

    # Step 4: 用户B合并
    await api_client.post("/api/v1/volume/merge", json={
        "volumeIds": ["vol-002", "vol-003"]
    })

    # Step 5: 用户A收到事件
    event_a = await ws_a.receive_event(timeout=5)
    assert event_a["type"] == "volume.merged"

    await ws_a.close()
    await ws_b.close()
```

---

## 1.5 性能测试

### 性能指标

| 指标 | 目标值 | 测试方法 |
|------|--------|----------|
| 分卷计划生成 | < 45秒 (2000章) | 基准测试 |
| 分卷拆分 | < 2秒 | 响应时间测试 |
| 分卷合并 | < 2秒 | 响应时间测试 |
| 平衡度检查 | < 5秒 (12卷) | 响应时间测试 |
| API吞吐量 | > 100 req/s | 负载测试 |
| WebSocket延迟 | < 100ms | 延迟测试 |

### 性能测试用例

#### TC-PERF-001: 分卷计划生成性能

```python
@pytest.mark.benchmark
async def benchmark_volume_plan_generation():
    """测试2000章分卷计划生成性能"""

    input_data = create_large_volume_plan_input(total_chapters=2000)

    start_time = time.time()
    result = await volume_planner.generate_volume_plan(input_data)
    elapsed = time.time() - start_time

    assert elapsed < 45  # 秒
    assert len(result.volumes) > 0
```

#### TC-PERF-002: 并发分卷操作

```python
@pytest.mark.performance
async def test_concurrent_volume_operations():
    """测试并发分卷操作性能"""

    async def split_operation(volume_id: str, chapter: int):
        return await api_client.post(f"/api/v1/volume/{volume_id}/split",
                                    json={"splitChapter": chapter})

    # 并发执行10个拆分操作
    tasks = [split_operation(f"vol-{i:03d}", 100) for i in range(1, 11)]
    results = await asyncio.gather(*tasks)

    # 验证所有操作成功
    assert all(r.success for r in results)
```

#### TC-PERF-003: 大规模分卷计划

```python
@pytest.mark.performance
async def test_large_scale_volume_plan():
    """测试超长篇（5000章）分卷计划性能"""

    input_data = create_large_volume_plan_input(total_chapters=5000)

    start_time = time.time()
    result = await volume_planner.generate_volume_plan(input_data)
    elapsed = time.time() - start_time

    assert elapsed < 120  # 2分钟
    assert result.metadata.totalChapters == 5000
```

---

## 1.6 Mock 数据

### 测试数据生成器

```python
@pytest.fixture
def sample_master_timeline():
    """生成示例时间轴"""
    events = [
        TimelineEvent(
            id="E-001",
            type="breakthrough",
            name="突破练气期",
            chapter=50,
            importance="critical",
            description="主角成功引气入体"
        ),
        TimelineEvent(
            id="E-002",
            type="battle",
            name="青云宗大比",
            chapter=120,
            importance="major",
            description="主角参加宗门大比"
        ),
        TimelineEvent(
            id="E-015",
            type="breakthrough",
            name="突破筑基期",
            chapter=350,
            importance="critical",
            description="主角铸造道基"
        ),
    ]
    return MasterTimeline(
        id="tl-001",
        projectId="proj-001",
        events=events,
        milestones=[],
        phaseTransitions=[]
    )

@pytest.fixture
def sample_story_core():
    """生成示例故事核心"""
    return StoryCore(
        id="sc-001",
        title="仙途漫漫",
        mainConflict="主角寻找失踪的父亲，揭开世界真相",
        protagonist=Protagonist(
            id="char-001",
            name="林凡",
            gender="男",
            initialAge=16,
            initialRealm="凡人"
        ),
        worldView="修仙世界，实力为尊"
    )

@pytest.fixture
def sample_volume_plan():
    """生成示例分卷计划"""
    volumes = [
        Volume(
            id="vol-001",
            volumeNumber=1,
            name="崛起篇·初入仙途",
            chapterRange=[1, 180],
            chapterCount=180,
            theme="初入仙途",
            mainConflict="从凡人到修仙者的转变",
            climaxEvent="E-015",
            resolutionEvent="E-020"
        ),
        Volume(
            id="vol-002",
            volumeNumber=2,
            name="探索篇·走出宗门",
            chapterRange=[181, 360],
            chapterCount=180,
            theme="探索",
            mainConflict="探索更广阔的世界",
            climaxEvent="E-035",
            resolutionEvent="E-040"
        ),
    ]
    return VolumePlan(
        id="vp-001",
        projectId="proj-001",
        volumes=volumes,
        transitions=[],
        metadata=VolumeMetadata(totalVolumes=2, totalChapters=2000)
    )
```

---

## 1.7 测试执行

### 运行测试

```bash
# 运行所有测试
pytest tests/modules/volume/

# 运行单元测试
pytest tests/modules/volume/unit/

# 运行集成测试
pytest tests/modules/volume/integration/

# 运行E2E测试
pytest tests/modules/volume/e2e/ -m e2e

# 运行性能测试
pytest tests/modules/volume/ -m performance

# 生成覆盖率报告
pytest tests/modules/volume/ --cov=src/modules/volume --cov-report=html

# 运行特定测试
pytest tests/modules/volume/unit/test_volume_planner.py::test_generate_volume_plan_success
```

### CI/CD 集成

```yaml
# .github/workflows/test-volume-module.yml
name: Volume Module Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -e .[test]
      - name: Run unit tests
        run: pytest tests/modules/volume/unit/ --cov --cov-report=xml
      - name: Run integration tests
        run: pytest tests/modules/volume/integration/
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

---

## 1.8 测试报告模板

### 测试执行报告

| 项目 | 结果 | 详情 |
|------|------|------|
| 测试日期 | 2024-01-15 | - |
| 测试人员 | QA Team | - |
| 版本 | v1.0.0 | - |
| 单元测试 | ✅ 通过 | 150个测试，147个通过，3个失败 |
| 集成测试 | ✅ 通过 | 30个测试，28个通过，2个失败 |
| E2E测试 | ✅ 通过 | 8个测试全部通过 |
| 性能测试 | ⚠️ 部分通过 | 5个测试，4个通过，1个超时 |
| 代码覆盖率 | 88% | 目标: ≥85% |

### 失败用例分析

| 用例ID | 用例名称 | 失败原因 | 优先级 | 状态 |
|--------|----------|----------|--------|------|
| TC-VP-006 | 角色弧线生成 | LLM超时 | P1 | 待修复 |
| TC-INT-009 | 并发操作 | 数据竞争 | P2 | 待修复 |
| TC-PERF-003 | 大规模分卷 | 超时(135s) | P2 | 优化中 |

---

## 1.9 验收标准

### 功能验收

| 标准 | 验收方式 | 目标 |
|------|----------|------|
| 分卷计划生成 | 手工验证 | 生成的分卷合理可接受 |
| 拆分/合并功能 | 自动化测试 | 100%通过 |
| 平衡度检查 | 自动化测试 | 检测准确率≥95% |
| API响应 | API测试 | 响应时间符合指标 |

### 质量验收

| 指标 | 目标值 | 实际值 | 状态 |
|------|--------|--------|------|
| 代码覆盖率 | ≥85% | 88% | ✅ |
| 单元测试通过率 | ≥95% | 98% | ✅ |
| 集成测试通过率 | ≥90% | 93% | ✅ |
| E2E测试通过率 | 100% | 100% | ✅ |
| 性能达标率 | ≥90% | 80% | ⚠️ |
