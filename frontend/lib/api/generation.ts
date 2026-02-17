/**
 * 章节生成相关 API
 *
 * 提供单章节生成、批量生成、任务查询等功能
 */

import { apiFetch } from "./client";
import type {
  ApiResponse,
  ChapterGenerationRequest,
  ChapterGenerationConfig,
} from "./types";

// ========== 类型定义 ==========

// 重新导出 types.ts 中的类型，保持向后兼容
export type { ChapterGenerationRequest, ChapterGenerationConfig } from "./types";

/**
 * 批量生成请求
 */
export interface BatchGenerationRequest {
  /** 起始章节号 */
  startChapter: number;
  /** 结束章节号 */
  endChapter: number;
  /** 上下文信息 */
  context?: Record<string, unknown>;
  /** 生成配置 */
  config?: ChapterGenerationConfig;
  /** 是否包含质量检查 */
  includeQuality?: boolean;
}

/**
 * 章节生成结果
 */
export interface ChapterGenerationResult {
  /** 章节号 */
  chapterNumber: number;
  /** 章节 ID */
  chapterId: string;
  /** 章节标题 */
  title?: string;
  /** 字数 */
  wordCount: number;
  /** 质量分数 */
  qualityScore: number;
  /** 是否通过质量检查 */
  isPassed: boolean;
  /** 是否需要重写 */
  needsRewrite: boolean;
  /** 重写次数 */
  rewriteCount: number;
  /** 是否需要人工审核 */
  needsManualReview: boolean;
  /** 双轨校验结果 */
  dualTrackValidation: {
    overall_passed: boolean;
    track1_coherence: {
      passed: boolean;
      issues: Array<{
        type: string;
        severity: string;
        description: string;
      }>;
    };
    track2_character_consistency: {
      passed: boolean;
      issues: Array<{
        type: string;
        severity: string;
        description: string;
      }>;
    };
  };
  /** 角色状态是否已更新 */
  characterStatesUpdated: boolean;
}

/**
 * 批量生成结果
 */
export interface BatchGenerationResult {
  /** 任务 ID */
  taskId: string;
  /** 消息 */
  message: string;
  /** 章节数量 */
  chapterCount: number;
  /** 状态 */
  status: "pending" | "running" | "completed" | "partial" | "failed";
}

/**
 * 批量任务状态
 */
export interface BatchTaskStatus {
  /** 任务 ID */
  taskId: string;
  /** 项目 ID */
  projectId: string;
  /** 状态 */
  status: "pending" | "running" | "completed" | "partial" | "failed";
  /** 起始章节 */
  startChapter: number;
  /** 结束章节 */
  endChapter: number;
  /** 总章节数 */
  totalChapters: number;
  /** 已完成章节数 */
  completedChapters: number;
  /** 进度百分比 */
  progressPercentage: number;
  /** 创建时间 */
  createdAt?: string;
  /** 更新时间 */
  updatedAt?: string;
  /** 错误信息 */
  error?: string | null;
}

/**
 * 批量任务摘要
 */
export interface BatchTaskSummary {
  /** ID */
  id: string;
  /** 项目 ID */
  projectId: string;
  /** 状态 */
  status: string;
  /** 起始章节 */
  startChapter: number;
  /** 结束章节 */
  endChapter: number;
  /** 总章节数 */
  totalChapters: number;
  /** 创建时间 */
  createdAt?: string;
  /** 更新时间 */
  updatedAt?: string;
  /** 错误信息 */
  errorMessage?: string | null;
}

/**
 * 流水线状态
 */
export interface PipelineStatus {
  /** 项目 ID */
  projectId: string;
  /** 项目状态 */
  projectStatus: string;
  /** 完成百分比 */
  completionPercentage: number;
  /** 实际章节数 */
  actualChapters: number;
  /** 实际字数 */
  actualWords: number;
  /** 引擎状态 */
  engineStatus: Record<string, unknown>;
  /** 已完成的引擎列表 */
  completedEngines: string[];
  /** 总引擎数 */
  totalEngines: number;
}

// ========== 单章节生成 ==========

/**
 * 生成单个章节（同步，等待完成）
 *
 * @param projectId - 项目 ID
 * @param request - 生成请求
 * @returns 生成结果
 * @throws Error 当生成失败时抛出
 *
 * @example
 * ```typescript
 * const result = await generateChapter('project-123', {
 *   chapterNumber: 1,
 *   targetWordCount: 3000,
 *   includeQuality: true,
 * });
 * console.log(`生成完成: ${result.wordCount} 字`);
 * ```
 */
export async function generateChapter(
  projectId: string,
  request: ChapterGenerationRequest
): Promise<ChapterGenerationResult> {
  const response = await apiFetch<ApiResponse<ChapterGenerationResult>>(
    `/pipeline/chapters/generate?project_id=${projectId}`,
    {
      method: "POST",
      body: JSON.stringify({
        chapter_number: request.chapterNumber,
        context: request.context,
        config: request.config,
        include_quality: request.includeQuality,
      }),
    }
  );

  if (!response.success) {
    throw new Error(response.message || "章节生成失败");
  }

  return response.data;
}

// ========== 批量生成 ==========

/**
 * 批量生成章节（异步，立即返回任务 ID）
 *
 * @param projectId - 项目 ID
 * @param request - 批量生成请求
 * @returns 批量任务信息
 *
 * @example
 * ```typescript
 * const result = await batchGenerateChapters('project-123', {
 *   startChapter: 1,
 *   endChapter: 10,
 * });
 * console.log(`任务 ID: ${result.taskId}`);
 * ```
 */
export async function batchGenerateChapters(
  projectId: string,
  request: BatchGenerationRequest
): Promise<BatchGenerationResult> {
  const response = await apiFetch<ApiResponse<BatchGenerationResult>>(
    `/pipeline/chapters/batch-generate?project_id=${projectId}`,
    {
      method: "POST",
      body: JSON.stringify({
        start_chapter: request.startChapter,
        end_chapter: request.endChapter,
        context: request.context,
        config: request.config,
        include_quality: request.includeQuality,
      }),
    }
  );

  if (!response.success) {
    throw new Error(response.message || "批量生成失败");
  }

  return response.data;
}

/**
 * 获取批量任务状态
 *
 * @param taskId - 任务 ID
 * @returns 任务状态
 */
export async function getBatchTaskStatus(taskId: string): Promise<BatchTaskStatus> {
  const response = await apiFetch<ApiResponse<BatchTaskStatus>>(
    `/pipeline/batch/${taskId}`
  );

  if (!response.success) {
    throw new Error(response.message || "获取任务状态失败");
  }

  return response.data;
}

/**
 * 获取项目的批量任务列表
 *
 * @param projectId - 项目 ID
 * @param options - 查询选项
 * @returns 任务列表和总数
 */
export async function listBatchTasks(
  projectId: string,
  options: {
    status?: string;
    page?: number;
    pageSize?: number;
  } = {}
): Promise<{ items: BatchTaskSummary[]; total: number }> {
  const params = new URLSearchParams();
  if (options.status) params.append("status", options.status);
  if (options.page) params.append("page", options.page.toString());
  if (options.pageSize) params.append("page_size", options.pageSize.toString());

  const response = await apiFetch<{ items: BatchTaskSummary[]; total: number }>(
    `/pipeline/projects/${projectId}/batch-tasks?${params.toString()}`
  );

  return {
    items: response.items,
    total: response.total,
  };
}

/**
 * 获取流水线状态
 *
 * @param projectId - 项目 ID
 * @returns 流水线状态
 */
export async function getPipelineStatus(projectId: string): Promise<PipelineStatus> {
  const response = await apiFetch<ApiResponse<{
    project_id: string;
    project_status: string;
    completion_percentage: number;
    actual_chapters: number;
    actual_words: number;
    engine_status: Record<string, unknown>;
    completed_engines: string[];
    total_engines: number;
  }>>(
    `/pipeline/projects/${projectId}/status`
  );

  if (!response.success) {
    throw new Error(response.message || "获取流水线状态失败");
  }

  return {
    projectId: response.data.project_id,
    projectStatus: response.data.project_status,
    completionPercentage: response.data.completion_percentage,
    actualChapters: response.data.actual_chapters,
    actualWords: response.data.actual_words,
    engineStatus: response.data.engine_status,
    completedEngines: response.data.completed_engines,
    totalEngines: response.data.total_engines,
  };
}
