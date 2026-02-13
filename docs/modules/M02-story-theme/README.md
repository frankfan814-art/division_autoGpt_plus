# M02 - 故事母题与冲突引擎

> **引擎ID**: `engine.story-theme`
> **引擎类别**: `FOUNDATION`
> **依赖引擎**: `engine.project-positioning`

---

## 📁 本模块文档

- [概述](./overview.md) - 模块功能详解
- [API设计](./api.md) - 接口规范
- [数据模型](./data-model.md) - 数据结构定义
- [实现指南](./implementation.md) - 代码实现
- [测试计划](./tests.md) - 测试用例

---

## 快速开始

### 功能描述

定义全书的核心主题和冲突驱动力，构建故事的"灵魂"——主角为什么要行动？读者为什么要追？

### 核心能力

| 能力 | 描述 |
|------|------|
| `theme_generation` | 核心母题生成 |
| `conflict_design` | 冲突结构设计 |
| `arc_planning` | 角色弧光规划 |

### 输入输出

```typescript
// 输入
interface ThemeInput {
  project_config: ProjectConfig;
  theme_preferences?: {
    central_theme?: string;
    tone?: string;
  };
}

// 输出
interface StoryCore {
  central_theme: string;
  core_conflict: ConflictStructure;
  protagonist_arc: CharacterArc;
  final_boss: BossDefinition;
  drive_engine: ProgressionStage[];
}
```

---

## 状态

| 组件 | 状态 |
|------|------|
| 概述文档 | ✅ 已完成 |
| 数据模型 | ✅ 已完成 |
| 实现指南 | ✅ 已完成 |
| API文档 | ✅ 已完成 |
| 测试计划 | ✅ 已完成 |
