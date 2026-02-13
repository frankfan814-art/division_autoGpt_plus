# M05 - 金手指系统生成器 - 实现指南

## 1.1 技术选型

| 组件 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 语言 | Python | 3.11+ | 异步支持 |
| 框架 | FastAPI | 0.109+ | REST API |
| 数据库 | PostgreSQL | 15+ | JSONB存储 |
| 缓存 | Redis | 7+ | 状态缓存 |
| LLM | OpenAI/DeepSeek | - | 内容生成 |
| 验证 | Pydantic | 2.0+ | 数据验证 |

---

## 1.2 目录结构

```
src/modules/golden-finger/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── engine.py              # 引擎主类
│   ├── ability_designer.py    # 能力设计器
│   ├── limitation_designer.py # 限制设计器
│   ├── progression_designer.py# 成长设计器
│   ├── awakening_designer.py  # 觉醒设计器
│   └── balance_validator.py   # 平衡验证器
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
    ├── test_ability_designer.py
    └── test_api.py
```

---

## 1.3 核心类设计

### GoldenFingerEngine

金手指系统生成引擎主类。

```python
from typing import Optional, Dict, Any
from pydantic import BaseModel
import asyncpg
from openai import AsyncOpenAI

class GoldenFingerConfig(BaseModel):
    """金手指系统配置"""
    model: str = "gpt-4o"
    temperature: float = 0.8
    max_tokens: int = 3000
    default_max_level: int = 10
    enable_balance_check: bool = True

class GoldenFingerEngine:
    """金手指系统生成引擎"""

    def __init__(
        self,
        config: GoldenFingerConfig,
        db_pool: asyncpg.Pool,
        redis_client,
        llm_client: AsyncOpenAI
    ):
        self.config = config
        self.db_pool = db_pool
        self.redis = redis_client
        self.llm = llm_client

        # 子模块
        self.ability_designer = AbilityDesigner(self)
        self.limitation_designer = LimitationDesigner(self)
        self.progression_designer = ProgressionDesigner(self)
        self.awakening_designer = AwakeningDesigner(self)
        self.balance_validator = BalanceValidator(self)

    async def generate(
        self,
        project_id: str,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None
    ) -> GoldenFingerSystem:
        """生成完整金手指系统"""

        # 1. 设计核心能力
        ability = await self.ability_designer.design(
            world_rules=world_rules,
            cultivation_system=cultivation_system,
            config=options.get("ability", {})
        )

        # 2. 设计使用限制
        limitations = await self.limitation_designer.design(
            ability=ability,
            world_rules=world_rules,
            strictness=options.get("limitation_strictness", 5)
        )

        # 3. 设计成长路径
        progression = await self.progression_designer.design(
            ability=ability,
            limitations=limitations,
            max_level=options.get("max_level", self.config.default_max_level)
        )

        # 4. 设计觉醒机制
        awakening = await self.awakening_designer.design(
            ability=ability,
            progression=progression,
            world_rules=world_rules
        )

        # 5. 平衡验证
        balance = await self.balance_validator.validate(
            ability=ability,
            limitations=limitations,
            progression=progression
        )

        # 6. 组装完整系统
        system = GoldenFingerSystem(
            id=generate_id(),
            projectId=project_id,
            version=1,
            ability=ability,
            limitations=limitations,
            progression=progression,
            awakening=awakening,
            balance=balance
        )

        # 7. 保存到数据库
        await self._save_system(system)

        return system

    async def get_state_at_chapter(
        self,
        project_id: str,
        chapter: int
    ) -> GoldenFingerState:
        """获取指定章节的金手指状态"""
        cache_key = f"{project_id}:gf_state:{chapter}"

        # 尝试从缓存获取
        cached = await self.redis.get(cache_key)
        if cached:
            return GoldenFingerState(**json.loads(cached))

        # 从数据库计算
        system = await self._get_system(project_id)
        state = self._calculate_state_at_chapter(system, chapter)

        # 缓存结果
        await self.redis.setex(
            cache_key,
            3600,
            json.dumps(state.dict())
        )

        return state

    async def use_ability(
        self,
        project_id: str,
        function_id: string,
        chapter: int,
        context: Dict[str, Any]
    ) -> GoldenFingerEffect:
        """使用金手指能力"""
        system = await self._get_system(project_id)
        state = await self.get_state_at_chapter(project_id, chapter)

        # 检查是否可用
        function = next(
            (f for f in system.ability.functions if f.id == function_id),
            None
        )
        if not function:
            raise ValueError(f"Function {function_id} not found")

        # 检查限制
        await self._check_limitations(system, state, function, chapter)

        # 计算效果
        effect = self._calculate_effect(system, state, function, context)

        # 更新状态
        await self._update_usage_log(state, function, chapter, effect)

        return effect

    def _calculate_state_at_chapter(
        self,
        system: GoldenFingerSystem,
        chapter: int
    ) -> GoldenFingerState:
        """根据章节计算金手指状态"""
        # 计算当前等级
        level = self._calculate_level(system.progression, chapter)

        # 获取已解锁能力
        unlocked = self._get_unlocked_abilities(system.progression, level)

        # 计算觉醒进度
        awakening_progress = self._calculate_awakening_progress(
            system.awakening,
            chapter
        )

        return GoldenFingerState(
            id=generate_id(),
            goldenFingerId=system.id,
            projectId=system.projectId,
            chapter=chapter,
            currentLevel=level,
            currentExperience=0,
            unlockedAbilities=unlocked,
            activeEffects=[],
            usageLog=[],
            awakeningProgress=awakening_progress
        )
```

---

### AbilityDesigner

金手指能力设计器。

```python
class AbilityDesigner:
    """金手指能力设计器"""

    def __init__(self, engine: GoldenFingerEngine):
        self.engine = engine
        self.type_templates = self._load_type_templates()

    async def design(
        self,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any],
        config: Dict[str, Any]
    ) -> GoldenFingerAbility:
        """设计金手指能力"""

        # 选择类型
        gf_type = config.get("type") or self._select_type(world_rules)

        # 生成核心信息
        essence = await self._generate_essence(
            gf_type=gf_type,
            world_rules=world_rules,
            cultivation_system=cultivation_system
        )

        # 设计功能
        functions = await self._generate_functions(
            gf_type=gf_type,
            essence=essence,
            power_level=config.get("powerLevel", 5)
        )

        # 设计使用方式
        usage = self._design_usage(gf_type, essence)

        # 设计初始状态
        initial_state = self._design_initial_state(
            functions,
            config.get("initialPower", 1)
        )

        return GoldenFingerAbility(
            essence=essence,
            functions=functions,
            usage=usage,
            initialState=initial_state
        )

    async def _generate_essence(
        self,
        gf_type: str,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any]
    ) -> Dict[str, str]:
        """生成金手指本质"""

        prompt = self._build_essence_prompt(
            gf_type=gf_type,
            world_rules=world_rules,
            cultivation_system=cultivation_system
        )

        response = await self.engine.llm.chat.completions.create(
            model=self.engine.config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.engine.config.temperature,
            max_tokens=2000
        )

        essence_data = self._parse_essence_response(
            response.choices[0].message.content
        )

        return {
            "name": essence_data["name"],
            "type": gf_type,
            "nature": essence_data["nature"],
            "source": essence_data["source"],
            "originStory": essence_data["originStory"]
        }

    async def _generate_functions(
        self,
        gf_type: str,
        essence: Dict,
        power_level: int
    ) -> List[Dict]:
        """生成金手指功能"""

        # 根据类型和威力等级确定功能数量
        function_count = self._calculate_function_count(power_level)

        # 使用模板或LLM生成
        if gf_type in self.type_templates:
            base_functions = self.type_templates[gf_type]["functions"]
        else:
            base_functions = await self._llm_generate_functions(
                gf_type,
                essence,
                function_count
            )

        # 调整威力等级
        functions = []
        for i, func in enumerate(base_functions[:function_count]):
            functions.append({
                "id": f"func_{i+1}",
                "name": func["name"],
                "description": func["description"],
                "trigger": func["trigger"],
                "effect": func["effect"],
                "powerLevel": min(power_level, func.get("maxPower", 10)),
                "unlockLevel": func.get("unlockLevel", 1)
            })

        return functions

    def _calculate_function_count(self, power_level: int) -> int:
        """根据威力等级计算功能数量"""
        # 威力越高，初始功能越少（后期解锁）
        if power_level <= 3:
            return 3
        elif power_level <= 6:
            return 2
        else:
            return 1
```

---

### LimitationDesigner

金手指限制设计器。

```python
class LimitationDesigner:
    """金手指限制设计器"""

    def __init__(self, engine: GoldenFingerEngine):
        self.engine = engine

    async def design(
        self,
        ability: GoldenFingerAbility,
        world_rules: Dict[str, Any],
        strictness: int = 5
    ) -> GoldenFingerLimitations:
        """设计使用限制"""

        # 根据能力强度计算限制
        max_power = max(f.powerLevel for f in ability.functions)
        base_strictness = self._calculate_base_strictness(max_power)

        # 应用用户指定的严格度
        final_strictness = (base_strictness + strictness) // 2

        # 设计各类限制
        usage = self._design_usage_limits(ability, final_strictness)
        environmental = self._design_environmental_limits(ability, world_rules)
        realm = self._design_realm_limits(ability, world_rules)
        quantity = self._design_quantity_limits(ability, final_strictness)
        special = self._design_special_limits(ability, final_strictness)

        return GoldenFingerLimitations(
            usage=usage,
            environmental=environmental,
            realm=realm,
            quantity=quantity,
            special=special
        )

    def _calculate_base_strictness(self, max_power: int) -> int:
        """根据最大威力计算基础严格度"""
        # 威力越高，限制越严格
        return max(1, min(10, max_power))

    def _design_usage_limits(
        self,
        ability: GoldenFingerAbility,
        strictness: int
    ) -> Dict[str, str]:
        """设计使用限制"""

        # 根据严格度和类型确定冷却
        if ability.essence["type"] == "item":
            cooldown = self._calculate_cooldown(strictness, "hours")
            mp_cost = "无需"
        elif ability.essence["type"] == "skill":
            cooldown = self._calculate_cooldown(strictness, "minutes")
            mp_cost = self._calculate_mp_cost(strictness)
        else:
            cooldown = self._calculate_cooldown(strictness, "days")
            mp_cost = "大量"

        return {
            "cooldown": cooldown["description"],
            "cooldownValue": cooldown["value"],
            "mpCost": mp_cost,
            "physicalCost": self._calculate_physical_cost(strictness),
            "mentalCost": self._calculate_mental_cost(strictness)
        }

    def _design_quantity_limits(
        self,
        ability: GoldenFingerAbility,
        strictness: int
    ) -> Dict[str, Any]:
        """设计数量限制"""

        # 根据严格度计算每日使用次数
        base_per_day = 10 - strictness  # 0-9次

        return {
            "perDay": max(1, base_per_day),
            "perUse": self._get_per_use_cost(ability),
            "recovery": self._get_recovery_method(ability),
            "recoveryRate": self._get_recovery_rate(strictness)
        }
```

---

### ProgressionDesigner

金手指成长设计器。

```python
class ProgressionDesigner:
    """金手指成长设计器"""

    def __init__(self, engine: GoldenFingerEngine):
        self.engine = engine

    async def design(
        self,
        ability: GoldenFingerAbility,
        limitations: GoldenFingerLimitations,
        max_level: int = 10
    ) -> GoldenFingerProgression:
        """设计成长路径"""

        # 设计升级方式
        upgrade = await self._design_upgrade(
            ability,
            limitations
        )

        # 设计解锁内容
        unlocks = self._design_unlocks(
            ability,
            max_level
        )

        # 设计等级路线
        levels = self._design_levels(
            max_level,
            upgrade
        )

        # 设计进化
        evolution = await self._design_evolution(
            ability,
            max_level
        )

        return GoldenFingerProgression(
            upgrade=upgrade,
            unlocks=unlocks,
            levels=levels,
            evolution=evolution
        )

    async def _design_upgrade(
        self,
        ability: GoldenFingerAbility,
        limitations: GoldenFingerLimitations
    ) -> Dict[str, Any]:
        """设计升级方式"""

        prompt = self._build_upgrade_prompt(
            ability_type=ability.essence["type"],
            limitations=limitations
        )

        response = await self.engine.llm.chat.completions.create(
            model=self.engine.config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=1500
        )

        upgrade_data = self._parse_upgrade_response(
            response.choices[0].message.content
        )

        # 计算难度
        difficulty = self._calculate_upgrade_difficulty(
            ability,
            limitations
        )

        return {
            "trigger": upgrade_data["trigger"],
            "requirements": upgrade_data["requirements"],
            "process": upgrade_data["process"],
            "difficulty": difficulty
        }

    def _design_unlocks(
        self,
        ability: GoldenFingerAbility,
        max_level: int
    ) -> List[Dict]:
        """设计解锁内容"""

        unlocks = []
        base_functions = len([f for f in ability.functions if f.unlockLevel is None or f.unlockLevel <= 1])

        # 为每个等级设计解锁
        for level in range(2, max_level + 1):
            # 每隔几级解锁新功能
            if level % 2 == 0:
                new_function = self._generate_function_for_level(
                    ability,
                    level
                )
            else:
                new_function = None

            unlocks.append({
                "level": level,
                "abilities": [new_function["name"]] if new_function else [],
                "functions": [new_function] if new_function else [],
                "limits": self._get_remaining_limits(level, max_level),
                "powerBoost": self._calculate_power_boost(level)
            })

        return unlocks
```

---

### AwakeningDesigner

金手指觉醒设计器。

```python
class AwakeningDesigner:
    """金手指觉醒设计器"""

    def __init__(self, engine: GoldenFingerEngine):
        self.engine = engine

    async def design(
        self,
        ability: GoldenFingerAbility,
        progression: GoldenFingerProgression,
        world_rules: Dict[str, Any]
    ) -> GoldenFingerAwakening:
        """设计觉醒机制"""

        # 设计觉醒阶段
        stages = await self._design_stages(
            ability,
            progression,
            world_rules
        )

        # 设计隐藏能力
        hidden = self._design_hidden(ability)

        # 设计特殊状态
        special_states = self._design_special_states(ability)

        # 设计觉醒条件
        awakening_conditions = self._design_awakening_conditions(ability)

        return GoldenFingerAwakening(
            stages=stages,
            hidden=hidden,
            specialStates=special_states,
            awakeningConditions=awakening_conditions
        )

    async def _design_stages(
        self,
        ability: GoldenFingerAbility,
        progression: GoldenFingerProgression,
        world_rules: Dict[str, Any]
    ) -> List[Dict]:
        """设计觉醒阶段"""

        stages = []
        # 通常设计3-4次觉醒
        awakening_count = random.randint(3, 4)

        story_length = world_rules.get("storyLength", 2000)
        chapters_per_awakening = story_length // (awakening_count + 1)

        for i in range(awakening_count):
            chapter = chapters_per_awakening * (i + 1)

            stage = await self._design_stage(
                index=i,
                ability=ability,
                chapter=chapter,
                world_rules=world_rules
            )
            stages.append(stage)

        return stages

    async def _design_stage(
        self,
        index: int,
        ability: GoldenFingerAbility,
        chapter: int,
        world_rules: Dict[str, Any]
    ) -> Dict:
        """设计单个觉醒阶段"""

        prompt = self._build_stage_prompt(
            index=index,
            ability_type=ability.essence["type"],
            chapter=chapter,
            world_rules=world_rules
        )

        response = await self.engine.llm.chat.completions.create(
            model=self.engine.config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=1500
        )

        stage_data = self._parse_stage_response(
            response.choices[0].message.content
        )

        return {
            "stage": f"第{index + 1}次觉醒",
            "trigger": {
                "chapter": chapter,
                "event": stage_data["event"],
                "condition": stage_data["condition"]
            },
            "awakening": {
                "description": stage_data["description"],
                "abilities": stage_data["abilities"],
                "changes": stage_data["changes"],
                "powerIncrease": stage_data["powerIncrease"]
            },
            "difficulty": 5 + index * 2  # 越后越难
        }
```

---

### BalanceValidator

金手指平衡验证器。

```python
class BalanceValidator:
    """金手指平衡验证器"""

    def __init__(self, engine: GoldenFingerEngine):
        self.engine = engine

    async def validate(
        self,
        ability: GoldenFingerAbility,
        limitations: GoldenFingerLimitations,
        progression: GoldenFingerProgression
    ) -> BalanceValidation:
        """验证金手指平衡性"""

        # 战力评估
        power_assessment = self._assess_power(
            ability,
            progression
        )

        # 限制强度
        limitation_strength = self._assess_limitations(limitations)

        # 成长曲线
        growth_curve = self._assess_growth_curve(progression)

        # 剧情影响
        story_impact = await self._assess_story_impact(ability)

        # 综合验证
        validation = self._validate_balance(
            power_assessment,
            limitation_strength,
            growth_curve
        )

        return BalanceValidation(
            powerAssessment=power_assessment,
            limitationStrength=limitation_strength,
            growthCurve=growth_curve,
            storyImpact=story_impact,
            validation=validation
        )

    def _assess_power(
        self,
        ability: GoldenFingerAbility,
        progression: GoldenFingerProgression
    ) -> Dict[str, str]:
        """评估战力"""

        max_power = max(f.powerLevel for f in ability.functions)

        # 计算各级战力
        level1_power = self._calculate_power_at_level(ability, progression, 1)
        level5_power = self._calculate_power_at_level(ability, progression, 5)
        max_power_desc = self._calculate_power_at_level(
            ability,
            progression,
            len(progression.levels)
        )

        return {
            "atLevel1": level1_power,
            "atLevel5": level5_power,
            "atMax": max_power_desc,
            "comparisonToNormal": self._compare_to_normal(max_power)
        }

    def _validate_balance(
        self,
        power_assessment: Dict,
        limitation_strength: Dict,
        growth_curve: Dict
    ) -> Dict[str, Any]:
        """综合验证平衡性"""

        # 计算评分
        power_score = min(10, max_power for max_power in [power_assessment])
        limit_score = limitation_strength["severity"]
        growth_score = growth_curve["balanceRating"]

        # 平衡性评分（越接近5越平衡）
        balance_score = 10 - abs(5 - (power_score - limit_score))

        # 识别问题
        concerns = []
        if power_score > 7 and limit_score < 5:
            concerns.append("能力过强而限制不足")
        if growth_score < 4:
            concerns.append("成长曲线不合理")
        if power_score > 8:
            concerns.append("战力可能破坏平衡")

        # 生成建议
        suggestions = self._generate_suggestions(
            power_score,
            limit_score,
            growth_score
        )

        return {
            "isBalanced": balance_score >= 6,
            "concerns": concerns,
            "suggestions": suggestions,
            "rating": balance_score
        }
```

---

## 1.4 关键算法

### 平衡性评估算法

**描述**：评估金手指的平衡性

**步骤**：
1. 计算能力战力得分
2. 计算限制严格度得分
3. 计算成长曲线合理性
4. 综合评估平衡性
5. 生成问题和建议

**公式**：
```
balance_score = 10 - |5 - (power_score - limit_score)|
```

**复杂度**：O(n) - n为功能数量

---

### 状态计算算法

**描述**：根据章节计算金手指状态

**步骤**：
1. 根据章节和升级要求计算当前等级
2. 获取该等级已解锁能力
3. 计算觉醒进度
4. 生成状态快照

**复杂度**：O(n) - n为等级数量

---

## 1.5 配置说明

```python
class GoldenFingerConfig(BaseModel):
    """金手指系统配置"""

    # LLM配置
    model: str = Field(default="gpt-4o", description="LLM模型")
    temperature: float = Field(default=0.8, ge=0, le=2)
    max_tokens: int = Field(default=3000, ge=1000, le=16000)

    # 默认参数
    default_max_level: int = Field(default=10, ge=5, le=20)

    # 功能开关
    enable_balance_check: bool = Field(default=True)
    enable_auto_rebalance: bool = Field(default=False)

    # 高级配置
    balance_tolerance: float = Field(
        default=0.3,
        description="平衡容忍度"
    )
```

**配置项**：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| model | str | "gpt-4o" | LLM模型 |
| temperature | float | 0.8 | 生成温度（略高增加创意） |
| default_max_level | int | 10 | 默认最大等级 |
| enable_balance_check | bool | True | 启用平衡检查 |

---

## 1.6 错误处理

```python
class GoldenFingerError(Exception):
    """金手指错误基类"""
    pass

class AbilityDesignError(GoldenFingerError):
    """能力设计错误"""
    pass

class BalanceValidationError(GoldenFingerError):
    """平衡验证失败"""
    def __init__(self, message: str, rating: int):
        self.rating = rating
        super().__init__(message)

class UsageLimitError(GoldenFingerError):
    """使用限制错误"""
    def __init__(self, message: str, remaining_cooldown: int):
        self.remaining_cooldown = remaining_cooldown
        super().__init__(message)
```

---

## 1.7 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 状态计算 | 缓存中间状态 | 减少计算50% |
| 平衡验证 | 并行评估多项指标 | 减少时间60% |
| 功能生成 | 模板+LLM混合 | 减少LLM调用70% |

---

## 1.8 日志规范

```python
logger.info(
    "Generating golden finger ability",
    extra={
        "project_id": project_id,
        "type": gf_type,
        "power_level": power_level
    }
)

logger.warning(
    "Balance validation failed",
    extra={
        "project_id": project_id,
        "rating": rating,
        "concerns": concerns
    }
)
```
