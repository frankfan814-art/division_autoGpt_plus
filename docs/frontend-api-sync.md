# 前端 API Client 同步指南

本文档描述了后端 API 的最新变更，前端需要进行相应的同步更新。

## 最后更新

2026-02-08

---

## 1. 新增 API 端点

### 1.1 任务管理接口 (`/api/v1/tasks`)

新增完整的任务管理功能，前端可使用以下接口：

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/tasks/{task_id}` | 查询任务状态 |
| POST | `/api/v1/tasks/{task_id}/retry` | 重试失败任务 |
| POST | `/api/v1/tasks/{task_id}/cancel` | 取消任务 |
| GET | `/api/v1/tasks/{task_id}/logs` | 获取任务日志 |
| GET | `/api/v1/tasks` | 获取任务列表（分页） |

**响应格式（ApiResponse）：**
```typescript
interface TaskDetail {
  taskId: string;
  projectId: string;
  engineId: string;
  status: 'pending' | 'running' | 'success' | 'error';
  input: Record<string, any>;
  output: Record<string, any> | null;
  errorMessage: string | null;
  llmModel: string;
  promptTokens: number;
  completionTokens: number;
  totalTokens: number;
  durationMs: number | null;
  createdAt: string;
  updatedAt: string;
}
```

**前端实现建议：**
```typescript
// frontend/lib/api/tasks.ts（新增文件）
export async function getTask(taskId: string): Promise<ApiResponse<TaskDetail>> {
  return client.get(`/tasks/${taskId}`);
}

export async function retryTask(taskId: string): Promise<ApiResponse<{taskId: string}>> {
  return client.post(`/tasks/${taskId}/retry`);
}

export async function cancelTask(taskId: string): Promise<ApiResponse<{taskId: string}>> {
  return client.post(`/tasks/${taskId}/cancel`);
}

export async function getTaskLogs(taskId: string): Promise<ApiResponse<{logs: string[]}>> {
  return client.get(`/tasks/${taskId}/logs`);
}

export async function listTasks(params: {
  projectId: string;
  page?: number;
  pageSize?: number;
}): Promise<PaginatedResponse<TaskDetail>> {
  return client.get('/tasks', { params });
}
```

### 1.2 队列状态接口 (`/api/v1/queue`)

获取系统队列状态信息。

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/queue` | 获取队列状态 |

**响应格式：**
```typescript
interface QueueStatus {
  totalTasks: number;
  pendingTasks: number;
  runningTasks: number;
  completedTasks: number;
  failedTasks: number;
  avgWaitTimeMs: number;
}
```

### 1.3 系统级指标接口 (`/api/v1/metrics`)

获取系统整体指标（之前仅有项目级指标）。

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/metrics` | 获取系统级指标 |

**响应格式：**
```typescript
interface SystemMetrics {
  totalProjects: number;
  totalChapters: number;
  totalEngines: number;
  totalTasks: number;
  avgLatencyMs: number;
  avgTokensPerChapter: number;
  totalTokens: number;
  estimatedCost: number;
}
```

### 1.4 健康检查兼容路由 (`/api/v1/health`)

新增 API v1 路径的健康检查端点（兼容原 `/health`）。

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/health` | 健康检查 |

### 1.5 章节生成统一入口 (`/api/v1/projects/{id}/generate`)

符合 SRS 规范的章节生成入口。

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | `/api/v1/projects/{project_id}/generate` | 生成章节 |

**请求格式：**
```typescript
interface ChapterGenerationRequest {
  chapterNumber?: number;
  targetWordCount?: number;
  plotRequirements?: string[];
  modelConfig?: {
    model?: string;
    temperature?: number;
    maxTokens?: number;
  };
}
```

### 1.6 章节列表路径 (`/api/v1/projects/{id}/chapters`)

符合 SRS 规范的章节列表路径（原路径仍保留）。

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/projects/{project_id}/chapters` | 获取项目章节列表 |

### 1.7 SSE 流式生成接口

新增 Server-Sent Events 流式生成接口，用于实时推送进度。

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | `/api/v1/engines/{engine_id}/stream` | 流式执行引擎 |
| GET | `/api/v1/projects/{project_id}/engines/{engine_id}/stream` | 流式执行引擎（项目路由） |

**SSE 事件格式：**
```typescript
interface SSEEvent {
  event: 'start' | 'progress' | 'complete' | 'error';
  data: any;
}

// start 事件数据
interface StartData {
  taskId: string;
  engineId: string;
}

// progress 事件数据
interface ProgressData {
  stage: string;
  progress: number;
  message?: string;
}

// complete 事件数据
interface CompleteData {
  taskId: string;
  status: 'success' | 'error';
  output?: any;
  progress: 100;
}
```

**前端实现示例：**
```typescript
export function streamEngine(
  engineId: string,
  projectId: string,
  onProgress: (data: ProgressData) => void,
  onComplete: (data: CompleteData) => void,
  onError: (error: Error) => void
): EventSource {
  const url = `/engines/${engineId}/stream?projectId=${projectId}`;
  const eventSource = new EventSource(url);

  eventSource.addEventListener('start', (e) => {
    const data = JSON.parse(e.data);
    console.log('Task started:', data);
  });

  eventSource.addEventListener('progress', (e) => {
    const data = JSON.parse(e.data) as ProgressData;
    onProgress(data);
  });

  eventSource.addEventListener('complete', (e) => {
    const data = JSON.parse(e.data) as CompleteData;
    onComplete(data);
    eventSource.close();
  });

  eventSource.addEventListener('error', (e) => {
    onError(new Error('Stream error'));
    eventSource.close();
  });

  return eventSource;
}
```

---

## 2. 响应格式统一

### 2.1 ApiResponse 统一格式

所有 API 响应现在统一使用 `ApiResponse` 包装：

```typescript
interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  requestId?: string;
}
```

**前端需要更新的位置：**
1. `frontend/lib/api/projects.ts` - 项目创建响应
2. 所有 API 调用的类型定义

**示例修复（原代码问题）：**
```typescript
// 原代码（假设返回 ProjectSummary）
const response = await createProject(data);
const message = response.message; // ❌ 错误：ApiResponse 格式

// 修复后
const response = await createProject(data);
const message = response.message; // ✅ 正确：直接访问 ApiResponse 字段
const project = response.data;     // ✅ 实际数据在 data 字段
```

### 2.2 camelCase 字段转换

后端已启用 camelCase 别名生成器，API 响应字段自动转换为 camelCase：

**示例：**
| 后端字段 (snake_case) | 前端接收 (camelCase) |
|----------------------|---------------------|
| project_id | projectId |
| chapter_number | chapterNumber |
| target_chapters | targetChapters |
| last_latency_ms | lastLatencyMs |

**前端无需手动转换**，直接使用 camelCase 字段名。

---

## 3. 模型字段变更

### 3.1 Chapter 模型新增字段

```typescript
interface Chapter {
  // ... 原有字段
  rewriteCount: number;        // 当前重写次数
  specId?: string;             // 关联 M12 章节规格
  traceId?: string;            // 关联最新的引擎执行追踪
  metadata?: Record<string, any>;  // 扩展元数据
  qualityScore?: number;       // 最新质量评分
  qualityPassed?: boolean;     // 是否通过质量检查
  needsManualReview?: boolean; // 是否需要人工复核
}
```

### 3.2 Fact 模型新增字段

```typescript
interface Fact {
  // ... 原有字段
  importance: number;          // 重要性权重（默认 1.0）
  supersededBy?: string;       // 被哪个事实取代
  supersededAt?: string;       // 被取代的时间戳
  contentHash?: string;        // 内容哈希（用于去重和合并）
  embedding?: number[];        // 向量嵌入（用于语义检索）
  confidence?: number;         // 置信度（0-1）
  sourceType?: string;         // 来源类型
  decayFactor?: number;        // 衰减因子
  lastAccessedAt?: string;     // 最后访问时间
  accessCount: number;         // 访问次数
  relatedFacts?: string[];     // 相关事实 ID 列表
}
```

### 3.3 EngineTrace 模型新增字段

```typescript
interface EngineTrace {
  // ... 原有字段
  // Prompt 三层结构（支持 Prompt 调试面板）
  promptSystem?: string;       // System 层
  promptContext?: string;      // Context 层
  promptTask?: string;         // Task 层
  fullMessages?: any[];        // 完整消息列表
  templateName?: string;       // 使用的模板名称
  modelConfig?: Record<string, any>;  // 模型配置
  // 重写循环相关
  rewriteCount: number;        // 当前重写次数
  parentTraceId?: string;      // 父追踪 ID（用于重写链）
}
```

### 3.4 QualityReport 模型统一

质量报告模型已统一，整合了原 `quality.py` 和 `quality_report.py` 的字段：

```typescript
interface QualityReport {
  id: string;
  projectId: string;
  chapterId: string;
  chapterNumber: number;
  // 评分字段
  overallScore: number;
  dimensionScores: Record<string, number>;
  // 质量检查结果
  consistencyCheck?: Record<string, any>;
  issues?: Array<{
    type: string;
    severity: string;
    description: string;
    location?: string;
    suggestion?: string;
  }>;
  violatedRules?: Array<any>;
  suggestions?: string[];
  // 审核决策
  isPassed: boolean;
  needsRewrite: boolean;
  decision?: string;
  rewriteCount?: number;
  // 引擎执行信息
  traceId?: string;
  model?: string;
  durationMs?: number;
  // 版本控制
  version: number;
  // 人工审批流程字段
  approvalStatus?: 'approved' | 'rejected' | 'pending';
  approvedBy?: string;
  approvedAt?: string;
  approvalNotes?: string;
  rejectedBy?: string;
  rejectedAt?: string;
  rejectionReason?: string;
  createdAt: string;
  updatedAt: string;
}
```

---

## 4. 质量审核接口统一

原有的 `/quality/*` 和 `/quality-review/*` 两套接口现在使用统一的数据模型。

**建议前端统一使用 `/quality/*` 接口**，`/quality-review/*` 保留用于人工审批流程。

### 推荐接口映射

| 功能 | 推荐接口 | 原接口 |
|------|----------|--------|
| 获取质量报告列表 | `GET /quality/projects/{id}/reports` | - |
| 获取报告详情 | `GET /quality/reports/{id}` | `GET /quality-review/reports/{id}` |
| 创建报告 | `POST /quality/reports` | - |
| 批准报告 | `POST /quality-review/reports/{id}/approve` | - |
| 拒绝报告 | `POST /quality-review/reports/{id}/reject` | - |
| 导出报告 | `GET /quality/reports/{id}/export` | `GET /quality-review/reports/export` |
| 获取指标 | `GET /quality/projects/{id}/metrics` | `GET /quality-review/statistics` |

---

## 5. 章节版本接口位置调整

章节版本历史接口现在统一在章节模块下：

| 推荐接口 | 原接口位置 |
|----------|-----------|
| `GET /chapters/{id}/versions` | `GET /quality/chapters/{id}/versions` |

**建议：** 前端迁移到章节模块的版本接口，质量模块的重复接口将在后续版本废弃。

---

## 6. 前端迁移清单

### 必须更新

- [ ] 更新项目创建响应处理（`projects.ts`）
- [ ] 添加任务管理接口（新增 `tasks.ts`）
- [ ] 更新章节生成路径为 `/projects/{id}/generate`
- [ ] 更新章节列表路径为 `/projects/{id}/chapters`
- [ ] 添加 SSE 流式生成支持

### 建议更新

- [ ] 使用 camelCase 字段名（后端已自动转换）
- [ ] 统一使用 `/quality/*` 接口
- [ ] 移除对章节版本质量接口的依赖
- [ ] 利用新增的 Chapter/Fact/EngineTrace 字段

### 可选优化

- [ ] 实现 SSE 实时进度显示
- [ ] 添加任务重试/取消功能
- [ ] 使用 Prompt 三层结构进行调试
- [ ] 显示章节重写次数和质量评分

---

## 7. API 类型定义文件

建议更新 `frontend/lib/api/types.ts` 以包含新的类型定义：

```typescript
// 新增类型
export interface TaskDetail { /* ... */ }
export interface QueueStatus { /* ... */ }
export interface SystemMetrics { /* ... */ }
export interface SSEEvent { /* ... */ }

// 更新现有类型
export interface Chapter { /* 添加新字段 */ }
export interface Fact { /* 添加新字段 */ }
export interface EngineTrace { /* 添加新字段 */ }
export interface QualityReport { /* 统一字段 */ }
```

---

## 8. 测试建议

更新前端测试以覆盖新的 API 端点和响应格式：

- 任务管理流程测试
- SSE 流式接收测试
- 质量审批流程测试
- 章节版本历史测试
- 统一错误处理测试

---

## 联系方式

如有疑问或需要进一步说明，请参考：
- 后端 API 文档: http://localhost:8000/docs
- OpenAPI Schema: http://localhost:8000/openapi.json
- 后端实现缺口清单: `docs/implementation-gaps.md`
