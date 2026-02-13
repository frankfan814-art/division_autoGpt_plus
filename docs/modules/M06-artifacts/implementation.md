# M06 - 功法与法宝体系生成器 - 实现指南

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
src/modules/artifacts/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── engine.py              # 引擎主类
│   ├── technique_classifier.py# 功法分类器
│   ├── artifact_designer.py   # 法宝设计器
│   ├── crafting_designer.py   # 炼制设计器
│   └── progression_designer.py# 成长设计器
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
    └── test_api.py
```

---

## 1.3 核心类设计

### ArtifactSystemEngine

功法与法宝体系生成引擎主类。

```python
class ArtifactSystemConfig(BaseModel):
    """物品系统配置"""
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 3000
    default_grade_count: int = 5

class ArtifactSystemEngine:
    """功法与法宝体系生成引擎"""

    def __init__(
        self,
        config: ArtifactSystemConfig,
        db_pool: asyncpg.Pool,
        redis_client,
        llm_client: AsyncOpenAI
    ):
        self.config = config
        self.db_pool = db_pool
        self.redis = redis_client
        self.llm = llm_client

        # 子模块
        self.technique_classifier = TechniqueClassifier(self)
        self.artifact_designer = ArtifactDesigner(self)
        self.crafting_designer = CraftingDesigner(self)
        self.progression_designer = ProgressionDesigner(self)

    async def generate(
        self,
        project_id: str,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None
    ) -> ArtifactSystem:
        """生成完整物品系统"""

        # 1. 功法分类
        technique_classification = await self.technique_classifier.classify(
            world_rules=world_rules,
            cultivation_system=cultivation_system
        )

        # 2. 法宝系统
        artifact_system = await self.artifact_designer.design(
            world_rules=world_rules,
            cultivation_system=cultivation_system
        )

        # 3. 炼制系统
        crafting_system = await self.crafting_designer.design(
            artifact_system=artifact_system,
            world_rules=world_rules
        )

        # 4. 成长路径
        item_progression = await self.progression_designer.design(
            technique_classification=technique_classification,
            artifact_system=artifact_system
        )

        # 组装系统
        system = ArtifactSystem(
            id=generate_id(),
            projectId=project_id,
            version=1,
            techniqueClassification=technique_classification,
            artifactSystem=artifact_system,
            craftingSystem=crafting_system,
            itemProgression=item_progression
        )

        await self._save_system(system)
        return system

    async def get_technique_by_category(
        self,
        project_id: str,
        category: str,
        grade?: str
    ) -> List[Technique]:
        """按类别获取功法"""
        cache_key = f"{project_id}:techniques:{category}:{grade or 'all'}"

        cached = await self.redis.get(cache_key)
        if cached:
            return [Technique(**t) for t in json.loads(cached)]

        system = await self._get_system(project_id)
        techniques = self._filter_techniques(system, category, grade)

        await self.redis.setex(cache_key, 3600, json.dumps([t.dict() for t in techniques]))
        return techniques

    async def get_crafting_recipe(
        self,
        project_id: str,
        item_id: str
    ) -> CraftingRecipe:
        """获取炼制配方"""
        system = await self._get_system(project_id)
        return self._find_recipe(system, item_id)
```

---

### TechniqueClassifier

功法分类器。

```python
class TechniqueClassifier:
    """功法分类器"""

    def __init__(self, engine: ArtifactSystemEngine):
        self.engine = engine
        self.category_templates = self._load_templates()

    async def classify(
        self,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any]
    ) -> Dict[str, Any]:
        """分类功法"""

        # 功法类型
        categories = await self._generate_categories(world_rules)

        # 等级体系
        grades = self._generate_grades(cultivation_system)

        # 功法属性
        attributes = self._define_attributes()

        # 特殊功法
        special = await self._design_special(world_rules)

        return {
            "categories": categories,
            "grades": grades,
            "attributes": attributes,
            "special": special
        }

    async def _generate_categories(
        self,
        world_rules: Dict[str, Any]
    ) -> List[Dict]:
        """生成功法类型"""

        # 使用模板基础
        base_categories = [
            {
                "name": "炼体功法",
                "description": "强化肉身的功法",
                "subcategories": ["外功", "内功", "特殊"],
                "examples": ["不灭金身", "龙象般若功"]
            },
            {
                "name": "术法",
                "description": "战斗技能",
                "subcategories": ["剑术", "法术", "身法"],
                "examples": ["万剑诀", "火球术"]
            }
        ]

        # LLM补充细节
        for category in base_categories:
            if not category["description"] or len(category["description"]) < 20:
                category["description"] = await self._llm_enhance_description(category)

        return base_categories

    def _generate_grades(
        self,
        cultivation_system: Dict[str, Any]
    ) -> List[Dict]:
        """生成等级体系"""

        realm_count = len(cultivation_system.get("realms", []))
        grade_count = min(5, realm_count // 2 + 1)

        grades = []
        for i in range(grade_count):
            grades.append({
                "grade": self._get_grade_name(i),
                "level": i + 1,
                "characteristics": self._get_grade_characteristics(i),
                "powerRange": self._get_power_range(i, grade_count)
            })

        return grades
```

---

### ArtifactDesigner

法宝设计器。

```python
class ArtifactDesigner:
    """法宝设计器"""

    def __init__(self, engine: ArtifactSystemEngine):
        self.engine = engine
        self.artifact_types = self._load_artifact_types()

    async def design(
        self,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计法宝系统"""

        # 法宝分类
        categories = self._define_categories()

        # 品级体系
        grades = self._define_grades(cultivation_system)

        # 法宝属性
        properties = self._define_properties()

        # 特殊法宝
        special = await self._design_special_artifacts(
            world_rules,
            cultivation_system
        )

        return {
            "categories": categories,
            "grades": grades,
            "properties": properties,
            "special": special
        }

    def _define_categories(self) -> List[Dict]:
        """定义法宝分类"""

        return [
            {
                "name": "武器",
                "description": "用于战斗的武器",
                "examples": ["飞剑", "战刀", "法杖"]
            },
            {
                "name": "防具",
                "description": "防护类物品",
                "examples": ["护甲", "盾牌", "法袍"]
            },
            {
                "name": "辅助",
                "description": "辅助修炼物品",
                "examples": ["丹炉", "蒲团", "阵盘"]
            },
            {
                "name": "特殊",
                "description": "特殊功能物品",
                "examples": ["储物袋", "传音符", "符箓"]
            }
        ]

    def _define_grades(
        self,
        cultivation_system: Dict[str, Any]
    ) -> List[Dict]:
        """定义品级体系"""

        realm_count = len(cultivation_system.get("realms", []))

        return [
            {
                "grade": "凡品",
                "level": 1,
                "characteristics": ["略强于普通物品", "无灵性"],
                "power": "对凡人有效",
                "craftingDifficulty": "简单"
            },
            {
                "grade": "法器",
                "level": 2,
                "characteristics": ["蕴含法力", "可存储灵气"],
                "power": "对练气期有效",
                "craftingDifficulty": "中等"
            },
            {
                "grade": "灵器",
                "level": 3,
                "characteristics": ["灵性很强", "可自行护主"],
                "power": "对筑基期有效",
                "craftingDifficulty": "困难"
            },
            {
                "grade": "法宝",
                "level": 4,
                "characteristics": ["威力强大", "有器灵"],
                "power": "对金丹期有效",
                "craftingDifficulty": "极难"
            },
            {
                "grade": "仙器",
                "level": 5,
                "characteristics": ["传说级别", "威力无穷"],
                "power": "对元婴期有效",
                "craftingDifficulty": "几乎不可能"
            }
        ]
```

---

### CraftingDesigner

炼制设计器。

```python
class CraftingDesigner:
    """炼制设计器"""

    def __init__(self, engine: ArtifactSystemEngine):
        self.engine = engine

    async def design(
        self,
        artifact_system: Dict[str, Any],
        world_rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计炼制系统"""

        # 炼制方法
        methods = self._define_methods()

        # 炼制材料
        materials = await self._generate_materials(
            artifact_system,
            world_rules
        )

        # 炼制地点
        locations = self._define_locations(world_rules)

        # 成功率
        success = self._define_success_rates()

        return {
            "methods": methods,
            "materials": materials,
            "locations": locations,
            "success": success
        }

    async def _generate_materials(
        self,
        artifact_system: Dict[str, Any],
        world_rules: Dict[str, Any]
    ) -> Dict[str, List[Dict]]:
        """生成炼制材料"""

        # 灵药
        herbs = await self._generate_herbs(world_rules)

        # 灵矿
        minerals = await self._generate_minerals(world_rules)

        # 特殊材料
        special = await self._generate_special_materials(world_rules)

        return {
            "herbs": herbs,
            "minerals": minerals,
            "special": special
        }

    async def _generate_herbs(
        self,
        world_rules: Dict[str, Any],
        count: int = 20
    ) -> List[Dict]:
        """生成灵药"""

        prompt = self._build_herb_prompt(
            count=count,
            world_rules=world_rules
        )

        response = await self.engine.llm.chat.completions.create(
            model=self.engine.config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=2000
        )

        herbs_data = self._parse_herbs_response(response.choices[0].message.content)

        return [
            {
                "name": herb["name"],
                "grade": herb["grade"],
                "rarity": herb["rarity"],
                "uses": herb["uses"],
                "growthLocations": herb.get("growthLocations", []),
                "harvestingDifficulty": herb.get("harvestingDifficulty", "普通")
            }
            for herb in herbs_data
        ]

    def _define_success_rates(self) -> Dict[str, Any]:
        """定义成功率"""

        return {
            "baseRate": 0.5,  # 基础成功率50%
            "factors": [
                {
                    "factor": "炼制师水平",
                    "effect": "每高一小境界增加5%",
                    "bonus": 0.05
                },
                {
                    "factor": "材料品质",
                    "effect": "高品质材料增加10%",
                    "bonus": 0.1
                },
                {
                    "factor": "特殊地点",
                    "effect": "在灵脉等地方增加15%",
                    "bonus": 0.15
                },
                {
                    "factor": "丹方/图纸",
                    "effect": "有完整丹方增加20%",
                    "bonus": 0.2
                }
            ]
        }
```

---

### ProgressionDesigner

物品成长设计器。

```python
class ProgressionDesigner:
    """物品成长设计器"""

    def __init__(self, engine: ArtifactSystemEngine):
        self.engine = engine

    async def design(
        self,
        technique_classification: Dict[str, Any],
        artifact_system: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计成长路径"""

        # 功法升级
        technique = self._design_technique_progression(
            technique_classification
        )

        # 法宝强化
        artifact = self._design_artifact_progression(
            artifact_system
        )

        # 特殊成长
        special = await self._design_special_progression()

        return {
            "technique": technique,
            "artifact": artifact,
            "special": special
        }

    def _design_technique_progression(
        self,
        classification: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计功法升级"""

        grade_count = len(classification.get("grades", []))

        levels = []
        for i in range(1, grade_count + 1):
            levels.append({
                "level": i,
                "mastery": self._get_mastery_name(i, grade_count),
                "benefits": self._get_level_benefits(i),
                "requirements": self._get_level_requirements(i),
                "timeRequired": self._get_time_required(i)
            })

        return {
            "levels": levels,
            "breakthrough": {
                "conditions": self._get_breakthrough_conditions(),
                "rewards": self._get_breakthrough_rewards(),
                "risks": self._get_breakthrough_risks()
            }
        }

    def _design_artifact_progression(
        self,
        artifact_system: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计法宝强化"""

        grade_count = len(artifact_system.get("grades", []))

        return {
            "enhancement": {
                "levels": grade_count,
                "materials": self._get_enhancement_materials(grade_count),
                "successRate": self._get_enhancement_success_rate(),
                "failure": self._get_enhancement_failure()
            },
            "evolution": {
                "possible": True,
                "conditions": self._get_evolution_conditions(),
                "forms": self._get_evolution_forms()
            }
        }
```

---

## 1.4 关键算法

### 成功率计算算法

**描述**：计算炼制成功率

**步骤**：
1. 获取基础成功率
2. 应用加成因素
3. 计算最终成功率
4. 限制在0-95%之间

**公式**：
```
final_rate = min(0.95, base_rate + sum(bonuses))
```

**复杂度**：O(n) - n为加成因素数量

---

## 1.5 配置说明

```python
class ArtifactSystemConfig(BaseModel):
    """物品系统配置"""
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 3000
    default_grade_count: int = 5
```

**配置项**：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| model | str | "gpt-4o" | LLM模型 |
| temperature | float | 0.7 | 生成温度 |
| default_grade_count | int | 5 | 默认品级数量 |

---

## 1.6 错误处理

```python
class ArtifactSystemError(Exception):
    """物品系统错误基类"""
    pass

class MaterialNotFoundError(ArtifactSystemError):
    """材料不存在错误"""
    pass

class CraftingFailureError(ArtifactSystemError):
    """炼制失败错误"""
    def __init__(self, message: str, success_rate: float):
        self.success_rate = success_rate
        super().__init__(message)
```

---

## 1.7 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 功法查询 | Redis缓存 + 分类索引 | 响应<10ms |
| 配方查找 | 预计算配方表 | 查询<5ms |
| 材料生成 | 模板+LLM混合 | 减少LLM调用60% |

---

## 1.8 日志规范

```python
logger.info(
    "Generating artifact system",
    extra={
        "project_id": project_id,
        "grade_count": grade_count
    }
)
```
