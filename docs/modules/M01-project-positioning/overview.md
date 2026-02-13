# M01 功能概述

## 1.1 模块职责

项目定位与约束定义引擎是整个系统的起点，负责定义项目的基本属性和创作边界。它为后续所有设定提供"可写/不可写"的判断标准，确保整个创作过程在明确的约束范围内进行。

## 1.2 核心能力

| 能力ID | 能力名称 | 描述 |
|--------|----------|------|
| C01-001 | 题材分析 | 分析用户选择的题材类型，生成题材特征 |
| C01-002 | 受众匹配 | 根据题材和内容匹配目标受众 |
| C01-003 | 约束验证 | 验证内容是否符合预设的约束条件 |
| C01-004 | 风格推荐 | 推荐适合的文风模板 |

## 1.3 业务价值

- **明确边界**：为后续所有创作设定提供明确的约束边界
- **降低风险**：提前定义禁区清单，避免后期内容违规
- **提高效率**：明确的受众定位和风格设定，减少后期调整成本
- **质量保证**：统一的约束标准确保作品风格一致

---

## 2. 功能详解

### 2.1 项目配置生成

**功能描述**：根据用户输入的偏好，生成完整的项目配置

**输入**：
```typescript
interface UserPreferences {
  genre?: '玄幻' | '仙侠' | '修真' | '异世界';
  targetAudience?: {
    age_range?: '13-18' | '18-35' | '35+';
    gender?: 'male' | 'female' | 'all';
    reading_habits?: string;
  };
  scale?: {
    total_chapters?: number;
    words_per_chapter?: number;
  };
  restrictions?: {
    political?: boolean;
    religious?: boolean;
    violent?: boolean;
  };
  style?: {
    tone?: string;
    darkness?: string;
    pace?: string;
  };
}
```

**输出**：
```typescript
interface ProjectConfig {
  id: string;
  name: string;
  genre: string;
  target_audience: AudienceProfile;
  scale: ScaleConfig;
  restrictions: RestrictionConfig;
  style: StyleConfig;
  created_at: Date;
}
```

**处理流程**：
1. 验证用户输入的完整性和合法性
2. 根据题材类型，填充默认配置
3. 根据目标受众，调整风格参数
4. 根据篇幅要求，计算更新节奏
5. 生成完整的项目配置对象

### 2.2 约束验证

**功能描述**：验证内容是否符合预设的约束条件

**输入**：
```typescript
interface ContentToCheck {
  type: 'chapter' | 'dialogue' | 'description';
  content: string;
}
```

**输出**：
```typescript
interface ValidationResult {
  valid: boolean;
  violations: Violation[];
  suggestions: string[];
}
```

**违规类型**：

| 违规类型 | 描述 | 严重程度 |
|----------|------|----------|
| POLITICAL | 政治敏感内容 | 严重 |
| RELIGIOUS | 宗教争议内容 | 严重 |
| VIOLENT | 过度血腥暴力 | 中等 |
| INCONSISTENT | 与约束不一致 | 轻微 |

---

## 3. 约束条件

| 约束 | 描述 | 示例 |
|------|------|------|
| 题材一致性 | 所有内容必须符合选定的题材类型 | 玄幻小说不能出现科幻元素 |
| 受众适配性 | 内容必须适合目标受众年龄段 | 18-35岁受众可包含成人内容 |
| 禁区清单 | 绝对不能触碰的内容 | 政治、宗教、过度暴力 |
| 风格统一性 | 文风必须与设定保持一致 | 爽文节奏、基调一致 |

---

## 4. 边界情况

| 场景 | 处理方式 |
|------|----------|
| 用户输入不完整 | 使用默认值填充，并提示用户 |
| 题材与受众不匹配 | 给出警告，允许用户确认 |
| 约束条件冲突 | 优先级：禁区 > 受众 > 风格 |
| 禁区内容检测 | 自动标记并拒绝，不支持人工覆盖 |
