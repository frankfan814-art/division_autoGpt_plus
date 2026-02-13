# M02 - 故事母题与冲突引擎 - 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 |
|------|----------|------|
| 语言 | Python | 3.11+ |
| 框架 | FastAPI | 0.109+ |
| 数据库 | PostgreSQL | 15+ |
| LLM | OpenAI/DeepSeek | gpt-4/deepseek-chat |
| 数据验证 | Pydantic | 2.0+ |
| 缓存 | Redis | 7+ |

---

## 1.2 目录结构

```
src/modules/story_theme/
├── __init__.py              # 模块入口
├── core.py                  # 核心逻辑
├── theme_generator.py       # 主题生成器
├── conflict_designer.py     # 冲突设计器
├── arc_planner.py           # 弧光规划器
├── boss_designer.py         # Boss设计器
├── progression_planner.py   # 推进阶段规划器
├── validator.py             # 验证器
├── models.py                # 数据模型
├── repository.py            # 数据访问
├── config.py                # 配置管理
├── prompts/                 # LLM提示词
│   ├── theme.txt
│   ├── conflict.txt
│   ├── arc.txt
│   ├── boss.txt
│   └── progression.txt
└── tests/
    ├── __init__.py
    ├── test_theme_generator.py
    ├── test_conflict_designer.py
    ├── test_arc_planner.py
    ├── test_boss_designer.py
    └── test_validator.py
```

---

## 1.3 核心类设计

### StoryThemeEngine（主引擎）

```python
class StoryThemeEngine:
    """故事母题与冲突引擎主类"""

    def __init__(
        self,
        config: EngineConfig,
        llm_client: LLMClient,
        theme_repo: ThemeRepository,
        core_repo: StoryCoreRepository
    ):
        self.config = config
        self.llm = llm_client
        self.theme_repo = theme_repo
        self.core_repo = core_repo

        # 子组件
        self.theme_generator = ThemeGenerator(llm_client, theme_repo)
        self.conflict_designer = ConflictDesigner(llm_client)
        self.arc_planner = ArcPlanner(llm_client)
        self.boss_designer = BossDesigner(llm_client)
        self.progression_planner = ProgressionPlanner(llm_client)
        self.validator = ThemeValidator()

    async def generate_story_core(
        self,
        input_data: StoryCoreInput
    ) -> StoryCore:
        """生成完整的故事核心"""
        # 1. 生成主题
        theme_set = await self.theme_generator.generate(
            input_data.project_positioning,
            input_data.user_preferences
        )

        # 2. 设计冲突
        conflict_structure = await self.conflict_designer.design(
            theme_set,
            input_data.protagonist,
            input_data.world_context
        )

        # 3. 规划弧光
        protagonist_arc = await self.arc_planner.plan(
            theme_set,
            conflict_structure,
            input_data.protagonist,
            input_data.story_length
        )

        # 4. 设计Boss
        final_boss = await self.boss_designer.design(
            theme_set,
            protagonist_arc,
            input_data.story_scope
        )

        # 5. 规划推进阶段
        progression_stages = await self.progression_planner.plan(
            theme_set,
            protagonist_arc,
            input_data.story_length
        )

        # 6. 验证
        validation = await self.validator.validate_all(
            theme_set,
            conflict_structure,
            protagonist_arc,
            final_boss,
            progression_stages
        )

        # 7. 构建StoryCore
        story_core = StoryCore(
            id=f"sc-{uuid.uuid4()}",
            projectId=input_data.project_id,
            themeSet=theme_set,
            conflictStructure=conflict_structure,
            protagonistArc=protagonist_arc,
            finalBoss=final_boss,
            progressionStages=progression_stages,
            validation=validation,
            version=1,
            createdAt=datetime.now().isoformat(),
            updatedAt=datetime.now().isoformat()
        )

        # 8. 保存
        await self.core_repo.save(story_core)

        return story_core
```

---

### ThemeGenerator（主题生成器）

```python
class ThemeGenerator:
    """主题生成器"""

    def __init__(
        self,
        llm_client: LLMClient,
        theme_repo: ThemeRepository
    ):
        self.llm = llm_client
        self.theme_repo = theme_repo
        self.prompt = self._load_prompt()

    async def generate(
        self,
        positioning: ProjectPositioning,
        user_preferences: Optional[ThemePreferences] = None
    ) -> ThemeSet:
        """生成主题集合"""

        # 1. 分析定位确定主题方向
        theme_type = self._analyze_genre_theme_type(positioning.genre)

        # 2. 从主题库筛选
        candidate_themes = await self.theme_repo.query_by_type(theme_type)

        # 3. 用户偏好或自动选择
        if user_preferences and user_preferences.central_theme:
            primary = await self._customize_theme(
                user_preferences.central_theme,
                positioning
            )
        else:
            primary = await self._select_best_theme(
                candidate_themes,
                positioning
            )

        # 4. 选择次要主题
        secondary = await self._select_complementary_themes(
            primary,
            candidate_themes,
            max_count=2
        )

        # 5. 验证一致性
        consistency = await self._validate_consistency(
            primary,
            secondary
        )

        return ThemeSet(
            primary=primary,
            secondary=secondary,
            consistency=consistency
        )

    async def _select_best_theme(
        self,
        candidates: List[Theme],
        positioning: ProjectPositioning
    ) -> Theme:
        """从候选主题中选择最合适的"""

        # 构建选择提示
        prompt = self._build_selection_prompt(
            candidates,
            positioning
        )

        # LLM选择
        response = await self.llm.generate(
            prompt=prompt,
            response_format={"type": "json_object"}
        )

        result = json.loads(response)
        selected_id = result["selected_theme_id"]

        # 查找并返回
        for theme in candidates:
            if theme.id == selected_id:
                return theme

        # 默认返回第一个
        return candidates[0]

    def _analyze_genre_theme_type(
        self,
        genre: str
    ) -> str:
        """根据类型确定主题方向"""
        genre_theme_map = {
            "玄幻": "power",      # 力量主题
            "仙侠": "existence",  # 存在主题
            "武侠": "belonging",  # 归属主题
            "奇幻": "knowledge",  # 知识主题
        }
        return genre_theme_map.get(genre, "identity")

    async def _validate_consistency(
        self,
        primary: Theme,
        secondary: List[Theme]
    ) -> ThemeConsistency:
        """验证主题一致性"""

        # 检查主题兼容性
        issues = []

        for theme in secondary:
            if theme.opposite == primary.name:
                issues.append(
                    f"次要主题'{theme.name}'与主主题'{primary.name}'对立"
                )

        # 计算评分
        score = 1.0 - (len(issues) * 0.2)

        return ThemeConsistency(
            score=max(0, score),
            issues=issues
        )
```

---

### ConflictDesigner（冲突设计器）

```python
class ConflictDesigner:
    """冲突设计器"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.prompt = self._load_prompt()

    async def design(
        self,
        theme_set: ThemeSet,
        protagonist: ProtagonistInfo,
        world_context: WorldContext
    ) -> ConflictStructure:
        """设计冲突结构"""

        # 1. 设计外部冲突
        external = await self._design_external(
            theme_set,
            protagonist,
            world_context
        )

        # 2. 设计内部冲突
        internal = await self._design_internal(
            theme_set,
            external,
            protagonist
        )

        # 3. 建立关系
        relationship = await self._design_relationship(
            external,
            internal
        )

        # 4. 规划升级
        escalation = await self._design_escalation(
            external,
            internal
        )

        return ConflictStructure(
            external=external,
            internal=internal,
            relationship=relationship,
            escalation=escalation
        )

    async def _design_external(
        self,
        theme_set: ThemeSet,
        protagonist: ProtagonistInfo,
        world_context: WorldContext
    ) -> ExternalConflict:
        """设计外部冲突"""

        # 构建提示
        prompt = self._build_external_prompt(
            theme_set,
            protagonist,
            world_context
        )

        # LLM生成
        response = await self.llm.generate(
            prompt=prompt,
            response_format={"type": "json_object"}
        )

        result = json.loads(response)

        return ExternalConflict(**result)

    async def _design_internal(
        self,
        theme_set: ThemeSet,
        external: ExternalConflict,
        protagonist: ProtagonistInfo
    ) -> InternalConflict:
        """设计内部冲突"""

        # 内部冲突应该与外部冲突形成镜像
        prompt = self._build_internal_prompt(
            theme_set,
            external,
            protagonist
        )

        response = await self.llm.generate(
            prompt=prompt,
            response_format={"type": "json_object"}
        )

        result = json.loads(response)

        return InternalConflict(**result)

    async def _design_escalation(
        self,
        external: ExternalConflict,
        internal: InternalConflict
    ) -> List[ConflictEscalation]:
        """设计冲突升级路径"""

        escalation = []

        # 5个升级等级
        for level in range(1, 6):
            step = await self._design_escalation_step(
                level,
                external,
                internal,
                escalation
            )
            escalation.append(step)

        return escalation

    async def _design_escalation_step(
        self,
        level: int,
        external: ExternalConflict,
        internal: InternalConflict,
        previous_steps: List[ConflictEscalation]
    ) -> ConflictEscalation:
        """设计单个升级步骤"""

        # 确定章节位置
        chapter_ranges = {
            1: (1, 100),
            2: (101, 400),
            3: (401, 800),
            4: (801, 1400),
            5: (1401, 2000)
        }

        chapter_range = chapter_ranges.get(level, (1, 2000)

        prompt = f"""
        设计冲突升级第{level}级：

        外部冲突类型：{external.type}
        内部冲突类型：{internal.type}

        章节范围：{chapter_range[0]}-{chapter_range[1]}

        生成以下内容：
        1. trigger: 触发事件（一句话）
        2. escalation: 升级方式描述（2-3句话）
        3. stakes: 赌注如何提高（一句话）

        返回JSON格式。
        """

        response = await self.llm.generate(
            prompt=prompt,
            response_format={"type": "json_object"}
        )

        result = json.loads(response)

        return ConflictEscalation(
            level=level,
            chapter=random.randint(*chapter_range),
            **result
        )
```

---

### ArcPlanner（弧光规划器）

```python
class ArcPlanner:
    """角色弧光规划器"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.prompt = self._load_prompt()

    async def plan(
        self,
        theme_set: ThemeSet,
        conflict_structure: ConflictStructure,
        protagonist: ProtagonistInfo,
        story_length: StoryLength
    ) -> CharacterArc:
        """规划角色弧光"""

        total_chapters = story_length.totalChapters

        # 1. 定义起始和目标状态
        start_state = self._define_start_state(protagonist)
        goal_state = await self._define_goal_state(
            theme_set,
            start_state,
            story_length
        )

        # 2. 划分三阶段
        phases = await self._plan_phases(
            total_chapters,
            theme_set,
            conflict_structure
        )

        # 3. 规划成长指标
        metrics = await self._plan_metrics(
            start_state,
            goal_state,
            phases
        )

        # 4. 生成转折点
        turning_points = await self._generate_turning_points(
            phases,
            conflict_structure
        )

        return CharacterArc(
            startState=start_state,
            goalState=goal_state,
            phases=phases,
            metrics=metrics,
            turningPoints=turning_points
        )

    async def _plan_phases(
        self,
        total_chapters: int,
        theme_set: ThemeSet,
        conflict_structure: ConflictStructure
    ) -> ArcPhases:
        """规划三阶段成长"""

        # 标准比例：20% : 60% : 20%
        awakening_end = int(total_chapters * 0.2)
        conflict_end = int(total_chapters * 0.8)

        phases = {
            "awakening": await self._plan_awakening_phase(
                1, awakening_end, theme_set
            ),
            "conflict": await self._plan_conflict_phase(
                awakening_end + 1,
                conflict_end,
                theme_set,
                conflict_structure
            ),
            "transcendence": await self._plan_transcendence_phase(
                conflict_end + 1,
                total_chapters,
                theme_set
            )
        }

        return ArcPhases(**phases)

    async def _plan_awakening_phase(
        self,
        start_chapter: int,
        end_chapter: int,
        theme_set: ThemeSet
    ) -> ArcPhase:
        """规划觉醒阶段"""

        prompt = f"""
        规划角色成长的第一阶段：觉醒阶段

        章节范围：{start_chapter}-{end_chapter}
        主主题：{theme_set.primary.name}

        生成：
        1. objective: 阶段目标（一句话）
        2. triggerEvent: 触发事件（2-3句话）
        3. internalChange: 内心变化（2-3句话）
        4. milestone: 关键里程碑（一句话）
        5. test: 挑战、失败可能、成功条件

        返回JSON格式。
        """

        response = await self.llm.generate(
            prompt=prompt,
            response_format={"type": "json_object"}
        )

        result = json.loads(response)

        return ArcPhase(
            chapterRange=[start_chapter, end_chapter],
            **result
        )

    async def _generate_turning_points(
        self,
        phases: ArcPhases,
        conflict_structure: ConflictStructure
    ) -> List[TurningPoint]:
        """生成关键转折点"""

        turning_points = []

        # 每个阶段1-2个转折点
        all_phases = [
            phases.awakening,
            phases.conflict,
            phases.transcendence
        ]

        for phase in all_phases:
            num_points = random.randint(1, 2)
            for _ in range(num_points):
                chapter = random.randint(
                    phase.chapterRange[0],
                    phase.chapterRange[1]
                )

                tp = await self._generate_turning_point(
                    chapter,
                    conflict_structure
                )
                turning_points.append(tp)

        # 按章节排序
        turning_points.sort(key=lambda x: x.chapter)

        return turning_points

    async def _generate_turning_point(
        self,
        chapter: int,
        conflict_structure: ConflictStructure
    ) -> TurningPoint:
        """生成单个转折点"""

        prompt = f"""
        设计一个关键转折点：

        章节：{chapter}
        外部冲突：{conflict_structure.external.type}
        内部冲突：{conflict_structure.internal.type}

        生成：
        1. event: 事件描述（2-3句话）
        2. impact: 对主角的影响（2-3句话）
        3. before: 转折前状态（一句话）
        4. after: 转折后状态（一句话）

        返回JSON格式。
        """

        response = await self.llm.generate(
            prompt=prompt,
            response_format={"type": "json_object"}
        )

        result = json.loads(response)

        return TurningPoint(chapter=chapter, **result)
```

---

### BossDesigner（Boss设计器）

```python
class BossDesigner:
    """最终Boss设计器"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.prompt = self._load_prompt()

    async def design(
        self,
        theme_set: ThemeSet,
        protagonist_arc: CharacterArc,
        story_scope: StoryScope
    ) -> BossDefinition:
        """设计最终Boss"""

        # 1. 确定对立类型
        opposition_type = self._determine_opposition_type(
            theme_set,
            protagonist_arc
        )

        # 2. 设计对立关系
        opposition = await self._design_opposition(
            theme_set,
            opposition_type
        )

        # 3. 设计力量
        power = await self._design_power(
            protagonist_arc,
            story_scope
        )

        # 4. 设计动机与背景
        motivation = await self._design_motivation(
            opposition,
            theme_set
        )

        # 5. 规划对抗史
        encounters = await self._design_encounters(
            protagonist_arc,
            story_scope
        )

        # 6. 增加角色深度
        depth = await self._design_depth(
            opposition,
            motivation
        )

        # 7. 生成名称
        name_info = await self._generate_name(
            opposition_type,
            theme_set
        )

        return BossDefinition(
            id=f"boss-{uuid.uuid4()}",
            name=name_info["name"],
            title=name_info["title"],
            opposition=opposition,
            power=power,
            motivation=motivation,
            encounters=encounters,
            depth=depth
        )

    def _determine_opposition_type(
        self,
        theme_set: ThemeSet,
        protagonist_arc: CharacterArc
    ) -> str:
        """确定对立类型"""

        # 根据主题和弧光确定
        primary_theme = theme_set.primary.name

        type_map = {
            "逆天改命": "system",      # 天道化身
            "守护所爱": "nemesis",     # 宿敌
            "探索真理": "transcendent", # 超然存在
            "复仇雪恨": "mirror",      # 镜像型
        }

        return type_map.get(primary_theme, "nemesis")

    async def _design_encounters(
        self,
        protagonist_arc: CharacterArc,
        story_scope: StoryScope
    ) -> BossEncounters:
        """设计对抗历史"""

        total_chapters = story_scope.totalChapters

        # 初次相遇：前期
        first_encounter = await self._design_first_encounter(
            int(total_chapters * 0.15)
        )

        # 中期对抗：2-3次
        middle_encounters = []
        for i in range(3):
            chapter = int(total_chapters * (0.4 + i * 0.2))
            encounter = await self._design_middle_encounter(
                chapter,
                i + 1
            )
            middle_encounters.append(encounter)

        # 最终对决
        final_encounter = await self._design_final_encounter(
            int(total_chapters * 0.95)
        )

        return BossEncounters(
            firstEncounter=first_encounter,
            middleEncounters=middle_encounters,
            finalEncounter=final_encounter
        )

    async def _design_first_encounter(
        self,
        chapter: int
    ) -> dict:
        """设计初次相遇"""

        prompt = f"""
        设计主角与最终Boss的初次相遇：

        章节：{chapter}
        要求：主角被碾压，勉强逃脱，留下深刻印象

        生成：
        1. outcome: 相遇结果（2-3句话）
        2. impression: 给主角的印象（一句话）

        返回JSON格式。
        """

        response = await self.llm.generate(
            prompt=prompt,
            response_format={"type": "json_object"}
        )

        result = json.loads(response)

        return {
            "chapter": chapter,
            **result
        }

    async def _design_depth(
        self,
        opposition: BossOpposition,
        motivation: BossMotivation
    ) -> BossDepth:
        """设计角色深度"""

        # 根据类型确定深度
        if opposition.type == "system":
            # 体制型：值得同情但有复杂性
            return BossDepth(
                sympathetic=True,
                complexity=0.8,
                redemption=False
            )

        elif opposition.type == "mirror":
            # 镜像型：高复杂性，可能有救赎
            return BossDepth(
                sympathetic=True,
                complexity=0.9,
                redemption=True
            )

        else:
            # 其他类型：默认
            return BossDepth(
                sympathetic=False,
                complexity=0.6,
                redemption=False
            )
```

---

### ProgressionPlanner（推进阶段规划器）

```python
class ProgressionPlanner:
    """推进阶段规划器"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.prompt = self._load_prompt()

    async def plan(
        self,
        theme_set: ThemeSet,
        protagonist_arc: CharacterArc,
        story_length: StoryLength
    ) -> List[ProgressionStage]:
        """规划推进阶段"""

        total_chapters = story_length.totalChapters

        # 根据总章节数确定阶段数
        stage_count = self._determine_stage_count(total_chapters)

        # 计算每阶段章节数
        chapters_per_stage = total_chapters // stage_count

        # 生成各阶段
        stages = []
        for i in range(stage_count):
            stage_num = i + 1
            start_chapter = i * chapters_per_stage + 1
            end_chapter = (i + 1) * chapters_per_stage

            if i == stage_count - 1:
                end_chapter = total_chapters

            stage = await self._design_stage(
                stage_num,
                start_chapter,
                end_chapter,
                theme_set,
                protagonist_arc,
                i < stage_count - 1  # 是否有下一阶段
            )

            stages.append(stage)

        return stages

    def _determine_stage_count(self, total_chapters: int) -> int:
        """根据总章节数确定阶段数"""

        if total_chapters <= 500:
            return 4
        elif total_chapters <= 1000:
            return 5
        elif total_chapters <= 1500:
            return 6
        else:
            return 7

    async def _design_stage(
        self,
        stage_number: int,
        start_chapter: int,
        end_chapter: int,
        theme_set: ThemeSet,
        protagonist_arc: CharacterArc,
        has_next: bool
    ) -> ProgressionStage:
        """设计单个推进阶段"""

        # 阶段名称模板
        stage_names = [
            "初入江湖",
            "崭露头角",
            "遭遇挫折",
            "蜕变成长",
            "巅峰对决",
            "超越飞升",
            "永恒传说"
        ]

        name = stage_names[stage_number - 1] if stage_number <= len(stage_names) else f"第{stage_number}阶段"

        prompt = f"""
        设计故事推进第{stage_number}阶段：

        阶段名称：{name}
        章节范围：{start_chapter}-{end_chapter}
        主主题：{theme_set.primary.name}

        生成：
        1. objective: 核心目标（一句话）
        2. obstacles: 主要障碍和次要障碍
        3. growth: 力量、人脉、认知的提升
        4. theme: 体现主题的方面和学到的教训
        5. transition: 触发事件和下一阶段ID

        返回JSON格式。
        """

        response = await self.llm.generate(
            prompt=prompt,
            response_format={"type": "json_object"}
        )

        result = json.loads(response)

        return ProgressionStage(
            id=f"ps-{uuid.uuid4()}",
            stageNumber=stage_number,
            name=name,
            chapterRange=[start_chapter, end_chapter],
            **result
        )
```

---

### ThemeValidator（主题验证器）

```python
class ThemeValidator:
    """主题验证器"""

    async def validate_all(
        self,
        theme_set: ThemeSet,
        conflict_structure: ConflictStructure,
        protagonist_arc: CharacterArc,
        boss_definition: BossDefinition,
        progression_stages: List[ProgressionStage]
    ) -> ValidationReport:
        """全面验证"""

        # 1. 各维度评分
        dimensions = {
            "themeClarity": self._validate_theme_clarity(theme_set),
            "conflictDepth": self._validate_conflict_depth(conflict_structure),
            "arcConsistency": self._validate_arc_consistency(
                protagonist_arc,
                theme_set
            ),
            "bossRelevance": self._validate_boss_relevance(
                boss_definition,
                theme_set
            ),
            "pacing": self._validate_pacing(progression_stages)
        }

        # 2. 整体评分
        overall_score = sum(dimensions.values()) / len(dimensions)

        # 3. 问题检测
        issues = self._detect_issues(
            theme_set,
            conflict_structure,
            protagonist_arc,
            boss_definition,
            progression_stages,
            dimensions
        )

        # 4. 优势总结
        strengths = self._identify_strengths(dimensions)

        # 5. 生成建议
        recommendations = self._generate_recommendations(
            issues,
            dimensions
        )

        return ValidationReport(
            overallScore=overall_score,
            dimensions=dimensions,
            issues=issues,
            strengths=strengths,
            recommendations=recommendations
        )

    def _validate_theme_clarity(self, theme_set: ThemeSet) -> float:
        """验证主题清晰度"""

        score = 0.5  # 基础分

        # 主主题明确
        if theme_set.primary and theme_set.primary.valueStatement:
            score += 0.3

        # 关键词充分
        if theme_set.primary.keywords and len(theme_set.primary.keywords) >= 3:
            score += 0.1

        # 一致性高
        if theme_set.consistency.score >= 0.8:
            score += 0.1

        return min(1.0, score)

    def _validate_conflict_depth(self, conflict: ConflictStructure) -> float:
        """验证冲突深度"""

        score = 0.0

        # 有外部冲突
        if conflict.external:
            score += 0.3

        # 有内部冲突
        if conflict.internal:
            score += 0.3

        # 内外冲突有关联
        if conflict.relationship:
            score += 0.2

        # 有升级路径
        if conflict.escalation and len(conflict.escalation) >= 3:
            score += 0.2

        return min(1.0, score)

    def _detect_issues(
        self,
        theme_set: ThemeSet,
        conflict_structure: ConflictStructure,
        protagonist_arc: CharacterArc,
        boss_definition: BossDefinition,
        progression_stages: List[ProgressionStage],
        dimensions: dict
    ) -> List[ValidationIssue]:
        """检测问题"""

        issues = []

        # 检查主题清晰度
        if dimensions["themeClarity"] < 0.7:
            issues.append(ValidationIssue(
                severity="critical",
                category="theme",
                description="主题表达不够清晰",
                suggestion="建议明确价值陈述，增加更多关键词"
            ))

        # 检查冲突深度
        if dimensions["conflictDepth"] < 0.6:
            issues.append(ValidationIssue(
                severity="warning",
                category="conflict",
                description="冲突层次不够丰富",
                suggestion="建议增加内部冲突或提升内外冲突的关联"
            ))

        # 检查Boss相关性
        if dimensions["bossRelevance"] < 0.8:
            issues.append(ValidationIssue(
                severity="warning",
                category="boss",
                description="Boss与主题对立不够明显",
                suggestion="建议强化Boss的哲学对立或力量对比"
            ))

        # 检查节奏
        if dimensions["pacing"] < 0.6:
            issues.append(ValidationIssue(
                severity="info",
                category="pacing",
                description="阶段节奏可能不够平衡",
                suggestion="检查各阶段章节数分配是否合理"
            ))

        return issues
```

---

## 1.4 关键算法

### 主题选择算法

```python
async def select_best_theme(
    candidates: List[Theme],
    positioning: ProjectPositioning
) -> Theme:
    """选择最合适的主题"""

    # 计算每个主题的匹配分数
    scores = []
    for theme in candidates:
        score = 0.0

        # 1. 类型匹配
        if positioning.genre in theme.metadata.applicableGenres:
            score += 0.3

        # 2. 基调匹配
        tone_match = {
            ("热血", "power"): 0.2,
            ("暗黑", "existence"): 0.2,
            ("轻松", "belonging"): 0.2,
        }
        score += tone_match.get((positioning.tone, theme.metadata.type), 0)

        # 3. 流行度调整（避免过于常见）
        popularity_adjust = 0.1 * (1 - theme.metadata.popularity)
        score += popularity_adjust

        scores.append((theme, score))

    # 按分数排序
    scores.sort(key=lambda x: x[1], reverse=True)

    # 返回最高分的主题
    return scores[0][0]
```

---

### 冲突升级算法

```python
def calculate_escalation_curve(
    total_chapters: int,
    num_levels: int = 5
) -> List[Tuple[int, float]]:
    """计算冲突升级曲线

    返回: [(章节, 强度), ...]
    """

    # 使用指数曲线
    # 强度从0.2到1.0

    curve = []
    chapter_step = total_chapters / num_levels

    for i in range(num_levels):
        chapter = int((i + 0.5) * chapter_step)

        # 指数增长
        intensity = 0.2 + 0.8 * ((i + 1) / num_levels) ** 1.5

        curve.append((chapter, min(1.0, intensity)))

    return curve
```

---

### 弧光阶段划分算法

```python
def calculate_arc_phases(
    total_chapters: int,
    arc_type: str = "standard"
) -> Dict[str, Tuple[int, int]]:
    """计算弧光阶段划分

    标准三阶段比例：20% : 60% : 20%
    """

    if arc_type == "standard":
        awakening_end = int(total_chapters * 0.2)
        conflict_end = int(total_chapters * 0.8)

        return {
            "awakening": (1, awakening_end),
            "conflict": (awakening_end + 1, conflict_end),
            "transcendence": (conflict_end + 1, total_chapters)
        }

    elif arc_type == "fast_start":
        # 快速开局：10% : 70% : 20%
        awakening_end = int(total_chapters * 0.1)
        conflict_end = int(total_chapters * 0.8)

        return {
            "awakening": (1, awakening_end),
            "conflict": (awakening_end + 1, conflict_end),
            "transcendence": (conflict_end + 1, total_chapters)
        }

    # 默认标准
    return calculate_arc_phases(total_chapters, "standard")
```

---

## 1.5 配置说明

```python
from pydantic import BaseModel

class ThemeEngineConfig(BaseModel):
    """故事母题引擎配置"""

    # LLM配置
    llm_model: str = "gpt-4"
    llm_temperature: float = 0.7
    llm_max_tokens: int = 2000

    # 主题配置
    max_secondary_themes: int = 2
    theme_consistency_threshold: float = 0.7

    # 冲突配置
    min_escalation_levels: int = 3
    max_escalation_levels: int = 5

    # 弧光配置
    default_arc_type: str = "standard"
    min_turning_points: int = 3
    max_turning_points: int = 5

    # Boss配置
    boss_encounter_count: int = 3

    # 推进阶段配置
    min_stages: int = 4
    max_stages: int = 7

    # 验证配置
    validation_thresholds: dict = {
        "themeClarity": 0.7,
        "conflictDepth": 0.6,
        "arcConsistency": 0.7,
        "bossRelevance": 0.8,
        "pacing": 0.6
    }
```

---

## 1.6 错误处理

```python
class ThemeEngineError(Exception):
    """故事母题引擎基础错误"""
    pass

class ThemeGenerationError(ThemeEngineError):
    """主题生成失败"""
    pass

class ConflictDesignError(ThemeEngineError):
    """冲突设计失败"""
    pass

class ArcPlanningError(ThemeEngineError):
    """弧光规划失败"""
    pass

class ValidationError(ThemeEngineError):
    """验证失败"""

    def __init__(self, report: ValidationReport):
        self.report = report
        super().__init__(f"验证失败，整体评分: {report.overallScore}")
```

---

## 1.7 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 主题选择 | 预先计算匹配分数 | 减少LLM调用 |
| 冲突生成 | 并行生成内外冲突 | 50%时间减少 |
| 阶段规划 | 复用模板快速生成 | 30%时间减少 |
| 缓存 | Redis缓存主题模板 | 90%命中率 |

---

## 1.8 日志规范

```python
import structlog

logger = structlog.get_logger()

class StoryThemeEngine:
    async def generate_story_core(self, input_data: StoryCoreInput):
        logger.info(
            "开始生成故事核心",
            project_id=input_data.project_id,
            genre=input_data.project_positioning.genre
        )

        try:
            theme_set = await self.theme_generator.generate(...)
            logger.info(
                "主题生成完成",
                primary_theme=theme_set.primary.name,
                consistency_score=theme_set.consistency.score
            )

            # ... 其他步骤

        except Exception as e:
            logger.error(
                "故事核心生成失败",
                project_id=input_data.project_id,
                error=str(e),
                exc_info=True
            )
            raise
```

---

## 1.9 LLM提示词设计

### 主题生成提示词

```text
你是一位资深的小说创作顾问，专门帮助作者设计小说的核心主题。

# 任务
根据项目定位生成一个核心主题。

# 输入信息
- 小说类型：{genre}
- 目标读者：{target_audience}
- 基调：{tone}

# 输出要求
生成JSON格式，包含：
1. name: 主题名称（2-4字，如"逆天改命"）
2. description: 详细描述（100-200字）
3. keywords: 关键词列表（3-5个）
4. valueStatement: 价值陈述（一句话，如"我命由我不由天"）
5. philosophicalQuestion: 哲学问题（引发思考）
6. opposite: 对立主题名称

# 注意事项
- 主题要符合{genre}类型的传统
- 价值陈述要简洁有力
- 哲学问题要有深度但不晦涩
```

### 冲突设计提示词

```text
你是一位资深的小说剧情设计师，专门设计多层次冲突结构。

# 任务
为主题设计外部冲突和内部冲突。

# 输入信息
- 主主题：{primary_theme}
- 主角背景：{protagonist_background}
- 世界类型：{world_type}

# 输出要求
生成JSON格式：
1. external: 外部冲突
   - type: 冲突类型（character/organization/world/fate）
   - antagonist: 对立者描述
   - conflictPoints: 3-5个具体冲突点
2. internal: 内部冲突
   - type: 冲突类型（belief/desire/identity）
   - description: 内心挣扎描述
   - opposingElements: 对立要素

# 注意事项
- 外部冲突要与主题相关
- 内部冲突要能引发读者共鸣
- 内外冲突要有关联性
```

### Boss设计提示词

```text
你是一位资深的小说角色设计师，专门设计具有深度的最终Boss。

# 任务
设计一个与主角主题对立的最终Boss。

# 输入信息
- 主主题：{protagonist_theme}
- 对立类型：{opposition_type}
- 主角最终力量：{protagonist_final_power}

# 输出要求
生成JSON格式：
1. name: Boss名字
2. title: 称号/头衔
3. opposition: 对立关系
   - theme: 对立主题
   - type: 类型（mirror/nemesis/system/transcendent）
4. power: 力量设计
   - finalLevel: 最终力量描述
   - specialAbilities: 特殊能力
5. motivation: 动机与背景
   - primary: 主要动机
   - philosophy: 哲学理念
6. depth: 角色深度
   - sympathetic: 是否值得同情
   - complexity: 复杂度(0-1)

# 注意事项
- Boss要有复杂性，非单纯反派
- 理念对立要明确
- 力量要有独特性
```
