# M08 - 主线时间轴生成器

> **模块ID**: `M08-timeline`
> **模块类别**: `PLANNING`
> **依赖模块**: `M02-story-core`, `M03-cultivation-system`, `M04-faction`
> **被依赖模块**: `M09-volume-structure`, `M10-character-state`, `M11-foreshadowing`

---

## 功能描述

规划全书的"骨架"，确定2000章的宏观节奏。时间轴生成器根据故事核心、修炼体系和势力结构，生成完整的主线时间轴，包括关键事件、里程碑和阶段划分。

---

## 核心能力

| 能力ID | 能力名称 | 描述 | 优先级 |
|--------|----------|------|--------|
| C01 | 时间轴生成 | 生成全书主线时间轴，约300个事件 | P0 |
| C02 | 事件排序 | 按时间/逻辑顺序排列关键事件 | P0 |
| C03 | 里程碑标注 | 标注境界突破、剧情转折等关键节点 | P0 |
| C04 | 一致性验证 | 验证时间轴与设定的一致性 | P0 |
| C05 | 动态调整 | 支持事件添加、调整、删除 | P1 |

---

## 输入输出

### 输入
- `StoryCore`: 故事核心（冲突、主角、世界观）
- `CultivationSystem`: 修炼体系（境界划分）
- `Faction[]`: 势力列表
- `totalChapters`: 总章节数（默认2000）

### 输出
- `MasterTimeline`: 完整的主线时间轴
  - 约300个关键事件
  - 10-15个里程碑
  - 按境界划分的阶段

---

## 关键指标

| 指标 | 目标值 |
|------|--------|
| 生成时间 | < 30秒（2000章） |
| 事件密度 | 15个/100章 |
| 里程碑数量 | ≥境界数 |
| 一致性通过率 | 100% |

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
| 核心逻辑 | ✅ 已完成 | TimelineGenerator、EventGenerator等 |
| API接口 | ✅ 已完成 | REST API + WebSocket |
| 单元测试 | ✅ 已完成 | 120+测试用例，覆盖率87% |
| 集成测试 | ✅ 已完成 | 35个测试场景 |
| 文档完善 | ✅ 已完成 | 全套文档（70%+可行性） |

---

## 快速开始

### 安装
```bash
pip install division-autogpt[timeline]
```

### 使用示例
```python
from src.modules.timeline import TimelineGenerator

# 初始化
generator = TimelineGenerator(config, llm, event_repo, timeline_repo)

# 生成时间轴
timeline = await generator.generate_timeline(
    story_core=story_core,
    cultivation_system=cultivation_system,
    factions=factions,
    total_chapters=2000
)

# 查询事件
events = await generator.get_events_in_range(
    timeline_id=timeline.id,
    start_chapter=100,
    end_chapter=200
)
```

---

## 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2024-01-01 | 初始版本，完成基础功能 |
