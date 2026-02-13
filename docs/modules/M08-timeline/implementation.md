# 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 语言 | Python | 3.11+ | 类型注解、async/await |
| 框架 | FastAPI | 0.109+ | 高性能异步框架 |
| 数据库 | PostgreSQL | 15+ | JSONB 存储时间轴结构 |
| LLM | OpenAI/DeepSeek | - | 用于事件生成与排序 |
| 依赖注入 | dependency-injector | 4.41+ | 控制反转容器 |
| 验证 | pydantic | 2.5+ | 数据验证 |

---

## 1.2 目录结构

```
src/modules/timeline/
├── __init__.py           # 模块入口，导出核心类
├── core.py               # TimelineGenerator 核心逻辑
├── models.py             # 数据模型（Pydantic）
├── api.py                # FastAPI 路由定义
├── state_machine.py      # 事件状态机
├── config.py             # 配置管理
├── validators.py         # 业务验证器
├── services/
│   ├── event_generator.py    # 事件生成服务
│   ├── event_sorter.py       # 事件排序服务
│   ├── milestone_marker.py   # 里程碑标注服务
│   └── consistency_checker.py # 一致性检查服务
├── repositories/
│   ├── timeline_repo.py   # 时间轴仓储
│   └── event_repo.py      # 事件仓储
├── prompts/
│   ├── generate_events.txt # 事件生成提示词
│   └── sort_events.txt     # 事件排序提示词
└── tests/
    ├── __init__.py
    ├── test_core.py
    ├── test_event_generator.py
    ├── test_event_sorter.py
    └── test_api.py
```

---

## 1.3 核心类设计

### TimelineGenerator

```python
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import uuid4
import asyncio
from langchain.schema import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

class TimelineGenerator:
    """主线时间轴生成器

    职责：
    1. 根据故事核心生成关键事件列表
    2. 按时间顺序排列事件
    3. 标注里程碑节点
    4. 验证与设定的一致性
    """

    def __init__(
        self,
        config: TimelineConfig,
        llm: ChatOpenAI,
        event_repo: EventRepository,
        timeline_repo: TimelineRepository
    ):
        self.config = config
        self.llm = llm
        self.event_repo = event_repo
        self.timeline_repo = timeline_repo
        self.event_generator = EventGenerator(config, llm)
        self.event_sorter = EventSorter(config)
        self.milestone_marker = MilestoneMarker(config)
        self.consistency_checker = ConsistencyChecker(config)

    async def generate_timeline(
        self,
        input_data: TimelineInput
    ) -> MasterTimeline:
        """生成主线时间轴

        流程：
        1. 分析故事核心，提取关键冲突节点
        2. 生成初始事件列表（按修炼阶段）
        3. 填充过渡事件，连接关键节点
        4. 按章节分配事件
        5. 标注里程碑
        6. 验证一致性
        7. 生成阶段划分

        Args:
            input_data: 时间轴生成输入

        Returns:
            MasterTimeline: 完整的主线时间轴
        """
        # 1. 分析故事核心，确定关键冲突
        key_conflicts = await self._analyze_key_conflicts(
            input_data.storyCore,
            input_data.cultivationSystem
        )

        # 2. 生成关键事件
        critical_events = await self.event_generator.generate_critical_events(
            key_conflicts=key_conflicts,
            story_core=input_data.storyCore,
            cultivation_system=input_data.cultivationSystem,
            factions=input_data.factions,
            total_chapters=input_data.totalChapters
        )

        # 3. 填充过渡事件
        all_events = await self._fill_transition_events(
            critical_events,
            input_data.totalChapters
        )

        # 4. 按章节分配事件
        sorted_events = await self.event_sorter.sort_events_by_chapter(
            all_events,
            input_data.totalChapters
        )

        # 5. 标注里程碑
        milestones = await self.milestone_marker.mark_milestones(
            sorted_events,
            input_data.cultivationSystem
        )

        # 6. 验证一致性
        validation_result = await self.consistency_checker.validate(
            events=sorted_events,
            milestones=milestones,
            cultivation_system=input_data.cultivationSystem,
            story_core=input_data.storyCore
        )

        if not validation_result.is_valid:
            # 自动修复或报告错误
            if validation_result.can_auto_fix:
                sorted_events = await self._fix_timeline_issues(
                    sorted_events,
                    validation_result.issues
                )
            else:
                raise TimelineValidationError(
                    f"时间轴验证失败: {validation_result.issues}"
                )

        # 7. 生成阶段划分
        phase_transitions = await self._generate_phase_transitions(
            sorted_events,
            milestones,
            input_data.totalChapters
        )

        # 8. 构建最终时间轴
        timeline = MasterTimeline(
            id=str(uuid4()),
            projectId=input_data.projectId,
            events=sorted_events,
            milestones=milestones,
            phaseTransitions=phase_transitions,
            metadata=TimelineMetadata(
                totalEvents=len(sorted_events),
                chapterRange=(1, input_data.totalChapters),
                estimatedChapters=input_data.totalChapters,
                generatedAt=datetime.now().isoformat()
            ),
            version=1,
            createdAt=datetime.now().isoformat(),
            updatedAt=datetime.now().isoformat()
        )

        # 持久化
        await self.timeline_repo.save(timeline)
        for event in sorted_events:
            await self.event_repo.save(event)

        return timeline

    async def _analyze_key_conflicts(
        self,
        story_core: StoryCore,
        cultivation_system: CultivationSystem
    ) -> List[KeyConflict]:
        """分析关键冲突点

        从故事核心中提取：
        1. 主角成长路径上的冲突
        2. 与反派的对抗节点
        3. 世界真相揭露节点
        """
        prompt = self._build_conflict_analysis_prompt(story_core, cultivation_system)
        result = await self.llm.ainvoke([
            SystemMessage(content="你是修仙小说剧情分析专家。"),
            HumanMessage(content=prompt)
        ])
        return self._parse_conflicts(result.content)

    async def _fill_transition_events(
        self,
        critical_events: List[TimelineEvent],
        total_chapters: int
    ) -> List[TimelineEvent]:
        """填充过渡事件

        在关键事件之间插入过渡事件：
        1. 修炼积累事件
        2. 资源获取事件
        3. 人际关系发展事件
        """
        all_events = []
        critical_events_sorted = sorted(critical_events, key=lambda e: e.approximateChapter)

        for i, event in enumerate(critical_events_sorted):
            all_events.append(event)

            # 计算到下一事件的距离
            if i < len(critical_events_sorted) - 1:
                next_event = critical_events_sorted[i + 1]
                distance = next_event.approximateChapter - event.approximateChapter

                # 如果距离大于50章，插入过渡事件
                if distance > 50:
                    transition_events = await self.event_generator.generate_transition_events(
                        from_event=event,
                        to_event=next_event,
                        available_chapters=distance
                    )
                    all_events.extend(transition_events)

        return all_events

    async def _generate_phase_transitions(
        self,
        events: List[TimelineEvent],
        milestones: List[Milestone],
        total_chapters: int
    ) -> List[PhaseTransition]:
        """生成阶段划分

        根据里程碑和修炼阶段划分故事阶段：
        1. 凡人阶段
        2. 练气阶段
        3. 筑基阶段
        4. 金丹阶段
        5. 元婴阶段
        ...
        """
        transitions = []

        # 按境界划分阶段
        realm_groups = self._group_events_by_realm(events)

        for i, (realm, realm_events) in enumerate(realm_groups.items()):
            if i > 0:
                prev_realm = list(realm_groups.keys())[i - 1]
                transition = PhaseTransition(
                    id=str(uuid4()),
                    fromPhase=prev_realm,
                    toPhase=realm,
                    chapter=realm_events[0].chapter,
                    triggerEvent=realm_events[0].id,
                    description=f"主角突破至{realm}",
                    createdAt=datetime.now().isoformat()
                )
                transitions.append(transition)

        return transitions

    async def _fix_timeline_issues(
        self,
        events: List[TimelineEvent],
        issues: List[TimelineIssue]
    ) -> List[TimelineEvent]:
        """修复时间轴问题

        处理常见问题：
        1. 事件重叠 -> 调整章节
        2. 因果倒置 -> 重新排序
        3. 密度过高 -> 合并事件
        """
        fixed_events = events.copy()

        for issue in issues:
            if issue.type == "overlap":
                fixed_events = self._resolve_overlap(fixed_events, issue)
            elif issue.type == "causality_inversion":
                fixed_events = self._resolve_causality(fixed_events, issue)
            elif issue.type == "high_density":
                fixed_events = self._reduce_density(fixed_events, issue)

        return fixed_events
```

### EventGenerator

```python
class EventGenerator:
    """事件生成器

    职责：
    1. 根据冲突点生成关键事件
    2. 生成过渡事件
    3. 确保事件类型多样性
    """

    EVENT_TEMPLATES = {
        "breakthrough": [
            "主角在{location}突破至{realm}",
            "主角获得{resource}，助其突破{realm}"
        ],
        "battle": [
            "主角在{location}与{enemy}展开激战",
            "主角遭遇{faction}伏击"
        ],
        "discovery": [
            "主角发现{secret}",
            "主角获得{artifact}"
        ],
        "relationship": [
            "主角结识{character}",
            "主角与{character}关系{change}"
        ]
    }

    async def generate_critical_events(
        self,
        key_conflicts: List[KeyConflict],
        story_core: StoryCore,
        cultivation_system: CultivationSystem,
        factions: List[Faction],
        total_chapters: int
    ) -> List[TimelineEvent]:
        """生成关键事件

        为每个冲突生成对应的剧情事件
        """
        events = []
        chapters_per_realm = total_chapters // len(cultivation_system.realms)

        for i, realm in enumerate(cultivation_system.realms):
            realm_start = i * chapters_per_realm + 1
            realm_end = (i + 1) * chapters_per_realm

            # 境界突破事件
            breakthrough_event = TimelineEvent(
                id=self._generate_event_id("E", i),
                type="breakthrough",
                name=f"突破{realm.name}",
                description=f"主角在修炼中突破至{realm.name}",
                chapter=realm_end,
                approximateChapter=realm_end,
                importance="critical",
                impact=["protagonist"],
                status="planned",
                createdAt=datetime.now().isoformat(),
                updatedAt=datetime.now().isoformat()
            )
            events.append(breakthrough_event)

            # 为每个冲突生成事件
            for conflict in key_conflicts:
                if self._should_happen_in_realm(conflict, realm, i, len(cultivation_system.realms)):
                    conflict_event = await self._generate_conflict_event(
                        conflict,
                        realm,
                        realm_start,
                        realm_end,
                        factions
                    )
                    if conflict_event:
                        events.append(conflict_event)

        return events

    async def generate_transition_events(
        self,
        from_event: TimelineEvent,
        to_event: TimelineEvent,
        available_chapters: int
    ) -> List[TimelineEvent]:
        """生成过渡事件

        在两个关键事件之间生成过渡事件
        """
        transition_events = []
        num_transitions = min(available_chapters // 30, 3)  # 每30章最多一个过渡事件

        for i in range(num_transitions):
            chapter_offset = (i + 1) * (available_chapters // (num_transitions + 1))
            target_chapter = from_event.chapter + chapter_offset

            # 根据事件类型生成过渡
            if to_event.type == "breakthrough":
                transition = TimelineEvent(
                    id=self._generate_event_id("T", i),
                    type="discovery",
                    name=f"获取突破资源",
                    description=f"主角为突破做准备，获取相关资源",
                    chapter=target_chapter,
                    approximateChapter=target_chapter,
                    importance="minor",
                    impact=["protagonist"],
                    status="planned",
                    createdAt=datetime.now().isoformat(),
                    updatedAt=datetime.now().isoformat()
                )
            else:
                transition = await self._generate_contextual_transition(
                    from_event,
                    to_event,
                    target_chapter
                )

            transition_events.append(transition)

        return transition_events
```

### EventSorter

```python
class EventSorter:
    """事件排序器

    职责：
    1. 按时间顺序排列事件
    2. 处理事件依赖关系
    3. 调整事件密度
    """

    async def sort_events_by_chapter(
        self,
        events: List[TimelineEvent],
        total_chapters: int
    ) -> List[TimelineEvent]:
        """按章节排序事件

        步骤：
        1. 拓扑排序处理依赖
        2. 分配具体章节号
        3. 调整密度
        """
        # 1. 拓扑排序
        sorted_events = self._topological_sort(events)

        # 2. 分配章节号
        allocated_events = self._allocate_chapters(sorted_events, total_chapters)

        # 3. 调整密度
        balanced_events = self._balance_density(allocated_events, total_chapters)

        return balanced_events

    def _topological_sort(
        self,
        events: List[TimelineEvent]
    ) -> List[TimelineEvent]:
        """拓扑排序处理依赖关系"""
        # 构建依赖图
        graph = {event.id: [] for event in events}
        in_degree = {event.id: 0 for event in events}

        for event in events:
            if event.prerequisites:
                for prereq_id in event.prerequisites:
                    graph[prereq_id].append(event.id)
                    in_degree[event.id] += 1

        # Kahn 算法
        queue = [eid for eid, degree in in_degree.items() if degree == 0]
        result = []

        while queue:
            current_id = queue.pop(0)
            current_event = next(e for e in events if e.id == current_id)
            result.append(current_event)

            for neighbor_id in graph[current_id]:
                in_degree[neighbor_id] -= 1
                if in_degree[neighbor_id] == 0:
                    queue.append(neighbor_id)

        if len(result) != len(events):
            raise TimelineValidationError("存在循环依赖")

        return result

    def _allocate_chapters(
        self,
        events: List[TimelineEvent],
        total_chapters: int
    ) -> List[TimelineEvent]:
        """为事件分配具体章节号"""
        allocated = []

        for event in events:
            # 如果是估算章节，转换为精确章节
            if hasattr(event, 'approximateChapter') and event.approximateChapter:
                event.chapter = event.approximateChapter
            # 否则根据序号分配
            elif not hasattr(event, 'chapter') or event.chapter is None:
                # 基于事件序号和重要性分配
                base_chapter = (len(allocated) * total_chapters) // len(events)
                event.chapter = base_chapter

            allocated.append(event)

        return allocated

    def _balance_density(
        self,
        events: List[TimelineEvent],
        total_chapters: int
    ) -> List[TimelineEvent]:
        """平衡事件密度

        确保：
        - 每章最多1个主要事件
        - 每100章约15个事件
        - 避免长时间空白
        """
        target_events = (total_chapters // 100) * 15

        if len(events) > target_events * 1.5:
            # 合并次要事件
            return self._merge_minor_events(events)
        elif len(events) < target_events * 0.5:
            # 插入过渡事件（由调用者处理）
            return events
        else:
            return events
```

### MilestoneMarker

```python
class MilestoneMarker:
    """里程碑标注器

    职责：
    1. 识别境界突破里程碑
    2. 识别剧情转折里程碑
    3. 标注高潮和结局
    """

    MILESTONE_TYPES = {
        "realm_breakthrough": "境界突破",
        "plot_twist": "剧情转折",
        "climax": "高潮",
        "resolution": "结局"
    }

    async def mark_milestones(
        self,
        events: List[TimelineEvent],
        cultivation_system: CultivationSystem
    ) -> List[Milestone]:
        """标注里程碑

        从事件中提取里程碑：
        1. 所有关键境界突破事件
        2. 重要的剧情转折
        3. 高潮事件
        """
        milestones = []

        for event in events:
            if event.importance == "critical":
                if event.type == "breakthrough":
                    milestone = Milestone(
                        id=str(uuid4()),
                        name=f"突破{event.description}",
                        chapter=event.chapter,
                        type="realm_breakthrough",
                        description=event.description,
                        achieved=False,
                        createdAt=datetime.now().isoformat()
                    )
                    milestones.append(milestone)

                elif event.type in ["battle", "discovery"]:
                    # 判断是否为重要转折
                    if self._is_plot_twist(event):
                        milestone = Milestone(
                            id=str(uuid4()),
                            name=event.name,
                            chapter=event.chapter,
                            type="plot_twist",
                            description=event.description,
                            achieved=False,
                            createdAt=datetime.now().isoformat()
                        )
                        milestones.append(milestone)

        return sorted(milestones, key=lambda m: m.chapter)
```

### ConsistencyChecker

```python
class ConsistencyChecker:
    """一致性检查器

    职责：
    1. 检查时间因果一致性
    2. 检查境界合理性
    3. 检查事件密度
    """

    async def validate(
        self,
        events: List[TimelineEvent],
        milestones: List[Milestone],
        cultivation_system: CultivationSystem,
        story_core: StoryCore
    ) -> ValidationResult:
        """验证时间轴一致性"""
        issues = []

        # 1. 检查时间因果
        causality_issues = self._check_causality(events)
        issues.extend(causality_issues)

        # 2. 检查境界顺序
        realm_issues = self._check_realm_sequence(events, cultivation_system)
        issues.extend(realm_issues)

        # 3. 检查事件密度
        density_issues = self._check_event_density(events)
        issues.extend(density_issues)

        is_valid = len(issues) == 0
        can_auto_fix = all(issue.autoFixable for issue in issues)

        return ValidationResult(
            isValid=is_valid,
            issues=issues,
            canAutoFix=can_auto_fix
        )

    def _check_causality(self, events: List[TimelineEvent]) -> List[TimelineIssue]:
        """检查因果一致性"""
        issues = []
        event_map = {e.id: e for e in events}

        for event in events:
            if event.prerequisites:
                for prereq_id in event.prerequisites:
                    if prereq_id not in event_map:
                        continue
                    prereq_event = event_map[prereq_id]

                    if prereq_event.chapter >= event.chapter:
                        issues.append(TimelineIssue(
                            type="causality_inversion",
                            description=f"事件 {event.name} 的前置事件 {prereq_event.name} 章节号不小于当前事件",
                            affectedEvents=[event.id, prereq_id],
                            autoFixable=True
                        ))

        return issues

    def _check_realm_sequence(
        self,
        events: List[TimelineEvent],
        cultivation_system: CultivationSystem
    ) -> List[TimelineIssue]:
        """检查境界顺序"""
        issues = []
        realm_events = [e for e in events if e.type == "breakthrough"]
        realm_order = {r.name: i for i, r in enumerate(cultivation_system.realms)}

        for i in range(1, len(realm_events)):
            prev_realm = self._extract_realm_name(realm_events[i-1].name)
            curr_realm = self._extract_realm_name(realm_events[i].name)

            if prev_realm in realm_order and curr_realm in realm_order:
                if realm_order[prev_realm] >= realm_order[curr_realm]:
                    issues.append(TimelineIssue(
                        type="realm_order",
                        description=f"境界顺序错误: {prev_realm} -> {curr_realm}",
                        affectedEvents=[realm_events[i-1].id, realm_events[i].id],
                        autoFixable=True
                    ))

        return issues

    def _check_event_density(self, events: List[TimelineEvent]) -> List[TimelineIssue]:
        """检查事件密度"""
        issues = []
        chapter_groups = {}

        for event in events:
            chapter_group = (event.chapter // 100) * 100
            if chapter_group not in chapter_groups:
                chapter_groups[chapter_group] = []
            chapter_groups[chapter_group].append(event)

        for chapter_range, range_events in chapter_groups.items():
            if len(range_events) > 25:  # 超过合理密度
                issues.append(TimelineIssue(
                    type="high_density",
                    description=f"章节范围 {chapter_range}-{chapter_range+100} 事件密度过高 ({len(range_events)}个)",
                    affectedEvents=[e.id for e in range_events],
                    autoFixable=True
                ))

        return issues
```

---

## 1.4 状态机设计

### 事件状态机

```python
class EventStateMachine:
    """事件状态机

    状态流转：
    planned -> occurred -> adjusted
                ↓
    (可手动调整章节)
    """

    TRANSITIONS = {
        'planned': ['occurred', 'adjusted', 'cancelled'],
        'occurred': ['adjusted'],
        'adjusted': ['occurred', 'adjusted'],
        'cancelled': []
    }

    def can_transition(self, from_status: str, to_status: str) -> bool:
        """检查状态流转是否合法"""
        return to_status in self.TRANSITIONS.get(from_status, [])

    def transition(self, event: TimelineEvent, new_status: str) -> TimelineEvent:
        """执行状态流转"""
        if not self.can_transition(event.status, new_status):
            raise InvalidStateTransitionError(
                f"Cannot transition from {event.status} to {new_status}"
            )

        event.status = new_status
        event.updatedAt = datetime.now().isoformat()
        return event
```

---

## 1.5 配置管理

```python
from pydantic import BaseModel, Field

class TimelineConfig(BaseModel):
    """时间轴生成配置"""

    # 事件生成配置
    events_per_100_chapters: int = Field(
        default=15,
        description="每100章的事件数量"
    )
    critical_event_ratio: float = Field(
        default=0.2,
        ge=0.1,
        le=0.4,
        description="关键事件占比"
    )
    transition_event_interval: int = Field(
        default=30,
        description="过渡事件间隔（章节数）"
    )

    # 里程碑配置
    milestone_interval: int = Field(
        default=200,
        description="大里程碑间隔（章节数）"
    )
    auto_mark_realm_breakthrough: bool = Field(
        default=True,
        description="自动标注境界突破里程碑"
    )

    # 验证配置
    strict_causality_check: bool = Field(
        default=True,
        description="严格因果检查"
    )
    max_events_per_100_chapters: int = Field(
        default=25,
        description="每100章最大事件数"
    )
    min_events_per_100_chapters: int = Field(
        default=5,
        description="每100章最小事件数"
    )

    # LLM 配置
    generation_model: str = Field(
        default="gpt-4o-mini",
        description="事件生成模型"
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="生成温度"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "events_per_100_chapters": 15,
                "critical_event_ratio": 0.2,
                "milestone_interval": 200
            }
        }
```

---

## 1.6 提示词设计

### 事件生成提示词

```
你是一位修仙小说剧情规划专家。请根据以下信息生成关键剧情事件。

## 故事背景
- 核心冲突：{story_core.main_conflict}
- 主角设定：{story_core.protagonist}
- 世界观：{story_core.world_view}

## 修炼体系
- 境界划分：{cultivation_system.realms}
- 突破条件：{cultivation_system.breakthrough_conditions}

## 势力结构
{factions_details}

## 任务要求
为 {realm} 境界阶段生成 {num_events} 个关键事件，包括：
1. 境界突破事件（1个）
2. 与反派对抗事件（1-2个）
3. 重大发现事件（1个）
4. 人际关系变化事件（1个）

请以JSON格式返回，每个事件包含：
- name: 事件名称
- type: 事件类型（breakthrough/battle/discovery/relationship/conflict）
- description: 事件描述（100字以内）
- importance: 重要程度（critical/major/minor）
- approximate_chapter: 预计章节（1-{total_chapters}）
```

### 事件排序提示词

```
你是一位剧情编辑。请根据因果关系和逻辑顺序调整以下事件列表。

## 输入事件
{events_list}

## 要求
1. 确保前置事件在后续事件之前
2. 同等重要的事件可并行
3. 保持合理的节奏（张弛有度）

请返回排序后的事件ID列表。
```

---

## 1.7 错误处理

```python
class TimelineError(Exception):
    """时间轴错误基类"""
    pass

class TimelineValidationError(TimelineError):
    """时间轴验证失败"""
    def __init__(self, message: str, issues: List[TimelineIssue] = None):
        super().__init__(message)
        self.issues = issues or []

class InvalidStateTransitionError(TimelineError):
    """非法状态流转"""
    pass

class EventDependencyCycleError(TimelineError):
    """事件依赖循环"""
    pass

class EventDensityError(TimelineError):
    """事件密度异常"""
    pass
```

**错误处理策略**：

| 错误类型 | 处理方式 |
|----------|----------|
| TimelineValidationError | 尝试自动修复，失败则进入人工队列 |
| InvalidStateTransitionError | 拒绝操作，返回错误 |
| EventDependencyCycleError | 拆解循环，重新排序 |
| EventDensityError | 合并/拆分事件调整密度 |

---

## 1.8 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 事件生成 | 批量调用LLM，使用batch模式 | 降低API调用次数 |
| 拓扑排序 | Kahn算法，O(V+E) | 高效处理依赖 |
| 缓存 | 缓存已验证的时间轴片段 | 加速验证 |
| 并行处理 | 事件生成与验证并行 | 提升吞吐量 |

---

## 1.9 日志规范

```python
import logging

logger = logging.getLogger(__name__)

# 日志格式
logger.info("生成时间轴", extra={
    "module": "timeline",
    "project_id": input_data.projectId,
    "total_chapters": input_data.totalChapters,
    "action": "generate_timeline"
})

logger.warning("事件密度异常", extra={
    "module": "timeline",
    "chapter_range": f"{start}-{end}",
    "event_count": count,
    "threshold": threshold
})

logger.error("验证失败", extra={
    "module": "timeline",
    "timeline_id": timeline.id,
    "issues": [issue.dict() for issue in issues]
})
```

**日志级别**：

| 级别 | 使用场景 |
|------|----------|
| DEBUG | 事件生成详情、排序过程 |
| INFO | 时间轴生成完成、里程碑标注 |
| WARNING | 事件密度异常、自动修复 |
| ERROR | 验证失败、循环依赖 |
