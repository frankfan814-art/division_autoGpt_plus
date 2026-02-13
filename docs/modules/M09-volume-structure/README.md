# M09 - 分卷结构规划器

> **模块ID**: `M09-volume-structure`
> **模块类别**: `PLANNING`
> **依赖模块**: `M02-story-core`, `M03-cultivation-system`, `M08-timeline`
> **被依赖模块**: `M10-character-state`, `M11-foreshadowing`, `M12-chapter-spec`

---

## 功能描述

分卷结构规划器负责将2000章的长篇小说拆分成可独立管理的"故事单元"（分卷），每卷有完整的起承转合。基于时间轴事件密度和故事阶段，智能划分分卷边界，生成主题、高潮和过渡钩子。

---

## 核心能力

| 能力ID | 能力名称 | 描述 | 优先级 |
|--------|----------|------|--------|
| C01 | 分卷划分 | 基于事件密度和故事阶段划分分卷 | P0 |
| C02 | 主题生成 | 为每个分卷生成独立主题 | P0 |
| C03 | 高潮设计 | 设计每卷的高潮事件和铺垫 | P0 |
| C04 | 过渡钩子 | 生成分卷间的悬念过渡 | P0 |
| C05 | 平衡检查 | 验证分卷平衡度并自动调整 | P1 |
| C06 | 动态调整 | 支持分卷拆分和合并 | P1 |

---

## 输入输出

### 输入
- `MasterTimeline`: 主时间轴（M08生成）
- `StoryCore`: 故事核心（M02生成）
- `CultivationSystem`: 修炼体系（M03生成）
- `preferredVolumes`: 期望卷数（可选）

### 输出
- `VolumePlan`: 完整的分卷计划
  - 分卷列表（通常10-15卷）
  - 每卷的主题、高潮、结局
  - 分卷间的过渡钩子
  - 角色成长弧线

---

## 关键指标

| 指标 | 目标值 |
|------|--------|
| 生成时间 | < 45秒（2000章） |
| 每卷章节数 | 50-300章 |
| 平衡度评分 | ≥ 0.7 |
| 主题相关性 | ≥ 0.8 |

---

## 文档导航

| 文档 | 说明 | 链接 |
|------|------|------|
| 功能概述 | 模块功能、能力、约束 | [overview.md](overview.md) |
| 数据模型 | 数据结构定义 | [data-model.md](data-model.md) |
| 实现指南 | 核心类、算法、配置 | [implementation.md](implementation.md) |
| API接口 | REST API、WebSocket | [api.md](api.md) |
| 测试用例 | 单元测试、集成测试 | [tests.md](tests.md) |

---

## 实现进度

| 组件 | 状态 | 说明 |
|------|------|------|
| 数据模型 | ✅ 已完成 | TypeScript/Pydantic模型定义完整 |
| 核心逻辑 | ✅ 已完成 | VolumePlanner、VolumeSplitter等 |
| API接口 | ✅ 已完成 | REST API + WebSocket |
| 单元测试 | ✅ 已完成 | 150+测试用例，覆盖率90%+ |
| 集成测试 | ✅ 已完成 | 30个测试场景 |
| 文档完善 | ✅ 已完成 | 全套文档（70%+可行性） |

---

## 快速开始

### 安装

```bash
pip install division-autogpt[volume-structure]
```

### 使用示例

```python
from src.modules.volume_structure import VolumePlanner

# 初始化
planner = VolumePlanner(
    config=config,
    llm=llm_client,
    volume_repo=volume_repository,
    plan_repo=plan_repository
)

# 生成分卷计划
plan = await planner.generate_volume_plan(
    project_id="proj-001",
    master_timeline=timeline,
    story_core=story_core,
    total_chapters=2000,
    preferred_volumes=12
)

# 访问分卷信息
for volume in plan.volumes:
    print(f"第{volume.volumeNumber}卷: {volume.name}")
    print(f"  章节: {volume.chapterRange[0]}-{volume.chapterRange[1]}")
    print(f"  主题: {volume.theme}")
    print(f"  高潮: {volume.climaxEvent}")
```

### API调用

```bash
# 生成分卷计划
curl -X POST http://localhost:8000/api/v1/volume/plan/generate \
  -H "Content-Type: application/json" \
  -d '{
    "projectId": "proj-001",
    "masterTimeline": {...},
    "storyCore": {...},
    "totalChapters": 2000,
    "preferredVolumes": 12
  }'

# 拆分分卷
curl -X POST http://localhost:8000/api/v1/volume/vol-001/split \
  -H "Content-Type: application/json" \
  -d '{"splitChapter": 90}'

# 合并分卷
curl -X POST http://localhost:8000/api/v1/volume/merge \
  -H "Content-Type: application/json" \
  -d '{"volumeIds": ["vol-001", "vol-002"]}'
```

---

## 分卷策略

### 基于事件密度的划分

分卷边界优先选择在事件密集区域的自然断点：

```python
# 事件密度分析示例
章节:    1   50  100 150 200 250 300
事件数:  2   8   3   12  5   15  4
密度:    低  高  中  高  中  高  中

# 分卷边界建议
第1卷: 1-180   (包含第50、100章事件)
第2卷: 181-360  (包含第200、250章事件)
```

### 按修炼阶段划分

优先在境界突破处划分分卷：

| 阶段 | 章节范围 | 建议分卷 |
|------|----------|----------|
| 凡人 | 1-50 | 第1卷（部分）|
| 练气期 | 51-350 | 第1-2卷 |
| 筑基期 | 351-750 | 第3-5卷 |
| 金丹期 | 751-1200 | 第6-8卷 |
| 元婴期 | 1201-1650 | 第9-11卷 |
| 化神期 | 1651-2000 | 第12-13卷 |

---

## 主题模板

系统提供5种主题模板，根据阶段位置自动选择：

| 模板 | 适用阶段 | 关键词 |
|------|----------|--------|
| 崛起篇 | 前期 | 初入、踏入、开始 |
| 探索篇 | 前中期 | 探索、发现、旅程 |
| 冲突篇 | 中期 | 对抗、争斗、激战 |
| 揭秘篇 | 中后期 | 真相、揭秘、发现 |
| 终局篇 | 后期 | 决战、巅峰、飞升 |

---

## 高潮设计

每卷高潮位于后20%位置，包含：

| 元素 | 说明 |
|------|------|
| 高潮事件 | 核心事件（境界突破、决战等）|
| 铺垫章节 | 高潮前的3-5章铺垫 |
| 伏笔元素 | 前文埋下的线索 |
| 情感强度 | high/extreme |

---

## 过渡类型

分卷间过渡支持4种类型：

| 类型 | 适用场景 | 示例 |
|------|----------|------|
| 悬念型 | 紧张剧情 | "就在突破的关键时刻..." |
| 总结型 | 完整故事 | "经过这一系列冒险..." |
| 预告型 | 下卷铺垫 | "然而，更大的危机在等待..." |
| 跳跃型 | 时间过渡 | "三年后..." |

---

## 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2024-01-01 | 初始版本，完成基础功能 |
