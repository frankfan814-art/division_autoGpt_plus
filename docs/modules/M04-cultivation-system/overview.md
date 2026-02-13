# M04 - 修炼体系生成器 - 功能概述

## 1.1 模块职责

修炼体系生成器负责构建可持续支撑2000章小说内容的升级系统。通过设计大境界序列、小境界划分、突破条件和战力跨度，确保主角在2000章的篇幅中持续获得成长感和突破感。

### 核心职责

| 职责 | 说明 |
|------|------|
| 境界序列 | 设计完整的大境界层级 |
| 小境界划分 | 定义每个大境界内的小阶段 |
| 突破条件 | 设计突破所需的资源和风险 |
| 成长节奏 | 规划境界与章节的对应关系 |
| 战力体系 | 定义各境界的战斗力标准 |

---

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 | 优先级 |
|--------|----------|------|--------|
| C01 | 境界序列设计 | 定义大境界序列（7-12个）| P0 |
| C02 | 小境界划分 | 定义每个大境界的小阶段 | P0 |
| C03 | 突破条件设计 | 设计突破的资源、时间、风险 | P0 |
| C04 | 成长节奏规划 | 定义境界与章节的对应关系 | P0 |
| C05 | 战力体系设计 | 定义各境界的战斗力标准 | P1 |
| C06 | 特殊境界设计 | 设计特殊境界（如渡劫、飞升）| P1 |

---

## 1.3 业务价值

### 在系统中的定位

```
世界观规则 (M03)
    ↓
修炼体系 (M04) ← 基于规则设计境界
    ↓
金手指 (M05) ← 基于境界设计外挂
    ↓
功法法宝 (M06) ← 基于境界设计物品
    ↓
势力结构 (M07) ← 基于境界设计组织
```

### 业务价值

| 价值点 | 说明 |
|--------|------|
| 成长感 | 每100章都有突破感 |
| 节奏控制 | 境界推进与剧情高潮同步 |
| 战力锚定 | 为战斗场景提供战力基准 |
| 可扩展性 | 预留特殊境界空间 |

---

## 2. 功能详解

### 2.1 境界序列设计

**功能描述**：设计完整的大境界层级序列（7-12个大境界）。

**输入**：
```typescript
interface RealmSequenceInput {
  worldRules: WorldRules;
  storyLength: number;                 // 总章节数
  finalPowerLevel: string;             // 最终力量描述
  preferredRealmCount?: number;         // 期望境界数
}
```

**输出**：
```typescript
interface RealmSequence {
  // 境界列表
  realms: Realm[];

  // 境界关系
  relationships: RealmRelationships;

  // 元数据
  metadata: RealmMetadata;
}
```

**标准境界模板**：

| 序号 | 境界名称 | 章节范围 | 特点 |
|------|----------|----------|------|
| 1 | 练气期 | 1-150 | 入门，感知灵气 |
| 2 | 筑基期 | 151-350 | 筑造道基，初步掌握法术 |
| 3 | 金丹期 | 351-600 | 凝结金丹，寿元大增 |
| 4 | 元婴期 | 601-900 | 碎丹成婴，神识外放 |
| 5 | 化神期 | 901-1200 | 元婴化神，掌握领域 |
| 6 | 炼虚期 | 1201-1500 | 炼化虚空，触及法则 |
| 7 | 合体期 | 1501-1750 | 元神合一，法相天地 |
| 8 | 渡劫期 | 1751-1950 | 渡过天劫，肉身不朽 |
| 9 | 大乘期 | 1951-2000 | 功德圆满，等待飞升 |

**处理流程**：
1. 根据故事长度确定境界数量
2. 选择境界类型模板
3. 为每个境界分配章节范围
4. 设计境界间的关系
5. 验证境界跨度合理性

---

### 2.2 小境界划分

**功能描述**：定义每个大境界内的小阶段划分。

**输出**：
```typescript
interface MinorRealms {
  // 划分方式
  type: 'four_stage' | 'nine_stage' | 'custom';

  // 小境界列表
  stages: Array<{
    name: string;                       // 如：初期、中期、后期、圆满
    percentage: number;                 // 占大境界的比例
    powerMultiplier: number;            // 战力倍数
    characteristics: string[];          // 该阶段特征
  }>;

  // 突破节点
  breakthroughs: Array<{
    from: string;                       // 从哪个小境界
    to: string;                         // 到哪个小境界
    difficulty: string;                 // 突破难度
    requirements: string[];             // 突破要求
  }>;
}
```

**标准划分方式**：

| 方式 | 小境界 | 适用场景 |
|------|--------|----------|
| 四阶段 | 初期、中期、后期、圆满 | 常规境界 |
| 九阶段 | 一至九转 | 筑基、金丹等 |
| 三阶段 | 初期、中期、后期 | 低境界或特殊境界 |

---

### 2.3 突破条件设计

**功能描述**：设计突破到下一境界所需的资源和风险。

**输出**：
```typescript
interface BreakthroughConditions {
  // 基础要求
  requirements: {
    cultivation: string;               // 修为要求
    understanding: string;             // 悟性要求
    preparation: string;               // 准备工作
  };

  // 资源需求
  resources: {
    primary: string[];                 // 主要资源（丹药、灵石等）
    quantity: string;                   // 数量描述
    alternatives: string[];             // 替代方案
  };

  // 时间需求
  time: {
    minimum: string;                   // 最短时间
    typical: string;                    // 通常时间
    maximum: string;                   // 最长时间
  };

  // 风险评估
  risks: {
    failure_rate: number;              // 失败率 0-1
    consequences: string[];            // 失败后果
    mitigation: string[];              // 降低风险的方法
  };

  // 辅助方法
  assistance: {
    external: string[];                // 外部辅助
    internal: string[];                // 内在方法
    locations: string[];                // 特殊地点
  };
}
```

---

### 2.4 成长节奏规划

**功能描述**：规划境界进度与章节的对应关系。

**输出**：
```typescript
interface ProgressionPacing {
  // 境界-章节映射
  realmChapters: Array<{
    realm: string;
    startChapter: number;
    endChapter: number;
    chapterCount: number;
    milestones: Array<{
      chapter: number;
      event: string;                   // 里程碑事件
      breakthrough: boolean;           // 是否突破
    }>;
  }>;

  // 突破节奏
  breakthroughRhythm: {
    interval: number;                  // 突破间隔（章节数）
    variance: number;                  // 间隔变化幅度
    majorBreakthroughs: number[];     // 大突破章节
  };

  // 战力曲线
  powerCurve: Array<{
    chapter: number;
    powerLevel: number;                // 战力指数
    description: string;
  }>;
}
```

---

### 2.5 战力体系设计

**功能描述**：定义各境界的战斗力标准和跨境界战斗规则。

**输出**：
```typescript
interface PowerSystem {
  // 境界战力
  realmPower: Array<{
    realm: string;
    basePower: number;                 // 基础战力
    range: [number, number];          // 战力范围
    characteristics: string[];        // 该境界战力特点
  }>;

  // 跨界战斗规则
  crossRealm: {
    possible: boolean;                // 是否可能
    disadvantage: string;              // 低境界劣势
    requirements: string[];            // 跨界战斗条件
    examples: string[];                // 跨境战斗示例
  };

  // 战力倍数
  multipliers: {
    same_realm: number;                // 同境界倍数
    one_minor: number;                 // 高一个小境界
    one_major: number;                 // 高一个大境界
  };

  // 特殊情况
  exceptions: Array<{
    condition: string;                // 触发条件
    effect: string;                   // 效果描述
    examples: string[];                // 示例
  }>;
}
```

---

### 2.6 特殊境界设计

**功能描述**：设计特殊境界（如渡劫、飞升、半步境界等）。

**输出**：
```typescript
interface SpecialRealms {
  // 半步境界
  halfStep: Array<{
    name: string;                       // 如：半步金丹
    from: string;                       // 从哪个境界
    to: string;                         // 向哪个境界过渡
    characteristics: string[];          // 特点
    benefits: string[];                // 优势
    limitations: string[];             // 限制
  }>;

  // 渡劫境界
  tribulation: {
    name: string;                       // 境界名称
    triggers: string[];                 // 触发条件
    process: string;                    // 渡劫过程
    rewards: string[];                  // 渡过奖励
    failure: string;                    // 失败后果
  };

  // 飞升境界
  ascension: {
    name: string;                       // 境界名称
    requirements: string[];             // 飞升要求
    process: string;                    // 飞升过程
    destination: string;                // 飞升去向
  };
}
```

---

## 3. 约束条件

| 约束 | 描述 | 影响 |
|------|------|------|
| 覆盖性 | 境界必须覆盖2000章 | 境界数量和章节分配 |
| 合理性 | 战力跨度必须合理 | 战力倍数设计 |
| 一致性 | 必须符合世界规则 | 突破条件设计 |
| 节奏性 | 突破点要与剧情高潮配合 | 境界-章节映射 |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 境界过多导致节奏过快 | 合并相邻境界 |
| 境界过少导致节奏拖沓 | 增加半步境界 |
| 突破条件过严导致主角无法突破 | 提供特殊机缘 |
| 战力体系不平衡导致战力崩坏 | 调整战力倍数 |
