# M05 - 金手指系统生成器 - 功能概述

## 1.1 模块职责

金手指系统生成器负责设计主角的核心外挂能力。金手指是主角获得优势的主要手段，必须既能持续升级又有限制，确保不会让故事失去挑战性。

### 核心职责

| 职责 | 说明 |
|------|------|
| 能力设计 | 设计金手指的核心能力 |
| 限制设计 | 设计使用限制和代价 |
| 成长系统 | 设计金手指的升级路径 |
| 平衡机制 | 确保金手指不会过于强大 |

---

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 | 优先级 |
|--------|----------|------|--------|
| C01 | 能力设计 | 设计金手指核心能力 | P0 |
| C02 | 限制设计 | 设计使用限制和冷却 | P0 |
| C03 | 成长系统 | 设计升级和解锁机制 | P0 |
| C04 | 平衡机制 | 确保与境界体系平衡 | P1 |
| C05 | 觉醒机制 | 设计阶段性觉醒 | P1 |

---

## 1.3 业务价值

### 在系统中的定位

```
世界观规则 (M03)
    ↓
修炼体系 (M04)
    ↓
金手指 (M05) ← 基于境界设计外挂
    ↓
功法法宝 (M06) ← 金手指可产生特殊物品
    ↓
势力结构 (M07) ← 金手指影响主角地位
```

### 业务价值

| 价值点 | 说明 |
|--------|------|
| 差异化 | 主角与其他角色的区别 |
| 成长感 | 金手指随境界成长 |
| 剧情驱动 | 金手指引发的冲突和机遇 |
| 可信度 | 外挂必须符合世界规则 |

---

## 2. 功能详解

### 2.1 能力设计

**功能描述**：设计金手指的核心能力。

**输出**：
```typescript
interface GoldenFingerAbility {
  // 能力本质
  essence: {
    name: string;                       // 名称
    type: 'item' | 'skill' | 'physique' | 'companion' | 'system';
    nature: string;                     // 本质描述
    source: string;                     // 来源
  };

  // 核心功能
  functions: Array<{
    name: string;                       // 功能名称
    description: string;                // 功能描述
    trigger: string;                    // 触发条件
    effect: string;                     // 效果描述
  }>;

  // 使用方式
  usage: {
    method: string;                     // 使用方法
    requirements: string[];             // 使用要求
    frequency: string;                  // 使用频率限制
  };

  // 初始状态
  initialState: {
    level: number;                      // 初始等级
    capabilities: string[];             // 初始能力
    limitations: string[];              // 初始限制
  };
}
```

**金手指类型**：

| 类型 | 说明 | 示例 |
|------|------|------|
| 物品类 | 特殊物品 | 神秘空间、戒指 |
| 技能类 | 特殊技能 | 炼化术、推演 |
| 体质类 | 特殊体质 | 先天圣体、特殊血脉 |
| 伴生类 | 伴生存在 | 灵宠、器灵 |
| 系统类 | 系统面板 | 升级系统、兑换系统 |

---

### 2.2 限制设计

**功能描述**：设计金手指的使用限制和代价。

**输出**：
```typescript
interface GoldenFingerLimitations {
  // 使用限制
  usage: {
    cooldown: string;                    // 冷却时间
    mp_cost: string;                    // 能量消耗
    physical_cost: string;              // 身体代价
    mental_cost: string;                // 精神代价
  };

  // 环境限制
  environmental: {
    locations: string[];                // 可用地点
    restrictions: string[];              // 禁用情况
  };

  // 境界限制
  realm: {
    minRealm: string;                   // 最低境界要求
    maxEffectiveness: string;           // 最大效果境界
    decay: string;                      // 衰减描述
  };

  // 数量限制
  quantity: {
    perDay: number;                     // 每日使用次数
    perUse: string;                     // 每次消耗
    recovery: string;                   // 恢复方式
  };

  // 特殊限制
  special: string[];                    // 其他限制
}
```

---

### 2.3 成长系统

**功能描述**：设计金手指的升级和解锁机制。

**输出**：
```typescript
interface GoldenFingerProgression {
  // 升级方式
  upgrade: {
    trigger: string;                    // 升级触发条件
    requirements: string[];             // 升级要求
    process: string;                    // 升级过程
  };

  // 解锁内容
  unlocks: Array<{
    level: number;                      // 解锁等级
    abilities: string[];                // 解锁能力
    functions: string[];                // 解锁功能
    limits: string[];                   // 仍有限制
  }>;

  // 等级路线
  levels: Array<{
    level: number;
    name: string;                       // 等级名称
    milestone: string;                   // 里程碑描述
    power: string;                      // 能力描述
  }>;

  // 特殊进化
  evolution: {
    possible: boolean;                  // 是否可能
    conditions: string[];               // 进化条件
    forms: string[];                    // 进化形态
  };
}
```

---

### 2.4 觉醒机制

**功能描述**：设计金手指的阶段性觉醒。

**输出**：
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
    };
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
  }>;
}
```

---

## 3. 约束条件

| 约束 | 描述 | 影响 |
|------|------|------|
| 平衡性 | 不能过于强大 | 限制和代价设计 |
| 成长性 | 必须能持续升级 | 升级路径设计 |
| 一致性 | 符合世界规则 | 来源和本质设计 |
| 原创性 | 避免与知名作品雷同 | 能力组合创新 |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 金手指过于强大导致无敌 | 增加严格限制和强大敌人 |
| 金手指过于弱小鸡肋 | 增强核心能力或添加新功能 |
| 升级路径不清晰 | 设计明确的里程碑 |
| 与世界规则冲突 | 调整金手指来源设定 |
