# M03 - 世界观底层规则生成器 - 数据模型

## 1.1 核心数据结构

### WorldRules（世界观规则）

```typescript
interface WorldRules {
  // 基础信息
  id: string;                           // 规则ID，格式：wr-{uuid}
  projectId: string;                    // 项目ID

  // 基础法则
  physics: PhysicsRules;                // 物理规则
  magic: MagicRules;                    // 魔法/修仙规则

  // 能量体系
  energy: EnergySystem;                 // 能量系统

  // 时空规则
  spacetime: SpacetimeRules;            // 时空规则

  // 生命规则
  life: LifeRules;                      // 生命规则

  // 因果系统
  causality: CausalSystem;              // 因果系统

  // 禁止事项
  prohibitions: Prohibitions;            // 禁止事项

  // 元数据
  metadata: RulesMetadata;

  // 版本控制
  version: number;                      // 版本号

  // 时间戳
  createdAt: string;
  updatedAt: string;
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| id | string | 是 | 格式：wr-{uuid} |
| projectId | string | 是 | 关联项目ID |
| physics | PhysicsRules | 是 | 物理规则 |
| magic | MagicRules | 是 | 魔法规则 |
| energy | EnergySystem | 是 | 能量系统 |
| spacetime | SpacetimeRules | 是 | 时空规则 |
| life | LifeRules | 是 | 生命规则 |
| causality | CausalSystem | 是 | 因果系统 |
| prohibitions | Prohibitions | 是 | 禁止事项 |
| metadata | RulesMetadata | 是 | 元数据 |

---

### PhysicsRules（物理规则）

```typescript
interface PhysicsRules {
  // 基础物理
  basic: {
    gravity: number;                    // 重力系数（相对地球）
    temperature: {
      range: [number, number];          // 温度范围
      extremes: string;                 // 极端描述
    };
    time: {
      flow: string;                     // 时间流动方式
      variation: string;                // 时间变化
    };
  };

  // 物质规则
  matter: {
    states: string[];                   // 物质状态
    conversion: string;                 // 转化规则
  };

  // 能量规则
  energy: {
    conservation: boolean;              // 是否守恒
    transfer: string;                   // 传递方式
    dissipation: string;                // 耗散方式
  };
}
```

---

### MagicRules（魔法规则）

```typescript
interface MagicRules {
  // 本质
  essence: {
    name: string;                       // 能量名称
    nature: string;                     // 能量本质
    source: string;                     // 能量来源
  };

  // 施法规则
  casting: {
    requirements: string[];             // 施法要求
    limitations: string[];              // 施法限制
    costs: string[];                    // 施法代价
  };

  // 效果规则
  effects: {
    scope: string;                      // 效果范围
    duration: string;                   // 持续时间
    intensity: string;                  // 强度规则
  };

  // 学习规则
  learning: {
    methods: string[];                  // 学习方法
    requirements: string[];             // 学习要求
    limits: string[];                   // 学习限制
  };
}
```

---

### EnergySystem（能量系统）

```typescript
interface EnergySystem {
  // 能量本质
  essence: {
    name: string;                       // 名称：灵气/魔力/真元
    nature: string;                     // 本质描述
    source: string;                     // 来源
    form: string;                       // 存在形式
  };

  // 存在形式
  forms: {
    ambient: {
      name: string;                     // 环境能量名称
      density: string;                  // 密度描述
      distribution: string;             // 分布方式
    };
    concentrated: {
      name: string;                     // 凝聚形式名称
      types: string[];                  // 类型列表
      conversion: string;               // 转化方式
    };
    biological: {
      name: string;                     // 生物体内形式
      storage: string;                  // 储存方式
      usage: string;                    // 使用方式
    };
  };

  // 运行机制
  mechanics: {
    gathering: string;                  // 聚集方式
    storage: string;                    // 储存方式
    conversion: string;                 // 转化方式
    consumption: string;                // 消耗方式
    regeneration: string;               // 再生方式
  };

  // 地域分布
  distribution: {
    type: 'uniform' | 'gathering' | 'scattered' | 'stream';
    description: string;
    hotspots: Array<{
      name: string;
      location: string;
      quality: string;
      abundance: string;                // 丰富度 0-1
    }>;
    wastelands: Array<{
      name: string;
      location: string;
      reason: string;                    // 贫瘠原因
    }>;
  };

  // 时间变化
  temporal: {
    cycles: EnergyCycle[];              // 能量周期
    depletion: boolean;                 // 是否会枯竭
    renewal: boolean;                   // 是否可再生
    trend: string;                      // 长期趋势
  };
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| essence | object | 是 | 能量本质 |
| forms | object | 是 | 三种存在形式 |
| mechanics | object | 是 | 运行机制 |
| distribution | object | 是 | 地域分布 |
| temporal | object | 是 | 时间变化 |

---

### SpacetimeRules（时空规则）

```typescript
interface SpacetimeRules {
  // 空间结构
  space: {
    structure: string;                  // 世界结构
    dimensions: {
      count: number;                    // 维度数量
      accessible: number;              // 可感知维度
      description: string;              // 描述
    };
    boundaries: Array<{
      name: string;
      type: string;
      description: string;
      crossable: boolean;
    }>;
  };

  // 时间规则
  time: {
    flow: string;                       // 时间流动
    perception: string;                 // 时间感知
    manipulation: {
      possible: boolean;                // 是否可操控
      methods: string[];                // 操控方法
      limits: string[];                 // 操控限制
    };
  };

  // 传送规则
  teleportation: {
    possible: boolean;                  // 是否可能
    methods: string[];                  // 传送方法
    limitations: string[];              // 限制条件
    costs: string[];                    // 代价
  };

  // 界域
  realms: Array<{
    name: string;
    description: string;
    access: string;                     // 进入方式
    characteristics: string[];          // 特征
  }>;
}
```

---

### LifeRules（生命规则）

```typescript
interface LifeRules {
  // 基础寿命
  baseline: {
    mortal: number;                     // 凡人寿命（年）
    cultivator: number;                 // 修士基础寿命
  };

  // 境界寿命加成
  realmBonus: Array<{
    realm: string;                      // 境界名称
    bonus: number;                      // 增加年限
    cumulative: boolean;                // 是否累加
    description: string;
  }>;

  // 延寿方法
  extension: {
    natural: {
      methods: string[];                // 自然方法
      effectiveness: string;            // 效果描述
    };
    magical: {
      methods: string[];                // 魔法方法
      costs: string[];                  // 代价
    };
    extreme: {
      methods: string[];                // 极端方法
      risks: string[];                  // 风险
    };
  };

  // 死亡规则
  death: {
    causes: string[];                   // 死亡原因
    prevention: string[];               // 避免方法
    finality: string;                   // 死亡的终局性
    resurrection: {
      possible: boolean;                // 是否可能
      methods: string[];                // 复活方法
      costs: string[];                  // 复活代价
      limitations: string[];            // 复活限制
    };
    afterlife: string;                  // 死后世界
  };

  // 生命形态
  forms: {
    mortal: string;                     // 凡人形态
    cultivator: string;                 // 修士形态
    transcendent: string;               // 超凡形态
  };
}
```

---

### CausalSystem（因果系统）

```typescript
interface CausalSystem {
  // 因果类型
  types: {
    karmic: {
      description: string;              // 业力因果描述
      mechanism: string;                // 运行机制
    };
    magical: {
      description: string;              // 魔法因果描述
      mechanism: string;                // 运行机制
    };
    natural: {
      description: string;              // 自然因果描述
      mechanism: string;                // 运行机制
    };
  };

  // 果报机制
  retribution: {
    positive: Array<{
      action: string;                   // 善行
      reward: string;                   // 善报
      timing: string;                   // 报应时机
    }>;
    negative: Array<{
      action: string;                   // 恶行
      punishment: string;               // 恶报
      timing: string;                   // 报应时机
    }>;
    principles: string[];               // 因果原理
  };

  // 特殊规则
  special: {
    redemption: {
      possible: boolean;                // 是否可救赎
      methods: string[];                // 救赎方法
      costs: string[];                  // 救赎代价
    };
    transfer: {
      possible: boolean;                // 是否可转移
      methods: string[];                // 转移方法
      limitations: string[];            // 转移限制
    };
    cleansing: {
      possible: boolean;                // 是否可净化
      methods: string[];                // 净化方法
      effectiveness: string;            // 效果描述
    };
  };

  // 感知机制
  perception: {
    methods: string[];                  // 感知因果的方法
    limitations: string[];              // 感知限制
    consequences: string[];             // 感知后果
  };
}
```

---

### Prohibitions（禁止事项）

```typescript
interface Prohibitions {
  // 能力禁止
  abilities: Array<{
    ability: string;                    // 禁止的能力
    reason: string;                     // 禁止原因
    alternatives: string[];             // 替代方式
  }>;

  // 界限禁止
  boundaries: Array<{
    boundary: string;                   // 禁止跨越的界限
    reason: string;                     // 禁止原因
    consequences: string;               // 违反后果
  }>;

  // 时间禁止
  temporal: Array<{
    action: string;                     // 禁止的时间操作
    reason: string;                     // 禁止原因
    alternatives: string[];             // 替代方式
  }>;

  // 空间禁止
  spatial: Array<{
    action: string;                     // 禁止的空间操作
    reason: string;                     // 禁止原因
    alternatives: string[];             // 替代方式
  }>;

  // 绝对禁忌
  absolute: Array<{
    rule: string;                       // 规则
    reason: string;                     // 为什么禁止
    consequences: string;               // 违反后果
    warning: string;                    // 早期征兆
  }>;
}
```

---

### RulesMetadata（规则元数据）

```typescript
interface RulesMetadata {
  // 生成信息
  generatedAt: string;                  // 生成时间

  // 规则类型
  ruleType: string;                     // 规则类型

  // 复杂度
  complexity: {
    score: number;                      // 复杂度评分 0-1
    factors: string[];                  // 复杂因素
  };

  // 一致性
  consistency: {
    score: number;                      // 一致性评分 0-1
    issues: string[];                   // 潜在问题
  };

  // 兼容性
  compatibility: {
    withGenre: number;                  // 与类型的兼容性
    withTheme: number;                  // 与主题的兼容性
  };
}
```

---

## 1.2 辅助数据结构

### EnergyCycle（能量周期）

```typescript
interface EnergyCycle {
  name: string;                         // 周期名称
  duration: string;                     // 持续时间
  effect: string;                       // 效果描述
  predictability: string;               // 可预测性
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    WorldRules ||--|| PhysicsRules : "contains"
    WorldRules ||--|| MagicRules : "contains"
    WorldRules ||--|| EnergySystem : "contains"
    WorldRules ||--|| SpacetimeRules : "contains"
    WorldRules ||--|| LifeRules : "contains"
    WorldRules ||--|| CausalSystem : "contains"
    WorldRules ||--|| Prohibitions : "contains"
    EnergySystem ||--o{ EnergyCycle : "has"
    LifeRules ||--o{ RealmBonus : "has"
    CausalSystem ||--o{ Retribution : "has"
```

---

## 1.4 数据验证

```python
from pydantic import BaseModel, Field, validator

class WorldRules(BaseModel):
    id: str = Field(..., regex=r'^wr-[a-f0-9-]+$')
    projectId: str
    physics: PhysicsRules
    magic: MagicRules
    energy: EnergySystem
    spacetime: SpacetimeRules
    life: LifeRules
    causality: CausalSystem
    prohibitions: Prohibitions
    metadata: RulesMetadata
    version: int = Field(default=1, ge=1)
    createdAt: str
    updatedAt: str

    @validator('energy')
    def validate_energy(cls, v, values):
        # 规则1: 能量系统必须与魔法规则兼容
        if 'magic' in values:
            magic_system = values['magic'].essence.name
            energy_name = v.essence.name
            # 检查命名一致性
            if magic_system not in energy_name:
                # 灵活性：不强制要求完全一致，但应该相关
                pass
        return v

    @validator('life')
    def validate_lifespan(cls, v):
        # 规则2: 境界加成必须递增
        bonuses = [b.bonus for b in v.realmBonus]
        if bonuses != sorted(bonuses):
            raise ValueError('境界寿命加成必须递增')
        return v
```

---

## 1.5 数据持久化

```sql
-- 世界观规则表
CREATE TABLE world_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID NOT NULL REFERENCES projects(id),
    physics JSONB NOT NULL,
    magic JSONB NOT NULL,
    energy JSONB NOT NULL,
    spacetime JSONB NOT NULL,
    life JSONB NOT NULL,
    causality JSONB NOT NULL,
    prohibitions JSONB NOT NULL,
    metadata JSONB NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_world_rules_project ON world_rules(project_id);
CREATE INDEX idx_world_rules_updated ON world_rules(updated_at DESC);
```

---

## 1.6 数据转换

### 从故事主题到世界规则

```python
def theme_to_world_rules(
    story_core: StoryCore,
    genre: str,
    world_type: str
) -> WorldRules:
    """将故事主题转换为世界规则"""

    # 1. 根据类型选择规则模板
    rule_template = get_rule_template(genre, world_type)

    # 2. 根据主题调整规则
    if story_core.themeSet.primary.name == "逆天改命":
        # 强化天道压制
        rule_template.magic.casting.limitations.append(
            "受天道压制，修炼速度受限"
        )
    elif story_core.themeSet.primary.name == "探索真理":
        # 强化知识获取
        rule_template.magic.learning.methods.append(
            "通过理解天地法则获取力量"
        )

    # 3. 生成能量系统
    energy_system = generate_energy_system(
        genre,
        story_core.conflictStructure
    )

    # 4. 生成因果系统
    causal_system = generate_causal_system(
        story_core.themeSet
    )

    # 5. 组装完整规则
    return WorldRules(
        id=f"wr-{uuid.uuid4()}",
        projectId=story_core.projectId,
        physics=rule_template.physics,
        magic=rule_template.magic,
        energy=energy_system,
        spacetime=rule_template.spacetime,
        life=rule_template.life,
        causality=causal_system,
        prohibitions=rule_template.prohibitions,
        metadata=generate_metadata(rule_template),
        version=1,
        createdAt=datetime.now().isoformat(),
        updatedAt=datetime.now().isoformat()
    )
```
