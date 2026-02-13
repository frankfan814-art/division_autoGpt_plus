# API 规范

> **版本**: 1.1.0
> **最后更新**: 2026-02-07
> **相关文档**: [PRD](../PRD.md) | [模块API](../modules/) | [技术API规范](../technical/03-API.md)

---

## 1. 通用规范

- 协议：HTTPS + JSON
- 编码：UTF-8
- 认证：API Key / JWT（Header: `Authorization: Bearer <token>`）
- 版本：/api/v1
- Content-Type：`application/json; charset=utf-8`

### 1.1 请求规范

- 幂等键：`X-Idempotency-Key` Header（POST 请求推荐携带）
- 分页参数：`page`（从1开始）、`pageSize`（默认20，最大100）
- 排序参数：`sort=field:asc|desc`
- 时间格式：ISO 8601（`2026-02-07T10:00:00Z`）

### 1.2 认证方式

| 方式 | 使用场景 | 说明 |
|------|----------|------|
| API Key | 服务间调用 / CLI | Header: `X-API-Key: <key>` |
| JWT | 前端用户会话 | Header: `Authorization: Bearer <jwt>` |

---

## 2. 通用响应结构

### 成功响应

```json
{
  "success": true,
  "data": { ... },
  "meta": {
    "requestId": "req-uuid",
    "timestamp": "2026-02-07T10:00:00Z"
  }
}
```

### 分页响应

```json
{
  "success": true,
  "data": [ ... ],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "total": 150,
    "totalPages": 8
  }
}
```

### 错误响应

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Field 'moduleId' is required",
    "details": [
      { "field": "moduleId", "issue": "required" }
    ]
  },
  "meta": {
    "requestId": "req-uuid",
    "timestamp": "2026-02-07T10:00:00Z"
  }
}
```

---

## 3. 错误码清单

| 错误码 | HTTP Status | 类型 | 说明 | 处理策略 |
|--------|-------------|------|------|----------|
| VALIDATION_ERROR | 422 | 客户端 | 输入不合法 | 直接失败，前端提示 |
| NOT_FOUND | 404 | 客户端 | 资源不存在 | 前端提示 |
| UNAUTHORIZED | 401 | 客户端 | 未认证 | 重新登录 |
| FORBIDDEN | 403 | 客户端 | 无权限 | 提示联系管理员 |
| CONFLICT | 409 | 客户端 | 资源冲突 | 刷新后重试 |
| LLM_GENERATION_ERROR | 502 | 服务端 | LLM 生成失败 | 自动重试/降级 |
| RETRIEVAL_ERROR | 502 | 服务端 | 检索失败 | 回退摘要 |
| PARSE_ERROR | 500 | 服务端 | LLM 输出解析失败 | 人工介入 |
| HARD_VALIDATION_CRITICAL | 500 | 服务端 | 规则引擎致命冲突 | 重写/人工复核 |
| TIMEOUT | 504 | 服务端 | 请求超时 | 自动重试 |
| INTERNAL_ERROR | 500 | 服务端 | 未知内部错误 | 告警+人工介入 |

---

## 4. 核心接口清单

### 4.1 项目管理

| 接口 | 方法 | 说明 | 请求体 | 响应 |
|------|------|------|--------|------|
| /api/v1/projects | POST | 创建项目 | ProjectCreateReq | Project |
| /api/v1/projects/{id} | GET | 获取项目详情 | - | Project |
| /api/v1/projects/{id} | PUT | 更新项目配置 | ProjectUpdateReq | Project |
| /api/v1/projects | GET | 项目列表（分页） | - | Project[] |

### 4.2 引擎执行

| 接口 | 方法 | 说明 | 请求体 | 响应 |
|------|------|------|--------|------|
| /api/v1/engines/{engineId}/execute | POST | 触发引擎执行 | EngineExecuteReq | EngineTask |
| /api/v1/tasks/{taskId} | GET | 查询任务状态 | - | TaskStatus |
| /api/v1/tasks/{taskId}/logs | GET | 获取任务日志 | - | LogEvent[] |
| /api/v1/tasks/{taskId}/retry | POST | 重试任务 | - | TaskStatus |
| /api/v1/tasks/{taskId}/cancel | POST | 取消任务 | - | TaskStatus |

### 4.3 章节生成与审核

| 接口 | 方法 | 说明 | 请求体 | 响应 |
|------|------|------|--------|------|
| /api/v1/projects/{id}/generate | POST | 生成章节 | GenerateReq | ChapterTask |
| /api/v1/projects/{id}/chapters | GET | 章节列表 | - | Chapter[] |
| /api/v1/projects/{id}/chapters/{num} | GET | 获取章节详情 | - | ChapterDetail |
| /api/v1/projects/{id}/chapters/{num} | PUT | 人工修改章节 | ChapterUpdateReq | Chapter |
| /api/v1/projects/{id}/review | POST | 触发审核 | ReviewReq | QualityReport |

### 4.4 大纲与结构

| 接口 | 方法 | 说明 | 请求体 | 响应 |
|------|------|------|--------|------|
| /api/v1/projects/{id}/outline | GET | 获取整体大纲 | - | OverallOutline |
| /api/v1/projects/{id}/volume-plan | GET | 获取分卷结构 | - | VolumePlan |
| /api/v1/projects/{id}/timeline | GET | 获取时间轴 | - | MasterTimeline |

### 4.5 反馈与报告

| 接口 | 方法 | 说明 | 请求体 | 响应 |
|------|------|------|--------|------|
| /api/v1/projects/{id}/feedback | POST | 提交读者反馈 | FeedbackReq | Feedback |
| /api/v1/projects/{id}/reports/export | POST | 导出质量报告 | ExportReq | ExportJob |
| /api/v1/projects/{id}/reports/{jobId} | GET | 查询导出状态 | - | ExportJob |

### 4.6 系统运维

| 接口 | 方法 | 说明 | 请求体 | 响应 |
|------|------|------|--------|------|
| /api/v1/metrics | GET | 系统指标 | - | MetricSnapshot |
| /api/v1/health | GET | 健康检查 | - | HealthStatus |
| /api/v1/queue | GET | 队列状态 | - | QueueStatus |

---

## 5. 幂等性与重试

- **幂等键**：`taskId` + `engineId`，重复请求返回已有结果
- **重试上限**：默认 3 次
- **退避策略**：指数退避（1s, 2s, 4s）
- **不可重试**：critical 级一致性冲突、参数校验失败

---

## 6. 速率限制

| 接口类型 | 限制 | 窗口 |
|----------|------|------|
| 章节生成 | 10 次/分钟 | 滑动窗口 |
| 常规查询 | 100 次/分钟 | 滑动窗口 |
| 导出 | 5 次/分钟 | 滑动窗口 |

超过限制返回 `429 Too Many Requests`。

---

## 7. 模块接口索引

> 各模块详细接口定义（含请求/响应 Schema、示例）请参见对应 api.md：

| 模块 | API 文档 |
|------|----------|
| M01 项目定位 | [docs/modules/M01-project-positioning/api.md](../modules/M01-project-positioning/api.md) |
| M02 故事母题 | [docs/modules/M02-story-theme/api.md](../modules/M02-story-theme/api.md) |
| M03 世界规则 | [docs/modules/M03-world-rules/api.md](../modules/M03-world-rules/api.md) |
| M04 修炼体系 | [docs/modules/M04-cultivation-system/api.md](../modules/M04-cultivation-system/api.md) |
| M05 金手指 | [docs/modules/M05-golden-finger/api.md](../modules/M05-golden-finger/api.md) |
| M06 功法法宝 | [docs/modules/M06-artifacts/api.md](../modules/M06-artifacts/api.md) |
| M07 势力结构 | [docs/modules/M07-faction/api.md](../modules/M07-faction/api.md) |
| M08 时间轴 | [docs/modules/M08-timeline/api.md](../modules/M08-timeline/api.md) |
| M09 分卷 | [docs/modules/M09-volume-structure/api.md](../modules/M09-volume-structure/api.md) |
| M09a 整体大纲 | [docs/modules/M09a-overall-outline/api.md](../modules/M09a-overall-outline/api.md) |
| M10 人物状态 | [docs/modules/M10-character-state/api.md](../modules/M10-character-state/api.md) |
| M11 伏笔系统 | [docs/modules/M11-foreshadowing/api.md](../modules/M11-foreshadowing/api.md) |
| M12 章节规格 | [docs/modules/M12-chapter-spec/api.md](../modules/M12-chapter-spec/api.md) |
| M13 章节生成 | [docs/modules/M13-chapter-generation/api.md](../modules/M13-chapter-generation/api.md) |
| M14 质量审核 | [docs/modules/M14-quality-review/api.md](../modules/M14-quality-review/api.md) |
| M15 CLI 工具 | [docs/modules/M15-cli-tool/api.md](../modules/M15-cli-tool/api.md) |
