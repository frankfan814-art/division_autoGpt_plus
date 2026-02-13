# 03 API 与接口约定

> 本文为**接口规范**，用于指导实现。各模块详细接口请参考 docs/modules/*/api.md。

---

## 1. 统一引擎接口（逻辑模型）

```
POST /engines/{engineId}/execute
```

**请求体（建议结构）**

```
{
  "taskId": "uuid",
  "engineId": "engine.chapter-generation",
  "input": { ... },
  "dependencies": ["engine.chapter-spec"],
  "retryPolicy": { "maxRetries": 3, "backoff": "exponential" },
  "traceId": "uuid"
}
```

**响应体（建议结构）**

```
{
  "success": true,
  "output": { ... },
  "errors": [],
  "metrics": { "latency_ms": 1234 }
}
```

---

## 2. 引擎输入/输出最小集合（概念级）

| 引擎 | 输入 | 输出 |
|---|---|---|
| M12 章节规格 | 分卷大纲 + 伏笔状态 | ChapterSpec |
| M13 章节生成 | ChapterSpec + 状态快照 + 事实库 | ChapterContent |
| M14 质量审核 | ChapterContent | QualityReport |
| M10 角色状态更新 | ChapterContent + QualityReport | UpdatedCharacterState |

---

## 3. 任务与事件模型

- `TaskCreated`
- `TaskCompleted`
- `TaskFailed`
- `ChapterApproved`
- `ChapterRewriteRequested`
- `ChapterManualReview`

事件模型可用于：
- 监控与日志
- 任务追踪
- 失败重试

---

## 4. 幂等性与重试策略

- **幂等键**：`taskId` + `engineId`
- **重试上限**：默认 3 次
- **退避策略**：指数退避
- **不可重试类型**：严重一致性冲突、规则引擎 critical 级别失败

---

## 5. 错误码建议

| 错误码 | 类型 | 说明 | 处理策略 |
|---|---|---|---|
| 4001 | ValidationError | 输入不合法 | 直接失败 |
| 5001 | LLMGenerationError | LLM 生成失败 | 重试/降级 |
| 5002 | RetrievalError | 检索失败 | 回退摘要 |
| 5003 | ParseError | 解析失败 | 人工介入 |
| 6001 | HardValidationCritical | 规则引擎致命冲突 | 重写/人工复核 |

---

## 6. 与模块 API 文档的映射

| 模块 | API 文档 |
|---|---|
| M01 | docs/modules/M01-project-positioning/api.md |
| M02 | docs/modules/M02-story-theme/api.md |
| M03 | docs/modules/M03-world-rules/api.md |
| M04 | docs/modules/M04-cultivation-system/api.md |
| M05 | docs/modules/M05-golden-finger/api.md |
| M06 | docs/modules/M06-artifacts/api.md |
| M07 | docs/modules/M07-faction/api.md |
| M08 | docs/modules/M08-timeline/api.md |
| M09 | docs/modules/M09-volume-structure/api.md |
| M09a | docs/modules/M09a-overall-outline/api.md |
| M10 | docs/modules/M10-character-state/api.md |
| M11 | docs/modules/M11-foreshadowing/api.md |
| M12 | docs/modules/M12-chapter-spec/api.md |
| M13 | docs/modules/M13-chapter-generation/api.md |
| M14 | docs/modules/M14-quality-review/api.md |
| M15 | docs/modules/M15-cli-tool/api.md |
