# M09: 分卷结构生成器 - 功能概述

## 1.1 模块职责

分卷结构生成器（Volume Structure Planner）负责将2000章的小说划分为多个分卷，每卷具有：

- **分卷划分**：基于时间轴的事件密度和节奏划分分卷
- **主题定义**：为每卷定义核心主题和主要冲突
- **高潮设计**：设计每卷的高潮事件和结局事件
- **章节数分配**：合理分配各卷的章节数量
- **卷间过渡**：设计分卷间的过渡钩子，确保读者追更动力

---

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 | 优先级 |
|--------|----------|------|--------|
| C01 | 分卷划分 | 将时间轴划分为多个分卷 | P0 |
| C02 | 主题定义 | 为每卷定义核心主题 | P0 |
| C03 | 高潮设计 | 设计每卷的高潮事件 | P0 |
| C04 | 章节数分配 | 为每卷分配章节数量 | P0 |
| C05 | 卷间过渡 | 设计分卷间的过渡钩子 | P1 |
| C06 | 角色弧光 | 规划角色在每卷的成长弧线 | P1 |

---

## 1.3 业务价值

### 为什么需要分卷结构生成器？

1. **商业化连载**：网络小说通常按卷发布，需要自然的连载断点
2. **读者留存**：每卷结尾设置钩子，保持读者追更动力
3. **结构完整性**：每卷具有独立完整性和连续性
4. **节奏控制**：通过分卷控制剧情节奏，避免疲劳
5. **付费转化**：在关键节点设置付费墙

### 输出价值

| 产出物 | 价值 |
|--------|------|
| VolumePlan | 完整的分卷结构规划 |
| 每卷约10-15卷 | 每卷约150-200章 |
| 主题与冲突 | 每卷有独立主题 |
| 卷间钩子 | 悬念/预告保持读者追更 |

---

## 2. 功能详解

### 2.1 分卷划分

**功能描述**：基于时间轴的事件密度和节奏划分分卷。

**输入契约**：
```typescript
interface VolumePlanInput {
  projectId: string;
  masterTimeline: MasterTimeline;    // M08生成的时间轴
  storyCore: StoryCore;             // 故事核心
  totalChapters: number;            // 总章节数
  preferredVolumes?: number;        // 期望卷数（可选）
}
```

**输出契约**：
```typescript
interface VolumePlan {
  projectId: string;
  volumes: Volume[];                 // 分卷列表
  transitions: VolumeTransition[];  // 卷间过渡
  metadata: VolumePlanMetadata;     // 元数据
  version: number;
  createdAt: string;
  updatedAt: string;
}

interface VolumePlanMetadata {
  totalVolumes: number;             // 总卷数
  totalChapters: number;            // 总章节数
  avgChaptersPerVolume: number;     // 平均章节数
  balanceScore: number;             // 平衡度评分（0-1）
}
```

**分卷类型**：

| 类型 | 章节数 | 说明 | 占比 |
|------|--------|------|------|
| 短卷 | 50-80章 | 快速过渡卷 | ~10% |
| 标准卷 | 100-150章 | 常规篇幅 | ~60% |
| 长卷 | 150-200章 | 重要篇章 | ~30% |

**划分策略**：

```
┌─────────────────────────────────────────────────────────────┐
│                    分卷划分策略                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  策略1: 基于境界划分                                        │
│  └─ 每个境界对应1-2卷                                        │
│                                                             │
│  策略2: 基于事件密度划分                                      │
│  └─ 事件密集区划分为独立卷                                    │
│                                                             │
│  策略3: 基于剧情阶段划分                                      │
│  └─ 崛起→探索→冲突→揭秘→终局                                 │
│                                                             │
│  策略4: 基于商业节点划分                                      │
│  └─ 在付费转化点设置卷边界                                    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

### 2.2 主题设计

**主题模板**：

| 主题 | 适用阶段 | 核心冲突 | 典型事件 |
|------|----------|----------|----------|
| 崛起篇 | 开局 | 从弱小到崛起 | 拜入宗门、初露锋芒 |
| 探索篇 | 发展 | 探索世界、建立势力 | 游历四方、结识盟友 |
| 冲突篇 | 中期 | 与主要敌人冲突 | 宗门战争、复仇追杀 |
| 揭秘篇 | 后期 | 揭开世界真相 | 发现上古秘辛、身世揭秘 |
| 终局篇 | 结局 | 最终决战与结局 | 决战BOSS、建立新秩序 |

**主题生成流程**：

```python
def generate_volume_theme(
    volume: Volume,
    timeline_events: List[TimelineEvent],
    story_core: StoryCore
) -> VolumeTheme:
    # 1. 分析本卷的事件类型分布
    event_types = analyze_event_types(timeline_events)

    # 2. 识别本卷的核心冲突
    main_conflict = identify_main_conflict(timeline_events, story_core)

    # 3. 确定主角的成长阶段
    growth_stage = identify_growth_stage(timeline_events)

    # 4. 匹配主题模板
    theme_template = match_theme_template(event_types, main_conflict, growth_stage)

    # 5. 生成主题描述
    theme_description = generate_theme_description(theme_template, main_conflict)

    return VolumeTheme(
        name=theme_template.name,
        mainConflict=main_conflict,
        description=theme_description,
        growthStage=growth_stage
    )
```

---

### 2.3 高潮设计

**高潮类型**：

| 类型 | 描述 | 发生位置 | 示例 |
|------|------|----------|------|
| 境界高潮 | 主角境界突破 | 本卷末段 | 突破金丹 |
| 战斗高潮 | 重要战斗对决 | 本卷中后段 | 击败宿敌 |
| 剧情高潮 | 剧情重大转折 | 本卷末段 | 发现身世真相 |
| 情感高潮 | 情感关系突破 | 本卷任意位置 | 与红颜定情 |

**高潮设计规则**：

```python
def design_volume_climax(
    volume: Volume,
    timeline_events: List[TimelineEvent]
) -> ClimaxDesign:
    # 1. 识别本卷的关键事件
    critical_events = [e for e in timeline_events if e.importance == "critical"]

    # 2. 选择最关键的事件作为高潮
    climax_event = select_climax_event(critical_events, volume)

    # 3. 设计高潮铺垫（前30%章节）
    foreshadowing_events = design_foreshadowing(climax_event, volume)

    # 4. 设计高潮爆发（后20%章节）
    buildup_events = design_buildup(climax_event, volume)

    # 5. 设计高潮后续（最后10%章节）
    aftermath_events = design_aftermath(climax_event, volume)

    return ClimaxDesign(
        climaxEvent=climax_event,
        foreshadowingEvents=foreshadowing_events,
        buildupEvents=buildup_events,
        aftermathEvents=aftermath_events
    )
```

---

### 2.4 卷间过渡

**过渡类型**：

| 类型 | 描述 | 示例 | 追更效果 |
|------|------|------|----------|
| cliffhanger | 悬念结尾 | 主角陷入绝境，生死未卜 | ★★★★★ |
| conclusion | 完整结局 | 本卷故事完整结束，留下开放性 | ★★★ |
| teaser | 下卷预告 | 暗示下卷内容，埋下伏笔 | ★★★★ |

**过渡钩子示例**：

```typescript
// 悬念型结尾
const cliffhangerHook = {
  content: "就在林凡即将突破金丹的关键时刻，一道恐怖的气息突然降临...",
  impact: "high",
  expectedResolution: "下一卷开章"
};

// 预告型结尾
const teaserHook = {
  content: "青云宗的覆灭只是开始，更大的风暴即将来临...",
  impact: "medium",
  expectedResolution: "下卷中段"
};
```

---

### 2.5 角色弧光

**弧光类型**：

| 类型 | 描述 | 示例 |
|------|------|------|
| 成长弧 | 角色能力/地位提升 | 凡人→金丹修士 |
| 关系弧 | 角色关系变化 | 陌生人→挚友 |
| 揭秘弧 | 角色秘密揭露 | 身份、过去揭露 |
| 转变弧 | 角色信念/立场转变 | 正道→魔道 |

---

## 3. 约束条件

| 约束 | 描述 | 处理方式 |
|------|------|----------|
| 分卷平衡 | 各卷篇幅相差不超过30% | 自动调整卷边界 |
| 范围连续 | 相邻分卷章节范围连续 | 验证并拒绝不连续划分 |
| 范围无重叠 | 分卷范围无重叠 | 验证并自动调整 |
| 主题一致 | 分卷主题需与时间轴一致 | 验证事件-主题匹配 |
| 高潮完整 | 每卷必须有明确的高潮事件 | 拒绝无高潮的划分 |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 分卷不均 | 重新划分卷边界，或合并小卷 |
| 过渡生硬 | 调整卷间钩子类型或内容 |
| 主题偏离 | 重新定义分卷主题，匹配事件 |
| 章节数不合理 | 合并小卷或拆分大卷 |
| 高潮缺失 | 从关键事件中选取高潮 |
| 卷数过多 | 合并相近主题的分卷 |
| 卷数过少 | 拆分重要分卷 |

---

## 5. 输入输出契约

| 项目 | 值 |
|------|-----|
| **输入** | `MasterTimeline`, `StoryCore`, `totalChapters` |
| **输出** | `VolumePlan` |
| **触发时机** | M08 完成后，M10 之前 |
| **依赖模块** | M02, M08 |
| **被依赖模块** | M10, M11, M12, M13 |

---

## 6. 验收标准

| 标准 | 描述 | 验收方式 |
|------|------|----------|
| 分卷完整性 | 每卷有明确的主题和完整性 | 检查每卷主题、高潮、结局 |
| 篇幅平衡 | 各卷章节数相差不超过30% | 计算平衡度评分 |
| 过渡平滑 | 卷间过渡自然流畅 | 评估过渡钩子质量 |
| 覆盖完整 | 分卷覆盖全书2000章 | 验证范围连续无遗漏 |
| 高潮设置 | 每卷有明确的高潮事件 | 检查高潮事件类型和位置 |
| 商业价值 | 卷间钩子具有追更吸引力 | 评估钩子类型和强度 |

---

## 7. 与其他模块的关系

```mermaid
graph TD
    M08[M08-时间轴生成] -->|提供:时间轴| M09
    M02[M02-故事核心] -->|提供:故事设定| M09
    M09 -->|输出:分卷结构| M10[M10-人物状态]
    M09 -->|输出:分卷计划| M11[M11-伏笔系统]
    M09 -->|输出:卷框架| M12[M12-章节规格]
    M09 -->|输出:角色弧光| M13[M13-章节生成]

    style M09 fill:#f9f,stroke:#333,stroke-width:4px
```

---

## 8. 数据流示例

**分卷规划数据流**：

```
MasterTimeline {
  events: [...], // 300个事件
  milestones: [...]
}
+
StoryCore {
  mainConflict: "主角寻找失踪的父亲，揭开世界真相"
}
=
VolumePlan {
  volumes: [
    {
      volumeNumber: 1,
      name: "崛起篇",
      chapterRange: [1, 180],
      theme: "初入仙途",
      mainConflict: "从凡人到修仙者的转变",
      climaxEvent: "E-015",
      resolutionEvent: "E-020"
    },
    ...
  ],
  transitions: [
    {
      fromVolume: "1",
      toVolume: "2",
      type: "cliffhanger",
      hook: "就在突破的关键时刻..."
    }
  ]
}
```
