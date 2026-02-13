# M01 - 项目定位与约束定义

> **引擎ID**: `engine.project-positioning`
> **引擎类别**: `FOUNDATION`
> **依赖引擎**: 无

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

定义项目的基本属性和创作边界，为后续所有设定提供"可写/不可写"的判断标准。

### 核心能力

| 能力 | 描述 |
|------|------|
| `genre_analysis` | 题材类型分析 |
| `audience_matching` | 目标受众匹配 |
| `constraint_validation` | 约束条件验证 |

### 输入输出

```typescript
// 输入
interface UserPreferences {
  genre?: string;
  targetAudience?: {
    age_range?: string;
    gender?: string;
  };
  scale?: {
    total_chapters?: number;
    words_per_chapter?: number;
  };
}

// 输出
interface ProjectConfig {
  id: string;
  genre: string;
  target_audience: AudienceProfile;
  scale: ScaleConfig;
  restrictions: RestrictionConfig;
  style: StyleConfig;
}
```

---

## 状态

| 组件 | 状态 |
|------|------|
| 接口定义 | ⏳ 待完成 |
| 核心逻辑 | ⏳ 待完成 |
| 单元测试 | ⏳ 待完成 |
| 文档完善 | ✅ 已完成 |
