# API 设计

## 1.1 公开接口

### 方法列表

| 方法名 | 描述 | 输入 | 输出 |
|--------|------|------|------|
| generateStoryCore | 生成故事核心 | StoryCoreInput | StoryCore |
| updateStoryCore | 更新故事核心 | StoryCorePatch | StoryCore |
| getStoryCore | 获取故事核心 | projectId | StoryCore |

### 详细定义

#### generateStoryCore

```typescript
async generateStoryCore(params: StoryCoreInput): Promise<StoryCore> {
  // 生成主题、冲突、弧光、Boss、推进阶段
}
```

**参数说明**：

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| projectId | string | 是 | 项目ID |
| projectPositioning | object | 是 | 项目定位输入 |
| protagonist | object | 是 | 主角画像 |
| worldContext | object | 是 | 世界观背景 |

**返回值说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| id | string | 核心ID |
| themeSet | ThemeSet | 主题集合 |
| conflictStructure | ConflictStructure | 冲突结构 |

**异常情况**：

| 异常 | 条件 | 处理方式 |
|------|------|----------|
| ThemeConflictError | 主题不兼容 | 返回校验错误 |
| ConflictDesignError | 冲突设计失败 | 重试或降级模板 |

---

## 1.2 事件接口

### 发布事件

| 事件名 | 描述 | 负载 |
|--------|------|------|
| story.core.generated | 故事核心生成完成 | StoryCore |
| story.core.updated | 故事核心更新完成 | StoryCore |

### 订阅事件

| 事件名 | 描述 | 处理逻辑 |
|--------|------|----------|
| project.positioned | 项目定位完成 | 触发生成故事核心 |

---

## 1.3 调用示例

```typescript
const engine = new StoryThemeEngine();
const result = await engine.generateStoryCore({
  projectId,
  projectPositioning,
  protagonist,
  worldContext
});
```
