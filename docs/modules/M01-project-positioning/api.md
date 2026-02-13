# M01 API 设计

## 1.1 公开接口

### 方法列表

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| `generateConfig` | 生成项目配置 | `UserPreferences` | `ProjectConfig` |
| `validateConstraints` | 验证约束条件 | `ContentToCheck` | `ValidationResult` |
| `updateConfig` | 更新项目配置 | `ConfigUpdate` | `ProjectConfig` |
| `getConstraints` | 获取约束清单 | - | `RestrictionConfig` |

### 详细定义

#### generateConfig

生成完整的项目配置，包含题材、受众、篇幅、约束、风格等所有信息。

```typescript
async generateConfig(preferences: UserPreferences): Promise<ProjectConfig> {
  // 1. 验证输入
  this.validateInput(preferences);

  // 2. 填充默认值
  const config = await this.fillDefaults(preferences);

  // 3. 调整参数
  this.adjustParameters(config);

  // 4. 生成配置ID
  config.id = this.generateId();
  config.created_at = new Date();

  return config;
}
```

**参数说明**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| preferences | `UserPreferences` | 否 | 用户偏好，为空时使用默认值 |

**返回值说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | `string` | 配置唯一标识 |
| genre | `string` | 题材类型 |
| target_audience | `AudienceProfile` | 目标受众画像 |
| scale | `ScaleConfig` | 篇幅配置 |
| restrictions | `RestrictionConfig` | 约束配置 |
| style | `StyleConfig` | 风格配置 |
| created_at | `Date` | 创建时间 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| `InvalidGenreError` | 无效的题材类型 | 抛出异常，提示有效选项 |
| `InvalidAudienceError` | 无效的受众配置 | 抛出异常，提示有效选项 |

---

#### validateConstraints

验证内容是否符合预设的约束条件。

```typescript
async validateConstraints(content: ContentToCheck): Promise<ValidationResult> {
  // 1. 检查政治敏感内容
  const political = await this.checkPolitical(content);

  // 2. 检查宗教争议内容
  const religious = await this.checkReligious(content);

  // 3. 检查暴力内容
  const violent = await this.checkViolent(content);

  // 4. 检查风格一致性
  const style = await this.checkStyle(content);

  // 5. 汇总结果
  return this.buildResult({ political, religious, violent, style });
}
```

**参数说明**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| content | `ContentToCheck` | 是 | 待检查的内容 |

**返回值说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| valid | `boolean` | 是否通过验证 |
| violations | `Violation[]` | 违规列表 |
| suggestions | `string[]` | 修改建议 |

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| `config.generated` | 配置生成完成 | `{ configId: string }` |
| `config.updated` | 配置更新完成 | `{ configId: string, changes: string[] }` |
| `constraint.violation` | 检测到违规 | `{ contentId: string, violations: Violation[] }` |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| `genre.changed` | 题材变更 | 重新计算默认配置 |
| `audience.changed` | 受众变更 | 调整风格参数 |

---

## 1.3 调用示例

```typescript
// 示例1：生成项目配置
const engine = new ProjectPositioningEngine();
const config = await engine.generateConfig({
  genre: '玄幻',
  targetAudience: {
    age_range: '18-35',
    gender: 'male'
  },
  scale: {
    total_chapters: 2000,
    words_per_chapter: 3000
  }
});

console.log(config);
// {
//   id: "cfg_xxx",
//   genre: "玄幻",
//   target_audience: { age_range: "18-35", gender: "male", ... },
//   scale: { total_chapters: 2000, words_per_chapter: 3000 },
//   ...
// }

// 示例2：验证约束
const result = await engine.validateConstraints({
  type: 'chapter',
  content: '这是一段示例内容...'
});

console.log(result);
// {
//   valid: true,
//   violations: [],
//   suggestions: []
// }
```
