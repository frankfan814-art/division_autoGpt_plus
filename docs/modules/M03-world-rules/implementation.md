# M03 - 世界观底层规则生成器 - 实现指南

## 1. 技术选型

| 组件 | 技术选型 | 版本 | 说明 |
|------|----------|------|------|
| 编程语言 | Python | 3.11+ | 类型提示、async/await |
| API框架 | FastAPI | 0.109+ | 高性能异步框架 |
| 数据验证 | Pydantic | 2.0+ | 数据模型和验证 |
| 数据库 | PostgreSQL | 15+ | JSONB存储复杂规则 |
| 缓存 | Redis | 7+ | 缓存规则模板 |
| LLM | OpenAI/DeepSeek | - | GPT-4o / DeepSeek-V3 |
| 规则引擎 | Business | 0.5+ | 一致性验证 |

---

## 2. 目录结构

```
src/modules/world_rules/
├── __init__.py                        # 模块初始化
├── core.py                            # 核心逻辑
├── models.py                          # Pydantic数据模型
├── prompts.py                         # LLM提示词模板
├── validators.py                      # 规则验证器
├── templates/                         # 规则模板库
│   ├── physics_rules.json             # 物理规则模板
│   ├── magic_systems.json             # 魔法系统模板
│   ├── energy_systems.json            # 能量系统模板
│   └── causality_types.json           # 因果类型模板
├── api.py                             # FastAPI路由
├── config.py                          # 配置管理
├── repositories/                      # 数据访问层
│   ├── __init__.py
│   └── world_rules_repo.py            # 世界规则仓储
├── services/                          # 业务服务层
│   ├── __init__.py
│   ├── physics_service.py             # 物理规则服务
│   ├── magic_service.py               # 魔法规则服务
│   ├── energy_service.py              # 能量系统服务
│   ├── spacetime_service.py           # 时空规则服务
│   ├── life_service.py                # 生命规则服务
│   ├── causality_service.py           # 因果系统服务
│   └── validation_service.py          # 一致性验证服务
└── tests/                             # 测试
    ├── __init__.py
    ├── test_physics_service.py
    ├── test_magic_service.py
    ├── test_energy_service.py
    ├── test_validation_service.py
    └── test_integration.py
```

---

## 3. 核心类设计

### 3.1 WorldRulesGenerator（主生成器）

```python
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from llm_client import LLMClient
from .repositories.world_rules_repo import WorldRulesRepository
from .services.physics_service import PhysicsRulesService
from .services.magic_service import MagicRulesService
from .services.energy_service import EnergySystemService
from .services.spacetime_service import SpacetimeRulesService
from .services.life_service import LifeRulesService
from .services.causality_service import CausalitySystemService
from .services.validation_service import ValidationService


class WorldRulesGenerator(BaseModel):
    """世界观规则生成器

    负责建立小说世界中不可违背的"物理定律"，
    包括物理规则、魔法规则、能量系统、时空规则、生命规则和因果系统。
    """

    # 依赖服务
    llm_client: LLMClient
    physics_service: PhysicsRulesService
    magic_service: MagicRulesService
    energy_service: EnergySystemService
    spacetime_service: SpacetimeRulesService
    life_service: LifeRulesService
    causality_service: CausalitySystemService
    validation_service: ValidationService
    repository: WorldRulesRepository

    # 配置参数
    max_retries: int = Field(default=3, ge=1, le=10)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    enable_validation: bool = True

    class Config:
        arbitrary_types_allowed = True

    async def generate(
        self,
        story_core: StoryCore,
        project_config: ProjectConfig,
        existing_rules: Optional[WorldRules] = None
    ) -> WorldRules:
        """生成世界观规则

        Args:
            story_core: 故事核心（来自M02）
            project_config: 项目配置（来自M01）
            existing_rules: 已存在的规则（用于更新）

        Returns:
            完整的世界观规则

        Raises:
            WorldRulesGenerationError: 生成失败
            ValidationError: 验证失败
        """
        logger.info(
            "开始生成世界观规则",
            extra={
                "module": "world_rules",
                "project_id": project_config.id,
                "genre": project_config.genre,
                "existing": existing_rules is not None
            }
        )

        try:
            # 1. 生成物理规则
            physics_rules = await self._generate_physics_rules(
                story_core,
                project_config,
                existing_rules
            )

            # 2. 生成魔法规则
            magic_rules = await self._generate_magic_rules(
                story_core,
                project_config,
                existing_rules
            )

            # 3. 生成能量系统（与魔法规则协调）
            energy_system = await self._generate_energy_system(
                story_core,
                magic_rules,
                project_config,
                existing_rules
            )

            # 4. 生成时空规则
            spacetime_rules = await self._generate_spacetime_rules(
                story_core,
                project_config,
                existing_rules
            )

            # 5. 生成生命规则
            life_rules = await self._generate_life_rules(
                story_core,
                project_config,
                existing_rules
            )

            # 6. 生成因果系统
            causality_system = await self._generate_causality_system(
                story_core,
                project_config,
                existing_rules
            )

            # 7. 生成禁止事项
            prohibitions = await self._generate_prohibitions(
                story_core,
                [physics_rules, magic_rules, energy_system,
                 spacetime_rules, life_rules, causality_system],
                project_config
            )

            # 8. 组装完整规则
            world_rules = WorldRules(
                id=existing_rules.id if existing_rules else f"wr-{uuid.uuid4()}",
                projectId=project_config.id,
                physics=physics_rules,
                magic=magic_rules,
                energy=energy_system,
                spacetime=spacetime_rules,
                life=life_rules,
                causality=causality_system,
                prohibitions=prohibitions,
                metadata=RulesMetadata(
                    generatedAt=datetime.now().isoformat(),
                    ruleType=self._determine_rule_type(project_config.genre),
                    complexity=self._calculate_complexity(world_rules),
                    consistency=self._check_consistency(world_rules),
                    compatibility=self._check_compatibility(world_rules, story_core)
                ),
                version=existing_rules.version + 1 if existing_rules else 1,
                createdAt=existing_rules.createdAt if existing_rules else datetime.now().isoformat(),
                updatedAt=datetime.now().isoformat()
            )

            # 9. 验证整体一致性
            if self.enable_validation:
                await self.validation_service.validate_world_rules(world_rules)

            # 10. 持久化
            await self.repository.save(world_rules)

            logger.info(
                "世界观规则生成成功",
                extra={
                    "module": "world_rules",
                    "project_id": project_config.id,
                    "rules_id": world_rules.id,
                    "version": world_rules.version
                }
            )

            return world_rules

        except Exception as e:
            logger.error(
                f"世界观规则生成失败: {str(e)}",
                extra={
                    "module": "world_rules",
                    "project_id": project_config.id
                },
                exc_info=True
            )
            raise WorldRulesGenerationError(f"生成失败: {str(e)}") from e
```

### 3.2 PhysicsRulesService（物理规则服务）

```python
class PhysicsRulesService(BaseModel):
    """物理规则生成服务

    负责生成世界的基础物理定律。
    """

    llm_client: LLMClient
    template_manager: TemplateManager

    class Config:
        arbitrary_types_allowed = True

    async def generate_physics_rules(
        self,
        story_core: StoryCore,
        project_config: ProjectConfig
    ) -> PhysicsRules:
        """生成物理规则

        流程：
        1. 根据类型选择物理规则模板
        2. 构建LLM提示词
        3. 调用LLM生成
        4. 验证物理一致性

        Args:
            story_core: 故事核心
            project_config: 项目配置

        Returns:
            物理规则对象
        """
        # 1. 选择物理规则模板
        template = await self._select_physics_template(
            project_config.genre,
            project_config.worldType
        )

        # 2. 构建提示词
        prompt = self._build_physics_prompt(
            story_core,
            project_config,
            template
        )

        # 3. 调用LLM生成（带重试）
        response = await self._call_llm_with_retry(
            prompt=prompt,
            response_model=PhysicsRules,
            max_retries=3
        )

        # 4. 后处理和验证
        physics_rules = await self._post_process_physics(response)

        return physics_rules

    def _build_physics_prompt(
        self,
        story_core: StoryCore,
        config: ProjectConfig,
        template: PhysicsTemplate
    ) -> str:
        """构建物理规则生成提示词"""
        prompt = f"""你是一位世界构建专家，擅长设计虚构世界的底层规则。

请根据以下信息，设计一套基础物理规则：

【作品类型】{config.genre}
【世界类型】{config.worldType}
【故事主题】{story_core.centralTheme.primary.name}

【物理规则参考模板】
{template.example}

请生成：
1. 基础物理（basic）：
   - gravity: 重力系数（1.0 = 地球重力）
   - temperature: 温度范围和极端描述
   - time: 时间流动和变化

2. 物质规则（matter）：
   - states: 物质存在的状态
   - conversion: 状态转化规则

3. 能量规则（energy）：
   - conservation: 是否守恒
   - transfer: 传递方式
   - dissipation: 耗散方式

要求：
- 物理规则必须自洽
- 为后续魔法系统留出接口
- 考虑对剧情的影响

输出JSON格式：
```json
{PhysicsRules.model_json_schema()}
```
"""
        return prompt
```

### 3.3 MagicRulesService（魔法规则服务）

```python
class MagicRulesService(BaseModel):
    """魔法规则生成服务

    负责设计世界的超自然力量规则。
    """

    llm_client: LLMClient
    template_manager: TemplateManager

    class Config:
        arbitrary_types_allowed = True

    async def generate_magic_rules(
        self,
        story_core: StoryCore,
        project_config: ProjectConfig,
        physics_rules: PhysicsRules
    ) -> MagicRules:
        """生成魔法规则

        基于物理规则，设计与之协调的超自然力量系统。
        """
        # 1. 确定魔法系统类型
        magic_type = await self._determine_magic_type(
            story_core,
            project_config
        )

        # 2. 构建提示词
        prompt = self._build_magic_prompt(
            story_core,
            project_config,
            physics_rules,
            magic_type
        )

        # 3. 调用LLM生成
        response = await self._call_llm_with_retry(
            prompt=prompt,
            response_model=MagicRules
        )

        # 4. 验证与物理规则的协调性
        await self._validate_magic_physics_consistency(
            response,
            physics_rules
        )

        return response

    async def _determine_magic_type(
        self,
        story_core: StoryCore,
        config: ProjectConfig
    ) -> str:
        """确定魔法系统类型"""
        # 根据故事类型和主题确定
        type_mapping = {
            "仙侠": "修炼",
            "玄幻": "灵力",
            "武侠": "内力",
            "西幻": "魔力"
        }

        return type_mapping.get(config.genre, "灵力")

    def _build_magic_prompt(
        self,
        story_core: StoryCore,
        config: ProjectConfig,
        physics: PhysicsRules,
        magic_type: str
    ) -> str:
        """构建魔法规则生成提示词"""
        prompt = f"""基于以下物理规则，设计超自然力量系统：

【作品类型】{config.genre}
【力量类型】{magic_type}
【故事主题】{story_core.centralTheme.primary.name}

【基础物理规则】
- 重力: {physics.basic.gravity}g
- 能量守恒: {'是' if physics.energy.conservation else '否'}

请生成：
1. 本质（essence）：
   - name: 能量名称
   - nature: 能量本质描述
   - source: 能量来源

2. 施法规则（casting）：
   - requirements: 施法要求
   - limitations: 施法限制
   - costs: 施法代价

3. 效果规则（effects）：
   - scope: 效果范围
   - duration: 持续时间规则
   - intensity: 强度规则

4. 学习规则（learning）：
   - methods: 学习方法
   - requirements: 学习要求
   - limits: 学习限制

要求：
- 魔法规则不能违反物理规则的基础设定
- 为修炼体系（M04）预留空间
- 考虑金手指（M05）的可行性

输出JSON格式：
```json
{MagicRules.model_json_schema()}
```
"""
        return prompt
```

### 3.4 EnergySystemService（能量系统服务）

```python
class EnergySystemService(BaseModel):
    """能量系统生成服务

    负责设计世界能量（灵气/魔力）的完整系统。
    """

    llm_client: LLMClient
    template_manager: TemplateManager

    class Config:
        arbitrary_types_allowed = True

    async def generate_energy_system(
        self,
        story_core: StoryCore,
        magic_rules: MagicRules,
        project_config: ProjectConfig
    ) -> EnergySystem:
        """生成能量系统

        基于魔法规则，设计详细的能量存在和运行机制。
        """
        # 1. 构建提示词
        prompt = self._build_energy_prompt(
            story_core,
            magic_rules,
            project_config
        )

        # 2. 调用LLM生成
        response = await self._call_llm_with_retry(
            prompt=prompt,
            response_model=EnergySystem
        )

        # 3. 验证与魔法规则的一致性
        await self._validate_energy_magic_consistency(
            response,
            magic_rules
        )

        return response

    def _build_energy_prompt(
        self,
        story_core: StoryCore,
        magic: MagicRules,
        config: ProjectConfig
    ) -> str:
        """构建能量系统生成提示词"""
        energy_name = magic.essence.name

        prompt = f"""基于以下超自然力量设定，设计完整的能量系统：

【能量名称】{energy_name}
【能量本质】{magic.essence.nature}
【能量来源】{magic.essence.source}

请生成：
1. 能量本质（essence）：详细描述
2. 存在形式（forms）：
   - ambient: 环境能量（如天地灵气）
   - concentrated: 凝聚形式（如灵石）
   - biological: 生物体内形式

3. 运行机制（mechanics）：
   - gathering: 聚集方式
   - storage: 储存方式
   - conversion: 转化方式
   - consumption: 消耗方式
   - regeneration: 再生方式

4. 地域分布（distribution）：
   - type: 分布类型
   - hotspots: 能量富集点（至少3个）
   - wastelands: 能量贫瘠地（至少2个）

5. 时间变化（temporal）：
   - cycles: 能量周期
   - depletion: 是否会枯竭
   - renewal: 是否可再生

要求：
- 能量分布要为后续势力（M07）设计提供依据
- 能量周期要能驱动剧情变化

输出JSON格式：
```json
{EnergySystem.model_json_schema()}
```
"""
        return prompt
```

### 3.5 ValidationService（一致性验证服务）

```python
class ValidationService(BaseModel):
    """规则一致性验证服务

    负责检查各项规则之间的协调性。
    """

    llm_client: LLMClient

    class Config:
        arbitrary_types_allowed = True

    async def validate_world_rules(
        self,
        rules: WorldRules
    ) -> ValidationResult:
        """验证世界规则整体一致性

        检查项：
        1. 物理与魔法规则的协调性
        2. 魔法与能量系统的一致性
        3. 生命规则的合理性
        4. 因果系统的完整性
        5. 禁止事项的明确性
        """
        issues = []
        warnings = []

        # 检查1: 魔法与物理规则的协调
        magic_physics = await self._check_magic_physics_consistency(
            rules.magic,
            rules.physics
        )
        if not magic_physics.consistent:
            issues.extend(magic_physics.issues)

        # 检查2: 魔法与能量系统的一致性
        magic_energy = await self._check_magic_energy_consistency(
            rules.magic,
            rules.energy
        )
        if not magic_energy.consistent:
            issues.extend(magic_energy.issues)

        # 检查3: 寿命规则的合理性
        lifespan = await self._check_lifespan_reasonableness(rules.life)
        if not lifespan.reasonable:
            warnings.extend(lifespan.warnings)

        # 检查4: 禁止事项的明确性
        prohibitions = await self._check_prohibitions_clarity(rules.prohibitions)
        if not prohibitions.clear:
            issues.extend(prohibitions.issues)

        # 检查5: 因果系统的完整性
        causality = await self._check_causality_completeness(rules.causality)
        if not causality.complete:
            warnings.extend(causality.warnings)

        return ValidationResult(
            valid=len(issues) == 0,
            issues=issues,
            warnings=warnings,
            compatibility_score=self._calculate_compatibility_score(
                issues, warnings
            )
        )

    async def _check_magic_physics_consistency(
        self,
        magic: MagicRules,
        physics: PhysicsRules
    ) -> ConsistencyResult:
        """检查魔法与物理规则的协调性"""
        issues = []

        # 如果物理规则要求能量守恒，魔法不应无限产生
        if physics.energy.conservation:
            if "无限制" in str(magic.effects.intensity):
                issues.append(
                    "物理规则要求能量守恒，但魔法效果可能无限"
                )

        # 检查施法是否违反物理规律
        for limit in magic.casting.limitations:
            if "瞬移" in limit and physics.time.flow == "线性":
                issues.append(
                    "魔法允许瞬移但时间流动为线性，可能存在矛盾"
                )

        return ConsistencyResult(
            consistent=len(issues) == 0,
            issues=issues
        )

    async def _check_magic_energy_consistency(
        self,
        magic: MagicRules,
        energy: EnergySystem
    ) -> ConsistencyResult:
        """检查魔法与能量系统的一致性"""
        issues = []

        # 检查命名一致性
        magic_name = magic.essence.name
        energy_name = energy.essence.name

        if magic_name not in energy_name and energy_name not in magic_name:
            issues.append(
                f"魔法能量名称({magic_name})与能量系统名称({energy_name})不一致"
            )

        # 检查来源一致性
        if magic.essence.source != energy.essence.source:
            # 不强制一致，但应该相关
            pass

        return ConsistencyResult(
            consistent=len(issues) == 0,
            issues=issues
        )
```

---

## 4. 关键算法

### 4.1 世界规则生成算法

```python
async def generate_world_rules(
    story_core: StoryCore,
    project_config: ProjectConfig,
    existing_rules: Optional[WorldRules] = None
) -> WorldRules:
    """世界观规则生成主流程

    算法流程：
    1. 分析故事核心确定规则方向
    2. 生成基础物理规则
    3. 基于物理规则生成魔法规则
    4. 基于魔法规则生成能量系统
    5. 生成时空规则
    6. 生成生命规则
    7. 生成因果系统
    8. 生成禁止事项
    9. 验证整体一致性
    10. 持久化到数据库

    时间复杂度：O(n * m) 其中n是规则组件数，m是LLM调用次数
    空间复杂度：O(w) 其中w是WorldRules的大小
    """
    # 步骤1：初始化生成器
    generator = WorldRulesGenerator(
        llm_client=llm_client,
        physics_service=physics_service,
        magic_service=magic_service,
        energy_service=energy_service,
        spacetime_service=spacetime_service,
        life_service=life_service,
        causality_service=causality_service,
        validation_service=validation_service,
        repository=repository
    )

    # 步骤2-8：生成各个组件
    world_rules = await generator.generate(
        story_core=story_core,
        project_config=project_config,
        existing_rules=existing_rules
    )

    return world_rules
```

### 4.2 规则一致性验证算法

```python
async def validate_rule_consistency(
    rules: WorldRules
) -> ValidationResult:
    """规则一致性验证算法

    验证规则集的内部一致性。

    检查维度：
    1. 物理与魔法的协调性
    2. 魔法与能量的匹配性
    3. 时空规则的合理性
    4. 生命规则的连贯性
    5. 因果系统的完整性
    6. 禁止事项的明确性
    """
    issues = []
    warnings = []

    # 维度1: 物理与魔法
    if rules.physics.energy.conservation:
        # 检查魔法是否有能量来源限制
        if not rules.magic.casting.costs:
            issues.append("物理能量守恒但魔法无施法代价")

    # 维度2: 魔法与能量
    if rules.magic.essence.name not in rules.energy.essence.name:
        warnings.append("魔法与能量命名不一致")

    # 维度3: 时空合理性
    if rules.spacetime.teleportation.possible:
        if not rules.spacetime.teleportation.limitations:
            issues.append("允许传送但没有限制")

    # 维度4: 生命连贯性
    lifespan_progression = [
        b.bonus for b in rules.life.realmBonus
    ]
    if lifespan_progression != sorted(lifespan_progression):
        issues.append("境界寿命加成不递增")

    # 维度5: 因果完整性
    if not rules.causality.retribution.positive:
        warnings.append("因果系统缺少善报定义")

    # 维度6: 禁止事项明确性
    for prohibition in rules.prohibitions.absolute:
        if not prohibition.consequences:
            issues.append(f"禁止事项'{prohibition.rule}'缺少后果说明")

    return ValidationResult(
        valid=len(issues) == 0,
        issues=issues,
        warnings=warnings
    )
```

### 4.3 规则模板匹配算法

```python
async def match_rule_template(
    genre: str,
    world_type: str,
    templates: List[RuleTemplate]
) -> RuleTemplate:
    """规则模板匹配算法

    使用向量相似度找到最匹配的规则模板。
    """
    # 1. 构建查询文本
    query_text = f"{genre} {world_type}"

    # 2. 生成查询向量
    query_embedding = await embedding_model.embed(query_text)

    # 3. 计算相似度
    similarities = []
    for template in templates:
        template_embedding = template.embedding
        similarity = cosine_similarity(query_embedding, template_embedding)
        similarities.append((template, similarity))

    # 4. 返回最佳匹配
    similarities.sort(key=lambda x: x[1], reverse=True)
    return similarities[0][0]
```

---

## 5. 配置说明

### 5.1 服务配置

```python
from pydantic_settings import BaseSettings


class WorldRulesConfig(BaseSettings):
    """世界观规则模块配置"""

    # LLM配置
    llm_model: str = Field(
        default="gpt-4o",
        description="使用的LLM模型"
    )
    llm_temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="LLM温度参数"
    )
    llm_max_tokens: int = Field(
        default=4000,
        ge=1000,
        description="LLM最大token数"
    )

    # 验证配置
    enable_strict_validation: bool = Field(
        default=True,
        description="是否启用严格验证"
    )
    consistency_threshold: float = Field(
        default=0.8,
        ge=0.0,
        le=1.0,
        description="一致性阈值"
    )

    # 规则模板配置
    template_path: str = Field(
        default="src/modules/world_rules/templates",
        description="模板文件路径"
    )

    # 缓存配置
    enable_template_cache: bool = Field(
        default=True,
        description="是否缓存模板"
    )

    class Config:
        env_prefix = "WORLD_RULES_"
        env_file = ".env"
```

### 5.2 Prompt模板

```python
# prompts.py

PHYSICS_RULES_PROMPT = """你是一位世界构建专家，请设计基础物理规则：

【类型】{genre}
【世界类型】{world_type}

请生成物理规则（gravity、temperature、time等），确保自洽。

输出JSON格式：
```json
{PhysicsRules.model_json_schema()}
```
"""


MAGIC_RULES_PROMPT = """基于物理规则，设计超自然力量系统：

【物理规则】{physics_rules}
【力量类型】{magic_type}

请生成魔法规则（essence、casting、effects、learning）。

输出JSON格式：
```json
{MagicRules.model_json_schema()}
```
"""


ENERGY_SYSTEM_PROMPT = """基于魔法规则，设计完整能量系统：

【魔法规则】{magic_rules}

请生成能量系统（essence、forms、mechanics、distribution、temporal）。

输出JSON格式：
```json
{EnergySystem.model_json_schema()}
```
"""


LIFE_RULES_PROMPT = """设计生命和寿命数据：

【故事长度】{target_length}章

请生成生命规则（baseline、realmBonus、extension、death）。

输出JSON格式：
```json
{LifeRules.model_json_schema()}
```
"""


CAUSALITY_SYSTEM_PROMPT = """设计因果系统：

【故事主题】{theme_name}

请生成因果系统（types、retribution、special、perception）。

输出JSON格式：
```json
{CausalSystem.model_json_schema()}
```
"""


PROHIBITIONS_PROMPT = """设计世界的绝对禁止事项：

【所有规则】{all_rules_summary}

请生成禁止事项（abilities、boundaries、temporal、spatial、absolute）。

要求：
- 每条禁止事项必须有明确原因
- 提供可行的替代方式

输出JSON格式：
```json
{Prohibitions.model_json_schema()}
```
"""
```

---

## 6. 数据库设计

### 6.1 表结构

```sql
-- 世界观规则表
CREATE TABLE world_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,

    -- 规则组件（JSONB存储）
    physics JSONB NOT NULL,
    magic JSONB NOT NULL,
    energy JSONB NOT NULL,
    spacetime JSONB NOT NULL,
    life JSONB NOT NULL,
    causality JSONB NOT NULL,
    prohibitions JSONB NOT NULL,
    metadata JSONB NOT NULL,

    -- 版本控制
    version INTEGER NOT NULL DEFAULT 1,

    -- 元信息
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- 约束
    CONSTRAINT unique_project_version UNIQUE (project_id, version)
);

-- 索引
CREATE INDEX idx_world_rules_project ON world_rules(project_id);
CREATE INDEX idx_world_rules_updated ON world_rules(updated_at DESC);
CREATE INDEX idx_world_rules_version ON world_rules(project_id, version);

-- JSONB字段索引（GIN索引）
CREATE INDEX idx_world_rules_physics ON world_rules USING GIN (physics);
CREATE INDEX idx_world_rules_magic ON world_rules USING GIN (magic);
CREATE INDEX idx_world_rules_energy ON world_rules USING GIN (energy);

-- 自动更新触发器
CREATE TRIGGER update_world_rules_updated_at
    BEFORE UPDATE ON world_rules
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();
```

### 6.2 数据访问层

```python
# repositories/world_rules_repo.py

from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .models import WorldRulesModel


class WorldRulesRepository:
    """世界观规则仓储"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, rules: WorldRules) -> WorldRules:
        """保存世界观规则"""
        # 检查是否已存在
        stmt = select(WorldRulesModel).where(
            WorldRulesModel.id == rules.id,
            WorldRulesModel.version == rules.version
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing:
            # 更新
            existing.physics = rules.physics.model_dump()
            existing.magic = rules.magic.model_dump()
            existing.energy = rules.energy.model_dump()
            existing.spacetime = rules.spacetime.model_dump()
            existing.life = rules.life.model_dump()
            existing.causality = rules.causality.model_dump()
            existing.prohibitions = rules.prohibitions.model_dump()
            existing.metadata = rules.metadata.model_dump()
            existing.updated_at = datetime.now()
        else:
            # 创建
            db_model = WorldRulesModel(
                id=rules.id,
                project_id=rules.projectId,
                physics=rules.physics.model_dump(),
                magic=rules.magic.model_dump(),
                energy=rules.energy.model_dump(),
                spacetime=rules.spacetime.model_dump(),
                life=rules.life.model_dump(),
                causality=rules.causality.model_dump(),
                prohibitions=rules.prohibitions.model_dump(),
                metadata=rules.metadata.model_dump(),
                version=rules.version
            )
            self.session.add(db_model)

        await self.session.commit()
        return rules

    async def get_by_project(
        self,
        project_id: str,
        version: Optional[int] = None
    ) -> Optional[WorldRules]:
        """获取项目的指定版本规则"""
        stmt = select(WorldRulesModel).where(
            WorldRulesModel.project_id == project_id
        )

        if version is not None:
            stmt = stmt.where(WorldRulesModel.version == version)
        else:
            stmt = stmt.order_by(WorldRulesModel.version.desc()).limit(1)

        result = await self.session.execute(stmt)
        db_model = result.scalar_one_or_none()

        if db_model:
            return self._to_domain(db_model)
        return None

    def _to_domain(self, db_model: WorldRulesModel) -> WorldRules:
        """将数据库模型转换为领域模型"""
        return WorldRules(
            id=str(db_model.id),
            projectId=str(db_model.project_id),
            physics=PhysicsRules(**db_model.physics),
            magic=MagicRules(**db_model.magic),
            energy=EnergySystem(**db_model.energy),
            spacetime=SpacetimeRules(**db_model.spacetime),
            life=LifeRules(**db_model.life),
            causality=CausalSystem(**db_model.causality),
            prohibitions=Prohibitions(**db_model.prohibitions),
            metadata=RulesMetadata(**db_model.metadata),
            version=db_model.version,
            createdAt=db_model.created_at.isoformat(),
            updatedAt=db_model.updated_at.isoformat()
        )
```

---

## 7. API设计

### 7.1 REST API

```python
# api.py

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from .core import WorldRulesGenerator
from .models import WorldRules, RulesInput, RulesOutput
from .repositories.world_rules_repo import WorldRulesRepository
from ..database import get_session


router = APIRouter(prefix="/api/world-rules", tags=["World Rules"])


@router.post("/generate", response_model=RulesOutput)
async def generate_world_rules(
    story_core_id: str,
    session: AsyncSession = Depends(get_session)
) -> RulesOutput:
    """生成世界观规则

    Args:
        story_core_id: 故事核心ID

    Returns:
        生成的世界观规则
    """
    try:
        repository = WorldRulesRepository(session)

        # 获取故事核心
        story_core = await get_story_core(story_core_id)
        if not story_core:
            raise HTTPException(
                status_code=404,
                detail=f"故事核心不存在: {story_core_id}"
            )

        # 获取现有规则
        existing_rules = await repository.get_by_project(story_core.projectId)

        # 生成规则
        generator = WorldRulesGenerator(
            llm_client=llm_client,
            repository=repository,
            # ... 其他依赖
        )

        world_rules = await generator.generate(
            story_core=story_core,
            project_config=story_core.projectConfig,
            existing_rules=existing_rules
        )

        return RulesOutput(
            success=True,
            data=world_rules,
            message="世界观规则生成成功"
        )

    except ValidationError as e:
        raise HTTPException(
            status_code=400,
            detail=f"验证失败: {str(e)}"
        )
    except WorldRulesGenerationError as e:
        raise HTTPException(
            status_code=500,
            detail=f"生成失败: {str(e)}"
        )


@router.get("/project/{project_id}", response_model=WorldRules)
async def get_world_rules(
    project_id: str,
    version: Optional[int] = None,
    session: AsyncSession = Depends(get_session)
) -> WorldRules:
    """获取项目的世界观规则"""
    repository = WorldRulesRepository(session)
    rules = await repository.get_by_project(project_id, version)

    if not rules:
        raise HTTPException(
            status_code=404,
            detail=f"世界观规则不存在: project_id={project_id}"
        )

    return rules


@router.post("/validate", response_model=ValidationResult)
async def validate_rules(
    rules: WorldRules
) -> ValidationResult:
    """验证规则一致性

    独立验证接口，可用于规则修改后的验证。
    """
    validation_service = ValidationService(llm_client=llm_client)
    result = await validation_service.validate_world_rules(rules)
    return result
```

---

## 8. 错误处理

```python
# exceptions.py

class WorldRulesError(Exception):
    """世界观规则模块基础异常"""
    pass


class WorldRulesGenerationError(WorldRulesError):
    """规则生成失败"""
    pass


class RulesValidationError(WorldRulesError):
    """规则验证失败"""

    def __init__(self, message: str, conflicts: List[str] = None):
        self.message = message
        self.conflicts = conflicts or []
        super().__init__(message)


class InconsistencyError(WorldRulesError):
    """规则不一致错误"""

    def __init__(self, message: str, rule_type: str = None):
        self.message = message
        self.rule_type = rule_type
        super().__init__(message)
```

---

## 9. 测试策略

### 9.1 单元测试

```python
# tests/test_validation_service.py

import pytest
from unittest.mock import Mock, AsyncMock
from your_module.services.validation_service import ValidationService
from your_module.models import WorldRules, PhysicsRules, MagicRules


@pytest.mark.asyncio
async def test_magic_physics_consistency():
    """测试魔法与物理规则一致性检查"""
    # 准备
    service = ValidationService(llm_client=Mock())

    physics = PhysicsRules(
        basic={"gravity": 1.0},
        energy={"conservation": True}
    )
    magic = MagicRules(
        essence={"name": "灵气"},
        casting={"costs": ["消耗自身灵气"]}
    )

    # 执行
    result = await service._check_magic_physics_consistency(
        magic, physics
    )

    # 断言
    assert result.consistent is True
    assert len(result.issues) == 0


@pytest.mark.asyncio
async def test_magic_physics_inconsistency():
    """测试魔法与物理规则不一致"""
    service = ValidationService(llm_client=Mock())

    physics = PhysicsRules(
        basic={"gravity": 1.0},
        energy={"conservation": True}
    )
    magic = MagicRules(
        essence={"name": "无限之力"},
        casting={"costs": []}  # 无代价，违反守恒
    )

    result = await service._check_magic_physics_consistency(
        magic, physics
    )

    assert result.consistent is False
    assert len(result.issues) > 0
```

### 9.2 测试覆盖率目标

| 模块 | 目标覆盖率 |
|------|-----------|
| PhysicsRulesService | 85%+ |
| MagicRulesService | 85%+ |
| EnergySystemService | 85%+ |
| ValidationService | 90%+ |
| 总体 | 85%+ |

---

## 10. 性能优化

### 10.1 模板缓存

```python
from functools import lru_cache

@lru_cache(maxsize=50)
def get_rule_template(genre: str, world_type: str) -> RuleTemplate:
    """缓存规则模板"""
    return load_template(genre, world_type)
```

### 10.2 批量验证

```python
async def batch_validate_rules(
    rules_list: List[WorldRules]
) -> List[ValidationResult]:
    """批量验证规则"""
    tasks = [
        validate_rules(rules)
        for rules in rules_list
    ]
    return await asyncio.gather(*tasks)
```

---

## 11. 监控指标

| 指标 | 说明 | 目标值 |
|------|------|--------|
| 生成成功率 | 成功生成规则的比例 | > 95% |
| 平均生成时间 | 生成规则的平均耗时 | < 20s |
| 验证通过率 | 首次验证通过的比例 | > 85% |
| 一致性评分 | 规则一致性的平均分 | > 0.8 |
