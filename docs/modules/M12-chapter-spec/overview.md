# M12: 章节规格生成器 - 功能概述

## 1.1 模块职责

- 为每章生成详细的创作规格说明
- 整合上游模块的设定与计划
- 输出结构化的章节规格供 M13 使用

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 |
|--------|----------|------|
| C01 | 规格生成 | 生成章节创作规格 |
| C02 | 设定整合 | 整合上游设定与计划 |
| C03 | 伏指注入 | 注入伏笔执行指令 |
| C04 | 约束输出 | 输出创作约束与禁忌 |

## 1.3 业务价值

章节规格是章节生成的蓝图：
- 确保每章有明确的目标和范围
- 整合所有相关设定，避免遗漏
- 提供结构化的创作指导

---

## 2. 功能详解

### 2.1 章节规格生成

**功能描述**：根据上游信息生成章节的创作规格。

**输入**：
```typescript
interface ChapterSpecInput {
  chapterNumber: number;
  volumePlan: VolumePlan;
  masterTimeline: MasterTimeline;
  foreshadowingPlan: ForeshadowingPlan;
  characterStates: Record<string, CharacterState>;
  previousChapter?: Chapter;  // 上一章内容摘要
}
```

**输出**：
```typescript
interface ChapterSpec {
  chapterNumber: number;
  title: string;
  
  // 剧情目标
  plotGoals: string[];
  mainConflict: string;
  expectedOutcome: string;
  
  // 内容要求
  contentRequirements: {
    wordCount: number;
    keyEvents: string[];
    sceneLocations: string[];
    involvedCharacters: string[];
  };
  
  // 伏笔指令
  foreshadowingInstructions: ForeshadowingInstruction[];
  
  // 创作约束
  constraints: {
    prohibitedItems: string[];
    styleReference: number;  // 参考章节
    tone: string;
  };
  
  // 元信息
  metadata: {
    volumeNumber: number;
    chapterInVolume: number;
    phase: string;
  };
}
```

### 2.2 规格内容结构

| 内容项 | 说明 | 示例 |
|--------|------|------|
| title | 章节标题建议 | "突破筑基" |
| plotGoals | 剧情目标列表 | ["主角突破境界", "击败对手"] |
| mainConflict | 主要冲突 | "主角与心魔的斗争" |
| wordCount | 目标字数 | 3000 |
| keyEvents | 关键事件列表 | ["闭关", "突破", "出关"] |
| sceneLocations | 场景地点 | ["炼心塔", "宗门大殿"] |
| involvedCharacters | 出场角色 | ["主角", "师父", "对手"] |

---

## 3. 约束条件

| 约束 | 描述 |
|------|------|
| 连续性 | 与上一章内容连贯 |
| 一致性 | 与设定库一致 |
| 伏笔完整性 | 只处理计划内的伏笔 |
| 字数范围 | 3000±10% |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 首章 | 使用项目设定作为初始上下文 |
| 卷首章节 | 添加卷主题引入 |
| 卷末章节 | 添加卷总结或悬念 |
| 无上游信息 | 使用默认模板 |

---

## 5. 输入输出契约

| 项目 | 值 |
|------|-----|
| **输入** | `VolumePlan`, `MasterTimeline`, `ForeshadowingPlan`, `CharacterState[]` |
| **输出** | `ChapterSpec` |
| **触发时机** | 每章生成前 |
| **依赖模块** | M08, M09, M10, M11 |

---

## 6. 验收标准

| 标准 | 描述 |
|------|------|
| 完整性 | 包含所有必需字段 |
| 准确性 | 章节号、卷号正确 |
| 可操作性 | 规格清晰可执行 |
| 约束有效性 | 约束条件完整 |
