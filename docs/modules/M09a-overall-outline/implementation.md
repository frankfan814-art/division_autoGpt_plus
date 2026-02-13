# 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 |
|------|----------|------|
| 语言 | Python | 3.11+ |
| 框架 | FastAPI | 0.109+ |
| 数据验证 | Pydantic | 2.0+ |
| LLM | OpenAI/DeepSeek | - |
| 模板 | Jinja2 | 3.1+ |

---

## 1.2 目录结构

```
src/engines/overall-outline/
├── __init__.py
├── core.py              # OverallOutlineEngine（主入口）
├── arc_planner.py       # BookArcPlanner（主线阶段划分）
├── volume_mapper.py     # VolumeArcMapper（分卷主题映射）
├── snapshot_builder.py  # StageNodeBuilder（阶段节点快照）
├── foreshadow_planner.py # ForeshadowingBaselinePlanner
├── models.py            # 数据模型
├── prompts/
│   ├── arc_planning.jinja2
│   ├── volume_mapping.jinja2
│   └── snapshot_building.jinja2
├── api.py               # API 接口
├── config.py            # OutlineConfig
└── tests/
    ├── __init__.py
    ├── test_core.py
    ├── test_arc_planner.py
    ├── test_volume_mapper.py
    ├── test_snapshot_builder.py
    └── test_foreshadow_planner.py
```

---

## 1.3 核心类设计

### OverallOutlineEngine

```python
class OverallOutlineEngine(BaseEngine):
    """整体大纲引擎
    
    生成流程：
    1. 解析故事母题（story_core）与主时间轴（master_timeline）
    2. 划分主线阶段（book_arcs）— 基于时间轴密度与母题推进
    3. 映射分卷主题（volume_arcs）— 与分卷计划对齐
    4. 生成阶段节点快照（stage_nodes）— 世界/人物状态
    5. 规划伏笔基线（foreshadowing_baseline）— 全书级伏笔布局
    
    参考文档：
    - 数据模型 → data-model.md
    - 功能需求 → FR-09A-001, FR-09A-002
    """

    def __init__(self, config: OutlineConfig):
        super().__init__()
        self.config = config
        self.arc_planner = BookArcPlanner(config)
        self.volume_mapper = VolumeArcMapper(config)
        self.snapshot_builder = StageNodeBuilder(config)
        self.foreshadow_planner = ForeshadowingBaselinePlanner(config)

    async def execute(self, task: EngineTask) -> EngineResult:
        """引擎主入口"""
        outline = await self.generate_overall_outline(task.input)
        return EngineResult(success=True, output=outline)

    async def generate_overall_outline(
        self, input_data: OutlineInput
    ) -> OverallOutline:
        """完整大纲生成流程"""
        # 1. 输入校验
        self._validate_input(input_data)
        
        # 2. 划分主线阶段
        book_arcs = await self.arc_planner.plan(
            story_core=input_data.storyCore,
            master_timeline=input_data.masterTimeline,
            total_chapters=self.config.total_chapters,
        )
        
        # 3. 映射分卷主题
        volume_arcs = await self.volume_mapper.map(
            book_arcs=book_arcs,
            volume_plan=input_data.volumePlan,
        )
        
        # 4. 生成阶段节点快照
        stage_nodes = await self.snapshot_builder.build(
            book_arcs=book_arcs,
            volume_arcs=volume_arcs,
        )
        
        # 5. 规划伏笔基线
        foreshadowing_baseline = await self.foreshadow_planner.plan(
            book_arcs=book_arcs,
            stage_nodes=stage_nodes,
            max_count=self.config.max_foreshadowing_baseline,
        )
        
        return OverallOutline(
            id=str(uuid4()),
            projectId=input_data.projectId,
            version=1,
            bookArcs=book_arcs,
            volumeArcs=volume_arcs,
            stageNodes=stage_nodes,
            foreshadowingBaseline=foreshadowing_baseline,
            createdAt=datetime.now().isoformat(),
            updatedAt=datetime.now().isoformat(),
        )

    def _validate_input(self, input_data: OutlineInput):
        """输入校验"""
        if not input_data.storyCore:
            raise OutlineInputError("story_core is required")
        if not input_data.masterTimeline:
            # 时间轴缺失不是致命错误，使用默认模板
            logger.warning("master_timeline is empty, using default template")
```

### BookArcPlanner（主线阶段划分）

```python
class BookArcPlanner:
    """主线阶段划分器
    
    基于时间轴事件密度与母题推进，将全书拆分为若干阶段（BookArc）。
    """

    def __init__(self, config: OutlineConfig):
        self.config = config
        self.llm_client = LLMClient(config.llm_config)
        self.prompt_builder = PromptBuilder("arc_planning.jinja2")

    async def plan(
        self,
        story_core: dict,
        master_timeline: dict,
        total_chapters: int,
    ) -> list[BookArc]:
        """划分主线阶段"""
        # 1. 计算时间轴事件密度分布
        density = self._calculate_event_density(master_timeline, total_chapters)
        
        # 2. 确定阶段边界（基于密度变化点 + 默认间隔）
        boundaries = self._find_stage_boundaries(
            density, 
            interval=self.config.stage_interval
        )
        
        # 3. 为每段生成目标与转折点（LLM 辅助）
        prompt = self.prompt_builder.build(
            story_core=story_core,
            boundaries=boundaries,
            total_chapters=total_chapters,
        )
        arcs_raw = await self.llm_client.generate(prompt)
        
        # 4. 解析与校验
        book_arcs = self._parse_and_validate(arcs_raw, boundaries)
        return book_arcs

    def _calculate_event_density(
        self, timeline: dict, total_chapters: int
    ) -> list[float]:
        """计算每 50 章区间的事件密度"""
        bucket_size = 50
        buckets = [0.0] * (total_chapters // bucket_size + 1)
        for event in timeline.get("events", []):
            idx = min(event["chapter"] // bucket_size, len(buckets) - 1)
            buckets[idx] += 1
        return buckets

    def _find_stage_boundaries(
        self, density: list[float], interval: int
    ) -> list[int]:
        """基于密度变化与默认间隔确定边界"""
        boundaries = [1]
        for i in range(interval, len(density) * 50, interval):
            boundaries.append(i)
        return boundaries
    
    def _parse_and_validate(
        self, arcs_raw: dict, boundaries: list[int]
    ) -> list[BookArc]:
        """解析 LLM 输出并校验连续性"""
        arcs = []
        for raw in arcs_raw.get("arcs", []):
            arc = BookArc(**raw)
            arcs.append(arc)
        # 校验首尾覆盖
        if arcs:
            assert arcs[0].chapterRange.startswith("1-")
        return arcs
```

### VolumeArcMapper（分卷主题映射）

```python
class VolumeArcMapper:
    """分卷主题映射器
    
    将分卷结构与主线阶段匹配，生成卷主题与结尾落点。
    """

    def __init__(self, config: OutlineConfig):
        self.config = config
        self.llm_client = LLMClient(config.llm_config)

    async def map(
        self,
        book_arcs: list[BookArc],
        volume_plan: dict | None,
    ) -> list[VolumeArc]:
        """映射分卷主题"""
        if not volume_plan:
            volume_plan = self._default_volume_plan()
        
        volume_arcs = []
        for vol in volume_plan.get("volumes", []):
            # 找到该卷所属的主线阶段
            matching_arc = self._find_matching_arc(vol, book_arcs)
            
            # LLM 生成卷主题
            theme = await self._generate_theme(matching_arc, vol)
            
            volume_arcs.append(VolumeArc(
                volume=vol["number"],
                chapters=vol["chapters"],
                theme=theme["theme"],
                start=theme["start"],
                end=theme["end"],
                keyEvents=theme["keyEvents"],
            ))
        return volume_arcs

    def _default_volume_plan(self) -> dict:
        """默认分卷模板（每 100 章一卷）"""
        total = self.config.total_chapters
        volumes = []
        for i in range(0, total, 100):
            volumes.append({
                "number": i // 100 + 1,
                "chapters": f"{i + 1}-{min(i + 100, total)}",
            })
        return {"volumes": volumes}
```

### StageNodeBuilder（阶段节点快照）

```python
class StageNodeBuilder:
    """阶段节点快照构建器"""

    async def build(
        self,
        book_arcs: list[BookArc],
        volume_arcs: list[VolumeArc],
    ) -> list[StageNode]:
        """生成阶段关键章节的状态快照"""
        nodes = []
        for arc in book_arcs:
            start, end = map(int, arc.chapterRange.split("-"))
            key_chapters = self._extract_key_chapters(start, end)
            for ch in key_chapters:
                node = await self._build_node(ch, arc)
                nodes.append(node)
        return nodes
    
    def _extract_key_chapters(self, start: int, end: int) -> list[int]:
        """提取关键章节号（起始、中点、高潮、结尾）"""
        mid = (start + end) // 2
        return [start, mid, end]
```

### ForeshadowingBaselinePlanner（伏笔基线规划）

```python
class ForeshadowingBaselinePlanner:
    """全书级伏笔基线规划器"""

    async def plan(
        self,
        book_arcs: list[BookArc],
        stage_nodes: list[StageNode],
        max_count: int = 200,
    ) -> list[ForeshadowingBaselineItem]:
        """规划全书伏笔基线
        
        策略：
        - 每个阶段交界处布置 high-impact 伏笔
        - 每卷内部布置 medium/low 伏笔
        - 确保 plantChapter < resolveChapter
        - 总数不超过 max_count
        """
        items = []
        for i, arc in enumerate(book_arcs):
            # 跨阶段伏笔
            if i < len(book_arcs) - 1:
                plant_ch = int(arc.chapterRange.split("-")[1])
                resolve_ch = int(book_arcs[i + 1].chapterRange.split("-")[1])
                items.append(ForeshadowingBaselineItem(
                    id=str(uuid4()),
                    content=f"跨阶段伏笔: {arc.goal} → {book_arcs[i+1].goal}",
                    plantChapter=plant_ch,
                    resolveChapter=resolve_ch,
                    impact="high",
                ))
        return items[:max_count]
```

---

## 1.4 关键算法

### 算法1：主线阶段划分

**描述**：基于时间轴密度与母题推进，将2000章拆分为若干阶段。

**步骤**：
1. 计算时间轴事件密度分布（每50章一个桶）
2. 在密度变化显著处确定阶段边界（默认每200章）
3. 调用 LLM 为每段生成目标、转折点、高潮与结局

**复杂度**：O(n)，n = total_chapters

---

### 算法2：分卷主题映射

**描述**：将分卷结构与主线目标匹配，生成卷主题与关键事件。

**步骤**：
1. 为每卷找到所属主线阶段（按章节范围重叠匹配）
2. 提取该阶段的冲突焦点与目标
3. 调用 LLM 生成卷主题、起止描述与关键事件列表

---

### 算法3：伏笔基线布局

**描述**：在全书尺度上规划伏笔的埋设与回收时机。

**步骤**：
1. 在每个阶段交界处布置 high-impact 伏笔
2. 确保 plantChapter 与 resolveChapter 跨越至少 1 个阶段
3. 在卷内补充 medium/low 级别伏笔
4. 截断至 max_count 上限

---

## 1.5 Prompt 模板

### arc_planning.jinja2（主线阶段规划）

```jinja2
{# System #}
你是一位资深网文架构师，负责为一部 {{ total_chapters }} 章的玄幻小说规划主线阶段。

{# Context #}
## 故事母题
{{ story_core | tojson }}

## 时间轴关键事件
{{ boundaries | tojson }}

{# Task #}
请将全书划分为若干主线阶段，每个阶段包含：
- chapterRange: "起始章-结束章"
- goal: 该阶段的核心目标
- turningPoint: 关键转折点
- climax: 高潮事件
- resolution: 阶段结局

输出 JSON 格式：
{"arcs": [{"chapterRange": "1-200", "goal": "...", ...}]}
```

---

## 1.6 配置说明

```python
class OutlineConfig(BaseModel):
    total_chapters: int = 2000
    min_volume_chapters: int = 50
    max_volume_chapters: int = 150
    stage_interval: int = 200        # 默认阶段间隔
    max_foreshadowing_baseline: int = 200  # 伏笔基线上限
    llm_config: LLMConfig = Field(default_factory=LLMConfig)
```

---

## 1.7 错误处理

| 错误 | 条件 | 处理方式 | 严重级别 |
|------|------|----------|----------|
| OutlineInputError | story_core 缺失 | 返回错误并记录 | critical |
| TimelineGapError | 时间轴有显著缺口 | 发出 warning，使用默认模板补全 | warning |
| VolumePlanError | 分卷跨度不合法 | 回退默认分卷模板 | major |
| LLMParseError | LLM 输出无法解析 | 重试一次，仍失败则报错 | critical |
| ArcCoverageError | book_arcs 未覆盖全章节 | 自动补全尾段 | major |

---

## 1.8 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 分段缓存 | 只重算受影响阶段 | 降低重算成本 |
| 快照索引 | 按章节号索引快照 | 提升检索速度 |
| LLM 并行 | 多阶段同时生成 | 降低总耗时 |
| 增量更新 | 仅更新变更范围的 arcs | 避免全量重建 |

---

## 1.9 与其他模块的交互

```mermaid
flowchart TD
    M02[M02 故事母题] --> M09a
    M08[M08 时间轴] --> M09a
    M09[M09 分卷结构] --> M09a
    M09a[M09a 整体大纲] --> M11[M11 伏笔系统]
    M09a --> M12[M12 章节规格]
```

| 上游模块 | 提供数据 | 用途 |
|----------|----------|------|
| M02 | story_core | 故事母题与冲突结构 |
| M08 | master_timeline | 事件密度与关键节点 |
| M09 | volume_plan | 分卷范围与数量 |

| 下游模块 | 消费数据 | 用途 |
|----------|----------|------|
| M11 | foreshadowing_baseline | 伏笔初始布局 |
| M12 | book_arcs + stage_nodes | 章节规格参考 |
