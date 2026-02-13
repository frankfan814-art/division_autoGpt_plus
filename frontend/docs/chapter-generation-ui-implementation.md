# 章节生成 UI 实现方案

## 概述

本文档提供了 AI 长篇玄幻小说创作系统章节生成功能的前端完整实现方案，包括组件设计、状态管理、API 集成和 SSE 实时进度更新。

---

## 架构设计

### 组件层次结构

```
ChaptersPage (服务器组件)
└── ChaptersPageContent (客户端组件)
    ├── ChapterListTable (章节列表)
    └── ChapterGeneratePanel (生成面板)
        ├── 单章节生成表单
        ├── ChapterGenerateProgress (进度显示)
        └── ChapterGenerateBatch (批量生成)
```

### 质量审批组件

```
QualityPage
├── QualityReportDetail (报告详情)
└── QualityApprovalPanel (审批操作)
```

---

## 核心组件

### 1. ChapterGeneratePanel

**位置**: `frontend/components/generation/ChapterGeneratePanel.tsx`

**功能**:
- 提供单章节和批量生成两种模式
- 标签切换界面
- 集成生成进度和批量任务状态

**状态**:
- `activeTab`: 当前激活的标签（single/batch）
- `chapterNumber`: 待生成的章节号
- 生成配置（最大重写次数、最低质量分数等）

**关键方法**:
```typescript
handleSingleGenerate(): 启动单章节生成
handleBatchGenerate(): 启动批量生成
```

### 2. ChapterGenerateProgress

**位置**: `frontend/components/generation/ChapterGenerateProgress.tsx`

**功能**:
- 实时显示生成进度
- 显示各个阶段（M12-M14-M10）
- 展示双轨校验结果
- 显示生成结果统计

**阶段流程**:
```
idle → validating → submitting → submitted → m12_spec →
m13_generating → m14_quality → m10_state → dual_track →
rewriting (可选) → completed
```

**关键数据**:
- `stage`: 当前阶段
- `progress`: 进度百分比 (0-100)
- `result`: 生成结果
- `dualTrackValidation`: 双轨校验结果
- `history`: 进度历史记录

### 3. ChapterGenerateBatch

**位置**: `frontend/components/generation/ChapterGenerateBatch.tsx`

**功能**:
- 配置批量生成参数
- 快速预设选项
- 高级配置（并行模式、质量阈值）
- 预计耗时计算

**配置项**:
- `startChapter`: 起始章节
- `endChapter`: 结束章节
- `maxRewrites`: 最大重写次数
- `minQualityScore`: 最低质量分数
- `parallelMode`: 并行生成模式
- `maxConcurrent`: 最大并发数

### 4. QualityApprovalPanel

**位置**: `frontend/components/quality/QualityApprovalPanel.tsx`

**功能**:
- 显示当前审批状态
- 提供批准/拒绝操作
- 审批备注和原因输入
- 显示审批历史

**审批流程**:
```
pending → approved / rejected
```

### 5. QualityReportDetail

**位置**: `frontend/components/quality/QualityReportDetail.tsx`

**功能**:
- 显示总体评分
- 各维度评分详情
- 问题列表和违规规则
- 一致性检查结果
- 改进建议

---

## 状态管理

### Zustand Store: GenerationStore

**位置**: `frontend/lib/stores/generation-store.ts`

**状态结构**:

```typescript
interface GenerationStore {
  // 单章节生成状态
  chapter: {
    chapterNumber: number | null;
    stage: GenerationStage;
    progress: number;
    message: string | null;
    result: {
      chapterId: string | null;
      wordCount: number | null;
      qualityScore: number | null;
      isPassed: boolean | null;
      rewriteCount: number | null;
      needsManualReview: boolean | null;
    } | null;
    error: GenerationError | null;
    dualTrackValidation: {
      overallPassed: boolean | null;
      coherencePassed: boolean | null;
      characterPassed: boolean | null;
      issues: Array<{
        type: string;
        severity: string;
        description: string;
      }>;
    } | null;
    history: GenerationProgress[];
    isGenerating: boolean;
    taskId: string | null;
    traceId: string | null;
  };

  // 批量生成状态
  batch: {
    isActive: boolean;
    taskId: string | null;
    status: "pending" | "running" | "completed" | "partial" | "failed" | null;
    startChapter: number | null;
    endChapter: number | null;
    totalChapters: number | null;
    completedChapters: number | null;
    progressPercentage: number;
    error: string | null;
    results: Array<{
      chapterNumber: number;
      success: boolean;
      qualityScore?: number;
      error?: string;
    }>;
    startedAt: number | null;
    completedAt: number | null;
  };
}
```

**核心操作**:
```typescript
// 单章节生成
setChapterStage(stage)
setChapterProgress(progress, message?)
setChapterResult(result)
setChapterError(error)
resetChapterGeneration()

// 批量生成
startBatchGeneration(taskId, startChapter, endChapter)
updateBatchProgress(completedChapters, progressPercentage)
setBatchStatus(status)
addBatchResult(result)
setBatchError(error)
resetBatchGeneration()
```

---

## API 客户端

### 1. Generation API

**位置**: `frontend/lib/api/generation.ts`

**接口**:
```typescript
// 单章节生成
generateChapter(projectId, request): Promise<ChapterGenerationResult>

// 批量生成
batchGenerateChapters(projectId, request): Promise<BatchGenerationResult>

// 批量任务状态
getBatchTaskStatus(taskId): Promise<BatchTaskStatus>
listBatchTasks(projectId, options): Promise<{ items, total }>

// 流水线状态
getPipelineStatus(projectId): Promise<PipelineStatus>
```

### 2. Quality Review API

**位置**: `frontend/lib/api/quality-review.ts`

**接口**:
```typescript
// 质量报告
listQualityReports(projectId, options): Promise<QualityReport[]>
getQualityReport(reportId): Promise<QualityReportDetail>

// 审批操作
approveQualityReport(reportId, request): Promise<QualityReport>
rejectQualityReport(reportId, request): Promise<QualityReport>

// 统计信息
getQualityStatistics(projectId): Promise<QualityStatistics>

// 导出
exportQualityReports(projectId, options): Promise<{ url, filename }>
```

---

## SSE 实时进度更新

### useSSEProgress Hook

**位置**: `frontend/lib/hooks/useSSEProgress.ts`

**功能**:
- 建立 SSE 连接
- 处理进度事件
- 自动重连机制
- 错误处理

**使用方式**:
```typescript
const { isConnected, connectionError, reconnect, close } = useSSEProgress({
  projectId,
  chapterNumber,
  taskId,
  enabled: true,
  onProgress: (stage, progress, message) => {
    // 处理进度更新
  },
  onComplete: (data) => {
    // 处理完成事件
  },
  onError: (error) => {
    // 处理错误
  },
});
```

**SSE 事件类型**:
```typescript
// 开始事件
event: start
data: { taskId, engineId, traceId }

// 进度事件
event: progress
data: { stage, progress, message }

// 完成事件
event: complete
data: { taskId, status, output, traceId }

// 错误事件
event: error
data: { message }
```

**重连机制**:
- 最大重试次数: 3 次
- 重试延迟: 指数退避 (1s, 2s, 3s)
- 超时时间: 5 分钟

---

## UI 交互流程

### 单章节生成流程

```
1. 用户输入章节号 → 点击"开始生成"
   ↓
2. 显示进度面板 → 建立 SSE 连接
   ↓
3. 实时显示各阶段进度
   - M12: 章节规格生成
   - M13: 章节内容生成
   - M14: 质量审核
   - M10: 人物状态更新
   - 双轨校验
   ↓
4. 显示生成结果
   - 字数、质量分数、重写次数
   - 双轨校验结果
   - 问题列表（如有）
   ↓
5. 提供后续操作
   - 查看章节
   - 查看质量报告
   - 开始新章节
```

### 批量生成流程

```
1. 用户配置生成参数
   - 选择章节范围
   - 配置质量要求
   - 选择是否并行
   ↓
2. 提交批量任务
   - 获取 taskId
   - 显示批量进度面板
   ↓
3. 实时更新进度
   - 已完成章节数
   - 进度百分比
   - 逐个显示结果
   ↓
4. 任务完成
   - 显示汇总统计
   - 成功/失败章节列表
   - 平均质量分数
```

### 质量审批流程

```
1. 打开质量报告详情
   - 查看总体评分
   - 查看各维度评分
   - 查看问题列表
   ↓
2. 决定批准或拒绝
   - 批准: 添加备注（可选）
   - 拒绝: 必须填写原因
   ↓
3. 提交审批决策
   - 更新报告状态
   - 记录审批人和时间
   ↓
4. 后续处理
   - 批准: 章节可发布
   - 拒绝: 需要重新生成或修改
```

---

## 类型定义

### 核心类型

```typescript
// 章节生成结果
interface ChapterGenerationResult {
  chapterNumber: number;
  chapterId: string;
  title?: string;
  wordCount: number;
  qualityScore: number;
  isPassed: boolean;
  needsRewrite: boolean;
  rewriteCount: number;
  needsManualReview: boolean;
  dualTrackValidation: {
    overall_passed: boolean;
    track1_coherence: { passed: boolean; issues: Issue[] };
    track2_character_consistency: { passed: boolean; issues: Issue[] };
  };
  characterStatesUpdated: boolean;
}

// 批量任务状态
interface BatchTaskStatus {
  taskId: string;
  projectId: string;
  status: "pending" | "running" | "completed" | "partial" | "failed";
  startChapter: number;
  endChapter: number;
  totalChapters: number;
  completedChapters: number;
  progressPercentage: number;
  createdAt?: string;
  updatedAt?: string;
  error?: string | null;
}

// 质量报告详情
interface QualityReportDetail {
  id: string;
  projectId: string;
  chapterId: string;
  chapterNumber: number;
  overallScore: number;
  dimensionScores: Record<string, number>;
  issues: Issue[];
  violatedRules: string[];
  suggestions: string[];
  isPassed: boolean;
  needsRewrite: boolean;
  approvalStatus: "approved" | "rejected" | "pending";
  consistencyCheck?: {
    coherence: { passed: boolean; issues: Issue[] };
    character: { passed: boolean; issues: Issue[] };
  };
  // ... 其他字段
}
```

---

## 样式规范

### 颜色系统

```css
/* 主色 */
--primary: 蓝色系

/* 状态色 */
--success: 绿色 (通过/成功)
--warning: 琥珀色 (警告/需审核)
--error: 红色 (错误/失败)
--info: 蓝色 (信息)

/* 中性色 */
--muted: 灰色 (次要信息)
```

### 组件样式

- 卡片: `surface-card rounded-2xl p-6 shadow-card`
- 按钮: `px-4 py-2 bg-primary text-white rounded-lg`
- 输入框: `px-4 py-2 border border-gray-300 rounded-lg`
- 徽章: `px-3 py-1 rounded-full text-sm`

---

## 性能优化

### 1. 状态管理优化
- 使用 Zustand 的选择器避免不必要的重渲染
- 分离单章节和批量生成的状态

### 2. SSE 连接优化
- 按需建立连接（enabled 参数）
- 自动清理连接（组件卸载时）
- 指数退避重连策略

### 3. 数据加载优化
- 服务器组件预加载数据
- 客户端组件处理交互
- 避免重复请求

---

## 错误处理

### 错误类型

```typescript
// 生成错误
interface GenerationError {
  code?: string;        // 错误码
  message: string;      // 错误信息
  details?: Record<string, unknown>; // 详细信息
}

// 网络错误
class NetworkError extends Error {
  constructor(message: string, public statusCode?: number) {
    super(message);
  }
}

// 验证错误
class ValidationError extends Error {
  constructor(message: string, public field?: string) {
    super(message);
  }
}
```

### 错误处理策略

1. **用户输入验证**: 客户端验证章节范围、配置参数
2. **API 错误处理**: 捕获并显示友好的错误信息
3. **SSE 错误处理**: 自动重连、超时处理、错误提示
4. **状态恢复**: 提供重试、重置等恢复操作

---

## 测试建议

### 单元测试
- Zustand store 操作
- API 客户端函数
- SSE hook 逻辑
- 组件渲染和交互

### 集成测试
- 章节生成完整流程
- 批量生成流程
- 质量审批流程
- SSE 连接和重连

### E2E 测试
- 用户从生成到审批的完整流程
- 错误场景和恢复操作
- 并发操作处理

---

## 部署注意事项

### 环境变量
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

### 代理配置
```javascript
// next.config.js
module.exports = {
  async rewrites() {
    return [
      {
        source: '/api/v1/:path*',
        destination: 'http://backend:8000/api/v1/:path*',
      },
    ];
  },
};
```

### SSE 配置
- 确保反向代理（Nginx）禁用缓冲
- 设置适当的超时时间
- 配置 CORS 策略

---

## 未来扩展

### 功能增强
1. **生成历史**: 记录每次生成的详细信息
2. **版本对比**: 可视化不同版本的差异
3. **批量操作**: 批量审批、批量重新生成
4. **智能推荐**: 基于历史数据推荐配置参数

### 性能提升
1. **虚拟滚动**: 处理大量章节列表
2. **增量更新**: 只更新变化的数据
3. **缓存策略**: 缓存常用数据减少请求

### 用户体验
1. **快捷键**: 支持键盘快捷操作
2. **拖拽排序**: 支持章节排序
3. **离线支持**: Service Worker 离线缓存

---

## 附录

### 相关文件清单

```
frontend/
├── components/
│   ├── generation/
│   │   ├── ChapterGeneratePanel.tsx
│   │   ├── ChapterGenerateProgress.tsx
│   │   └── ChapterGenerateBatch.tsx
│   ├── quality/
│   │   ├── QualityApprovalPanel.tsx
│   │   └── QualityReportDetail.tsx
│   └── chapter/
│       ├── ChaptersPageContent.tsx
│       └── ChapterListTable.tsx
├── lib/
│   ├── api/
│   │   ├── generation.ts
│   │   └── quality-review.ts
│   ├── hooks/
│   │   └── useSSEProgress.ts
│   └── stores/
│       └── generation-store.ts
└── app/
    └── (dashboard)/projects/[projectId]/
        └── chapters/
            └── page.tsx
```

### API 端点映射

```
前端方法                          → 后端端点
─────────────────────────────────────────────────────
generateChapter()               → POST /pipeline/chapters/generate
batchGenerateChapters()         → POST /pipeline/chapters/batch-generate
getBatchTaskStatus()            → GET  /pipeline/batch/{taskId}
listBatchTasks()                → GET  /pipeline/projects/{id}/batch-tasks
getPipelineStatus()             → GET  /pipeline/projects/{id}/status

listQualityReports()            → GET  /quality-review/reports
getQualityReport()              → GET  /quality-review/reports/{id}
approveQualityReport()          → POST /quality-review/reports/{id}/approve
rejectQualityReport()           → POST /quality-review/reports/{id}/reject
getQualityStatistics()          → GET  /quality-review/statistics
exportQualityReports()          → GET  /quality-review/reports/export

SSE 连接                        → GET  /engines/{engineId}/stream
```

---

## 总结

本实现方案提供了完整的章节生成和审批流程的前端解决方案，包括：

✅ **组件化设计**: 清晰的组件层次和职责划分
✅ **状态管理**: 基于 Zustand 的响应式状态管理
✅ **实时更新**: SSE 集成的实时进度更新
✅ **错误处理**: 完善的错误处理和用户反馈
✅ **类型安全**: 完整的 TypeScript 类型定义
✅ **可扩展性**: 易于扩展和维护的架构

该方案与后端 API 完全对接，支持单章节和批量生成、质量审批等核心功能，为用户提供流畅的操作体验。
