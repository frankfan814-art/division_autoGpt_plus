# M07 - 势力结构与社会架构生成器 - 数据模型

## 1.1 核心数据结构

### FactionSystem

势力结构与社会架构系统的完整定义。

```typescript
interface FactionSystem {
  // 基础信息
  id: string;
  projectId: string;
  version: number;
  createdAt: string;
  updatedAt: string;

  // 势力生成
  factions: Faction[];

  // 关系矩阵
  relationships: FactionRelationships;

  // 力量平衡
  powerBalance: PowerBalance;

  // 成员结构
  hierarchy: FactionHierarchyConfig;

  // 利益冲突
  conflicts: FactionConflicts;
}
```

---

### Faction

势力定义。

```typescript
interface Faction {
  id: string;
  name: string;                        // 势力名称
  type: string;                        // 类型：宗门、家族、帝国等

  // 基本信息
  info: {
    scale: string;                      // 规模
    history: string;                    // 历史
    reputation: string;                 // 声望
    location: string;                   // 所在地
  };

  // 实力
  power: {
    level: string;                      // 实力等级
    resources: string[];                // 资源
    experts: ExpertInfo;                // 高手信息
    overallStrength: number;            // 综合战力 0-100
  };

  // 结构
  structure: {
    hierarchy: FactionHierarchy;        // 层级结构
    branches: string[];                  // 分支
    members: MemberInfo;                // 成员信息
  };

  // 关系
  relationships: {
    allies: string[];                  // 盟友
    enemies: string[];                  // 敌人
    neutral: string[];                  // 中立
  };

  // 特点
  characteristics: {
    strengths: string[];                // 优势
    weaknesses: string[];               // 劣势
    specialties: string[];               // 专长
  };
}
```

**势力类型**：

| 类型 | 说明 | 示例 |
|------|------|------|
| 宗门 | 修炼组织 | 青云宗、万剑宗 |
| 家族 | 血脉组织 | 林家、王家 |
| 帝国 | 国家势力 | 大夏帝国、玄元帝国 |
| 魔道 | 非正道组织 | 血魔宗、合欢宗 |
| 散修联盟 | 散修联合 | 散修联盟 |

---

### FactionRelationships

势力关系矩阵。

```typescript
interface FactionRelationships {
  // 关系矩阵
  matrix: Array<{
    factionA: string;                   // 势力A
    factionB: string;                   // 势力B
    relationship: string;              // 关系类型
    intensity: number;                 // 关系强度 0-1
    description: string;                // 关系描述
    history: string;                   // 历史渊源
  }>;

  // 关系类型定义
  types: Array<{
    type: string;                       // 关系类型
    description: string;                // 描述
    examples: string[];                 // 示例
  }>;

  // 关系变化
  evolution: Array<{
    trigger: string;                    // 触发事件
    changes: Array<{
      from: string;
      to: string;
      reason: string;
    }>;
  }>;
}
```

**关系类型**：

| 类型 | 说明 | 强度 |
|------|------|------|
| 盟盟 | 合作关系 | 中 |
| 敌对 | 对立关系 | 高 |
| 依附 | 从属关系 | 高 |
| 中立 | 无交集 | 低 |
| 竞争 | 竞争关系 | 中 |

---

### PowerBalance

力量平衡系统。

```typescript
interface PowerBalance {
  // 实力分布
  distribution: Array<{
    faction: string;
    power: number;                      // 实力指数
    rank: number;                       // 排名
    advantages: string[];               // 优势
  }>;

  // 制衡机制
  checks: Array<{
    dominant: string;                   // 主导势力
    counterweights: string[];           // 制衡势力
    mechanism: string;                  // 制衡机制
  }>;

  // 实力变化
  evolution: {
    factors: string[];                  // 实力变化因素
    trends: string;                     // 长期趋势
    disruption: string;                 // 破坏性事件
  };

  // 平衡维护
  maintenance: {
    mechanisms: string[];              // 维护机制
    threats: string[];                  // 威胁因素
  };
}
```

---

### FactionHierarchy

势力层级结构。

```typescript
interface FactionHierarchy {
  // 层级定义
  levels: Array<{
    level: string;                      // 层级名称
    position: number;                  // 层级高度
    authority: string;                  // 权威描述
    responsibilities: string[];          // 职责
    typicalCount: number;               // 典型人数
  }>;

  // 关键人物
  keyFigures: Array<{
    name: string;
    position: string;
    power: string;
    personality: string;
    motivation: string;
    background: string;
  }>;

  // 成员构成
  membership: {
    total: number;                      // 总人数
    breakdown: Array<{
      category: string;
      count: number;
      power: string;
    }>;
    recruitment: string;                // 招募方式
    retention: string;                  // 留人方式
  };

  // 晋升规则
  promotion: {
    criteria: string[];                 // 晋升标准
    process: string;                    // 晋升流程
    challenges: string[];                // 晋升挑战
  };
}
```

---

### FactionConflicts

势力冲突系统。

```typescript
interface FactionConflicts {
  // 冲突列表
  conflicts: Array<{
    id: string;
    name: string;                       // 冲突名称
    type: string;                       // 冲突类型
    parties: string[];                  // 涉及势力
    issue: string;                      // 核心问题
    stakes: string;                     // 赌注
    intensity: string;                  // 激烈程度
    status: 'active' | 'dormant' | 'resolved';
  }>;

  // 冲突历史
  history: Array<{
    conflictId: string;
    events: Array<{
      time: string;
      event: string;
      outcome: string;
    }>;
  }>;

  // 当前局势
  current: {
    active: string[];                   // 进行中的冲突
    tensions: string[];                 // 潜在紧张
    flashpoints: string[];              // 冲突爆发点
  };

  // 调解可能
  resolution: {
    possible: boolean;
    methods: string[];
    requirements: string[];
  };
}
```

---

## 1.2 辅助数据结构

### ExpertInfo

高手信息。

```typescript
interface ExpertInfo {
  // 战力分布
  powerDistribution: Array<{
    realm: string;                     // 境界
    count: number;                     // 人数
    leaders: string[];                 // 领军人物
  }>;

  // 特殊高手
  elites: Array<{
    name: string;
    realm: string;
    position: string;
    strength: string;
  }>;

  // 总体评估
  overall: {
    topTier: number;                    // 顶级高手数量
    highTier: number;                   // 高手数量
    midTier: number;                    // 中层数量
  };
}
```

---

### MemberInfo

成员信息。

```typescript
interface MemberInfo {
  total: number;
  breakdown: Array<{
    category: string;
    count: number;
    power: string;
  }>;

  recruitment: string;
  retention: string;
  loyalty: string;                     // 忠诚度
  cohesion: string;                    // 凝聚力
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    FactionSystem ||--o{ Faction : "contains"
    FactionSystem ||--|| FactionRelationships : "defines"
    FactionSystem ||--|| PowerBalance : "analyzes"
    FactionSystem ||--|| FactionConflicts : "includes"
    Faction ||--|| FactionHierarchy : "has"
    FactionHierarchy ||--o{ KeyFigure : "includes"
    FactionRelationships ||--o{ Relationship : "defines"
    PowerBalance ||--o{ PowerCheck : "defines"
    FactionConflicts ||--o{ Conflict : "contains"
```

---

## 1.4 数据验证

```python
from pydantic import BaseModel, Field, validator

class Faction(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=50)
    type: str = Field(..., min_length=1)
    info: Dict[str, str]
    power: Dict[str, any]
    structure: Dict[str, any]
    relationships: Dict[str, List[str]]
    characteristics: Dict[str, List[str]]

    @validator('power')
    def validate_power(cls, v):
        if 'overallStrength' in v and not 0 <= v['overallStrength'] <= 100:
            raise ValueError('Overall strength must be between 0 and 100')
        return v

class FactionSystem(BaseModel):
    id: str = Field(..., min_length=1)
    projectId: str = Field(..., min_length=1)
    version: int = Field(default=1, ge=1)
    factions: List[Faction] = Field(..., min_items=3)
    relationships: Dict
    powerBalance: Dict
    hierarchy: Dict
    conflicts: Dict

    @validator('factions')
    def validate_factions(cls, v):
        if len(v) < 3:
            raise ValueError('At least 3 factions are required')
        # 检查势力名称唯一性
        names = [f.name for f in v]
        if len(names) != len(set(names)):
            raise ValueError('Faction names must be unique')
        return v
```

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 | 索引 |
|----------|----------|------|------|
| 势力系统配置 | PostgreSQL | JSONB | projectId, version |
| 势力定义 | PostgreSQL | JSONB | factionSystemId |
| 关系矩阵 | PostgreSQL | JSONB | factionSystemId |
| 冲突记录 | PostgreSQL | JSONB | factionSystemId |

### 数据迁移

```python
async def migrate_faction_system(
    old_version: int,
    new_version: int,
    project_id: str
) -> None:
    """势力系统数据迁移"""

    if old_version == 1 and new_version == 2:
        # 添加冲突系统
        await add_conflict_system(project_id)
```
