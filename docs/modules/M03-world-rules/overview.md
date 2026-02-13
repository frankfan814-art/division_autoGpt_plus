# M03 - 世界观底层规则生成器 - 功能概述

## 1.1 模块职责

世界观底层规则生成器负责建立小说世界中不可违背的"物理定律"。这些规则是所有后续设定（力量体系、技能、物品、势力等）的基础框架，确保世界内部的逻辑一致性和可信度。

### 核心职责

| 职责 | 说明 |
|------|------|
| 规则生成 | 生成世界的核心物理和魔法规则 |
| 力量体系基础 | 设计灵气/能量的来源和本质 |
| 一致性检查 | 验证新设定与现有规则的一致性 |
| 约束条件 | 明确规则的上限和例外 |

---

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 | 优先级 |
|--------|----------|------|--------|
| C01 | 法则定义 | 定义天地法则和物理规律 | P0 |
| C02 | 能量体系设计 | 设计灵气/魔力的来源和运行机制 | P0 |
| C03 | 因果系统 | 定义行为后果规则 | P0 |
| C04 | 寿命体系 | 定义生命-境界关系 | P0 |
| C05 | 禁止事项 | 定义绝对不可能的事 | P1 |
| C06 | 一致性验证 | 检查设定是否违反规则 | P1 |

---

## 1.3 业务价值

### 在系统中的定位

```
项目定位 (M01)
    ↓
故事母题 (M02)
    ↓
世界观规则 (M03) ← 定义世界物理定律
    ↓
修炼体系 (M04) ← 基于规则设计境界
    ↓
金手指 (M05) ← 基于规则设计外挂
    ↓
...
```

### 业务价值

| 价值点 | 说明 |
|--------|------|
| 逻辑一致性 | 确保全书设定不自我矛盾 |
| 可信度 | 让读者相信世界的真实性 |
| 冲突基础 | 为后续剧情提供约束框架 |
| 扩展性 | 为新内容提供设计空间 |

---

## 2. 功能详解

### 2.1 法则定义

**功能描述**：生成世界的核心物理规则和天地法则。

**输入**：
```typescript
interface RulesInput {
  storyTheme: StoryCore;              // 故事核心
  genre: string;                      // 类型：玄幻/仙侠/武侠
  worldType: string;                  // 世界类型
}
```

**输出**：
```typescript
interface WorldRules {
  // 基础法则
  physics: PhysicsRules;              // 物理规则
  magic: MagicRules;                  // 魔法/修仙规则

  // 能量体系
  energy: EnergySystem;               // 能量系统

  // 时空规则
  spacetime: SpacetimeRules;          // 时空规则

  // 生命规则
  life: LifeRules;                    // 生命规则

  // 禁止事项
  prohibitions: string[];             // 绝对不可能的事
}
```

**法则类型**：

| 法则类别 | 说明 | 示例 |
|----------|------|------|
| 物理法则 | 基础物理定律 | 重力、温度、时间流速 |
| 天地法则 | 超自然力量法则 | 灵气存在形式、施法限制 |
| 时空法则 | 空间和时间特性 | 界域划分、传送限制 |
| 生命法则 | 生命形式和极限 | 寿命、复活限制 |

**处理流程**：
1. 分析故事主题确定法则方向
2. 根据类型选择法则模板
3. 生成具体法则内容
4. 设计法则约束和例外
5. 验证法则一致性

---

### 2.2 能量体系设计

**功能描述**：设计世界中能量（灵气/魔力）的来源、形式和运行机制。

**输出**：
```typescript
interface EnergySystem {
  // 能量本质
  essence: {
    name: string;                       // 名称：灵气/魔力/真元
    nature: string;                     // 本质描述
    source: string;                     // 来源
  };

  // 存在形式
  forms: {
    ambient: string;                    // 环境能量
    concentrated: string;               // 凝聚形式（灵石等）
    biological: string;                 // 生物体内形式
  };

  // 运行机制
  mechanics: {
    gathering: string;                  // 聚集方式
    storage: string;                    // 储存方式
    conversion: string;                 // 转化方式
  };

  // 地域分布
  distribution: {
    type: string;                       // 分布类型
    hotspots: Location[];               // 能量富集点
  };
}
```

**能量类型模板**：

| 类型 | 来源 | 特点 | 适用场景 |
|------|------|------|----------|
| 天地灵气 | 天地自然生成 | 随处存在，浓度不均 | 传统仙侠 |
| 魔力元素 | 世界本源 | 稀有但强大 | 西方奇幻 |
| 信仰之力 | 生物信仰 | 与信徒数量相关 | 宗教背景 |
| 因果业力 | 行为累积 | 抽象概念 | 因果向 |

---

### 2.3 因果系统

**功能描述**：定义行为与后果之间的关联规则。

**输出**：
```typescript
interface CausalSystem {
  // 因果类型
  types: {
    karmic: string;                     // 业力因果
    magical: string;                    // 魔法因果
    natural: string;                    // 自然因果
  };

  // 果报机制
  retribution: {
    positive: string[];                 // 善报
    negative: string[];                 // 恶报
    timing: string;                     // 报应时机
  };

  // 特殊规则
  special: {
    redemption: string;                 // 救赎可能
    transfer: string;                   // 业力转移
    cleansing: string;                  // 业力净化
  };
}
```

---

### 2.4 寿命体系

**功能描述**：定义生命长度与境界的关系。

**输出**：
```typescript
interface LifespanSystem {
  // 基础寿命
  baseline: {
    mortal: number;                     // 凡人寿命
    cultivator: number;                 // 修士基础寿命
  };

  // 境界寿命加成
  realmBonus: Array<{
    realm: string;                      // 境界
    bonus: number;                      // 增加年限
    cumulative: boolean;                // 是否累加
  }>;

  // 延寿方法
  extension: {
    natural: string[];                  // 自然延寿
    magical: string[];                  // 魔法延寿
    extreme: string[];                  // 极端延寿（有代价）
  };

  // 死亡规则
  death: {
    causes: string[];                   // 死亡原因
    prevention: string[];               // 避免方法
    resurrection: string;               // 复活可能性
  };
}
```

---

### 2.5 禁止事项

**功能描述**：明确定义世界中绝对不可能发生的事。

**输出**：
```typescript
interface Prohibitions {
  // 能力限制
  abilities: string[];                  // 不可能的能力

  // 界限限制
  boundaries: string[];                 // 不可跨越的界限

  // 时间限制
  temporal: string[];                   // 时间相关禁止

  // 空间限制
  spatial: string[];                    // 空间相关禁止

  // 每条禁止事项的详细说明
  details: Array<{
    rule: string;                       // 规则
    reason: string;                     // 为什么禁止
    alternatives: string[];             // 可替代的方式
  }>;
}
```

**典型禁止事项**：

| 禁止事项 | 原因 | 替代 |
|----------|------|------|
| 完全复活 | 破坏生死平衡 | 转世、残魂 |
| 时间逆流 | 破坏因果 | 预言、推演 |
| 瞬间传送无限距离 | 破坏空间感 | 阵法传送 |
| 绝对无敌 | 破坏戏剧张力 | 极强但有限制 |

---

### 2.6 一致性验证

**功能描述**：检查新设定是否与现有规则冲突。

**输出**：
```typescript
interface ValidationResult {
  valid: boolean;                       // 是否通过
  compatibility: number;                // 兼容性评分 0-1
  conflicts: Conflict[];                // 冲突列表
  suggestions: string[];                // 修改建议
}
```

---

## 3. 约束条件

| 约束 | 描述 | 影响 |
|------|------|------|
| 自洽性 | 规则必须自洽 | 规则设计 |
| 兼容性 | 规则不能与修炼体系冲突 | 跨模块协调 |
| 明确性 | 禁止事项必须明确 | 表述方式 |
| 可扩展性 | 规则必须能支撑后续内容 | 设计深度 |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 规则自相矛盾 | 检测并提示，要求重新设计 |
| 禁止事项过多 | 精简为核心禁止 |
| 因果系统过于复杂 | 简化为更易理解的形式 |
| 寿命设定不合理 | 根据故事长度调整 |
