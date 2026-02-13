# M05 - 金手指系统生成器 - 数据模型

## 1.1 核心数据结构

### GoldenFingerSystem

金手指系统的完整定义，包含能力设计、限制条件、成长路径和觉醒机制。

```typescript
interface GoldenFingerSystem {
  // 基础信息
  id: string;
  projectId: string;
  version: number;
  createdAt: string;
  updatedAt: string;

  // 金手指能力
  ability: GoldenFingerAbility;

  // 使用限制
  limitations: GoldenFingerLimitations;

  // 成长系统
  progression: GoldenFingerProgression;

  // 觉醒机制
  awakening: GoldenFingerAwakening;

  // 平衡验证
  balance: BalanceValidation;
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| id | string | 是 | - | 唯一标识 |
| projectId | string | 是 | - | 所属项目ID |
| version | number | 是 | 1 | 版本号 |
| ability | GoldenFingerAbility | 是 | - | 能力定义 |
| limitations | GoldenFingerLimitations | 是 | - | 使用限制 |
| progression | GoldenFingerProgression | 是 | - | 成长路径 |
| awakening | GoldenFingerAwakening | 是 | - | 觉醒机制 |
| balance | BalanceValidation | 是 | - | 平衡验证 |

---

### GoldenFingerAbility

金手指核心能力定义。

```typescript
interface GoldenFingerAbility {
  // 能力本质
  essence: {
    name: string;                       // 名称
    type: 'item' | 'skill' | 'physique' | 'companion' | 'system';
    nature: string;                     // 本质描述
    source: string;                     // 来源
    originStory: string;                // 获得故事
  };

  // 核心功能
  functions: Array<{
    id: string;                         // 功能ID
    name: string;                       // 功能名称
    description: string;                // 功能描述
    trigger: string;                    // 触发条件
    effect: string;                     // 效果描述
    powerLevel: number;                 // 威力等级 1-10
    unlockLevel?: number;               // 解锁等级（如有）
  }>;

  // 使用方式
  usage: {
    method: string;                     // 使用方法
    requirements: string[];             // 使用要求
    frequency: string;                  // 使用频率限制
    conditions: string[];               // 触发条件
  };

  // 初始状态
  initialState: {
    level: number;                      // 初始等级
    capabilities: string[];             // 初始能力
    limitations: string[];              // 初始限制
    powerDescription: string;           // 初始战力描述
  };

  // 外观描述
  appearance?: {
    visual: string;                     // 视觉外观
    aura: string;                       // 气息描述
    changes: string[];                  // 带来的变化
  };
}
```

**字段说明**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| essence.name | string | 是 | - | 金手指名称 |
| essence.type | string | 是 | - | 金手指类型 |
| essence.source | string | 是 | - | 来源描述 |
| functions | Array | 是 | - | 功能列表 |
| usage.method | string | 是 | - | 使用方法 |
| initialState.level | number | 是 | 1 | 初始等级 |

**金手指类型**：

| 类型 | 说明 | 示例 |
|------|------|------|
| item | 物品类 | 神秘空间、戒指 |
| skill | 技能类 | 炼化术、推演 |
| physique | 体质类 | 先天圣体、特殊血脉 |
| companion | 伴生类 | 灵宠、器灵 |
| system | 系统类 | 升级系统、兑换系统 |

---

### GoldenFingerLimitations

金手指使用限制。

```typescript
interface GoldenFingerLimitations {
  // 使用限制
  usage: {
    cooldown: string;                    // 冷却时间描述
    cooldownValue?: number;              // 冷却值（秒/时/天）
    mpCost: string;                     // 能量消耗
    mpCostValue?: number;                // 消耗值
    physicalCost: string;               // 身体代价
    mentalCost: string;                 // 精神代价
  };

  // 环境限制
  environmental: {
    locations: string[];                // 可用地点
    restrictions: string[];             // 禁用情况
    forbiddenLocations: string[];       // 禁用地点
  };

  // 境界限制
  realm: {
    minRealm: string;                   // 最低境界要求
    maxEffectiveness: string;           // 最大效果境界
    decay: string;                      // 衰减描述
    decayRate?: number;                 // 衰减率
  };

  // 数量限制
  quantity: {
    perDay: number;                     // 每日使用次数
    perUse: string;                     // 每次消耗
    recovery: string;                   // 恢复方式
    recoveryRate?: string;              // 恢复速率
  };

  // 特殊限制
  special: string[];                    // 其他限制

  // 代价系统
  cost?: {
    type: 'life' | 'energy' | 'karma' | 'resources' | 'custom';
    description: string;                // 代价描述
    severity: 'mild' | 'moderate' | 'severe' | 'extreme';
    consequences: string[];            // 后果描述
  };
}
```

---

### GoldenFingerProgression

金手指成长系统。

```typescript
interface GoldenFingerProgression {
  // 升级方式
  upgrade: {
    trigger: string;                    // 升级触发条件
    requirements: Array<{
      type: string;                     // 要求类型
      description: string;              // 要求描述
      currentValue: number;             // 当前值
      targetValue: number;              // 目标值
    }>;
    process: string;                    // 升级过程描述
    difficulty: number;                 // 升级难度 1-10
  };

  // 解锁内容
  unlocks: Array<{
    level: number;                      // 解锁等级
    abilities: string[];                // 解锁能力
    functions: string[];                // 解锁功能
    limits: string[];                   // 仍有限制
    powerBoost: string;                 // 战力提升描述
  }>;

  // 等级路线
  levels: Array<{
    level: number;
    name: string;                       // 等级名称
    milestone: string;                   // 里程碑描述
    power: string;                      // 能力描述
    requirements: string[];             // 晋升要求
  }>;

  // 特殊进化
  evolution: {
    possible: boolean;                  // 是否可能
    conditions: string[];               // 进化条件
    forms: string[];                    // 进化形态
    evolutionPath: Array<{
      from: string;                     // 从
      to: string;                       // 到
      requirements: string[];           // 要求
    }>;
  };

  // 经验/能量系统
  experience?: {
    current: number;                    // 当前值
    max: number;                        // 最大值
    gainMethods: string[];              // 获取方式
    conversionRate: number;             // 转化率
  };
}
```

---

### GoldenFingerAwakening

金手指觉醒机制。

```typescript
interface GoldenFingerAwakening {
  // 觉醒阶段
  stages: Array<{
    stage: string;                      // 阶段名称
    trigger: {
      chapter: number;                  // 触发章节
      event: string;                    // 触发事件
      condition: string;                // 触发条件
    };
    awakening: {
      description: string;              // 觉醒描述
      abilities: string[];              // 觉醒能力
      changes: string[];                // 发生变化
      powerIncrease: string;            // 战力提升
    };
    difficulty: number;                 // 觉醒难度
  }>;

  // 隐藏能力
  hidden: {
    count: number;                      // 隐藏能力数量
    hints: string[];                    // 早期暗示
    unlockConditions: string[];         // 解锁条件
  };

  // 特殊状态
  specialStates: Array<{
    name: string;                       // 状态名称
    trigger: string;                    // 触发条件
    effects: string[];                  // 特殊效果
    duration: string;                   // 持续时间
    cooldown: string;                   // 冷却时间
  }>;

  // 觉醒条件
  awakeningConditions: {
    base: string[];                     // 基础条件
    special: string[];                  // 特殊条件
    alternatives: string[];             // 替代方案
  };
}
```

---

### BalanceValidation

平衡验证数据。

```typescript
interface BalanceValidation {
  // 战力评估
  powerAssessment: {
    atLevel1: string;                   // 1级战力
    atLevel5: string;                   // 5级战力
    atMax: string;                      // 满级战力
    comparisonToNormal: string;         // 与普通角色对比
  };

  // 限制强度
  limitationStrength: {
    severity: number;                   // 限制强度 1-10
    description: string;                // 描述
    effectiveness: string;              // 效果评估
  };

  // 成长曲线
  growthCurve: {
    type: 'linear' | 'exponential' | 'logarithmic' | 'custom';
    description: string;                // 描述
    balanceRating: number;              // 平衡评分 1-10
  };

  // 剧情影响
  storyImpact: {
    conflictGeneration: string[];       // 产生的冲突
    plotHooks: string[];                // 剧情钩子
    characterDevelopment: string;       // 角色发展影响
  };

  // 验证结果
  validation: {
    isBalanced: boolean;                // 是否平衡
    concerns: string[];                 // 潜在问题
    suggestions: string[];              // 改进建议
    rating: number;                     // 评分 1-10
  };
}
```

---

## 1.2 辅助数据结构

### GoldenFingerState

金手指当前状态。

```typescript
interface GoldenFingerState {
  id: string;                           // 状态ID
  goldenFingerId: string;               // 金手指ID
  projectId: string;                    // 项目ID
  chapter: number;                      // 当前章节

  // 当前状态
  currentLevel: number;                 // 当前等级
  currentExperience: number;            // 当前经验
  unlockedAbilities: string[];          // 已解锁能力
  activeEffects: string[];              // 激活效果

  // 使用记录
  usageLog: Array<{
    timestamp: string;                  // 时间戳
    function: string;                   // 使用的功能
    chapter: number;                    // 章节
    result: string;                     // 结果
  }>;

  // 觉醒进度
  awakeningProgress: {
    currentStage: number;               // 当前阶段
    completedStages: string[];          // 已完成阶段
    nextAwakening: string;              // 下次觉醒
  };
}
```

---

### GoldenFingerEffect

金手指效果评估。

```typescript
interface GoldenFingerEffect {
  // 效果类型
  effectType: 'buff' | 'debuff' | 'transform' | 'summon' | 'custom';

  // 效果描述
  description: string;

  // 效果数值
  magnitude: {
    value: number;                      // 数值
    unit: string;                       // 单位
    duration?: string;                  // 持续时间
  };

  // 影响范围
  scope: {
    target: 'self' | 'enemy' | 'ally' | 'area' | 'global';
    range?: string;                     // 范围描述
  };

  // 副作用
  sideEffects: string[];

  // 冷却
  cooldown: {
    base: number;                       // 基础冷却
    current: number;                    // 当前冷却
    reduction: number;                  // 冷却缩减
  };
}
```

---

### GoldenFingerConfig

金手指配置。

```typescript
interface GoldenFingerConfig {
  // 生成配置
  generation: {
    type?: GoldenFingerType;            // 指定类型
    powerLevel?: number;                // 威力等级 1-10
    complexity?: number;                // 复杂度 1-10
    originality?: 'low' | 'medium' | 'high'; // 原创度
  };

  // 限制配置
  limitations: {
    strictness: number;                 // 严格度 1-10
    costSeverity: number;               // 代价严重度 1-10
    cooldownLength: number;             // 冷却长度 1-10
  };

  // 成长配置
  progression: {
    maxLevel: number;                   // 最大等级
    growthSpeed: 'slow' | 'normal' | 'fast';
    unlockFrequency: number;            // 解锁频率
  };

  // 平衡配置
  balance: {
    targetRating: number;               // 目标平衡评分
    adjustDifficulty: boolean;          // 调整难度
    enforceLimits: boolean;             // 强制限制
  };
}
```

---

## 1.3 数据关系

```mermaid
erDiagram
    GoldenFingerSystem ||--|| GoldenFingerAbility : "defines"
    GoldenFingerSystem ||--|| GoldenFingerLimitations : "imposes"
    GoldenFingerSystem ||--|| GoldenFingerProgression : "governs"
    GoldenFingerSystem ||--|| GoldenFingerAwakening : "includes"
    GoldenFingerSystem ||--o| GoldenFingerState : "has states"
    GoldenFingerAbility ||--o{ GoldenFingerEffect : "produces"
    GoldenFingerProgression ||--o{ GoldenFingerState : "updates"
    GoldenFingerAwakening ||--o{ GoldenFingerState : "triggers changes"
```

---

## 1.4 数据验证

```python
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Literal
from enum import Enum

class GoldenFingerType(str, Enum):
    ITEM = "item"
    SKILL = "skill"
    PHYSIQUE = "physique"
    COMPANION = "companion"
    SYSTEM = "system"

class GoldenFingerFunction(BaseModel):
    id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1, max_length=50)
    description: str = Field(..., min_length=10)
    trigger: str = Field(..., min_length=5)
    effect: str = Field(..., min_length=10)
    powerLevel: int = Field(..., ge=1, le=10)
    unlockLevel: Optional[int] = Field(None, ge=1)

    @validator('powerLevel')
    def validate_power_level(cls, v, values):
        # 解锁的能力不能太强
        if 'unlockLevel' in values and values['unlockLevel'] and v > 7:
            raise ValueError('Unlocked abilities must have power level <= 7')
        return v

class GoldenFingerAbility(BaseModel):
    essence: Dict[str, str]
    functions: List[GoldenFingerFunction] = Field(..., min_items=1, max_items=10)
    usage: Dict[str, str]
    initialState: Dict[str, any]

    @validator('functions')
    def validate_functions(cls, v):
        if not v:
            raise ValueError('At least one function is required')

        # 检查功能ID唯一性
        ids = [f.id for f in v]
        if len(ids) != len(set(ids)):
            raise ValueError('Function IDs must be unique')

        return v

class GoldenFingerLimitations(BaseModel):
    usage: Dict[str, str]
    environmental: Dict[str, List[str]]
    realm: Dict[str, str]
    quantity: Dict[str, any]
    special: List[str] = Field(default_factory=list)

    @validator('quantity')
    def validate_quantity(cls, v):
        if v.get('perDay', 0) < 0:
            raise ValueError('perDay must be non-negative')
        if v.get('perDay', 0) > 100:
            raise ValueError('perDay must be <= 100')
        return v

class GoldenFingerProgression(BaseModel):
    upgrade: Dict[str, any]
    unlocks: List[Dict] = Field(..., min_items=1)
    levels: List[Dict] = Field(..., min_items=1)

    @validator('levels')
    def validate_levels(cls, v):
        # 检查等级连续性
        levels = [level['level'] for level in v]
        if sorted(levels) != levels:
            raise ValueError('Levels must be in ascending order')
        return v

class GoldenFingerSystem(BaseModel):
    id: str = Field(..., min_length=1)
    projectId: str = Field(..., min_length=1)
    version: int = Field(default=1, ge=1)
    ability: GoldenFingerAbility
    limitations: GoldenFingerLimitations
    progression: GoldenFingerProgression
    awakening: Dict
    balance: Dict

    @validator('ability')
    def validate_balance_with_limits(cls, v, values):
        # 确保强能力有严格限制
        if 'limitations' in values:
            limits = values['limitations']
            max_power = max(f.powerLevel for f in v.functions)

            # 高威力需要严格限制
            if max_power > 7:
                if limits.quantity.get('perDay', 999) > 10:
                    raise ValueError('High power abilities require stricter usage limits')

        return v

    class Config:
        json_schema_extra = {
            "example": {
                "id": "gf_001",
                "projectId": "proj_001",
                "version": 1
            }
        }
```

---

## 1.5 数据持久化

### 存储方式

| 数据类型 | 存储位置 | 格式 | 索引 |
|----------|----------|------|------|
| 金手指系统配置 | PostgreSQL | JSONB | projectId, version |
| 金手指状态 | PostgreSQL | JSONB | projectId, chapter |
| 效果缓存 | Redis | Hash | projectId:effects:{function_id} |
| 使用记录 | PostgreSQL | JSONB | projectId, timestamp |

### 数据迁移

```python
async def migrate_golden_finger(
    old_version: int,
    new_version: int,
    project_id: str
) -> None:
    """金手指系统数据迁移"""

    # 版本1到版本2的迁移
    if old_version == 1 and new_version == 2:
        # 添加效果系统
        await add_effects_field(project_id)
        await migrate_functions_to_effects(project_id)

    # 版本2到版本3的迁移
    elif old_version == 2 and new_version == 3:
        # 重新平衡战力评估
        await rebalance_power_assessment(project_id)
```

### 数据快照

```python
class GoldenFingerSnapshot:
    """金手指快照"""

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
            "state": await self._get_current_state(system_id)
        }
        return await self._store_snapshot(snapshot)

    async def restore_snapshot(
        self,
        snapshot_id: str
    ) -> GoldenFingerState:
        """恢复快照"""
        snapshot = await self._get_snapshot(snapshot_id)
        return GoldenFingerState(**snapshot["state"])
```
