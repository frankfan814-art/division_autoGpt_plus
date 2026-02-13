# 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 语言 | Python | 3.11+ | 类型注解、async/await |
| 框架 | FastAPI | 0.109+ | 高性能异步框架 |
| 数据库 | PostgreSQL | 15+ | JSONB 存储分卷结构 |
| LLM | OpenAI/DeepSeek | - | 用于主题生成、高潮设计 |

---

## 1.2 目录结构

```
src/modules/volume/
├── __init__.py           # 模块入口
├── core.py               # VolumePlanner 核心逻辑
├── models.py             # 数据模型（Pydantic）
├── api.py                # FastAPI 路由定义
├── state_machine.py      # 状态机
├── config.py             # 配置管理
├── validators.py         # 业务验证器
├── services/
│   ├── volume_splitter.py    # 分卷拆分服务
│   ├── theme_generator.py    # 主题生成服务
│   ├── climax_designer.py    # 高潮设计服务
│   ├── transition_hook.py    # 过渡钩子服务
│   └── balance_checker.py    # 平衡度检查服务
├── repositories/
│   ├── volume_plan_repo.py   # 分卷计划仓储
│   └── volume_repo.py        # 分卷仓储
├── prompts/
│   ├── generate_theme.txt     # 主题生成提示词
│   └── design_climax.txt      # 高潮设计提示词
└── tests/
    ├── __init__.py
    ├── test_core.py
    ├── test_volume_splitter.py
    └── test_api.py
```

---

## 1.3 核心类设计

### VolumePlanner

```python
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import uuid4
import asyncio

class VolumePlanner:
    """分卷结构生成器

    职责：
    1. 基于时间轴划分分卷
    2. 为每卷定义主题和冲突
    3. 设计每卷的高潮事件
    4. 设计卷间过渡钩子
    5. 验证分卷平衡度
    """

    def __init__(
        self,
        config: VolumeConfig,
        llm: ChatOpenAI,
        volume_plan_repo: VolumePlanRepository,
        volume_repo: VolumeRepository
    ):
        self.config = config
        self.llm = llm
        self.volume_plan_repo = volume_plan_repo
        self.volume_repo = volume_repo
        self.volume_splitter = VolumeSplitter(config)
        self.theme_generator = ThemeGenerator(config, llm)
        self.climax_designer = ClimaxDesigner(config, llm)
        self.transition_hook = TransitionHook(config, llm)
        self.balance_checker = BalanceChecker(config)

    async def generate_volume_plan(
        self,
        input_data: VolumePlanInput
    ) -> VolumePlan:
        """生成分卷计划

        流程：
        1. 分析时间轴的事件密度分布
        2. 确定分卷数量和大致边界
        3. 为每卷生成主题和冲突
        4. 设计每卷的高潮事件
        5. 设计卷间过渡钩子
        6. 验证平衡度并调整
        7. 规划角色弧光
        """
        # 1. 分析事件密度
        density_analysis = await self._analyze_event_density(
            input_data.masterTimeline.events,
            input_data.totalChapters
        )

        # 2. 确定分卷数量和边界
        volume_boundaries = await self.volume_splitter.determine_boundaries(
            density_analysis,
            input_data.totalChapters,
            input_data.preferredVolumes
        )

        # 3. 创建分卷对象
        volumes = []
        for i, boundary in enumerate(volume_boundaries):
            volume = Volume(
                id=str(uuid4()),
                volumeNumber=i + 1,
                chapterRange=boundary['range'],
                chapterCount=boundary['range'][1] - boundary['range'][0] + 1,
                createdAt=datetime.now().isoformat(),
                updatedAt=datetime.now().isoformat()
            )
            volumes.append(volume)

        # 4. 为每卷生成主题
        for volume in volumes:
            theme = await self.theme_generator.generate_theme(
                volume,
                input_data.masterTimeline.events,
                input_data.storyCore
            )
            volume.theme = theme.name
            volume.mainConflict = theme.mainConflict

        # 5. 设计每卷的高潮
        for volume in volumes:
            climax_design = await self.climax_designer.design_climax(
                volume,
                input_data.masterTimeline.events
            )
            volume.climaxEvent = climax_design.climaxEvent.id
            volume.resolutionEvent = climax_design.resolutionEvent.id
            volume.pacing = climax_design.pacing

        # 6. 设计卷间过渡
        transitions = await self._design_transitions(volumes, input_data.masterTimeline)

        # 7. 验证平衡度
        balance_score = await self.balance_checker.check_balance(volumes)
        if balance_score < 0.7:
            volumes = await self._rebalance_volumes(volumes, input_data.totalChapters)

        # 8. 规划角色弧光
        for volume in volumes:
            volume.characterArcs = await self._generate_character_arcs(
                volume,
                input_data.masterTimeline.events,
                input_data.storyCore.protagonist
            )

        # 9. 构建最终计划
        volume_plan = VolumePlan(
            id=str(uuid4()),
            projectId=input_data.projectId,
            volumes=volumes,
            transitions=transitions,
            metadata=VolumePlanMetadata(
                totalVolumes=len(volumes),
                totalChapters=input_data.totalChapters,
                avgChaptersPerVolume=input_data.totalChapters // len(volumes),
                balanceScore=balance_score
            ),
            version=1,
            createdAt=datetime.now().isoformat(),
            updatedAt=datetime.now().isoformat()
        )

        # 持久化
        await self.volume_plan_repo.save(volume_plan)
        for volume in volumes:
            await self.volume_repo.save(volume)

        return volume_plan

    async def split_volume(
        self,
        volume_id: str,
        split_chapter: int
    ) -> VolumePlan:
        """拆分分卷

        将一个分卷在指定章节处拆分为两个分卷
        """
        # 获取原分卷
        volume = await self.volume_repo.get(volume_id)
        original_range = volume.chapterRange

        # 验证拆分点在范围内
        if not (original_range[0] < split_chapter < original_range[1]):
            raise ValueError(f"拆分章节 {split_chapter} 不在分卷范围内")

        # 创建两个新分卷
        first_volume = Volume(
            id=str(uuid4()),
            volumeNumber=volume.volumeNumber,
            chapterRange=[original_range[0], split_chapter],
            chapterCount=split_chapter - original_range[0] + 1,
            theme=volume.theme,
            mainConflict=volume.mainConflict,
            createdAt=datetime.now().isoformat(),
            updatedAt=datetime.now().isoformat()
        )

        second_volume = Volume(
            id=str(uuid4()),
            volumeNumber=volume.volumeNumber + 1,
            chapterRange=[split_chapter + 1, original_range[1]],
            chapterCount=original_range[1] - split_chapter,
            theme=volume.theme,
            mainConflict=volume.mainConflict,
            createdAt=datetime.now().isoformat(),
            updatedAt=datetime.now().isoformat()
        )

        # 获取原计划并更新
        plan = await self.volume_plan_repo.get_by_volume(volume_id)

        # 移除原分卷，添加新分卷
        volumes = [v for v in plan.volumes if v.id != volume_id]
        volumes.extend([first_volume, second_volume])

        # 重新编号
        volumes = sorted(volumes, key=lambda v: v.chapterRange[0])
        for i, v in enumerate(volumes):
            v.volumeNumber = i + 1

        plan.volumes = volumes
        plan.version += 1
        plan.updatedAt = datetime.now().isoformat()

        await self.volume_plan_repo.save(plan)

        return plan

    async def merge_volumes(
        self,
        volume_ids: List[str]
    ) -> VolumePlan:
        """合并分卷

        将多个相邻分卷合并为一个分卷
        """
        # 获取分卷
        volumes = [await self.volume_repo.get(vid) for vid in volume_ids]

        # 验证相邻性
        volumes = sorted(volumes, key=lambda v: v.chapterRange[0])
        for i in range(len(volumes) - 1):
            if volumes[i].chapterRange[1] + 1 != volumes[i + 1].chapterRange[0]:
                raise ValueError("分卷不相邻，无法合并")

        # 创建合并后的分卷
        merged_volume = Volume(
            id=str(uuid4()),
            volumeNumber=volumes[0].volumeNumber,
            chapterRange=[
                volumes[0].chapterRange[0],
                volumes[-1].chapterRange[1]
            ],
            chapterCount=sum(v.chapterCount for v in volumes),
            theme=volumes[0].theme,
            mainConflict=volumes[0].mainConflict,
            createdAt=datetime.now().isoformat(),
            updatedAt=datetime.now().isoformat()
        )

        # 更新计划
        plan = await self.volume_plan_repo.get_by_volume(volume_ids[0])

        # 移除原分卷，添加合并后的分卷
        plan.volumes = [v for v in plan.volumes if v.id not in volume_ids]
        plan.volumes.append(merged_volume)

        # 重新编号
        plan.volumes = sorted(plan.volumes, key=lambda v: v.chapterRange[0])
        for i, v in enumerate(plan.volumes):
            v.volumeNumber = i + 1

        plan.version += 1
        plan.updatedAt = datetime.now().isoformat()

        await self.volume_plan_repo.save(plan)

        return plan

    async def _analyze_event_density(
        self,
        events: List[TimelineEvent],
        total_chapters: int
    ) -> Dict[str, Any]:
        """分析事件密度分布

        返回每100章的事件数量分布
        """
        density_map = {}

        for event in events:
            chapter_group = (event.chapter // 100) * 100
            if chapter_group not in density_map:
                density_map[chapter_group] = []
            density_map[chapter_group].append(event)

        return {
            'density_map': density_map,
            'avg_density': len(events) / (total_chapters / 100),
            'high_density_areas': self._identify_high_density_areas(density_map),
            'low_density_areas': self._identify_low_density_areas(density_map)
        }

    def _identify_high_density_areas(self, density_map: Dict) -> List[Dict]:
        """识别高密度区域"""
        high_areas = []
        for chapter_range, events in density_map.items():
            if len(events) > self.config.max_events_per_100_chapters:
                high_areas.append({
                    'range': (chapter_range, chapter_range + 99),
                    'event_count': len(events)
                })
        return high_areas

    def _identify_low_density_areas(self, density_map: Dict) -> List[Dict]:
        """识别低密度区域"""
        low_areas = []
        for chapter_range, events in density_map.items():
            if len(events) < self.config.min_events_per_100_chapters:
                low_areas.append({
                    'range': (chapter_range, chapter_range + 99),
                    'event_count': len(events)
                })
        return low_areas
```

### VolumeSplitter

```python
class VolumeSplitter:
    """分卷拆分器

    职责：
    1. 根据事件密度确定分卷边界
    2. 支持多种划分策略
    3. 处理边界情况
    """

    async def determine_boundaries(
        self,
        density_analysis: Dict,
        total_chapters: int,
        preferred_volumes: Optional[int] = None
    ) -> List[Dict]:
        """确定分卷边界

        划分策略：
        1. 如果指定了期望卷数，按卷数均分
        2. 否则根据事件密度自然划分
        3. 确保每卷章节数在合理范围内
        """
        if preferred_volumes:
            return await self._split_by_count(
                total_chapters,
                preferred_volumes,
                density_analysis
            )

        return await self._split_by_density(
            total_chapters,
            density_analysis
        )

    async def _split_by_count(
        self,
        total_chapters: int,
        volume_count: int,
        density_analysis: Dict
    ) -> List[Dict]:
        """按指定卷数划分"""
        target_chapters = total_chapters // volume_count
        boundaries = []

        for i in range(volume_count):
            start_chapter = i * target_chapters + 1
            end_chapter = (i + 1) * target_chapters if i < volume_count - 1 else total_chapters

            boundaries.append({
                'range': [start_chapter, end_chapter],
                'strategy': 'equal_split'
            })

        return boundaries

    async def _split_by_density(
        self,
        total_chapters: int,
        density_analysis: Dict
    ) -> List[Dict]:
        """根据事件密度自然划分"""
        # 在高密度区域设置边界
        boundaries = []
        current_chapter = 1

        while current_chapter <= total_chapters:
            # 计算下一卷的预期章节数
            remaining = total_chapters - current_chapter + 1
            target = min(
                self.config.target_chapters_per_volume,
                remaining
            )

            end_chapter = current_chapter + target - 1

            # 检查是否在高密度区域结尾
            chapter_group = (end_chapter // 100) * 100
            if chapter_group in density_analysis['density_map']:
                event_count = len(density_analysis['density_map'][chapter_group])
                if event_count > self.config.max_events_per_100_chapters * 0.8:
                    # 在高密度区域提前结束
                    end_chapter = chapter_group + self.config.target_chapters_per_volume // 2

            boundaries.append({
                'range': [current_chapter, min(end_chapter, total_chapters)],
                'strategy': 'density_based'
            })

            current_chapter = end_chapter + 1

        return boundaries
```

### ThemeGenerator

```python
class ThemeGenerator:
    """主题生成器

    职责：
    1. 分析分卷的事件类型分布
    2. 识别核心冲突
    3. 匹配主题模板
    4. 生成主题描述
    """

    THEME_TEMPLATES = {
        '崛起篇': {
            'keywords': ['拜入宗门', '初露锋芒', '首次突破'],
            'conflict_type': '自我突破',
            'growth_stage': 'early'
        },
        '探索篇': {
            'keywords': ['游历', '结识', '发现', '建立势力'],
            'conflict_type': '外部探索',
            'growth_stage': 'middle'
        },
        '冲突篇': {
            'keywords': ['战争', '复仇', '对决', '击败'],
            'conflict_type': '正面冲突',
            'growth_stage': 'middle_late'
        },
        '揭秘篇': {
            'keywords': ['真相', '秘密', '身世', '上古'],
            'conflict_type': '认知突破',
            'growth_stage': 'late'
        },
        '终局篇': {
            'keywords': ['决战', '最终', '建立', '新秩序'],
            'conflict_type': '终极决战',
            'growth_stage': 'final'
        }
    }

    async def generate_theme(
        self,
        volume: Volume,
        events: List[TimelineEvent],
        story_core: StoryCore
    ) -> VolumeTheme:
        """生成分卷主题"""
        # 获取分卷范围内的事件
        volume_events = [
            e for e in events
            if volume.chapterRange[0] <= e.chapter <= volume.chapterRange[1]
        ]

        # 分析事件类型分布
        event_type_distribution = self._analyze_event_types(volume_events)

        # 识别核心冲突
        main_conflict = self._identify_main_conflict(volume_events, story_core)

        # 匹配主题模板
        theme_template = self._match_theme_template(
            event_type_distribution,
            main_conflict,
            volume.volumeNumber,
            len(events)  # 总卷数估计
        )

        # 生成主题描述
        theme_description = await self._generate_theme_description(
            theme_template,
            main_conflict,
            volume_events
        )

        return VolumeTheme(
            name=theme_template,
            mainConflict=main_conflict,
            description=theme_description,
            keywords=event_type_distribution['top_keywords']
        )
```

### ClimaxDesigner

```python
class ClimaxDesigner:
    """高潮设计器

    职责：
    1. 识别分卷的关键事件
    2. 选择高潮事件
    3. 设计高潮铺垫
    4. 设计高潮后续
    """

    async def design_climax(
        self,
        volume: Volume,
        events: List[TimelineEvent]
    ) -> ClimaxDesign:
        """设计分卷高潮"""
        # 获取分卷范围内的事件
        volume_events = [
            e for e in events
            if volume.chapterRange[0] <= e.chapter <= volume.chapterRange[1]
        ]

        # 识别关键事件
        critical_events = [
            e for e in volume_events
            if e.importance == 'critical'
        ]

        if not critical_events:
            # 如果没有关键事件，选择最重要的事件
            critical_events = sorted(
                volume_events,
                key=lambda e: self._calculate_event_importance(e),
                reverse=True
            )[:3]

        # 选择高潮事件（优先选择在末段的事件）
        climax_event = self._select_climax_event(critical_events, volume)

        # 选择结局事件
        resolution_event = self._select_resolution_event(
            volume_events,
            climax_event,
            volume
        )

        # 设计节奏
        pacing = self._design_pacing(volume, climax_event, resolution_event)

        return ClimaxDesign(
            climaxEvent=climax_event,
            resolutionEvent=resolution_event,
            pacing=pacing
        )

    def _select_climax_event(
        self,
        critical_events: List[TimelineEvent],
        volume: Volume
    ) -> TimelineEvent:
        """选择高潮事件

        优先选择：
        1. 境界突破事件
        2. 位于分卷后段的事件
        3. 与主线冲突相关的事件
        """
        volume_end = volume.chapterRange[1]
        climax_zone_start = volume_end - int(volume.chapterCount * 0.3)

        # 筛选在高潮区域内的事件
        in_zone = [
            e for e in critical_events
            if climax_zone_start <= e.chapter <= volume_end
        ]

        if in_zone:
            # 优先选择境界突破
            breakthroughs = [e for e in in_zone if e.type == 'breakthrough']
            if breakthroughs:
                return breakthroughs[0]
            return in_zone[0]

        # 如果高潮区域没有事件，选择最接近末段的事件
        sorted_events = sorted(critical_events, key=lambda e: e.chapter, reverse=True)
        return sorted_events[0]
```

### TransitionHook

```python
class TransitionHook:
    """过渡钩子生成器

    职责：
    1. 分析卷间关系
    2. 选择过渡类型
    3. 生成钩子内容
    """

    HOOK_TEMPLATES = {
        'cliffhanger': [
            "就在{主角}即将{目标}的关键时刻，{意外}...",
            "{主角}看着{威胁}缓缓逼近，心中明白...",
            "一切似乎已经结束，但{线索}暗示..."
        ],
        'teaser': [
            "{本卷事件}只是开始，{下卷线索}即将来临",
            "{主角}并不知道，{下卷威胁}正在逼近",
            "这次的胜利换来的只是暂时的平静"
        ],
        'conclusion': [
            "{主角}终于完成了{目标}，准备迎接新的挑战",
            "随着{本卷事件}的结束，{主角}踏上了新的旅程"
        ]
    }

    async def generate_transition(
        self,
        from_volume: Volume,
        to_volume: Volume,
        events: List[TimelineEvent]
    ) -> VolumeTransition:
        """生成卷间过渡"""
        # 分析卷间关系
        relationship = self._analyze_volume_relationship(from_volume, to_volume, events)

        # 选择过渡类型
        transition_type = self._select_transition_type(relationship, to_volume.volumeNumber)

        # 生成钩子内容
        hook = await self._generate_hook_content(
            transition_type,
            from_volume,
            to_volume,
            events
        )

        return VolumeTransition(
            id=str(uuid4()),
            fromVolume=str(from_volume.volumeNumber),
            toVolume=str(to_volume.volumeNumber),
            chapter=from_volume.chapterRange[1],
            type=transition_type,
            description=hook,
            createdAt=datetime.now().isoformat()
        )
```

### BalanceChecker

```python
class BalanceChecker:
    """平衡度检查器

    职责：
    1. 计算分卷平衡度
    2. 识别不平衡的分卷
    3. 提供调整建议
    """

    async def check_balance(self, volumes: List[Volume]) -> float:
        """检查分卷平衡度

        返回 0-1 之间的分数：
        - 1.0: 完美平衡
        - 0.7+: 可接受
        - < 0.7: 需要调整
        """
        if len(volumes) == 0:
            return 1.0

        chapter_counts = [v.chapterCount for v in volumes]
        avg_count = sum(chapter_counts) / len(chapter_counts)

        # 计算变异系数（标准差/均值）
        variance = sum((c - avg_count) ** 2 for c in chapter_counts) / len(chapter_counts)
        std_dev = variance ** 0.5
        cv = std_dev / avg_count if avg_count > 0 else 0

        # 转换为0-1分数（变异系数越小，分数越高）
        max_cv = self.config.max_size_imbalance
        balance_score = max(0, 1 - (cv / max_cv))

        return balance_score
```

---

## 1.4 配置管理

```python
from pydantic import BaseModel, Field

class VolumeConfig(BaseModel):
    """分卷结构配置"""

    # 分卷配置
    min_chapters_per_volume: int = Field(
        default=50,
        ge=30,
        description="每卷最小章节数"
    )
    max_chapters_per_volume: int = Field(
        default=200,
        le=300,
        description="每卷最大章节数"
    )
    target_chapters_per_volume: int = Field(
        default=150,
        description="目标章节数"
    )
    max_size_imbalance: float = Field(
        default=0.3,
        ge=0.1,
        le=0.5,
        description="最大篇幅不平衡度"
    )

    # 事件密度配置
    min_events_per_100_chapters: int = Field(
        default=5,
        description="每100章最小事件数"
    )
    max_events_per_100_chapters: int = Field(
        default=25,
        description="每100章最大事件数"
    )

    # 主题配置
    theme_generation_model: str = Field(
        default="gpt-4o-mini",
        description="主题生成模型"
    )

    # 高潮配置
    climax_position_range: tuple = Field(
        default=(0.7, 0.9),
        description="高潮在分卷中的位置范围（相对位置）"
    )

    # 过渡配置
    default_transition_type: str = Field(
        default="cliffhanger",
        description="默认过渡类型"
    )
```

---

## 1.5 错误处理

```python
class VolumeError(Exception):
    """分卷错误基类"""
    pass

class VolumeSplitError(VolumeError):
    """分卷拆分错误"""
    pass

class VolumeMergeError(VolumeError):
    """分卷合并错误"""
    pass

class VolumeBalanceError(VolumeError):
    """分卷平衡度错误"""
    pass
```

---

## 1.6 提示词设计

### 主题生成提示词

```
你是一位小说编辑专家。请根据以下信息为分卷生成主题。

## 分卷信息
- 卷号：{volume_number}
- 章节范围：第{start_chapter}章 - 第{end_chapter}章
- 本卷事件类型分布：{event_types}

## 故事背景
- 主角：{protagonist}
- 核心冲突：{main_conflict}
- 当前阶段：{current_stage}

## 任务要求
为该分卷生成一个主题，包括：
1. 主题名称（2-4个字）
2. 核心冲突描述
3. 主题描述（100字以内）
4. 关键词列表

请以JSON格式返回。
```

### 高潮设计提示词

```
你是一位小说剧情设计专家。请为以下分卷设计高潮。

## 分卷信息
- 主题：{theme}
- 核心冲突：{main_conflict}
- 章节范围：第{start_chapter}章 - 第{end_chapter}章

## 关键事件
{critical_events}

## 任务要求
从以上事件中选择最合适的事件作为高潮，并设计：
1. 高潮事件选择
2. 铺垫事件（前30%章节）
3. 爆发事件（后20%章节）
4. 后续事件（最后10%章节）

请以JSON格式返回。
```

---

## 1.7 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 事件密度分析 | 按章节分组预计算 | 降低O(n)复杂度 |
| 并行主题生成 | 多卷主题并行生成 | 提升吞吐量 |
| 缓存划分策略 | 相似输入复用结果 | 加速处理 |

---

## 1.8 日志规范

```python
logger.info("生成分卷计划", extra={
    "module": "volume",
    "project_id": input_data.projectId,
    "total_volumes": len(volumes),
    "action": "generate_volume_plan"
})
```
