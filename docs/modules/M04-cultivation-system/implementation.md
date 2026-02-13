# M04 - 修炼体系生成器 - 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 语言 | Python | 3.11+ | 异步支持 |
| 框架 | FastAPI | 0.109+ | REST API |
| 数据库 | PostgreSQL | 15+ | JSONB存储 |
| 缓存 | Redis | 7+ | 热数据缓存 |
| LLM | OpenAI/DeepSeek | - | 内容生成 |
| 验证 | Pydantic | 2.0+ | 数据验证 |

---

## 1.2 目录结构

```
src/modules/cultivation-system/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── engine.py              # 引擎主类
│   ├── realm_generator.py     # 境界序列生成
│   ├── minor_stage.py         # 小境界划分
│   ├── breakthrough.py        # 突破条件设计
│   ├── progression.py         # 成长节奏规划
│   └── power_system.py        # 战力体系设计
├── models/
│   ├── __init__.py
│   ├── schemas.py             # Pydantic模型
│   └── database.py            # 数据库模型
├── api/
│   ├── __init__.py
│   └── routes.py              # API路由
├── config/
│   ├── __init__.py
│   └── settings.py            # 配置
├── prompts/
│   ├── __init__.py
│   └── templates.py           # LLM提示词模板
└── tests/
    ├── __init__.py
    ├── test_engine.py
    ├── test_realm_generator.py
    └── test_api.py
```

---

## 1.3 核心类设计

### CultivationSystemEngine

修炼体系生成引擎主类。

```python
from typing import Optional, Dict, Any
from pydantic import BaseModel
import asyncpg
from openai import AsyncOpenAI

class CultivationSystemConfig(BaseModel):
    """修炼体系配置"""
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 4000
    default_realm_count: int = 9
    default_story_length: int = 2000
    enable_cache: bool = True

class CultivationSystemEngine:
    """修炼体系生成引擎"""

    def __init__(
        self,
        config: CultivationSystemConfig,
        db_pool: asyncpg.Pool,
        redis_client,
        llm_client: AsyncOpenAI
    ):
        self.config = config
        self.db_pool = db_pool
        self.redis = redis_client
        self.llm = llm_client

        # 子模块
        self.realm_generator = RealmGenerator(self)
        self.minor_stage_divider = MinorStageDivider(self)
        self.breakthrough_designer = BreakthroughDesigner(self)
        self.progression_planner = ProgressionPlanner(self)
        self.power_system_designer = PowerSystemDesigner(self)

    async def generate(
        self,
        project_id: str,
        world_rules: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None
    ) -> CultivationSystem:
        """生成完整修炼体系"""

        # 1. 生成境界序列
        realms = await self.realm_generator.generate(
            world_rules=world_rules,
            story_length=options.get("story_length", self.config.default_story_length),
            realm_count=options.get("realm_count", self.config.default_realm_count)
        )

        # 2. 划分小境界
        minor_realms = await self.minor_stage_divider.divide(
            realms=realms,
            division_type=options.get("division_type", "four_stage")
        )

        # 3. 设计突破条件
        breakthrough_conditions = await self.breakthrough_designer.design(
            realms=realms,
            world_rules=world_rules
        )

        # 4. 规划成长节奏
        progression_pacing = await self.progression_planner.plan(
            realms=realms,
            story_length=options.get("story_length", self.config.default_story_length)
        )

        # 5. 设计战力体系
        power_system = await self.power_system_designer.design(
            realms=realms,
            world_rules=world_rules
        )

        # 6. 组装完整系统
        system = CultivationSystem(
            id=generate_id(),
            projectId=project_id,
            version=1,
            realms=realms,
            minorRealms=minor_realms,
            breakthroughConditions=breakthrough_conditions,
            progressionPacing=progression_pacing,
            powerSystem=power_system,
            specialRealms=await self._design_special_realms(realms, world_rules)
        )

        # 7. 保存到数据库
        await self._save_system(system)

        return system

    async def get_realm_at_chapter(
        self,
        project_id: str,
        chapter: int
    ) -> ChapterRealmMapping:
        """获取指定章节的境界状态"""
        cache_key = f"{project_id}:realm_mapping:{chapter}"

        # 尝试从缓存获取
        cached = await self.redis.get(cache_key)
        if cached:
            return ChapterRealmMapping(**json.loads(cached))

        # 从数据库计算
        system = await self._get_system(project_id)
        mapping = self._calculate_realm_at_chapter(system, chapter)

        # 缓存结果
        await self.redis.setex(
            cache_key,
            3600,
            json.dumps(mapping.dict())
        )

        return mapping

    async def compare_power(
        self,
        project_id: str,
        entity_a: Dict[str, Any],
        entity_b: Dict[str, Any]
    ) -> PowerComparison:
        """比较两个角色的战力"""
        system = await self._get_system(project_id)

        power_a = self._calculate_power(
            system.powerSystem,
            entity_a["realm"],
            entity_a.get("minor_stage", "中期")
        )
        power_b = self._calculate_power(
            system.powerSystem,
            entity_b["realm"],
            entity_b.get("minor_stage", "中期")
        )

        return PowerComparison(
            entityA={**entity_a, "power": power_a},
            entityB={**entity_b, "power": power_b},
            comparison=self._analyze_power_comparison(power_a, power_b, system)
        )

    def _calculate_realm_at_chapter(
        self,
        system: CultivationSystem,
        chapter: int
    ) -> ChapterRealmMapping:
        """根据章节计算境界"""
        for realm_mapping in system.progressionPacing.realmChapters:
            if realm_mapping.startChapter <= chapter <= realm_mapping.endChapter:
                # 计算小境界
                realm = next(r for r in system.realms if r.name == realm_mapping.realm)
                minor_stage = self._get_minor_stage_at_chapter(
                    realm,
                    chapter,
                    realm_mapping
                )
                progress = self._calculate_stage_progress(
                    realm,
                    chapter,
                    realm_mapping
                )

                return ChapterRealmMapping(
                    chapter=chapter,
                    realm=realm_mapping.realm,
                    minorStage=minor_stage,
                    progress=progress
                )

        # 超出范围，返回最终境界
        final_realm = system.realms[-1]
        return ChapterRealmMapping(
            chapter=chapter,
            realm=final_realm.name,
            minorStage=final_realm.minorStages[-1].name,
            progress=1.0
        )
```

---

### RealmGenerator

境界序列生成器。

```python
class RealmGenerator:
    """境界序列生成器"""

    def __init__(self, engine: CultivationSystemEngine):
        self.engine = engine
        self.templates = self._load_realm_templates()

    async def generate(
        self,
        world_rules: Dict[str, Any],
        story_length: int,
        realm_count: Optional[int] = None
    ) -> List[Realm]:
        """生成境界序列"""

        # 确定境界数量
        if realm_count is None:
            realm_count = self._calculate_realm_count(story_length)

        # 选择模板类型
        template_type = self._select_template_type(world_rules)

        # 生成境界名称和特征
        realms = await self._generate_realms(
            template_type=template_type,
            count=realm_count,
            world_rules=world_rules
        )

        # 分配章节范围
        realms = self._assign_chapter_ranges(realms, story_length)

        # 设计境界特征
        realms = await self._design_realm_characteristics(realms, world_rules)

        return realms

    def _calculate_realm_count(self, story_length: int) -> int:
        """根据故事长度计算境界数量"""
        # 平均每个境界200-300章
        base_count = story_length // 250

        # 确保7-12个境界
        return max(7, min(12, base_count))

    async def _generate_realms(
        self,
        template_type: str,
        count: int,
        world_rules: Dict[str, Any]
    ) -> List[Realm]:
        """生成境界"""

        prompt = self._build_realm_generation_prompt(
            template_type=template_type,
            count=count,
            world_rules=world_rules
        )

        response = await self.engine.llm.chat.completions.create(
            model=self.engine.config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.engine.config.temperature,
            max_tokens=self.engine.config.max_tokens
        )

        realms_data = self._parse_realms_response(response.choices[0].message.content)

        return [Realm(**data) for data in realms_data]

    def _assign_chapter_ranges(
        self,
        realms: List[Realm],
        story_length: int
    ) -> List[Realm]:
        """分配章节范围"""

        # 根据境界重要性分配章节
        weights = self._calculate_realm_weights(realms)
        total_weight = sum(weights)

        current_chapter = 1
        for i, realm in enumerate(realms):
            # 计算该境界应占章节数
            if i == len(realms) - 1:
                # 最后一个境界取剩余所有章节
                chapter_count = story_length - current_chapter + 1
            else:
                chapter_count = int((weights[i] / total_weight) * story_length)

            realm.chapterRange = ChapterRange(
                start=current_chapter,
                end=current_chapter + chapter_count - 1,
                count=chapter_count
            )

            current_chapter += chapter_count

        return realms

    def _calculate_realm_weights(self, realms: List[Realm]) -> List[int]:
        """计算境界权重"""
        weights = []
        for i, realm in enumerate(realms):
            # 前期境界权重较低，中期最高，后期略低
            if i < len(realms) // 3:
                weight = 1  # 前期
            elif i < 2 * len(realms) // 3:
                weight = 2  # 中期（高潮）
            else:
                weight = 1.5  # 后期
            weights.append(weight)
        return weights
```

---

### MinorStageDivider

小境界划分器。

```python
class MinorStageDivider:
    """小境界划分器"""

    def __init__(self, engine: CultivationSystemEngine):
        self.engine = engine
        self.division_templates = {
            "four_stage": ["初期", "中期", "后期", "圆满"],
            "nine_stage": [f"{i}转" for i in range(1, 10)],
            "three_stage": ["初期", "中期", "后期"]
        }

    async def divide(
        self,
        realms: List[Realm],
        division_type: str = "four_stage"
    ) -> MinorRealmsConfig:
        """划分小境界"""

        config = MinorRealmsConfig(
            type=division_type,
            templates={
                "fourStage": self.division_templates["four_stage"],
                "nineStage": self.division_templates["nine_stage"],
                "threeStage": self.division_templates["three_stage"]
            },
            breakthroughDifficulty=[]
        )

        # 为每个境界划分小境界
        for realm in realms:
            stages = self._divide_realm(realm, division_type)
            realm.minorStages = stages

            # 添加突破难度
            for stage in stages:
                config.breakthroughDifficulty.append({
                    "stage": stage.name,
                    "difficulty": self._calculate_breakthrough_difficulty(stage, realm),
                    "timeMultiplier": self._calculate_time_multiplier(stage, realm)
                })

        return config

    def _divide_realm(
        self,
        realm: Realm,
        division_type: str
    ) -> List[MinorStage]:
        """划分单个境界"""

        stage_names = self.division_templates.get(
            division_type,
            self.division_templates["four_stage"]
        )

        stages = []
        remaining_percentage = 1.0

        for i, name in enumerate(stage_names):
            # 最后一个阶段取剩余百分比
            if i == len(stage_names) - 1:
                percentage = remaining_percentage
            else:
                percentage = remaining_percentage / (len(stage_names) - i)
                remaining_percentage -= percentage

            # 计算战力倍数
            power_multiplier = self._calculate_stage_power_multiplier(i, len(stage_names))

            stage = MinorStage(
                name=name,
                sequence=i + 1,
                percentage=percentage,
                powerMultiplier=power_multiplier,
                characteristics=self._get_stage_characteristics(name, realm),
                requirements=self._get_stage_requirements(name, realm)
            )
            stages.append(stage)

        return stages

    def _calculate_stage_power_multiplier(
        self,
        index: int,
        total: int
    ) -> float:
        """计算小境界战力倍数"""
        base = 1.0
        increment = 0.2  # 每个小境界增加20%
        return base + (index * increment)
```

---

### BreakthroughDesigner

突破条件设计器。

```python
class BreakthroughDesigner:
    """突破条件设计器"""

    def __init__(self, engine: CultivationSystemEngine):
        self.engine = engine

    async def design(
        self,
        realms: List[Realm],
        world_rules: Dict[str, Any]
    ) -> BreakthroughConditionsMap:
        """设计突破条件"""

        conditions_map = BreakthroughConditionsMap(
            conditions=[],
            generalRules=self._get_general_rules(world_rules)
        )

        # 为每个境界设计突破条件
        for i in range(len(realms) - 1):
            from_realm = realms[i]
            to_realm = realms[i + 1]

            condition = await self._design_breakthrough_condition(
                from_realm,
                to_realm,
                world_rules
            )

            conditions_map.conditions.append({
                "fromRealm": from_realm.name,
                "toRealm": to_realm.name,
                "conditions": condition
            })

            from_realm.breakthrough = {
                "targetRealm": to_realm.name,
                "conditions": condition
            }

        return conditions_map

    async def _design_breakthrough_condition(
        self,
        from_realm: Realm,
        to_realm: Realm,
        world_rules: Dict[str, Any]
    ) -> BreakthroughConditions:
        """设计单个突破条件"""

        prompt = self._build_breakthrough_prompt(
            from_realm=from_realm,
            to_realm=to_realm,
            world_rules=world_rules
        )

        response = await self.engine.llm.chat.completions.create(
            model=self.engine.config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=2000
        )

        condition_data = self._parse_breakthrough_response(
            response.choices[0].message.content
        )

        # 计算失败率（境界越高失败率越高）
        base_failure_rate = 0.1 + (from_realm.sequence * 0.05)
        condition_data["risks"]["failureRate"] = min(0.8, base_failure_rate)

        return BreakthroughConditions(**condition_data)

    def _calculate_failure_rate(self, realm_sequence: int) -> float:
        """计算失败率"""
        # 基础失败率10%，每提升一个大境界增加5%
        return min(0.8, 0.1 + (realm_sequence * 0.05))
```

---

### ProgressionPlanner

成长节奏规划器。

```python
class ProgressionPlanner:
    """成长节奏规划器"""

    def __init__(self, engine: CultivationSystemEngine):
        self.engine = engine

    async def plan(
        self,
        realms: List[Realm],
        story_length: int
    ) -> ProgressionPacing:
        """规划成长节奏"""

        # 境界-章节映射
        realm_chapters = []
        for realm in realms:
            milestones = self._generate_milestones(realm)
            realm_chapters.append({
                "realm": realm.name,
                "startChapter": realm.chapterRange.start,
                "endChapter": realm.chapterRange.end,
                "chapterCount": realm.chapterRange.count,
                "milestones": milestones
            })

        # 突破节奏
        breakthrough_rhythm = self._calculate_breakthrough_rhythm(realms, story_length)

        # 战力曲线
        power_curve = await self._generate_power_curve(realms, story_length)

        # 高潮节点
        climaxes = self._identify_climaxes(realms, realm_chapters)

        return ProgressionPacing(
            realmChapters=realm_chapters,
            breakthroughRhythm=breakthrough_rhythm,
            powerCurve=power_curve,
            climaxes=climaxes
        )

    def _generate_milestones(self, realm: Realm) -> List[Dict]:
        """生成里程碑"""
        milestones = []

        # 每个小境界结束是一个里程碑
        current_chapter = realm.chapterRange.start
        for stage in realm.minorStages:
            stage_chapters = int(realm.chapterRange.count * stage.percentage)

            for i, sub_stage in enumerate(self._get_sub_stages(stage)):
                milestone_chapter = current_chapter + int(stage_chapters * (i + 1) / len(sub_stage))

                milestones.append({
                    "chapter": milestone_chapter,
                    "event": f"突破至{stage.name}",
                    "breakthrough": True,
                    "minorStage": stage.name,
                    "importance": "medium" if i < len(sub_stage) - 1 else "high"
                })

            current_chapter += stage_chapters

        return milestones

    def _calculate_breakthrough_rhythm(
        self,
        realms: List[Realm],
        story_length: int
    ) -> Dict:
        """计算突破节奏"""
        total_breakthroughs = sum(len(r.minorStages) for r in realms)
        avg_interval = story_length / total_breakthroughs

        # 大突破（大境界）
        major_breakthroughs = [
            r.chapterRange.start for r in realms[1:]
        ]

        return {
            "interval": avg_interval,
            "variance": avg_interval * 0.3,  # 30%的变化幅度
            "majorBreakthroughs": major_breakthroughs,
            "minorBreakthroughs": []  # 小突破章节太多，不全部列出
        }

    async def _generate_power_curve(
        self,
        realms: List[Realm],
        story_length: int
    ) -> List[Dict]:
        """生成战力曲线"""
        curve = []

        for chapter in range(1, story_length + 1, 50):  # 每50章采样一次
            realm_at_chapter = self._find_realm_at_chapter(realms, chapter)
            power = self._estimate_power_at_chapter(realms, chapter)

            curve.append({
                "chapter": chapter,
                "powerLevel": power,
                "realm": realm_at_chapter.name if realm_at_chapter else "unknown",
                "description": f"第{chapter}章战力水平"
            })

        return curve
```

---

### PowerSystemDesigner

战力体系设计器。

```python
class PowerSystemDesigner:
    """战力体系设计器"""

    def __init__(self, engine: CultivationSystemEngine):
        self.engine = engine

    async def design(
        self,
        realms: List[Realm],
        world_rules: Dict[str, Any]
    ) -> PowerSystem:
        """设计战力体系"""

        # 境界战力
        realm_power = self._calculate_realm_power(realms)

        # 跨界战斗规则
        crossRealm = await self._design_cross_realm_rules(realms, world_rules)

        # 战力倍数
        multipliers = self._define_multipliers()

        # 特殊情况
        exceptions = await self._define_exceptions(realms, world_rules)

        # 战力计算
        calculation = self._define_calculation_method()

        return PowerSystem(
            realmPower=realm_power,
            crossRealm=crossRealm,
            multipliers=multipliers,
            exceptions=exceptions,
            calculation=calculation
        )

    def _calculate_realm_power(self, realms: List[Realm]) -> List[Dict]:
        """计算各境界战力"""
        realm_power = []
        base_power = 100  # 第一个境界的基础战力

        for realm in realms:
            power_range = [
                int(base_power * 0.8),
                int(base_power * 1.2)
            ]

            realm_power.append({
                "realm": realm.name,
                "basePower": base_power,
                "powerRange": power_range,
                "characteristics": self._get_power_characteristics(realm)
            })

            # 下一境界战力提升3-5倍
            base_power = int(base_power * random.uniform(3, 5))

        return realm_power

    async def _design_cross_realm_rules(
        self,
        realms: List[Realm],
        world_rules: Dict[str, Any]
    ) -> Dict:
        """设计跨界战斗规则"""

        prompt = self._build_cross_realm_prompt(world_rules)

        response = await self.engine.llm.chat.completions.create(
            model=self.engine.config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=1500
        )

        rules = self._parse_cross_realm_response(response.choices[0].message.content)

        # 添加具体示例
        examples = []
        for i in range(min(3, len(realms) - 1)):
            examples.append({
                "lowRealm": realms[i].name,
                "highRealm": realms[i + 1].name,
                "method": "利用战术、法宝、环境优势",
                "outcome": "极度困难，需要特殊条件"
            })

        rules["examples"] = examples
        return rules

    def _define_multipliers(self) -> Dict:
        """定义战力倍数"""
        return {
            "sameRealm": 1.0,
            "sameRealmMinor": 1.2,
            "oneMinorHigher": 1.5,
            "oneMajorHigher": 4.0
        }
```

---

## 1.4 关键算法

### 境界生成算法

**描述**：根据世界规则和故事长度生成完整的境界序列

**步骤**：
1. 根据故事长度计算境界数量（7-12个）
2. 选择境界模板类型（修仙、魔法、武道等）
3. 调用LLM生成境界名称和特征
4. 分配章节范围（权重：中期>后期>前期）
5. 设计每个境界的核心能力

**复杂度**：O(n) - n为境界数量

---

### 战力计算算法

**描述**：计算角色在指定境界的战力值

**步骤**：
1. 获取境界基础战力
2. 应用小境界倍数
3. 考虑特殊因素（年龄、体质、法宝等）
4. 计算最终战力

**公式**：
```
final_power = base_power × minor_multiplier × (1 + special_bonus)
```

**复杂度**：O(1)

---

### 章节境界映射算法

**描述**：根据章节号快速查询角色所在境界

**优化**：
1. 使用Redis缓存映射结果
2. 境界章节范围预计算
3. 二分查找优化

**步骤**：
1. 检查缓存
2. 若无缓存，查询境界章节范围
3. 计算小境界进度
4. 缓存结果（1小时）

**复杂度**：O(log n) - n为境界数量

---

## 1.5 配置说明

```python
class CultivationSystemConfig(BaseModel):
    """修炼体系配置"""

    # LLM配置
    model: str = Field(default="gpt-4o", description="LLM模型")
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=4000, ge=1000, le=16000)

    # 默认参数
    default_realm_count: int = Field(default=9, ge=7, le=12)
    default_story_length: int = Field(default=2000, ge=500)

    # 功能开关
    enable_cache: bool = Field(default=True)
    enable_async: bool = Field(default=True)

    # 高级配置
    breakthrough_difficulty_curve: str = Field(
        default="exponential",
        description="突破难度曲线类型"
    )
    power_progression_type: str = Field(
        default="geometric",
        description="战力增长类型"
    )
```

**配置项**：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| model | str | "gpt-4o" | LLM模型 |
| temperature | float | 0.7 | 生成温度 |
| max_tokens | int | 4000 | 最大token数 |
| default_realm_count | int | 9 | 默认境界数量 |
| default_story_length | int | 2000 | 默认故事长度 |
| enable_cache | bool | True | 启用缓存 |
| breakthrough_difficulty_curve | str | "exponential" | 难度曲线 |

---

## 1.6 错误处理

```python
class CultivationSystemError(Exception):
    """修炼体系错误基类"""
    pass

class RealmGenerationError(CultivationSystemError):
    """境界生成错误"""
    def __init__(self, message: str, realm_index: int = None):
        self.realm_index = realm_index
        super().__init__(message)

class BreakthroughDesignError(CultivationSystemError):
    """突破条件设计错误"""
    pass

class PowerCalculationError(CultivationSystemError):
    """战力计算错误"""
    pass

class InvalidChapterError(CultivationSystemError):
    """无效章节号"""
    def __init__(self, chapter: int, valid_range: tuple):
        self.chapter = chapter
        self.valid_range = valid_range
        super().__init__(
            f"Chapter {chapter} is out of valid range {valid_range}"
        )
```

**错误处理策略**：

| 错误类型 | 条件 | 处理方式 |
|---------|------|----------|
| RealmGenerationError | LLM生成失败 | 使用模板重试1次，仍失败则报错 |
| BreakthroughDesignError | 突破条件不合理 | 记录警告，使用默认配置 |
| PowerCalculationError | 战力计算异常 | 返回基础战力，记录日志 |
| InvalidChapterError | 章节号超出范围 | 返回最近的有效境界 |

---

## 1.7 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| LLM调用 | 并行生成多个境界 | 减少时间60% |
| 境界查询 | Redis缓存 + 预计算 | 响应时间<10ms |
| 战力计算 | 公式预计算 + 缓存 | 计算时间<5ms |
| 数据库查询 | JSONB索引优化 | 查询时间<50ms |
| 章节映射 | 二分查找 + 缓存 | 查询时间<1ms |

---

## 1.8 日志规范

```python
import logging

logger = logging.getLogger(__name__)

# 境界生成
logger.info(
    "Starting realm generation",
    extra={
        "project_id": project_id,
        "realm_count": realm_count,
        "story_length": story_length
    }
)

# 突破条件设计
logger.debug(
    "Designing breakthrough conditions",
    extra={
        "from_realm": from_realm,
        "to_realm": to_realm,
        "failure_rate": failure_rate
    }
)

# 战力计算
logger.info(
    "Calculated power level",
    extra={
        "project_id": project_id,
        "realm": realm,
        "power": power
    }
)

# 错误日志
logger.error(
    "Failed to generate realm",
    extra={
        "project_id": project_id,
        "realm_index": i,
        "error": str(e)
    }
)
```

**日志级别**：

| 级别 | 使用场景 |
|------|----------|
| DEBUG | 详细的计算过程 |
| INFO | 关键操作（生成、查询） |
| WARNING | 使用默认值 |
| ERROR | 生成失败 |
| CRITICAL | 系统不可用 |
