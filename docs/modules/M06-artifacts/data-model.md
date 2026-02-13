# M06 - 功法与法宝体系生成器 - 数据模型

## 1.1 核心数据结构

### ArtifactSystem

功法与法宝体系的完整定义。

```typescript
interface ArtifactSystem {
  // 基础信息
  id: string;
  projectId: string;
  version: number;
  createdAt: string;
  updatedAt: string;

  // 功法分类
  techniqueClassification: TechniqueClassification;

  // 法宝系统
  artifactSystem: ArtifactSystemDefinition;

  // 炼制系统
  craftingSystem: CraftingSystem;

  // 成长路径
  itemProgression: ItemProgression;
}
```

---

### TechniqueClassification

功法分类体系。

```typescript
interface TechniqueClassification {
  // 功法类型
  categories: Array<{
    name: string;                       // 类型名称
    description: string;                // 描述
    subcategories: string[];            // 子类型
    examples: string[];                 // 示例
  }>;

  // 等级体系
  grades: Array<{
    grade: string;                      // 等级名称
    level: number;                      // 等级高度
    characteristics: string[];          // 该等级特征
    powerRange: string;                 // 威力范围
  }>;

  // 功法属性
  attributes: {
    element: string[];                  // 五行属性
    difficulty: string[];               // 修炼难度
    power: string[];                    // 威力类型
    special: string[];                  // 特殊属性
  };

  // 特殊功法
  special: {
    rare: string[];                     // 稀有功法
    forbidden: string[];                // 禁忌功法
    legendary: string[];                // 传说功法
    lost: string[];                     // 失传功法
  };
}
```

**功法类型**：

| 类型 | 说明 | 示例 |
|------|------|------|
| 炼体功法 | 强化肉身 | 不灭金身 |
| 术法 | 战斗技能 | 剑术、法术 |
| 辅助功法 | 辅助修炼 | 炼丹术、阵法 |
| 心法 | 内功心法 | 五行心法 |
| 禁术 | 代价强大的技能 | 燃烧寿元 |

---

### ArtifactSystemDefinition

法宝系统定义。

```typescript
interface ArtifactSystemDefinition {
  // 法宝分类
  categories: Array<{
    name: string;                       // 类型名称
    description: string;                // 描述
    examples: string[];                 // 示例
  }>;

  // 品级体系
  grades: Array<{
    grade: string;                      // 品级名称
    level: number;                      // 品级高度
    characteristics: string[];          // 该品级特征
    power: string;                      // 威力描述
    craftingDifficulty: string;         // 炼制难度
  }>;

  // 法宝属性
  properties: {
    material: string[];                 // 材质要求
    crafting: string;                   // 炼制要求
    enhancement: string;                // 强化方式
    damage: string;                     // 损坏方式
    bonding: string;                    // 绑定方式
  };

  // 特殊法宝
  special: Array<{
    name: string;                       // 名称
    type: string;                       // 类型
    rarity: string;                     // 稀有度
    abilities: string[];                // 特殊能力
    requirements: string[];             // 使用要求
    origin: string;                     // 来历
  }>;
}
```

**法宝品级**：

| 品级 | 威力 | 炼制难度 |
|------|------|----------|
| 凡品 | 略强于普通物品 | 简单 |
| 法器 | 具有法力 | 中等 |
| 灵器 | 灵性很强 | 困难 |
| 法宝 | 威力强大 | 极难 |
| 仙器 | 传说级别 | 几乎不可能 |

---

### CraftingSystem

炼制系统定义。

```typescript
interface CraftingSystem {
  // 炼制方法
  methods: Array<{
    name: string;                       // 方法名称
    description: string;                // 描述
    requirements: string[];             // 炼制要求
    time: string;                       // 炼制时间
    cost: string;                       // 消耗资源
    successRate: number;                // 基础成功率
  }>;

  // 炼制材料
  materials: {
    herbs: Array<{
      name: string;
      grade: string;
      rarity: string;
      uses: string[];
      growthLocations: string[];
      harvestingDifficulty: string;
    }>;
    minerals: Array<{
      name: string;
      grade: string;
      rarity: string;
      uses: string[];
      miningLocations: string[];
      processing: string;
    }>;
    special: Array<{
      name: string;
      source: string;
      rarity: string;
      uses: string[];
      acquisitionMethod: string;
    }>;
  };

  // 炼制地点
  locations: Array<{
    name: string;
    type: string;
    characteristics: string[];          // 特点
    bonus: string;                     // 加成效果
    requirements: string[];             // 进入要求
  }>;

  // 成功率
  success: {
    baseRate: number;                   // 基础成功率
    factors: Array<{
      factor: string;                   // 影响因素
      effect: string;                   // 影响描述
      bonus: number;                    // 加成数值
    }>;
  };
}
```

---

### ItemProgression

物品成长路径。

```typescript
interface ItemProgression {
  // 功法升级
  technique: {
    levels: Array<{
      level: number;
      mastery: string;                  // 修炼程度
      benefits: string[];               // 好处
      requirements: string[];           // 进阶要求
      timeRequired: string;             // 时间需求
    }>;
    breakthrough: {
      conditions: string[];             // 突破条件
      rewards: string[];                // 突破收获
      risks: string[];                  // 突破风险
    };
  };

  // 法宝强化
  artifact: {
    enhancement: {
      levels: number;                  // 强化等级上限
      materials: Array<{
        level: number;
        material: string;
        quantity: number;
      }>;
      successRate: string;             // 成功率描述
      failure: string;                  // 失败后果
    };
    evolution: {
      possible: boolean;               // 是否可能
      conditions: string[];             // 进化条件
      forms: string[];                  // 进化形态
    };
  };

  // 特殊成长
  special: Array<{
    item: string;                       // 物品类型
    method: string;                     // 成长方式
    conditions: string[];              // 成长条件
    limits: string[];                   // 成长上限
    effects: string[];                  // 成长效果
  }>;
}
```

---

## 1.2 辅助数据结构

### Technique

功法定义。

```typescript
interface Technique {
  id: string;
  name: string;
  category: string;
  grade: string;
  description: string;

  // 功法属性
  attributes: {
    element: string;                   // 五行属性
    difficulty: number;                // 难度 1-10
    power: number;                      // 威力 1-10
    cultivationSpeed: number;           // 修炼速度加成
  };

  // 修炼要求
  requirements: {
    minRealm: string;                  // 最低境界
    attributes: string[];              // 属性要求
    resources: string[];               // 资源需求
    time: string;                      // 修炼时间
  };

  // 效果
  effects: {
    passive: string[];                 // 被动效果
    active: string[];                  // 主动效果
    mastery: string[];                 // 精通效果
  };

  // 特殊标记
  tags: string[];
}
```

---

### Artifact

法宝定义。

```typescript
interface Artifact {
  id: string;
  name: string;
  type: string;
  grade: string;
  description: string;

  // 法宝属性
  attributes: {
    power: number;                      // 威力
    durability: number;                // 耐久度
    spirituality: number;              // 灵性
    binding: string;                   // 绑定方式
  };

  // 能力
  abilities: Array<{
    name: string;
    description: string;
    trigger: string;
    effect: string;
    cooldown?: string;
  }>;

  // 材料需求
  materials: Array<{
    name: string;
    quantity: number;
    quality: string;
  }>;

  // 炼制要求
  crafting: {
    method: string;
    time: string;
    difficulty: number;
    successRate: number;
  };
}
```

---

### CraftingRecipe

炼制配方。

```typescript
interface CraftingRecipe {
  id: string;
  itemType: 'technique' | 'artifact' | 'pill' | 'other';
  itemName: string;
  itemGrade: string;

  // 材料
  materials: Array<{
    name: string;
    quantity: number;
    quality: string;
    alternatives: string[];
  }>;

  // 炼制过程
  process: {
    method: string;
    steps: string[];
    time: string;
    temperature?: string;
    environment?: string;
  };

  // 成功率
  success: {
    baseRate: number;
    modifiers: Array<{
      condition: string;
      bonus: number;
    }>;
  };

  // 结果
  results: {
    success: string;                   // 成功产出
    failure: string;                   // 失败结果
    partial?: string;                  // 部分成功
  };
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    ArtifactSystem ||--|| TechniqueClassification : "defines"
    ArtifactSystem ||--|| ArtifactSystemDefinition : "defines"
    ArtifactSystem ||--|| CraftingSystem : "defines"
    ArtifactSystem ||--|| ItemProgression : "defines"
    TechniqueClassification ||--o{ Technique : "categorizes"
    ArtifactSystemDefinition ||--o{ Artifact : "includes"
    CraftingSystem ||--o{ CraftingRecipe : "contains"
    ItemProgression ||--o{ Technique : "governs"
    ItemProgression ||--o{ Artifact : "governs"
    CraftingRecipe ||--o{ Material : "requires"
```

---

## 1.4 数据验证

```python
from pydantic import BaseModel, Field, validator
from typing import List, Optional

class Technique(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=50)
    category: str = Field(..., min_length=1)
    grade: str = Field(..., min_length=1)
    description: str = Field(..., min_length=10)

    attributes: Dict[str, any]
    requirements: Dict[str, any]
    effects: Dict[str, List[str]]
    tags: List[str] = Field(default_factory=list)

    @validator('attributes')
    def validate_attributes(cls, v):
        if 'difficulty' in v and not 1 <= v['difficulty'] <= 10:
            raise ValueError('Difficulty must be between 1 and 10')
        if 'power' in v and not 1 <= v['power'] <= 10:
            raise ValueError('Power must be between 1 and 10')
        return v

class Artifact(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=50)
    type: str = Field(..., min_length=1)
    grade: str = Field(..., min_length=1)
    description: str = Field(..., min_length=10)

    attributes: Dict[str, any]
    abilities: List[Dict] = Field(..., min_items=1)
    materials: List[Dict]
    crafting: Dict[str, any]

    @validator('abilities')
    def validate_abilities(cls, v):
        if not v:
            raise ValueError('At least one ability is required')
        return v

class CraftingRecipe(BaseModel):
    id: str = Field(..., min_length=1)
    itemType: str = Field(..., regex='^(technique|artifact|pill|other)$')
    itemName: str = Field(..., min_length=1)
    itemGrade: str = Field(..., min_length=1)

    materials: List[Dict] = Field(..., min_items=1)
    process: Dict[str, any]
    success: Dict[str, any]
    results: Dict[str, str]

    @validator('materials')
    def validate_materials(cls, v):
        if not v:
            raise ValueError('At least one material is required')
        return v

    @validator('success')
    def validate_success(cls, v):
        if 'baseRate' in v and not 0 <= v['baseRate'] <= 1:
            raise ValueError('Base rate must be between 0 and 1')
        return v

class ArtifactSystem(BaseModel):
    id: str = Field(..., min_length=1)
    projectId: str = Field(..., min_length=1)
    version: int = Field(default=1, ge=1)

    techniqueClassification: Dict
    artifactSystem: Dict
    craftingSystem: Dict
    itemProgression: Dict

    @validator('techniqueClassification')
    def validate_technique_classification(cls, v):
        if 'grades' not in v or not v['grades']:
            raise ValueError('At least one grade is required')
        return v
```

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 | 索引 |
|----------|----------|------|------|
| 物品系统配置 | PostgreSQL | JSONB | projectId, version |
| 功法定义 | PostgreSQL | JSONB | artifactSystemId, category |
| 法宝定义 | PostgreSQL | JSONB | artifactSystemId, type |
| 炼制配方 | PostgreSQL | JSONB | artifactSystemId, itemType |
| 材料缓存 | Redis | Hash | projectId:materials |

### 数据迁移

```python
async def migrate_artifact_system(
    old_version: int,
    new_version: int,
    project_id: str
) -> None:
    """物品系统数据迁移"""

    # 版本1到版本2的迁移
    if old_version == 1 and new_version == 2:
        # 添加进化系统
        await add_evolution_system(project_id)
        await update_artifact_grades(project_id)
```
