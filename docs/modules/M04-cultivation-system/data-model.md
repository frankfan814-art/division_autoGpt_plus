# M04 - 修炼体系生成器 - 数据模型

## 1.1 核心数据结构

### CultivationSystem

修炼体系的完整定义，包含境界序列、小境界划分、突破条件和成长节奏。

```typescript
interface CultivationSystem {
  // 基础信息
  id: string;
  projectId: string;
  version: number;
  createdAt: string;
  updatedAt: string;

  // 境界序列
  realms: Realm[];

  // 小境界划分
  minorRealms: MinorRealmsConfig;

  // 突破条件
  breakthroughConditions: BreakthroughConditionsMap;

  // 成长节奏
  progressionPacing: ProgressionPacing;

  // 战力体系
  powerSystem: PowerSystem;

  // 特殊境界
  specialRealms: SpecialRealms;
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | string | 是 | - | 唯一标识 |
| projectId | string | 是 | - | 所属项目ID |
| version | number | 是 | 1 | 版本号 |
| realms | Realm[] | 是 | - | 境界序列 |
| minorRealms | MinorRealmsConfig | 是 | - | 小境界划分配置 |
| breakthroughConditions | BreakthroughConditionsMap | 是 | - | 突破条件映射 |
| progressionPacing | ProgressionPacing | 是 | - | 成长节奏规划 |
| powerSystem | PowerSystem | 是 | - | 战力体系 |
| specialRealms | SpecialRealms | 是 | - | 特殊境界配置 |

---

### Realm

单个大境界的定义。

```typescript
interface Realm {
  // 基础信息
  id: string;
  name: string;                        // 境界名称
  sequence: number;                    // 境界序号（从1开始）

  // 章节范围
  chapterRange: {
    start: number;                     // 起始章节
    end: number;                       // 结束章节
    count: number;                     // 章节数量
  };

  // 境界特征
  characteristics: {
    description: string;               // 境界描述
    coreAbilities: string[];           // 核心能力
    physicalChanges: string[];         // 身体变化
    spiritualChanges: string[];        // 精神变化
  };

  // 寿命系统
  lifespan: {
    base: number;                      // 基础寿命（年）
    withCultivation: number;           // 修炼后寿命
    extensionMethods: string[];        // 延寿方法
  };

  // 战力标准
  power: {
    basePower: number;                 // 基础战力
    powerRange: [number, number];      // 战力范围
    multiplier: number;                // 对上一境界倍数
  };

  // 小境界
  minorStages: MinorStage[];

  // 突破到下一境界
  breakthrough?: {
    targetRealm: string;               // 目标境界
    conditions: BreakthroughConditions;
  };

  // 特殊标记
  tags: string[];                      // 标签（如：入门、中期、后期等）
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | string | 是 | - | 境界ID |
| name | string | 是 | - | 境界名称 |
| sequence | number | 是 | - | 序号 |
| chapterRange | ChapterRange | 是 | - | 章节范围 |
| characteristics | RealmCharacteristics | 是 | - | 境界特征 |
| lifespan | LifespanInfo | 是 | - | 寿命信息 |
| power | PowerInfo | 是 | - | 战力信息 |
| minorStages | MinorStage[] | 是 | - | 小境界列表 |
| breakthrough | BreakthroughInfo | 否 | - | 突破信息（最高境界无） |

---

### MinorStage

小境界定义。

```typescript
interface MinorStage {
  name: string;                        // 小境界名称
  sequence: number;                    // 序号
  percentage: number;                  // 占大境界的比例（0-1）
  powerMultiplier: number;             // 战力倍数

  characteristics: {
    description: string;               // 阶段描述
    abilities: string[];               // 该阶段能力
    changes: string[];                 // 变化描述
  };

  requirements: {
    cultivation: string;               // 修为要求
    time: string;                      // 时间要求
    resources: string[];               // 资源要求
  };
}
```

---

### MinorRealmsConfig

小境界划分配置。

```typescript
interface MinorRealmsConfig {
  // 划分方式
  type: 'four_stage' | 'nine_stage' | 'three_stage' | 'custom';

  // 自定义划分（当type=custom时使用）
  customStages?: string[];

  // 标准划分模板
  templates: {
    fourStage: string[];               // ['初期', '中期', '后期', '圆满']
    nineStage: string[];               // ['一转', ..., '九转']
    threeStage: string[];              // ['初期', '中期', '后期']
  };

  // 每个小境界的突破难度
  breakthroughDifficulty: {
    stage: string;                     // 小境界名称
    difficulty: number;                // 难度系数 0-1
    timeMultiplier: number;            // 时间倍数
  }[];
}
```

---

### BreakthroughConditions

突破条件定义。

```typescript
interface BreakthroughConditions {
  // 基础要求
  requirements: {
    cultivation: string;               // 修为要求描述
    understanding: string;             // 悟性要求
    preparation: string;               // 准备工作
  };

  // 资源需求
  resources: {
    primary: Array<{
      name: string;                    // 资源名称
      type: 'pill' | 'stone' | 'herb' | 'other';
      quantity: string;                // 数量描述
      rarity: string;                  // 稀有度
      alternatives: string[];          // 替代方案
    }>;
    totalCost: string;                 // 总成本描述
  };

  // 时间需求
  time: {
    minimum: string;                   // 最短时间
    typical: string;                   // 通常时间
    maximum: string;                   // 最长时间
    preparationTime: string;           // 准备时间
  };

  // 风险评估
  risks: {
    failureRate: number;               // 失败率 0-1
    consequences: Array<{
      type: 'death' | 'injury' | 'setback' | 'loss';
      description: string;             // 后果描述
      probability: number;             // 发生概率
    }>;
    mitigation: string[];              // 降低风险的方法
  };

  // 辅助方法
  assistance: {
    external: string[];                // 外部辅助（护法、阵法等）
    internal: string[];                // 内在方法（冥想、顿悟等）
    locations: Array<{
      name: string;                    // 地点名称
      bonus: string;                   // 加成效果
      risk: string;                    // 额外风险
    }>;
  };

  // 特殊条件
  special?: {
    trigger: string;                   // 特殊触发条件
    event: string;                     // 需要发生的事件
    机遇: string[];                    // 需要的机缘
  };
}
```

---

### BreakthroughConditionsMap

突破条件映射表。

```typescript
interface BreakthroughConditionsMap {
  // 突破条件映射
  conditions: Array<{
    fromRealm: string;                 // 从哪个境界
    toRealm: string;                   // 到哪个境界
    conditions: BreakthroughConditions;
  }>;

  // 通用突破规则
  generalRules: {
    跨境界战斗: string;                 // 跨境战斗相关
    压制效果: string;                   // 境界压制
    逆天改命: string[];                // 逆天方法
  };
}
```

---

### ProgressionPacing

成长节奏规划。

```typescript
interface ProgressionPacing {
  // 境界-章节映射
  realmChapters: Array<{
    realm: string;                     // 境界名称
    startChapter: number;              // 起始章节
    endChapter: number;                // 结束章节
    chapterCount: number;              // 章节数

    // 里程碑
    milestones: Array<{
      chapter: number;                 // 章节号
      event: string;                   // 事件描述
      breakthrough: boolean;           // 是否突破
      minorStage?: string;             // 小境界突破
      importance: 'low' | 'medium' | 'high' | 'critical';
    }>;
  }>;

  // 突破节奏
  breakthroughRhythm: {
    interval: number;                  // 平均突破间隔（章节数）
    variance: number;                  // 间隔变化幅度
    majorBreakthroughs: number[];      // 大突破章节
    minorBreakthroughs: number[];      // 小突破章节
  };

  // 战力曲线
  powerCurve: Array<{
    chapter: number;                   // 章节号
    powerLevel: number;                // 战力指数
    realm: string;                     // 当前境界
    description: string;               // 描述
  }>;

  // 高潮节点
  climaxes: Array<{
    chapter: number;                   // 章节号
    type: string;                      // 高潮类型
    realm: string;                     // 境界
    event: string;                     // 事件
    powerChange: number;               // 战力变化
  }>;
}
```

---

### PowerSystem

战力体系定义。

```typescript
interface PowerSystem {
  // 境界战力
  realmPower: Array<{
    realm: string;                     // 境界名称
    basePower: number;                 // 基础战力
    powerRange: [number, number];      // 战力范围
    characteristics: string[];         // 战力特点
  }>;

  // 跨界战斗规则
  crossRealm: {
    possible: boolean;                 // 是否可能
    disadvantage: string;              // 低境界劣势描述
    requirements: Array<{
      condition: string;               // 条件描述
      effectiveness: number;           // 效果系数
    }>;
    examples: Array<{
      lowRealm: string;                // 低境界
      highRealm: string;               // 高境界
      method: string;                  // 战斗方法
      outcome: string;                 // 可能结果
    }>;
  };

  // 战力倍数
  multipliers: {
    sameRealm: number;                 // 同境界倍数
    sameRealmMinor: number;            // 同小境界倍数
    oneMinorHigher: number;            // 高一个小境界
    oneMajorHigher: number;            // 高一个大境界
  };

  // 特殊情况
  exceptions: Array<{
    condition: string;                 // 触发条件
    effect: string;                    // 效果描述
    multiplier: number;                // 倍数修正
    examples: string[];                // 示例
  }>;

  // 战力计算
  calculation: {
    baseFormula: string;               // 基础公式
    factors: Array<{
      factor: string;                  // 因素
      weight: number;                  // 权重
      description: string;             // 描述
    }>;
  };
}
```

---

### SpecialRealms

特殊境界定义。

```typescript
interface SpecialRealms {
  // 半步境界
  halfStep: Array<{
    name: string;                      // 如：半步金丹
    fromRealm: string;                 // 从哪个境界
    toRealm: string;                   // 向哪个境界过渡
    characteristics: string[];         // 特点
    benefits: string[];                // 优势
    limitations: string[];             // 限制
    powerLevel: number;                // 战力水平
  }>;

  // 渡劫境界
  tribulation: {
    name: string;                      // 境界名称
    position: number;                  // 在境界序列中的位置

    triggers: string[];                // 触发条件
    preparation: string[];             // 准备工作

    process: {
      stages: Array<{
        name: string;                  // 阶段名称
        description: string;           // 描述
        danger: number;                // 危险程度 0-1
        duration: string;              // 持续时间
      }>;
    };

    rewards: Array<{
      type: string;                    // 奖励类型
      description: string;             // 描述
    }>;

    failure: {
      consequences: string[];          // 失败后果
      survivalChance: number;          // 存活概率
      recovery: string;                // 恢复方式
    };
  };

  // 飞升境界
  ascension: {
    name: string;                      // 境界名称
    requirements: string[];            // 飞升要求

    process: {
      steps: Array<{
        description: string;           // 步骤描述
        challenges: string[];          // 挑战
      }>;
    };

    destination: {
      world: string;                   // 飞升去向
      description: string;             // 描述
      powerLevel: string;              // 飞升后战力
    };

    preparation: string[];             // 准备工作
  };

  // 其他特殊境界
  others: Array<{
    name: string;
    type: string;
    description: string;
    characteristics: string[];
    requirements: string[];
  }>;
}
```

---

## 1.2 辅助数据结构

### ChapterRealmMapping

章节到境界的映射关系。

```typescript
interface ChapterRealmMapping {
  chapter: number;                     // 章节号
  realm: string;                       // 当前境界
  minorStage: string;                  // 当前小境界
  progress: number;                    // 在当前小境界的进度（0-1）
}
```

---

### PowerComparison

战力比较结果。

```typescript
interface PowerComparison {
  entityA: {
    realm: string;
    minorStage: string;
    power: number;
  };
  entityB: {
    realm: string;
    minorStage: string;
    power: number;
  };
  comparison: {
    result: 'A_wins' | 'B_wins' | 'even' | 'uncertain';
    advantage: string;                 // 优势描述
    factors: string[];                 // 影响因素
  };
}
```

---

### CultivationPath

修炼路径。

```typescript
interface CultivationPath {
  // 境界路径
  realms: Array<{
    realm: string;
    minorStages: string[];
    approximateChapters: [number, number];
  }>;

  // 关键节点
  keyPoints: Array<{
    chapter: number;
    realm: string;
    event: string;
    importance: number;
  }>;

  // 总时间
  totalChapters: number;

  // 估计战力
  finalPower: number;
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    CultivationSystem ||--o{ Realm : "contains"
    CultivationSystem ||--|| MinorRealmsConfig : "defines"
    CultivationSystem ||--o{ BreakthroughConditions : "maps"
    CultivationSystem ||--|| ProgressionPacing : "schedules"
    CultivationSystem ||--|| PowerSystem : "defines"
    CultivationSystem ||--o{ SpecialRealms : "includes"
    Realm ||--o{ MinorStage : "divides into"
    Realm ||--o| BreakthroughConditions : "requires for next"
    BreakthroughConditionsMap ||--o{ BreakthroughConditions : "maps"
    ProgressionPacing ||--o{ ChapterRealmMapping : "generates"
```

---

## 1.4 数据验证

```python
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Literal
from enum import Enum

class MinorRealmType(str, Enum):
    FOUR_STAGE = "four_stage"
    NINE_STAGE = "nine_stage"
    THREE_STAGE = "three_stage"
    CUSTOM = "custom"

class MinorStage(BaseModel):
    name: str = Field(..., min_length=1, max_length=20)
    sequence: int = Field(..., ge=1)
    percentage: float = Field(..., ge=0, le=1)
    powerMultiplier: float = Field(..., gt=0)

    @validator('percentage')
    def validate_percentage(cls, v):
        if v <= 0 or v > 1:
            raise ValueError('Percentage must be between 0 and 1')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "name": "初期",
                "sequence": 1,
                "percentage": 0.25,
                "powerMultiplier": 1.0
            }
        }

class ChapterRange(BaseModel):
    start: int = Field(..., ge=1)
    end: int = Field(..., gt=0)
    count: int = Field(..., ge=1)

    @validator('end')
    def validate_end(cls, v, values):
        if 'start' in values and v <= values['start']:
            raise ValueError('End chapter must be after start chapter')
        return v

    @validator('count')
    def validate_count(cls, v, values):
        if 'start' in values and 'end' in values:
            expected = values['end'] - values['start'] + 1
            if v != expected:
                raise ValueError(f'Count must be {expected}')
        return v

class Realm(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=50)
    sequence: int = Field(..., ge=1)
    chapterRange: ChapterRange
    minorStages: List[MinorStage] = Field(..., min_items=1)
    tags: List[str] = Field(default_factory=list)

    @validator('minorStages')
    def validate_minor_stages(cls, v):
        if not v:
            raise ValueError('At least one minor stage is required')
        total_percentage = sum(stage.percentage for stage in v)
        if abs(total_percentage - 1.0) > 0.01:
            raise ValueError(f'Stage percentages must sum to 1.0, got {total_percentage}')
        return v

class BreakthroughConditions(BaseModel):
    failureRate: float = Field(..., ge=0, le=1)

    resources: List[Dict] = Field(default_factory=list)

    class Config:
        json_schema_extra = {
            "example": {
                "failureRate": 0.3,
                "resources": [
                    {
                        "name": "筑基丹",
                        "type": "pill",
                        "quantity": "1-3颗",
                        "rarity": "稀有"
                    }
                ]
            }
        }

class CultivationSystem(BaseModel):
    id: str = Field(..., min_length=1)
    projectId: str = Field(..., min_length=1)
    version: int = Field(default=1, ge=1)
    realms: List[Realm] = Field(..., min_items=5, max_items=15)
    createdAt: str = Field(..., pattern=r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}')
    updatedAt: str = Field(..., pattern=r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}')

    @validator('realms')
    def validate_realms(cls, v):
        if not v:
            raise ValueError('At least one realm is required')
        sequences = [realm.sequence for realm in v]
        if sorted(sequences) != sequences:
            raise ValueError('Realm sequences must be consecutive')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "id": "cs_001",
                "projectId": "proj_001",
                "version": 1,
                "realms": []
            }
        }
```

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 | 索引 |
|----------|----------|------|------|
| 修炼系统配置 | PostgreSQL | JSONB | projectId, version |
| 境界定义 | PostgreSQL | JSONB | cultivationSystemId, sequence |
| 突破条件 | PostgreSQL | JSONB | fromRealm, toRealm |
| 成长节奏缓存 | Redis | Hash | projectId:progression |
| 战力计算缓存 | Redis | String | projectId:power:{chapter} |

### 数据迁移

```python
async def migrate_cultivation_system(
    old_version: int,
    new_version: int,
    project_id: str
) -> None:
    """修炼系统数据迁移"""

    # 版本1到版本2的迁移
    if old_version == 1 and new_version == 2:
        # 添加新的字段
        await add_special_realms_field(project_id)
        await update_power_calculation_formula(project_id)

    # 版本2到版本3的迁移
    elif old_version == 2 and new_version == 3:
        # 重新计算战力曲线
        await recalculate_power_curve(project_id)
```

### 数据快照

```python
class CultivationSystemSnapshot:
    """修炼系统快照"""

    async def create_snapshot(
        self,
        system_id: str,
        chapter: int
    ) -> str:
        """创建快照"""
        snapshot = {
            "system_id": system_id,
            "chapter": chapter,
            "timestamp": datetime.now().isoformat(),
            "data": await self._get_system_state(system_id)
        }
        return await self._store_snapshot(snapshot)

    async def restore_snapshot(
        self,
        snapshot_id: str
    ) -> CultivationSystem:
        """恢复快照"""
        snapshot = await self._get_snapshot(snapshot_id)
        return CultivationSystem(**snapshot["data"])
```
