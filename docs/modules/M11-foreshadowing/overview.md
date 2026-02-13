# 功能概述

## 1.1 模块职责

- 规划全书的伏笔埋设与回收计划
- 在章节规格中注入伏笔指令（埋设/提示/回收）
- 追踪伏笔状态变化，确保无遗漏

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 |
|--------|----------|------|
| C01 | 伏笔规划 | 基于分卷大纲生成全书伏笔计划 |
| C02 | 伏指注入 | 在章节规格中注入伏笔执行指令 |
| C03 | 状态追踪 | 追踪伏笔状态（待埋设/已埋设/已提示/已回收） |
| C04 | 一致性检查 | 确保伏笔回收与原设定一致 |

## 1.3 业务价值

伏笔是长篇小说吸引读者的重要手段，系统化管理伏笔可确保：
- 前后呼应，提升阅读体验
- 避免伏笔遗漏导致的逻辑漏洞
- 支持复杂多线剧情的可控发展

---

## 2. 功能详解

### 2.1 伏笔规划

**功能描述**：根据分卷大纲与主线冲突，生成全书的伏笔计划。

**输入**：
```typescript
interface ForeshadowingPlanInput {
  volumePlan: VolumePlan;
  masterTimeline: MasterTimeline;
  storyCore: StoryCore;
}
```

**输出**：
```typescript
interface ForeshadowingPlan {
  foreshadowings: Foreshadowing[];
  statistics: {
    total: number;
    byType: Record<string, number>;
    byVolume: Record<string, number>;
  };
}
```

**规划原则**：
| 原则 | 描述 |
|------|------|
| 主线相关 | 伏笔应与核心冲突相关 |
| 均衡分布 | 每卷应有适量伏笔（约5-10个） |
| 长短结合 | 支持跨百章的长伏笔与单章短伏笔 |
| 可回收性 | 所有伏笔必须有明确的回收点 |

### 2.2 伏指注入

**功能描述**：在生成章节规格时，根据伏笔计划注入相关指令。

**注入策略**：
```typescript
interface ForeshadowingInstruction {
  foreshadowingId: string;
  action: 'plant' | 'hint' | 'resolve';
  priority: 'high' | 'medium' | 'low';
  description: string;
  constraints?: string[];
}
```

**指令类型**：
| 类型 | 触发时机 | 示例 |
|------|----------|------|
| plant | 计划埋设章节 | "埋下主角身世线索" |
| hint | 中间章节 | "暗示主角父亲可能还活着" |
| resolve | 计划回收章节 | "揭晓主角父亲是某某" |

### 2.3 状态追踪

**状态机**：
```
pending → planted → hinted → resolved
          ↓                      ↓
       expired               abandoned
```

**状态说明**：
| 状态 | 说明 |
|------|------|
| pending | 计划中，未开始执行 |
| planted | 已埋设，等待后续 |
| hinted | 已给出提示 |
| resolved | 已回收完成 |
| expired | 超过计划章节未处理 |
| abandoned | 主动放弃（需记录原因） |

---

## 3. 约束条件

| 约束 | 描述 |
|------|------|
| 回收一致性 | 回收时不能与原设定矛盾 |
| 时序约束 | 不能在埋设前回收 |
| 数量控制 | 单章伏笔不超过3个（避免混乱）|
| 追溯完整性 | 所有伏笔必须有ID溯源 |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 计划章节已过 | 标记为 expired，触发警告 |
| 伏笔冲突 | 记录冲突，建议调整计划 |
| 强制跳过 | 允许手动跳过，需记录原因 |
| 回收失败 | 标记为 failed，进入人工队列 |
