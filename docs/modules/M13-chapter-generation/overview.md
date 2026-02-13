# 功能概述

## 1.1 模块职责

- 基于 `chapter_spec` 生成章节正文（约3000字）
- 从设定库/事实库检索并引用关键设定
- 输出章节元信息（情绪、冲突、伏笔指令执行结果）

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 |
|--------|----------|------|
| C01 | 正文生成 | 生成符合规格的章节正文 |
| C02 | 设定检索融合 | RAG检索设定/事实并注入 | 
| C03 | 风格与节奏控制 | 按规格控制文风与节奏 |
| C04 | 引用清单输出 | 输出本章引用的设定ID列表 |

## 1.3 业务价值

提供系统核心产出，确保长篇创作具备稳定产能与可追溯的一致性引用。

---

## 2. 功能详解

### 2.1 章节正文生成

**功能描述**：根据章节规格与检索到的设定生成正文。

**输入**：
```typescript
interface ChapterGenerationInput {
  chapterSpec: ChapterSpec;
  characterState: any;
  foreshadowingPlan: any;
  retrievedFacts: FactRecord[];
  previousSummaries: string[];
}
```

**输出**：
```typescript
interface ChapterContent {
  chapterNumber: number;
  title: string;
  content: string;
  metadata: {
    emotions: string[];
    conflicts: string[];
    foreshadowing: { plant: string[]; resolve: string[] };
  };
  citations: string[];
}
```

**处理流程**：
1. 读取 `chapter_spec` 与角色状态
2. 执行RAG检索并构建提示词
3. 生成正文与元信息

### 2.2 引用清单与一致性约束

**功能描述**：输出本章引用的事实/设定ID清单，供审核使用。

---

## 3. 约束条件

| 约束 | 描述 |
|------|------|
| 字数范围 | 目标3000字，允许±10% |
| 引用要求 | 必须输出 `citations` |
| 禁区约束 | 避免触发禁区清单 |
| 伏笔一致性 | 仅处理 `chapter_spec` 指令 |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 检索为空 | 回退到结构化设定摘要 |
| 字数不足 | 自动补充场景/内心描写 |
| 生成失败 | 触发重试或模型降级 |
