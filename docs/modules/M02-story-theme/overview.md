# M02 - 故事母题与冲突引擎 - 功能概述

## 1.1 模块职责

故事母题与冲突引擎是小说创作系统的核心模块，负责定义全书的"灵魂"——即**主角为什么要行动**以及**读者为什么要追**。该模块生成故事的核心主题、冲突结构、角色成长弧线和最终对立面，为后续所有内容生成提供情感和逻辑基础。

### 核心职责

| 职责 | 说明 |
|------|------|
| 主题定义 | 确定全书的中心主题和价值观 |
| 冲突设计 | 构建多层次冲突结构（外部+内部） |
| 弧光规划 | 设计主角从起点到终点的成长路径 |
| 对立面塑造 | 创建与主角主题对立的最终Boss |

---

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 | 优先级 |
|--------|----------|------|--------|
| C01 | 主题生成 | 基于项目定位生成2-3个核心主题 | P0 |
| C02 | 冲突结构设计 | 设计外部冲突（人/环境）和内部冲突（信念/欲望）| P0 |
| C03 | 成长弧光规划 | 规划主角三阶段成长路径（觉醒-冲突-超越）| P0 |
| C04 | 最终Boss设计 | 设计与主题对立的终极对手 | P0 |
| C05 | 推进引擎设计 | 设计5-7个推动故事发展的关键阶段 | P1 |
| C06 | 主题验证 | 验证主题一致性并给出调整建议 | P1 |

---

## 1.3 业务价值

### 在系统中的定位

```
项目定位 (M01)
    ↓
故事母题 (M02) ← 定义故事灵魂
    ↓
世界规则 (M03) ← 基于主题设计世界
    ↓
修炼体系 (M04) ← 基于主题设计成长
    ↓
...
```

### 业务价值

| 价值点 | 说明 |
|--------|------|
| 情感共鸣 | 明确的主题让读者产生情感共鸣 |
| 结构支撑 | 冲突结构支撑后续2000章内容 |
| 角色驱动 | 清晰的成长弧光驱动角色行为 |
| 类型满足 | 确保符合玄幻/修仙类型期待 |

---

## 2. 功能详解

### 2.1 主题生成

**功能描述**：基于项目定位和用户偏好，生成2-3个相互交织的核心主题。

**输入**：
```typescript
interface ThemeGenerationInput {
  projectPositioning: {
    genre: string;           // 类型：玄幻/仙侠/武侠
    targetAudience: string;  // 目标读者
    tone: string;            // 基调：热血/暗黑/轻松
  };
  userPreferences?: {
    centralTheme?: string;   // 用户指定的核心主题
    secondaryThemes?: string[]; // 次要主题
  };
}
```

**输出**：
```typescript
interface ThemeSet {
  // 主主题（必填）
  primary: {
    id: string;
    name: string;            // 如："逆天改命"
    description: string;     // 详细描述
    keywords: string[];      // 关键词
    valueStatement: string;  // 价值陈述
  };

  // 次要主题（可选）
  secondary?: {
    id: string;
    name: string;            // 如："情义两全"
    description: string;
    relationship: string;    // 与主主题的关系
  }[];

  // 主题一致性评分
  consistency: {
    score: number;           // 0-1
    issues: string[];        // 潜在冲突点
  };
}
```

**处理流程**：
1. 分析项目定位确定主题方向
2. 从主题库中筛选匹配的主题
3. 生成主题描述和价值陈述
4. 验证主题间的兼容性
5. 计算一致性评分

**主题模板库**：

| 主题ID | 主题名称 | 适用场景 | 关键词 |
|--------|----------|----------|--------|
| T001 | 逆天改命 | 热血玄幻 | 打破命运、反抗、抗争 |
| T002 | 守护所爱 | 情感向 | 守护、牺牲、羁绊 |
| T003 | 探索真理 | 智力型 | 真相、奥秘、解谜 |
| T004 | 复仇雪恨 | 复仇向 | 复仇、血债、正义 |
| T005 | 成仙得道 | 传统仙侠 | 修行、飞升、长生 |

---

### 2.2 冲突结构设计

**功能描述**：设计多层次冲突结构，包括外部冲突和内部冲突。

**输入**：
```typescript
interface ConflictDesignInput {
  themeSet: ThemeSet;
  protagonist: {
    background: string;
    personality: string;
  };
  worldContext: {
    powerSystem: string;     // 力量体系类型
    socialStructure: string; // 社会结构
  };
}
```

**输出**：
```typescript
interface ConflictStructure {
  // 外部冲突（人/环境）
  external: {
    type: 'character' | 'organization' | 'world' | 'fate';
    antagonist: {
      id: string;
      name: string;
      motivation: string;    // 对立动机
      powerLevel: string;    // 相对力量等级
    };
    conflictPoints: string[]; // 具体冲突点
  };

  // 内部冲突（信念/欲望）
  internal: {
    type: 'belief' | 'desire' | 'identity';
    description: string;
    keyChoices: string[];    // 关键抉择点
    resolution: string;      // 解决方向
  };

  // 冲突层次关系
  relationships: {
    externalToInternal: string; // 外部如何触发内部
    interaction: string;        // 内外交互方式
  };
}
```

**冲突类型矩阵**：

| 外部类型 | 内部类型 | 典型组合 | 示例 |
|----------|----------|----------|------|
| character | belief | 敌对vs信念 | 杀父仇人vs"不杀无辜" |
| organization | desire | 组织vs个人 | 宗门命令vs个人自由 |
| world | identity | 世界vs自我 | 天命vs"我命由我" |
| fate | belief | 宿命vs信念 | 注定毁灭vs"逆天改命" |

**处理流程**：
1. 基于主题确定核心对立
2. 选择外部冲突类型
3. 设计内部冲突
4. 建立内外冲突关联
5. 规划冲突升级路径

---

### 2.3 成长弧光规划

**功能描述**：规划主角从起点到终点的三阶段成长路径。

**输入**：
```typescript
interface ArcPlanningInput {
  themeSet: ThemeSet;
  conflictStructure: ConflictStructure;
  protagonist: {
    startingState: string;   // 起始状态
    goalState: string;       // 目标状态
  };
  storyLength: {
    totalChapters: number;
  };
}
```

**输出**：
```typescript
interface CharacterArc {
  // 起始状态
  startState: {
    power: string;           // 力量等级
    mindset: string;         // 心态
    flaw: string;            // 致命弱点
  };

  // 三阶段成长
  phases: {
    // 第一阶段：觉醒
    awakening: {
      chapterRange: [number, number];
      triggerEvent: string;  // 触发事件
      internalChange: string; // 内心变化
      milestone: string;     // 关键里程碑
    };

    // 第二阶段：冲突
    conflict: {
      chapterRange: [number, number];
      centralChallenge: string; // 核心挑战
      darkMoment: string;   // 黑暗时刻
      breakthrough: string; // 突破点
    };

    // 第三阶段：超越
    transcendence: {
      chapterRange: [number, number];
      finalTest: string;    // 最终测试
      transformation: string; // 转变
      newEquilibrium: string; // 新平衡
    };
  };

  // 成长指标
  metrics: {
    powerGrowth: string;    // 力量成长轨迹
    emotionalGrowth: string; // 情感成长轨迹
    philosophicalGrowth: string; // 哲学成长轨迹
  };
}
```

**标准三阶段模式**：

| 阶段 | 章节比例 | 核心任务 | 典型事件 |
|------|----------|----------|----------|
| 觉醒 | 20% | 确立目标，初步成长 | 获得机缘、初战成名 |
| 冲突 | 60% | 挑战信念，突破极限 | 连番挫折、黑暗时刻 |
| 超越 | 20% | 整合成长，最终胜利 | 巅峰对决、飞升得道 |

**处理流程**：
1. 定义起始和目标状态
2. 划分三阶段章节范围
3. 设计每个阶段的关键事件
4. 规划成长指标轨迹
5. 验证弧光完整性

---

### 2.4 最终Boss设计

**功能描述**：设计与主题对立的终极对手。

**输入**：
```typescript
interface BossDesignInput {
  themeSet: ThemeSet;
  protagonistArc: CharacterArc;
  storyScope: {
    totalPowerLevels: number; // 总力量等级数
    finalBossPower: string;   // Boss最终力量
  };
}
```

**输出**：
```typescript
interface BossDefinition {
  // 基本信息
  id: string;
  name: string;
  title: string;             // 头衔/称号

  // 与主角的对立关系
  opposition: {
    theme: string;           // 对立的主题
    mirror: boolean;         // 是否是主角的"镜像"
    foilAspect: string[];    // 对比哪些方面
  };

  // 力量设计
  power: {
    startingLevel: string;   // 初始力量（相对于主角）
    finalLevel: string;      // 最终力量
    growthMethod: string;    // 成长方式
    specialAbilities: string[]; // 特殊能力
  };

  // 动机与背景
  motivation: {
    primary: string;         // 主要动机
    philosophy: string;      // 哲学理念（与主角对立）
    backstory: string;       // 背景故事
  };

  // 对抗史
  encounters: {
    firstEncounter: {
      chapter: number;
      outcome: string;       // 相遇结果
      impression: string;    // 给主角的印象
    };
    middleEncounters: Array<{
      chapter: number;
      outcome: string;
      powerGap: string;      // 力量差距
    }>;
    finalEncounter: {
      chapter: number;
      setup: string;         // 铺垫
      battle: string;        // 战斗特点
    };
  };

  // 角色深度
  depth: {
    sympathetic: boolean;    // 是否有值得同情之处
    complexity: number;      // 复杂度评分 0-1
    redemption: boolean;     // 是否有救赎可能
  };
}
```

**Boss类型矩阵**：

| 类型 | 特点 | 与主角关系 | 示例 |
|------|------|------------|------|
| 镜像型 | 能力相似，选择不同 | 暗示"可能的我" | 同门师兄、魔尊真身 |
| 宿敌型 | 天然对立，理念相反 | 命中注定的对手 | 帝国皇子、宗门叛徒 |
| 体制型 | 代表压迫性的体制 | 反派力量化身 | 天道化身、帝国皇帝 |
| 超然型 | 超越善恶，追求真理 | 不同的道路 | 飞升者、上古大能 |

**处理流程**：
1. 基于主题确定对立性质
2. 选择Boss类型
3. 设计力量成长轨迹
4. 编写背景和动机
5. 规划多次对抗
6. 增加角色深度

---

### 2.5 推进引擎设计

**功能描述**：设计5-7个推动故事发展的关键阶段。

**输入**：
```typescript
interface ProgressionInput {
  themeSet: ThemeSet;
  characterArc: CharacterArc;
  storyLength: {
    totalChapters: number;
  };
}
```

**输出**：
```typescript
interface ProgressionStage {
  id: string;
  name: string;             // 如："初入江湖"
  chapterRange: [number, number];

  // 核心目标
  objective: string;

  // 障碍
  obstacles: {
    primary: string;        // 主要障碍
    secondary: string[];    // 次要障碍
  };

  // 成长收获
  growth: {
    power: string;          // 力量提升
    relationship: string;   // 人脉变化
    knowledge: string;      // 认知提升
  };

  // 主题体现
  theme: {
    aspect: string;         // 体现主题的哪个方面
    lesson: string;         // 学到的教训
  };

  // 过渡到下一阶段
  transition: {
    trigger: string;        // 触发事件
    nextStage: string;      // 下一阶段ID
  };
}
```

**标准阶段模板**：

| 阶段序号 | 阶段名称 | 章节比例 | 核心内容 |
|----------|----------|----------|----------|
| 1 | 初入江湖 | 0-15% | 世界观介绍，初获力量 |
| 2 |崭露头角 | 15-30% | 小有名气，结识伙伴 |
| 3 | 遭遇挫折 | 30-50% | 首次重大挫折，认清现实 |
| 4 | 蜕变成长 | 50-70% | 深刻改变，力量质变 |
| 5 | 巅峰对决 | 70-90% | 最高挑战，终极考验 |
| 6 | 超越飞升 | 90-100% | 最终胜利，新的开始 |

**处理流程**：
1. 基于总章节数确定阶段数量
2. 为每个阶段分配核心目标
3. 设计阶段间的过渡
4. 确保主题贯穿各阶段
5. 验证节奏平衡

---

### 2.6 主题验证

**功能描述**：验证主题一致性并给出调整建议。

**输入**：
```typescript
interface ValidationInput {
  themeSet: ThemeSet;
  conflictStructure: ConflictStructure;
  characterArc: CharacterArc;
  bossDefinition: BossDefinition;
  progressionStages: ProgressionStage[];
}
```

**输出**：
```typescript
interface ValidationReport {
  // 整体评分
  overallScore: number;     // 0-1

  // 各维度评分
  dimensions: {
    themeClarity: number;   // 主题清晰度
    conflictDepth: number;  // 冲突深度
    arcConsistency: number; // 弧光一致性
    bossRelevance: number;  // Boss相关性
    pacing: number;         // 节奏合理性
  };

  // 问题列表
  issues: Array<{
    severity: 'critical' | 'warning' | 'info';
    category: string;       // 问题类别
    description: string;    // 问题描述
    suggestion: string;     // 改进建议
  }>;

  // 优势总结
  strengths: string[];

  // 整体建议
  recommendations: string[];
}
```

**验证规则**：

| 规则 | 检查内容 | 阈值 |
|------|----------|------|
| 主题清晰度 | 核心主题是否明确表达 | ≥ 0.7 |
| 冲突深度 | 是否有内外冲突交织 | ≥ 0.6 |
| 弧光一致性 | 成长是否体现主题 | ≥ 0.7 |
| Boss相关性 | Boss是否与主题对立 | ≥ 0.8 |
| 节奏合理性 | 阶段划分是否平衡 | ≥ 0.6 |

**处理流程**：
1. 计算各维度评分
2. 检测潜在问题
3. 生成改进建议
4. 总结优势亮点
5. 输出验证报告

---

## 3. 约束条件

| 约束 | 描述 | 影响 |
|------|------|------|
| 类型一致性 | 必须符合玄幻/仙侠类型传统 | 主题选择、力量设计 |
| 长度适应性 | 必须支撑2000章内容 | 冲突层次、阶段数量 |
| 情感共鸣 | 主角动机必须让读者共情 | 角色设计、冲突设计 |
| 原创性 | 避免与知名作品雷同 | 主题组合、Boss设计 |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 用户指定主题自相矛盾 | 检测并提示，要求重新选择 |
| 主题过于陈旧 | 提供创新角度建议 |
| 冲突结构过于简单 | 建议增加内部冲突或环境冲突 |
| Boss设计过于脸谱化 | 增加复杂性和背景深度 |
| 成长弧光不合理 | 调整阶段比例和成长速率 |
