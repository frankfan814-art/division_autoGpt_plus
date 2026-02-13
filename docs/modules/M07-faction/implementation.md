# M07 - 势力结构与社会架构生成器 - 实现指南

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
src/modules/faction/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── engine.py              # 引擎主类
│   ├── faction_generator.py   # 势力生成器
│   ├── relationship_designer.py# 关系设计器
│   ├── power_balancer.py      # 力量平衡器
│   └── hierarchy_designer.py  # 层级设计器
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

### FactionSystemEngine

势力结构生成引擎主类。

```python
class FactionSystemConfig(BaseModel):
    """势力系统配置"""
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 3000
    default_faction_count: int = 5

class FactionSystemEngine:
    """势力结构生成引擎"""

    def __init__(
        self,
        config: FactionSystemConfig,
        db_pool: asyncpg.Pool,
        redis_client,
        llm_client: AsyncOpenAI
    ):
        self.config = config
        self.db_pool = db_pool
        self.redis = redis_client
        self.llm = llm_client

        # 子模块
        self.faction_generator = FactionGenerator(self)
        self.relationship_designer = RelationshipDesigner(self)
        self.power_balancer = PowerBalancer(self)
        self.hierarchy_designer = HierarchyDesigner(self)
        self.conflict_designer = ConflictDesigner(self)

    async def generate(
        self,
        project_id: str,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None
    ) -> FactionSystem:
        """生成完整势力系统"""

        # 1. 生成势力
        factions = await self.faction_generator.generate(
            world_rules=world_rules,
            cultivation_system=cultivation_system,
            count=options.get("faction_count", self.config.default_faction_count)
        )

        # 2. 设计关系矩阵
        relationships = await self.relationship_designer.design(
            factions=factions,
            world_rules=world_rules
        )

        # 3. 分析力量平衡
        power_balance = await self.power_balancer.analyze(
            factions=factions
        )

        # 4. 设计层级结构
        hierarchy = await self.hierarchy_designer.design(
            factions=factions,
            cultivation_system=cultivation_system
        )

        # 5. 设计冲突系统
        conflicts = await self.conflict_designer.design(
            factions=factions,
            relationships=relationships,
            power_balance=power_balance
        )

        # 组装系统
        system = FactionSystem(
            id=generate_id(),
            projectId=project_id,
            version=1,
            factions=factions,
            relationships=relationships,
            powerBalance=power_balance,
            hierarchy=hierarchy,
            conflicts=conflicts
        )

        await self._save_system(system)
        return system

    async def get_faction_power(
        self,
        project_id: str,
        faction_name: str
    ) -> Dict[str, Any]:
        """获取势力战力"""
        system = await self._get_system(project_id)
        faction = next(f for f in system.factions if f.name == faction_name)
        return faction.power

    async def get_relationship(
        self,
        project_id: str,
        faction_a: str,
        faction_b: str
    ) -> Dict[str, Any]:
        """获取两个势力的关系"""
        system = await self._get_system(project_id)
        return self._find_relationship(system, faction_a, faction_b)
```

---

### FactionGenerator

势力生成器。

```python
class FactionGenerator:
    """势力生成器"""

    def __init__(self, engine: FactionSystemEngine):
        self.engine = engine
        self.faction_types = self._load_faction_types()

    async def generate(
        self,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any],
        count: int = 5
    ) -> List[Faction]:
        """生成势力"""

        factions = []

        # 确保势力类型多样性
        type_distribution = self._calculate_type_distribution(count)

        for i in range(count):
            faction_type = type_distribution[i]

            faction = await self._generate_faction(
                index=i,
                faction_type=faction_type,
                world_rules=world_rules,
                cultivation_system=cultivation_system
            )

            factions.append(faction)

        # 确保势力实力均衡
        factions = self._balance_power(factions)

        return factions

    async def _generate_faction(
        self,
        index: int,
        faction_type: str,
        world_rules: Dict[str, Any],
        cultivation_system: Dict[str, Any]
    ) -> Faction:
        """生成单个势力"""

        prompt = self._build_faction_prompt(
            faction_type=faction_type,
            world_rules=world_rules,
            cultivation_system=cultivation_system
        )

        response = await self.engine.llm.chat.completions.create(
            model=self.engine.config.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.engine.config.temperature,
            max_tokens=self.engine.config.max_tokens
        )

        faction_data = self._parse_faction_response(
            response.choices[0].message.content
        )

        # 生成层级结构
        hierarchy = await self._generate_hierarchy(
            faction_type,
            faction_data
        )

        return Faction(
            id=generate_id(),
            name=faction_data["name"],
            type=faction_type,
            info=faction_data["info"],
            power=faction_data["power"],
            structure={"hierarchy": hierarchy},
            relationships=faction_data.get("relationships", {}),
            characteristics=faction_data.get("characteristics", {})
        )

    def _balance_power(
        self,
        factions: List[Faction]
    ) -> List[Faction]:
        """平衡势力实力"""

        # 计算平均战力
        avg_power = sum(f.power["overallStrength"] for f in factions) / len(factions)

        # 调整战力，使差距不超过30%
        for faction in factions:
            current = faction.power["overallStrength"]
            if abs(current - avg_power) > 30:
                # 调整到合理范围
                faction.power["overallStrength"] = avg_power + random.randint(-15, 15)

        return factions
```

---

### RelationshipDesigner

关系设计器。

```python
class RelationshipDesigner:
    """势力关系设计器"""

    def __init__(self, engine: FactionSystemEngine):
        self.engine = engine

    async def design(
        self,
        factions: List[Faction],
        world_rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计关系矩阵"""

        # 生成关系矩阵
        matrix = await self._generate_matrix(factions)

        # 定义关系类型
        types = self._define_relationship_types()

        # 设计关系变化
        evolution = await self._design_evolution(
            factions,
            world_rules
        )

        return {
            "matrix": matrix,
            "types": types,
            "evolution": evolution
        }

    async def _generate_matrix(
        self,
        factions: List[Faction]
    ) -> List[Dict]:
        """生成关系矩阵"""

        matrix = []
        n = len(factions)

        for i in range(n):
            for j in range(i + 1, n):
                relationship = await self._determine_relationship(
                    factions[i],
                    factions[j]
                )

                matrix.append({
                    "factionA": factions[i].name,
                    "factionB": factions[j].name,
                    "relationship": relationship["type"],
                    "intensity": relationship["intensity"],
                    "description": relationship["description"],
                    "history": relationship.get("history", "")
                })

        return matrix

    async def _determine_relationship(
        self,
        faction_a: Faction,
        faction_b: Faction
    ) -> Dict[str, Any]:
        """确定两个势力的关系"""

        # 根据势力类型判断
        type_a = faction_a.type
        type_b = faction_b.type

        # 正魔对立
        if (type_a == "宗门" and type_b == "魔道") or (type_a == "魔道" and type_b == "宗门"):
            return {
                "type": "敌对",
                "intensity": 0.8,
                "description": "正邪不两立",
                "history": "自古以来的敌对"
            }

        # 随机生成其他关系
        relationship_type = random.choice(["盟盟", "中立", "竞争", "依附"])

        return {
            "type": relationship_type,
            "intensity": random.uniform(0.3, 0.7),
            "description": self._get_relationship_description(relationship_type),
            "history": "历史渊源"
        }
```

---

### PowerBalancer

力量平衡器。

```python
class PowerBalancer:
    """力量平衡器"""

    def __init__(self, engine: FactionSystemEngine):
        self.engine = engine

    async def analyze(
        self,
        factions: List[Faction]
    ) -> Dict[str, Any]:
        """分析力量平衡"""

        # 实力分布
        distribution = self._calculate_distribution(factions)

        # 制衡机制
        checks = self._identify_checks(factions, distribution)

        # 实力变化
        evolution = await self._predict_evolution(factions)

        # 平衡维护
        maintenance = self._design_maintenance(factions)

        return {
            "distribution": distribution,
            "checks": checks,
            "evolution": evolution,
            "maintenance": maintenance
        }

    def _calculate_distribution(
        self,
        factions: List[Faction]
    ) -> List[Dict]:
        """计算实力分布"""

        # 按战力排序
        sorted_factions = sorted(
            factions,
            key=lambda f: f.power["overallStrength"],
            reverse=True
        )

        distribution = []
        for i, faction in enumerate(sorted_factions):
            distribution.append({
                "faction": faction.name,
                "power": faction.power["overallStrength"],
                "rank": i + 1,
                "advantages": faction.characteristics.get("strengths", [])
            })

        return distribution

    def _identify_checks(
        self,
        factions: List[Faction],
        distribution: List[Dict]
    ) -> List[Dict]:
        """识别制衡机制"""

        checks = []

        # 找出最强势力
        if distribution:
            dominant = distribution[0]["faction"]

            # 找出可能的制衡势力
            counterweights = [
                d["faction"] for d in distribution[1:4]
                if d["power"] > distribution[0]["power"] * 0.7
            ]

            if counterweights:
                checks.append({
                    "dominant": dominant,
                    "counterweights": counterweights,
                    "mechanism": "联盟制衡"
                })

        return checks
```

---

### HierarchyDesigner

层级设计器。

```python
class HierarchyDesigner:
    """势力层级设计器"""

    def __init__(self, engine: FactionSystemEngine):
        self.engine = engine

    async def design(
        self,
        factions: List[Faction],
        cultivation_system: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计层级结构"""

        hierarchy_map = {}

        for faction in factions:
            hierarchy = await self._design_faction_hierarchy(
                faction,
                cultivation_system
            )
            hierarchy_map[faction.name] = hierarchy

        return hierarchy_map

    async def _design_faction_hierarchy(
        self,
        faction: Faction,
        cultivation_system: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计单个势力的层级"""

        # 根据势力类型确定层级
        if faction.type == "宗门":
            levels = self._get_sect_levels()
        elif faction.type == "家族":
            levels = self._get_family_levels()
        elif faction.type == "帝国":
            levels = self._get_empire_levels()
        else:
            levels = self._get_default_levels()

        # 生成关键人物
        key_figures = await self._generate_key_figures(
            faction,
            levels
        )

        # 生成成员构成
        membership = self._calculate_membership(faction)

        # 设计晋升规则
        promotion = self._design_promotion(faction.type)

        return {
            "levels": levels,
            "keyFigures": key_figures,
            "membership": membership,
            "promotion": promotion
        }

    def _get_sect_levels(self) -> List[Dict]:
        """获取宗门层级"""
        return [
            {
                "level": "宗主",
                "position": 5,
                "authority": "最高权威",
                "responsibilities": ["决策", "代表宗门"],
                "typicalCount": 1
            },
            {
                "level": "太上长老",
                "position": 4,
                "authority": "仅次于宗主",
                "responsibilities": ["顾问", "关键时刻决策"],
                "typicalCount": 3
            },
            {
                "level": "长老",
                "position": 3,
                "authority": "管理宗门事务",
                "responsibilities": ["管理", "传承"],
                "typicalCount": 10
            },
            {
                "level": "核心弟子",
                "position": 2,
                "authority": "宗门中坚",
                "responsibilities": ["执行任务", "培养"],
                "typicalCount": 50
            },
            {
                "level": "外门弟子",
                "position": 1,
                "authority": "普通成员",
                "responsibilities": ["修炼", "杂务"],
                "typicalCount": 500
            }
        ]
```

---

### ConflictDesigner

冲突设计器。

```python
class ConflictDesigner:
    """冲突设计器"""

    def __init__(self, engine: FactionSystemEngine):
        self.engine = engine

    async def design(
        self,
        factions: List[Faction],
        relationships: Dict[str, Any],
        power_balance: Dict[str, Any]
    ) -> Dict[str, Any]:
        """设计冲突系统"""

        # 冲突列表
        conflicts = await self._generate_conflicts(
            factions,
            relationships
        )

        # 冲突历史
        history = await self._generate_history(conflicts)

        # 当前局势
        current = self._analyze_current_situation(
            conflicts,
            power_balance
        )

        # 调解可能
        resolution = self._analyze_resolution(conflicts)

        return {
            "conflicts": conflicts,
            "history": history,
            "current": current,
            "resolution": resolution
        }

    async def _generate_conflicts(
        self,
        factions: List[Faction],
        relationships: Dict[str, Any]
    ) -> List[Dict]:
        """生成冲突"""

        conflicts = []

        # 从敌对关系生成冲突
        for rel in relationships.get("matrix", []):
            if rel["relationship"] == "敌对":
                conflict = {
                    "id": generate_id(),
                    "name": f"{rel['factionA']}与{rel['factionB']}之争",
                    "type": "领土争端",
                    "parties": [rel["factionA"], rel["factionB"]],
                    "issue": self._generate_issue(),
                    "stakes": "地盘与资源",
                    "intensity": self._calculate_intensity(rel["intensity"]),
                    "status": "active"
                }
                conflicts.append(conflict)

        return conflicts
```

---

## 1.4 关键算法

### 力量平衡算法

**描述**：确保势力间实力制衡

**步骤**：
1. 计算各势力战力
2. 识别过强势力
3. 设计制衡机制
4. 验证平衡性

**复杂度**：O(n²) - n为势力数量

---

## 1.5 配置说明

```python
class FactionSystemConfig(BaseModel):
    """势力系统配置"""
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 3000
    default_faction_count: int = 5
```

**配置项**：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| model | str | "gpt-4o" | LLM模型 |
| temperature | float | 0.7 | 生成温度 |
| default_faction_count | int | 5 | 默认势力数量 |

---

## 1.6 错误处理

```python
class FactionSystemError(Exception):
    """势力系统错误基类"""
    pass

class FactionNotFoundError(FactionSystemError):
    """势力不存在错误"""
    pass

class PowerImbalanceError(FactionSystemError):
    """实力不平衡错误"""
    pass
```

---

## 1.7 性能优化

| 优化项 | 优化方法 | 效果 |
|--------|----------|------|
| 关系计算 | 预计算关系矩阵 | 减少计算50% |
| 势力查询 | Redis缓存 | 响应<10ms |

---

## 1.8 日志规范

```python
logger.info(
    "Generating faction system",
    extra={
        "project_id": project_id,
        "faction_count": len(factions)
    }
)
```
