# M11 - 伏笔系统 - 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 语言 | Python | 3.11+ | 异步支持 |
| 框架 | FastAPI | 0.109+ | API框架 |
| 数据库 | PostgreSQL | 15+ | JSONB存储 |
| LLM | OpenAI/DeepSeek | - | 伏笔生成与一致性检查 |
| 缓存 | Redis | 7+ | 状态缓存 |

---

## 1.2 目录结构

```
src/modules/foreshadowing/
├── __init__.py                # 模块入口
├── core.py                    # 核心规划器
├── models.py                  # Pydantic数据模型
├── api.py                     # FastAPI路由
├── planner.py                 # 伏笔规划器
├── tracker.py                 # 伏笔追踪器
├── injector.py                # 章节注入器
├── classifier.py              # 伏笔类型分类器
├── allocator.py               # 章节分配器
├── validator.py               # 一致性验证器
├── state_machine.py           # 状态机定义
├── config.py                  # 配置管理
├── prompts.py                 # LLM提示词模板
└── tests/
    ├── __init__.py
    ├── test_planner.py
    ├── test_tracker.py
    └── test_validator.py
```

---

## 1.3 核心类设计

### ForeshadowingPlanner

```python
from typing import Dict, List, Optional
from datetime import datetime
import asyncio

class ForeshadowingPlanner:
    """伏笔规划器核心类

    职责：
    - 分析分卷结构，识别需要铺垫的关键事件
    - 生成伏笔候选列表
    - 为伏笔分配埋设、提示、回收章节
    - 生成伏笔计划
    """

    def __init__(
        self,
        config: ForeshadowingConfig,
        llm_client: LLMClient,
        plan_repo: ForeshadowingPlanRepository,
        classifier: ForeshadowingTypeClassifier,
        allocator: ChapterAllocator
    ):
        self.config = config
        self.llm = llm_client
        self.plan_repo = plan_repo
        self.classifier = classifier
        self.allocator = allocator

    async def generate_plan(
        self,
        volume_plan: VolumePlan,
        master_timeline: MasterTimeline,
        story_core: StoryCore
    ) -> ForeshadowingPlan:
        """生成完整伏笔计划

        Args:
            volume_plan: 分卷计划（M09生成）
            master_timeline: 主时间轴（M08生成）
            story_core: 故事核心（M02生成）

        Returns:
            ForeshadowingPlan: 完整的伏笔计划

        流程：
        1. 分析每卷的核心冲突与转折点
        2. 识别需要铺垫的剧情点
        3. 生成伏笔候选列表
        4. 按优先级筛选伏笔
        5. 分配埋设与回收章节
        6. 插入提示章节（长伏笔）
        7. 生成统计信息
        """
        logger.info(f"开始生成伏笔计划，分卷数: {len(volume_plan.volumes)}")

        foreshadowings = []

        # 遍历每个分卷
        for volume in volume_plan.volumes:
            logger.info(f"处理第{volume.volumeNumber}卷: {volume.name}")

            # 1. 识别本卷的关键事件
            key_events = await self._identify_key_events(
                volume, master_timeline
            )

            # 2. 为每个关键事件生成伏笔候选
            for event in key_events:
                candidates = await self._generate_foreshadowing_candidates(
                    event, story_core, volume, master_timeline
                )

                # 3. 筛选并分配章节
                for candidate in candidates:
                    foreshadowing = await self._allocate_and_validate(
                        candidate, volume, master_timeline
                    )
                    if foreshadowing:
                        foreshadowings.append(foreshadowing)

        # 4. 生成跨卷伏笔（长线伏笔）
        cross_volume_foreshadowings = await self._generate_cross_volume_foreshadowings(
            volume_plan, master_timeline, story_core
        )
        foreshadowings.extend(cross_volume_foreshadowings)

        # 5. 生成统计信息
        statistics = await self._generate_statistics(
            foreshadowings, volume_plan
        )

        plan = ForeshadowingPlan(
            id=self._generate_plan_id(),
            projectId=volume_plan.projectId,
            foreshadowings=foreshadowings,
            statistics=statistics,
            version=1,
            createdAt=datetime.now(),
            updatedAt=datetime.now()
        )

        # 持久化
        await self.plan_repo.create(plan)

        logger.info(
            f"伏笔计划生成完成: {len(foreshadowings)}个伏笔, "
            f"跨卷: {statistics.crossVolumeCount}, "
            f"单卷: {statistics.singleVolumeCount}"
        )

        return plan

    async def _identify_key_events(
        self,
        volume: Volume,
        timeline: MasterTimeline
    ) -> List[TimelineEvent]:
        """识别本卷需要铺垫的关键事件

        标准：
        - 重要性为critical或major
        - 位于分卷高潮位置（后20%）
        - 涉及主角或重要配角
        """
        key_events = []

        for event in timeline.events:
            # 检查是否在分卷范围内
            if not (volume.chapterRange[0] <= event.chapter <= volume.chapterRange[1]):
                continue

            # 检查重要性
            if event.importance not in ['critical', 'major']:
                continue

            # 检查是否为高潮事件
            if event.id == volume.climaxEvent or event.id == volume.resolutionEvent:
                key_events.append(event)
            elif event.importance == 'critical':
                key_events.append(event)

        return sorted(key_events, key=lambda e: e.chapter)

    async def _generate_foreshadowing_candidates(
        self,
        event: TimelineEvent,
        story_core: StoryCore,
        volume: Volume,
        timeline: MasterTimeline
    ) -> List[Dict]:
        """为关键事件生成伏笔候选

        策略：
        1. 分析事件类型和内容
        2. 确定需要铺垫的方面
        3. 生成多个伏笔候选
        4. 评估候选质量
        """
        prompt = self._build_candidate_prompt(
            event, story_core, volume, timeline
        )

        result = await self.llm.complete(prompt)
        candidates = self._parse_candidates(result)

        # 评估并筛选
        qualified_candidates = []
        for candidate in candidates:
            score = await self._evaluate_candidate(candidate, event)
            if score >= self.config.min_candidate_score:
                candidate['score'] = score
                qualified_candidates.append(candidate)

        # 按评分排序，返回前N个
        qualified_candidates.sort(key=lambda x: x['score'], reverse=True)
        return qualified_candidates[:self.config.max_candidates_per_event]

    async def _generate_cross_volume_foreshadowings(
        self,
        volume_plan: VolumePlan,
        timeline: MasterTimeline,
        story_core: StoryCore
    ) -> List[Foreshadowing]:
        """生成跨卷伏笔（长线伏笔）

        策略：
        1. 识别贯穿多卷的核心线索
        2. 在早期分卷埋设
        3. 在后续分卷逐步提示
        4. 在后期分卷回收
        """
        cross_volume_foreshadowings = []

        # 1. 识别长线线索（从故事核心）
        core_threads = await self._identify_core_threads(story_core)

        # 2. 为每个线索生成长线伏笔
        for thread in core_threads:
            # 计算埋设、提示、回收的卷号
            plant_volume = 1  # 第一卷埋设
            resolve_volume = len(volume_plan.volumes)  # 最后一卷回收

            # 提示卷号：在中间均匀分布
            hint_volumes = self._calculate_hint_volumes(
                plant_volume, resolve_volume, self.config.long_hint_count
            )

            # 转换为章节号
            plant_chapter = volume_plan.volumes[plant_volume - 1].chapterRange[0]
            resolve_chapter = volume_plan.volumes[resolve_volume - 1].chapterRange[1]

            hint_chapters = []
            for vol_num in hint_volumes:
                vol = volume_plan.volumes[vol_num - 1]
                # 取该卷中间章节
                hint_chapter = (vol.chapterRange[0] + vol.chapterRange[1]) // 2
                hint_chapters.append(hint_chapter)

            foreshadowing = Foreshadowing(
                id=self._generate_foreshadowing_id(),
                type=ForeshadowingType.PLOT,
                subtype='cross_volume',
                content=thread['description'],
                status=ForeshadowingStatus.PENDING,
                plantedAtChapter=plant_chapter,
                plannedResolveChapter=resolve_chapter,
                hintChapters=hint_chapters,
                priority=Priority.HIGH,
                impact=ForeshadowingImpact.CRITICAL,
                relatedEventId=None,
                constraints={
                    'cross_volume': True,
                    'plant_volume': plant_volume,
                    'resolve_volume': resolve_volume
                },
                version=1,
                createdAt=datetime.now(),
                updatedAt=datetime.now()
            )

            cross_volume_foreshadowings.append(foreshadowing)

        return cross_volume_foreshadowings

    async def _allocate_and_validate(
        self,
        candidate: Dict,
        volume: Volume,
        timeline: MasterTimeline
    ) -> Optional[Foreshadowing]:
        """为伏笔分配章节并验证

        分配策略：
        - 埋设章节：高潮前 50-100 章
        - 回收章节：高潮章节
        - 提示章节：埋设与回收之间均匀分布
        """
        climax_chapter = candidate.get('climax_chapter')
        if not climax_chapter:
            return None

        # 计算埋设章节
        impact = candidate.get('impact', 'minor')
        if impact == 'critical':
            plant_offset = random.randint(100, 200)
        elif impact == 'major':
            plant_offset = random.randint(50, 100)
        else:
            plant_offset = random.randint(20, 50)

        plant_chapter = climax_chapter - plant_offset

        # 确保在分卷范围内
        if plant_chapter < volume.chapterRange[0]:
            plant_chapter = volume.chapterRange[0]

        # 计算提示章节
        hint_chapters = []
        if plant_offset > 50:
            hints_count = min(plant_offset // 50, self.config.max_hints_per_foreshadowing)
            for i in range(1, hints_count + 1):
                hint_chapter = plant_chapter + i * (plant_offset // (hints_count + 1))
                if hint_chapter < climax_chapter:
                    hint_chapters.append(hint_chapter)

        # 创建伏笔
        foreshadowing = Foreshadowing(
            id=self._generate_foreshadowing_id(),
            type=self._map_type(candidate.get('type')),
            content=candidate.get('content'),
            status=ForeshadowingStatus.PENDING,
            plantedAtChapter=plant_chapter,
            plannedResolveChapter=climax_chapter,
            hintChapters=hint_chapters,
            priority=self._map_priority(candidate.get('priority')),
            impact=self._map_impact(impact),
            relatedEventId=candidate.get('event_id'),
            constraints=candidate.get('constraints'),
            version=1,
            createdAt=datetime.now(),
            updatedAt=datetime.now()
        )

        return foreshadowing

    def _build_candidate_prompt(
        self,
        event: TimelineEvent,
        story_core: StoryCore,
        volume: Volume,
        timeline: MasterTimeline
    ) -> str:
        """构建伏笔候选生成提示词"""
        return f"""你是小说创作专家，负责为关键事件设计伏笔。

【故事背景】
书名：{story_core.title}
核心冲突：{story_core.mainConflict}
主角：{story_core.protagonist.name}（{story_core.protagonist.initialRealm}）

【分卷信息】
第{volume.volumeNumber}卷：{volume.name}
主题：{volume.theme}
主要冲突：{volume.mainConflict}
章节范围：{volume.chapterRange[0]}-{volume.chapterRange[1]}

【关键事件】
事件名：{event.name}
类型：{event.type}
重要性：{event.importance}
章节：{event.chapter}
描述：{event.description}

【任务】
为这个关键事件设计2-3个伏笔。伏笔应该：
1. 在事件发生前埋下线索
2. 读者初看不会注意，回看会发现巧妙
3. 与故事核心或本卷主题相关
4. 类型多样化（物品、对话、场景、行为等）

请为每个伏笔提供：
- type: 伏笔类型（plot/character/world/item）
- content: 伏笔内容描述（50-100字）
- priority: 优先级（high/medium/low）
- impact: 影响力（critical/major/minor）
- constraints: 约束条件（可选）

请以JSON格式返回：
```json
{{
  "foreshadowings": [
    {{
      "type": "item",
      "content": "在主角获得神秘玉佩时，玉佩内侧有一行小字'得此佩者，当承天命'，但主角并未注意到",
      "priority": "high",
      "impact": "critical",
      "constraints": {{
        "requires_chapter": 50
      }}
    }}
  ]
}}
```
"""

    async def _evaluate_candidate(
        self,
        candidate: Dict,
        event: TimelineEvent
    ) -> float:
        """评估伏笔候选质量

        评分维度：
        - 相关性（0.3）：与事件/故事的相关程度
        - 巧妙性（0.3）：设计是否巧妙自然
        - 可回收性（0.2）：是否便于后续回收
        - 新颖性（0.2）：是否避免俗套
        """
        prompt = f"""请评估以下伏笔设计的质量（0-1分）。

事件：{event.name}
事件描述：{event.description}

伏笔内容：{candidate.get('content')}

请从以下维度评分（每项0-1）：
1. 相关性：与事件/故事的相关程度
2. 巧妙性：设计是否巧妙自然
3. 可回收性：是否便于后续回收
4. 新颖性：是否避免俗套

请以JSON格式返回：
```json
{{
  "relevance": 0.8,
  "cleverness": 0.7,
  "recoverability": 0.9,
  "novelty": 0.6
}}
```
"""

        result = await self.llm.complete(prompt)

        try:
            scores = json.loads(result)
            return (
                scores.get('relevance', 0) * 0.3 +
                scores.get('cleverness', 0) * 0.3 +
                scores.get('recoverability', 0) * 0.2 +
                scores.get('novelty', 0) * 0.2
            )
        except:
            return 0.5  # 默认分数
```

---

### ForeshadowingTracker

```python
class ForeshadowingTracker:
    """伏笔状态追踪器

    职责：
    - 追踪伏笔的状态变化
    - 提供状态查询接口
    - 检测过期/遗漏伏笔
    """

    def __init__(
        self,
        foreshadowing_repo: ForeshadowingRepository,
        state_machine: ForeshadowingStateMachine,
        config: ForeshadowingConfig
    ):
        self.repo = foreshadowing_repo
        self.state_machine = state_machine
        self.config = config

    async def update_state(
        self,
        foreshadowing_id: str,
        new_status: ForeshadowingStatus,
        chapter_number: int,
        actual_chapter: Optional[int] = None
    ) -> Foreshadowing:
        """更新伏笔状态

        Args:
            foreshadowing_id: 伏笔ID
            new_status: 新状态
            chapter_number: 当前章节号
            actual_chapter: 实际执行章节（可选）

        Returns:
            Foreshadowing: 更新后的伏笔

        Raises:
            InvalidStateTransitionError: 非法状态流转
        """
        # 获取伏笔
        foreshadowing = await self.repo.get(foreshadowing_id)
        if not foreshadowing:
            raise ForeshadowingNotFoundError(f"伏笔不存在: {foreshadowing_id}")

        # 验证状态流转
        if not self.state_machine.can_transition(
            foreshadowing.status,
            new_status
        ):
            raise InvalidStateTransitionError(
                f"非法状态流转: {foreshadowing.status} -> {new_status}"
            )

        # 更新状态
        old_status = foreshadowing.status
        foreshadowing.status = new_status
        foreshadowing.updatedAt = datetime.now()

        # 更新实际章节
        if new_status == ForeshadowingStatus.PLANTED:
            foreshadowing.actualPlantChapter = actual_chapter or chapter_number
        elif new_status == ForeshadowingStatus.RESOLVED:
            foreshadowing.actualResolveChapter = actual_chapter or chapter_number
        elif new_status == ForeshadowingStatus.HINTED:
            if not foreshadowing.actualHintChapters:
                foreshadowing.actualHintChapters = []
            foreshadowing.actualHintChapters.append(actual_chapter or chapter_number)

        # 持久化
        await self.repo.update(foreshadowing)

        logger.info(
            f"伏笔状态更新: {foreshadowing_id}, {old_status} -> {new_status}",
            extra={"foreshadowing_id": foreshadowing_id, "new_status": new_status}
        )

        return foreshadowing

    async def get_pending_for_chapter(
        self,
        project_id: str,
        chapter_number: int
    ) -> List[ForeshadowingInstruction]:
        """获取指定章节需要执行的伏笔操作

        Args:
            project_id: 项目ID
            chapter_number: 章节号

        Returns:
            List[ForeshadowingInstruction]: 伏笔指令列表
        """
        # 查询计划在该章节操作的伏笔
        foreshadowings = await self.repo.get_by_chapter(
            project_id, chapter_number
        )

        instructions = []
        for fs in foreshadowings:
            # 确定需要执行的操作
            action = None
            if fs.plantedAtChapter == chapter_number and fs.status == ForeshadowingStatus.PENDING:
                action = ForeshadowingAction.PLANT
            elif fs.plannedResolveChapter == chapter_number and fs.status in [
                ForeshadowingStatus.PLANTED, ForeshadowingStatus.HINTED
            ]:
                action = ForeshadowingAction.RESOLVE
            elif chapter_number in (fs.hintChapters or []):
                if fs.status == ForeshadowingStatus.PLANTED:
                    action = ForeshadowingAction.HINT

            if action:
                instructions.append(ForeshadowingInstruction(
                    foreshadowingId=fs.id,
                    action=action,
                    chapterNumber=chapter_number,
                    description=fs.content,
                    priority=fs.priority,
                    impact=fs.impact,
                    type=fs.type,
                    constraints=fs.constraints or {}
                ))

        # 按优先级和影响力排序
        instructions.sort(key=lambda x: (
            -self._priority_value(x.priority),
            -self._impact_value(x.impact)
        ))

        return instructions

    async def check_overdue(
        self,
        project_id: str,
        current_chapter: int
    ) -> List[Foreshadowing]:
        """检查过期或遗漏的伏笔

        过期条件：
        - 计划回收章节已过，状态未为resolved
        - 计划埋设章节已过，状态仍为pending

        Returns:
            List[Foreshadowing]: 过期伏笔列表
        """
        overdue = []

        foreshadowings = await self.repo.get_all(project_id)

        for fs in foreshadowings:
            # 检查过期埋设
            if (fs.status == ForeshadowingStatus.PENDING and
                fs.plantedAtChapter < current_chapter):
                overdue.append(fs)
                logger.warning(
                    f"伏笔未埋设: {fs.id}, 计划章节: {fs.plantedAtChapter}, "
                    f"当前章节: {current_chapter}"
                )

            # 检查过期回收
            elif (fs.status != ForeshadowingStatus.RESOLVED and
                  fs.plannedResolveChapter < current_chapter):
                overdue.append(fs)
                logger.warning(
                    f"伏笔未回收: {fs.id}, 计划章节: {fs.plannedResolveChapter}, "
                    f"当前章节: {current_chapter}"
                )

        return overdue

    def _priority_value(self, priority: Priority) -> int:
        return {'high': 3, 'medium': 2, 'low': 1}.get(priority.value, 0)

    def _impact_value(self, impact: ForeshadowingImpact) -> int:
        return {'critical': 3, 'major': 2, 'minor': 1}.get(impact.value, 0)
```

---

### ForeshadowingInjector

```python
class ForeshadowingInjector:
    """伏笔注入器

    职责：
    - 生成章节伏笔注入指令
    - 为LLM生成器提供伏笔指导
    """

    def __init__(
        self,
        tracker: ForeshadowingTracker,
        template_renderer: TemplateRenderer
    ):
        self.tracker = tracker
        self.renderer = template_renderer

    async def generate_injection_prompt(
        self,
        project_id: str,
        chapter_number: int,
        chapter_context: ChapterContext
    ) -> str:
        """生成章节生成时的伏笔注入提示

        Args:
            project_id: 项目ID
            chapter_number: 章节号
            chapter_context: 章节上下文

        Returns:
            str: 注入提示文本
        """
        # 获取该章节的伏笔指令
        instructions = await self.tracker.get_pending_for_chapter(
            project_id, chapter_number
        )

        if not instructions:
            return ""

        # 生成注入提示
        prompt_parts = [
            f"## 伏笔要求（第{chapter_number}章）\n\n"
        ]

        for inst in instructions:
            prompt_parts.append(f"### {inst.action.value.upper()}: {inst.type.value}\n")
            prompt_parts.append(f"**优先级**: {inst.priority.value}\n")
            prompt_parts.append(f"**内容**: {inst.description}\n")

            if inst.constraints:
                prompt_parts.append(f"**约束**:\n")
                for key, value in inst.constraints.items():
                    prompt_parts.append(f"- {key}: {value}\n")

            # 生成示例
            example = self._generate_injection_example(inst)
            prompt_parts.append(f"**示例**:\n{example}\n")

            prompt_parts.append("---\n\n")

        return "".join(prompt_parts)

    def _generate_injection_example(
        self,
        instruction: ForeshadowingInstruction
    ) -> str:
        """生成伏笔注入示例"""
        if instruction.action == ForeshadowingAction.PLANT:
            return f"""
在描写{instruction.description}时，采用以下方式：
- 轻描淡写，作为背景细节提及
- 让读者容易忽略，但回看时会发现
- 避免直接指出其重要性

示例：
"林凡在古修洞中发现了一枚残破的玉佩，上面刻着模糊的花纹，便随手收了起来。"
"""

        elif instruction.action == ForeshadowingAction.HINT:
            return f"""
在后续章节中，隐晦地提及或暗示：
- 通过其他角色或事件侧面提及
- 使用隐喻或象征
- 不要完全揭示真相

示例：
"林凡翻看储物袋时，那枚玉佩泛起一丝微弱的光芒，随即又暗淡下去。"
"""

        elif instruction.action == ForeshadowingAction.RESOLVE:
            return f"""
在高潮章节，揭示伏笔真相：
- 让读者恍然大悟
- 解释之前的种种线索
- 推动剧情发展

示例：
"玉佩突然爆发出耀眼的光芒，一道威严的声音响起：'天命传承者，终于到来！'"
"""

        return ""
```

---

### ForeshadowingValidator

```python
class ForeshadowingValidator:
    """伏笔一致性验证器

    职责：
    - 验证伏笔回收与原设定的一致性
    - 检测伏笔冲突
    - 提供一致性报告
    """

    def __init__(
        self,
        llm_client: LLMClient,
        config: ForeshadowingConfig
    ):
        self.llm = llm_client
        self.config = config

    async def validate_resolution(
        self,
        foreshadowing: Foreshadowing,
        resolution_content: str
    ) -> ConsistencyReport:
        """验证伏笔回收的一致性

        Args:
            foreshadowing: 伏笔对象
            resolution_content: 回收时的章节内容

        Returns:
            ConsistencyReport: 一致性报告

        评分维度：
        - 内容一致性（0.4）：回收内容与伏笔的匹配程度
        - 逻辑合理性（0.3）：回收是否合乎逻辑
        - 读者满足感（0.3）：能否给读者带来满足感
        """
        prompt = f"""请验证以下伏笔回收的一致性。

【伏笔信息】
类型：{foreshadowing.type.value}
内容：{foreshadowing.content}
埋设章节：{foreshadowing.plantedAtChapter}

【回收内容】
{resolution_content[:2000]}

请评估：
1. 内容一致性：回收内容是否与伏笔匹配（0-1）
2. 逻辑合理性：回收是否符合故事逻辑（0-1）
3. 读者满足感：能否给读者带来满足感（0-1）

请以JSON格式返回：
```json
{{
  "content_consistency": 0.9,
  "logical_consistency": 0.8,
  "reader_satisfaction": 0.85,
  "issues": [],
  "suggestions": []
}}
```
"""

        result = await self.llm.complete(prompt)

        try:
            data = json.loads(result)

            overall_score = (
                data.get('content_consistency', 0) * 0.4 +
                data.get('logical_consistency', 0) * 0.3 +
                data.get('reader_satisfaction', 0) * 0.3
            )

            return ConsistencyReport(
                foreshadowingId=foreshadowing.id,
                overallScore=overall_score,
                contentConsistency=data.get('content_consistency', 0),
                logicalConsistency=data.get('logical_consistency', 0),
                readerSatisfaction=data.get('reader_satisfaction', 0),
                issues=data.get('issues', []),
                suggestions=data.get('suggestions', []),
                isConsistent=overall_score >= self.config.consistency_threshold,
                validatedAt=datetime.now()
            )
        except:
            return ConsistencyReport(
                foreshadowingId=foreshadowing.id,
                overallScore=0.5,
                isConsistent=False,
                validatedAt=datetime.now()
            )
```

---

### ForeshadowingStateMachine

```python
class ForeshadowingStateMachine:
    """伏笔状态机

    状态流转：
    pending -> planted -> [hinted] -> resolved
                  -> abandoned
              -> expired
    """

    TRANSITIONS = {
        ForeshadowingStatus.PENDING: [
            ForeshadowingStatus.PLANTED,
            ForeshadowingStatus.ABANDONED
        ],
        ForeshadowingStatus.PLANTED: [
            ForeshadowingStatus.HINTED,
            ForeshadowingStatus.RESOLVED,
            ForeshadowingStatus.EXPIRED
        ],
        ForeshadowingStatus.HINTED: [
            ForeshadowingStatus.HINTED,
            ForeshadowingStatus.RESOLVED,
            ForeshadowingStatus.EXPIRED
        ],
        ForeshadowingStatus.RESOLVED: [],  # 终态
        ForeshadowingStatus.EXPIRED: [
            ForeshadowingStatus.ABANDONED
        ],
        ForeshadowingStatus.ABANDONED: []  # 终态
    }

    def can_transition(
        self,
        from_status: ForeshadowingStatus,
        to_status: ForeshadowingStatus
    ) -> bool:
        """检查状态流转是否合法"""
        return to_status in self.TRANSITIONS.get(from_status, [])

    def get_next_states(
        self,
        current_status: ForeshadowingStatus
    ) -> List[ForeshadowingStatus]:
        """获取可能的下一状态"""
        return self.TRANSITIONS.get(current_status, [])

    def get_valid_transition_path(
        self,
        from_status: ForeshadowingStatus,
        to_status: ForeshadowingStatus
    ) -> Optional[List[ForeshadowingStatus]]:
        """获取从from_status到to_status的有效路径"""
        if from_status == to_status:
            return [from_status]

        from_status_to_next = self.TRANSITIONS
        if to_status in from_status_to_next.get(from_status, []):
            return [from_status, to_status]

        # BFS查找路径
        queue = [(from_status, [from_status])]
        visited = {from_status}

        while queue:
            current, path = queue.pop(0)

            for next_status in from_status_to_next.get(current, []):
                if next_status == to_status:
                    return path + [next_status]

                if next_status not in visited:
                    visited.add(next_status)
                    queue.append((next_status, path + [next_status]))

        return None
```

---

## 1.4 关键算法

### 算法1：跨卷伏笔生成

**描述**：生成贯穿多个分卷的长线伏笔

**步骤**：
1. 识别故事核心线索（如主角身世、世界真相）
2. 确定线索的揭露时间线
3. 在早期分卷埋设
4. 在中期分卷逐步提示
5. 在后期分卷完全揭露

**复杂度**：O(n)，n为分卷数

### 算法2：伏笔章节分配优化

**描述**：优化伏笔的章节分配，避免冲突

**步骤**：
1. 收集所有伏笔的章节需求
2. 检测章节冲突（单章伏笔过多）
3. 调整伏笔优先级，延迟低优先级伏笔
4. 重新分配章节

**复杂度**：O(n²)，n为伏笔数量

### 算法3：一致性验证

**描述**：验证伏笔回收与设定的一致性

**步骤**：
1. 提取伏笔原始内容
2. 提取回收时章节内容
3. LLM评估一致性
4. 生成改进建议

**复杂度**：O(1)，单次LLM调用

---

## 1.5 配置说明

```python
class ForeshadowingConfig(BaseModel):
    """伏笔系统配置"""

    # 规划配置
    foreshadowings_per_volume: int = 8
    long_foreshadowing_ratio: float = 0.3
    max_candidates_per_event: int = 5
    min_candidate_score: float = 0.6

    # 章节分配配置
    max_hints_per_foreshadowing: int = 5
    long_hint_count: int = 3

    # 注入配置
    max_foreshadowings_per_chapter: int = 3

    # 验证配置
    consistency_check_model: str = "gpt-4o-mini"
    consistency_threshold: float = 0.7

    # 状态配置
    overdue_check_enabled: bool = True
    auto_adjust_chapters: bool = False
```

---

## 1.6 错误处理

```python
class ForeshadowingError(Exception):
    """伏笔系统错误基类"""
    pass

class InvalidStateTransitionError(ForeshadowingError):
    """非法状态流转"""
    pass

class ForeshadowingNotFoundError(ForeshadowingError):
    """伏笔不存在"""
    pass

class PlanGenerationError(ForeshadowingError):
    """规划生成失败"""
    pass

class ConsistencyCheckError(ForeshadowingError):
    """一致性检查失败"""
    pass
```

---

## 1.7 性能优化

| 优化项 | 方法 | 效果 |
|--------|------|------|
| 章节查询 | 按章节索引预加载 | 降低查询延迟 |
| 批量状态更新 | 批量处理状态变更 | 提升吞吐量 |
| 伏笔缓存 | 缓存章节伏笔指令 | 减少重复计算 |
| 候选评估 | 并行评估多个候选 | 加速规划生成 |
