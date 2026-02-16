// ========== 通用响应类型 ==========

/**
 * API 成功响应结构
 */
export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
  requestId?: string;
}

/**
 * API 错误响应结构
 */
export interface ApiErrorResponse {
  /** 是否成功（错误时为 false） */
  success?: false;
  /** 错误码 */
  code?: string;
  /** 错误消息 */
  message?: string;
  /** 错误描述（兼容字段） */
  error?: string;
  /** 详细错误信息 */
  details?: Record<string, unknown>;
  /** 请求 ID */
  requestId?: string;
}

/**
 * 分页响应结构
 */
export interface PaginatedResponse<T> {
  success: boolean;
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}

/**
 * 列表响应结构（非分页）
 */
export interface ListResponse<T> {
  success: boolean;
  items: T[];
}

// ========== 项目相关类型 ==========

export interface ProjectSummary {
  id: string;
  name: string;
  status: string;
  targetChapters: number;
  targetWordsPerChapter: number;
  targetTotalWords?: number | null;
  actualChapters?: number | null;
  actualWords?: number | null;
  completionPercentage?: number | null;
}

export interface ChapterSummary {
  id: string;
  chapterNumber: number;
  title: string | null;
  status: string | null;
  wordCount: number | null;
  rewriteCount?: number;
  qualityScore?: number | null;
  needsManualReview?: boolean;
}

// ========== 质量相关类型 ==========

export interface QualityMetrics {
  projectId: string;
  totalChapters: number;
  reviewedChapters: number;
  averageScore: number;
  passedRate: number;
  commonIssues: Array<{ type: string; count: number }>;
  improvementTrends?: Record<string, number> | null;
}

export interface QualityIssue {
  type: string;
  severity: string;
  description: string;
  location?: string;
  suggestion?: string;
}

export interface QualityReport {
  id: string;
  projectId: string;
  chapterId: string;
  chapterNumber: number;
  overallScore: number;
  dimensionScores: Record<string, number>;
  consistencyCheck?: Record<string, any> | null;
  issues?: QualityIssue[];
  violatedRules?: Array<any>;
  suggestions?: string[];
  isPassed: boolean;
  needsRewrite: boolean;
  decision?: string;
  rewriteCount?: number;
  traceId?: string;
  model?: string;
  durationMs?: number;
  version: number;
  approvalStatus?: "approved" | "rejected" | "pending";
  approvedBy?: string;
  approvedAt?: string;
  approvalNotes?: string;
  rejectedBy?: string;
  rejectedAt?: string;
  rejectionReason?: string;
  createdAt: string;
  updatedAt: string;
}

// ========== 引擎相关类型 ==========

export interface EngineSummary {
  engineId: string;
  status: string;
  lastExecuted: string;
  lastSuccess: boolean;
  durationMs?: number | null;
  totalTokens?: number | null;
}

export interface EngineInfo {
  engineId: string;
  engineName: string;
  engineVersion?: string;
  engineDescription: string;
  category: string;
  dependencies?: string[];
  defaultModel?: string;
  defaultTemperature?: number;
  defaultMaxTokens?: number;
}

// ========== 任务相关类型 ==========

export interface TaskDetail {
  taskId: string;
  projectId: string;
  engineId: string;
  status: "pending" | "running" | "success" | "error" | "cancelled";
  inputData: Record<string, any>;
  outputData: Record<string, any> | null;
  errorMessage: string | null;
  llmModel: string;
  promptTokens: number;
  completionTokens: number;
  totalTokens: number;
  durationMs: number | null;
  createdAt: string;
  updatedAt: string;
}

export interface QueueStatus {
  totalTasks: number;
  pendingTasks: number;
  runningTasks: number;
  completedTasks: number;
  failedTasks: number;
  avgWaitTimeMs: number;
}

// ========== 系统指标类型 ==========

export interface SystemMetrics {
  totalProjects: number;
  totalChapters: number;
  totalEngines: number;
  totalTasks: number;
  avgLatencyMs: number;
  avgTokensPerChapter: number;
  totalTokens: number;
  estimatedCost: number;
}

// ========== 项目指标聚合类型 ==========

export interface ProjectMetrics {
  project: ProjectSummary;
  quality: QualityMetrics;
  engines: {
    projectId: string;
    engines: EngineSummary[];
    totalEngines: number;
  };
  rag: {
    requestCount: number;
    errorCount: number;
    emptyCount: number;
    fallbackCount: number;
    lastLatencyMs: number;
    avgLatencyMs: number;
    levelCounts: {
      l1: number;
      l2: number;
      l3: number;
    };
  };
}

// ========== SSE 事件类型 ==========

export type SSEEventType = "start" | "progress" | "complete" | "error";

export interface SSEEvent {
  event: SSEEventType;
  data: any;
}

export interface SSEStartData {
  taskId: string;
  engineId: string;
}

export interface SSEProgressData {
  stage: string;
  progress: number;
  message?: string;
}

export interface SSECompleteData {
  taskId: string;
  status: "success" | "error";
  output?: any;
  progress: 100;
  error?: string;
}

// ========== 章节生成请求类型 ==========

/**
 * 章节生成配置
 */
export interface ChapterGenerationConfig {
  /** LLM 模型 */
  model?: string;
  /** 温度参数 */
  temperature?: number;
  /** 最大 token 数 */
  maxTokens?: number;
  /** 最大重写次数 */
  maxRewrites?: number;
  /** 最低质量分 */
  minQualityScore?: number;
}

/**
 * 章节生成请求（用于单章节生成）
 *
 * 注意：chapterNumber 是必需字段
 */
export interface ChapterGenerationRequest {
  /** 章节号（必需） */
  chapterNumber: number;
  /** 目标字数 */
  targetWordCount?: number;
  /** 剧情要求 */
  plotRequirements?: string[];
  /** 上下文信息 */
  context?: Record<string, unknown>;
  /** 生成配置 */
  config?: ChapterGenerationConfig;
  /** 是否包含质量检查 */
  includeQuality?: boolean;
}

// ========== Chapter 模型新增字段 ==========

export interface ChapterDetail extends ChapterSummary {
  projectId: string;
  content?: string | null;
  skeleton?: Record<string, any> | null;
  metadata?: Record<string, any> | null;
  citations?: string[] | null;
  version: number;
  specId?: string | null;
  traceId?: string | null;
  qualityPassed?: boolean;
}

// ========== Fact 模型新增字段 ==========

export interface Fact {
  id: string;
  projectId: string;
  chapter: number;
  factType: string;
  entities?: string[] | null;
  content: string;
  isActive: boolean;
  // 扩展字段
  importance: number;
  supersededBy?: string | null;
  supersededAt?: string | null;
  contentHash?: string | null;
  embedding?: number[] | null;
  confidence?: number | null;
  sourceType?: string | null;
  decayFactor?: number | null;
  lastAccessedAt?: string | null;
  accessCount: number;
  relatedFacts?: string[] | null;
}

// ========== EngineTrace 模型新增字段 ==========

export interface EngineTrace {
  id: string;
  projectId: string;
  engineId: string;
  taskId: string;
  status: string;
  inputData: Record<string, any> | null;
  outputData: Record<string, any> | null;
  errorMessage: string | null;
  llmModel: string;
  promptTokens: number;
  completionTokens: number;
  totalTokens: number;
  durationMs: number | null;
  rawOutput: string | null;
  createdAt: string;
  // Prompt 三层结构
  promptSystem?: string | null;
  promptContext?: string | null;
  promptTask?: string | null;
  fullMessages?: any[] | null;
  templateName?: string | null;
  modelConfig?: Record<string, any> | null;
  // 重写循环相关
  rewriteCount: number;
  parentTraceId?: string | null;
}

// ========== 一键生成流水线相关类型 ==========

/**
 * 引擎进度
 */
export interface EngineProgress {
  /** 引擎 ID */
  engineId: string;
  /** 引擎名称 */
  engineName?: string | null;
  /** 状态: pending, running, completed, failed */
  status: "pending" | "running" | "completed" | "failed";
  /** 开始时间 */
  startedAt?: string | null;
  /** 完成时间 */
  completedAt?: string | null;
  /** 错误信息 */
  error?: string | null;
}

/**
 * 完整流水线状态
 */
export interface FullPipelineStatus {
  /** 项目 ID */
  projectId: string;
  /** 状态: idle, running, completed, failed, cancelled */
  status: "idle" | "running" | "completed" | "failed" | "cancelled";
  /** 当前阶段: foundation, planning, generation, quality */
  currentPhase: string;
  /** 当前执行的引擎 */
  currentEngine?: string | null;
  /** 引擎进度列表 */
  engines: EngineProgress[];
  /** 目标章节总数 */
  chaptersTotal: number;
  /** 已完成章节数 */
  chaptersCompleted: number;
  /** 开始时间 */
  startedAt?: string | null;
  /** 完成时间 */
  completedAt?: string | null;
  /** 错误信息 */
  error?: string | null;
}

/**
 * 完整流水线执行请求
 */
export interface FullPipelineRequest {
  /** 从哪个引擎开始，默认 M01 */
  startFromEngine?: string | null;
  /** 目标章节数，默认使用项目配置 */
  targetChapters?: number | null;
  /** 额外配置 */
  config?: Record<string, any> | null;
}

/**
 * 引擎 Prompt 预览
 */
export interface EnginePromptPreview {
  /** 引擎 ID */
  engineId: string;
  /** 引擎名称 */
  engineName: string;
  /** 模板名称 */
  templateName?: string | null;
  /** 模板内容 */
  templateContent?: string | null;
  /** 最近执行时间 */
  lastExecutedAt?: string | null;
  /** 变量 */
  variables: Record<string, any>;
  /** 最近输入数据 */
  lastInputData?: Record<string, any> | null;
  /** 最近输出数据 */
  lastOutputData?: Record<string, any> | null;
}
