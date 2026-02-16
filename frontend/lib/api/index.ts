/**
 * API 客户端统一导出
 *
 * 导出所有 API 相关的类型、函数和类
 */

// 核心客户端和错误类
export {
  // 错误类
  ApiError,
  // 核心函数
  apiFetch,
  safeApiFetch,
  getApiBase,
  apiBase,
  unwrap,
  unwrapList,
  // HTTP 快捷方法
  apiGet,
  apiPost,
  apiPut,
  apiPatch,
  apiDelete,
  // 认证管理
  setAuthToken,
  getAuthToken,
  // 拦截器
  addRequestInterceptor,
  addResponseInterceptor,
  addErrorInterceptor,
  // 类型
  type RequestInterceptor,
  type ResponseInterceptor,
  type ErrorInterceptor,
} from "./client";

// 类型定义
export type {
  ApiResponse,
  ApiErrorResponse,
  PaginatedResponse,
  ListResponse,
  ProjectSummary,
  ChapterSummary,
  ChapterDetail,
  QualityMetrics,
  QualityIssue,
  QualityReport,
  EngineSummary,
  EngineInfo,
  TaskDetail,
  QueueStatus,
  SystemMetrics,
  ProjectMetrics,
  SSEEventType,
  SSEEvent,
  SSEStartData,
  SSEProgressData,
  SSECompleteData,
  ChapterGenerationRequest,
  ChapterGenerationConfig,
  Fact,
  EngineTrace,
  // 一键生成流水线相关类型
  EngineProgress,
  FullPipelineStatus,
  FullPipelineRequest,
  EnginePromptPreview,
} from "./types";

// 各模块 API
export * from "./chapters";
export * from "./projects";
export * from "./quality";
export * from "./quality-review";
export * from "./generation";
export * from "./tasks";
export * from "./traces";
export * from "./volumes";
export * from "./characters";
export * from "./factions";
export * from "./foreshadowing";
export * from "./settings";
export * from "./timeline";
export * from "./pipeline";

