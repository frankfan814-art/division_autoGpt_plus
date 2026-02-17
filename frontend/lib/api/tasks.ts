/**
 * 任务相关 API
 *
 * 提供任务查询、操作和 SSE 流式生成功能
 */

import { apiFetch, getApiBase } from "./client";
import type {
  ApiResponse,
  PaginatedResponse,
  TaskDetail,
  QueueStatus,
  SSEProgressData,
  SSECompleteData,
} from "./types";

// ========== 任务查询 ==========

/**
 * 获取单个任务详情
 */
export async function getTask(taskId: string): Promise<TaskDetail> {
  const response = await apiFetch<ApiResponse<TaskDetail>>(
    `/tasks/${taskId}`
  );
  if (!response.success) {
    throw new Error(response.message || "获取任务详情失败");
  }
  return response.data;
}

/**
 * 获取任务列表
 */
export async function listTasks(params: {
  projectId: string;
  page?: number;
  pageSize?: number;
  status?: string;
}): Promise<{ items: TaskDetail[]; total: number }> {
  const queryParams = new URLSearchParams();
  queryParams.append("project_id", params.projectId);
  if (params.page) queryParams.append("page", params.page.toString());
  if (params.pageSize) queryParams.append("page_size", params.pageSize.toString());
  if (params.status) queryParams.append("status", params.status);

  const response = await apiFetch<PaginatedResponse<TaskDetail>>(
    `/tasks?${queryParams.toString()}`
  );

  return {
    items: response.items,
    total: response.total,
  };
}

// ========== 任务操作 ==========

/**
 * 重试任务
 */
export async function retryTask(taskId: string): Promise<{ taskId: string }> {
  const response = await apiFetch<ApiResponse<{ taskId: string }>>(
    `/tasks/${taskId}/retry`,
    {
      method: "POST",
    }
  );
  if (!response.success) {
    throw new Error(response.message || "重试任务失败");
  }
  return response.data;
}

/**
 * 取消任务
 */
export async function cancelTask(taskId: string): Promise<{ taskId: string }> {
  const response = await apiFetch<ApiResponse<{ taskId: string }>>(
    `/tasks/${taskId}/cancel`,
    {
      method: "POST",
    }
  );
  if (!response.success) {
    throw new Error(response.message || "取消任务失败");
  }
  return response.data;
}

/**
 * 获取任务日志
 */
export async function getTaskLogs(taskId: string): Promise<string[]> {
  const response = await apiFetch<ApiResponse<{ logs: string[] }>>(
    `/tasks/${taskId}/logs`
  );
  if (!response.success) {
    throw new Error(response.message || "获取任务日志失败");
  }
  return response.data.logs;
}

// ========== 队列状态 ==========

/**
 * 获取队列状态
 */
export async function getQueueStatus(): Promise<QueueStatus> {
  const response = await apiFetch<ApiResponse<QueueStatus>>("/queue");
  if (!response.success) {
    throw new Error(response.message || "获取队列状态失败");
  }
  return response.data;
}

// ========== SSE 流式生成 ==========

/**
 * SSE 流式引擎选项
 */
export interface StreamEngineOptions {
  /** 引擎 ID */
  engineId: string;
  /** 项目 ID */
  projectId: string;
  /** 任务类型 */
  taskType?: string;
  /** 进度回调 */
  onProgress?: (data: SSEProgressData) => void;
  /** 完成回调 */
  onComplete?: (data: SSECompleteData) => void;
  /** 错误回调 */
  onError?: (error: Error) => void;
}

/**
 * 创建 SSE 流式连接
 *
 * @param options - SSE 选项
 * @returns EventSource 实例，可用于关闭连接
 *
 * @example
 * ```typescript
 * const eventSource = streamEngine({
 *   engineId: 'engine.m13-chapter-content',
 *   projectId: 'project-123',
 *   onProgress: (data) => console.log('进度:', data.progress),
 *   onComplete: (data) => console.log('完成:', data.output),
 *   onError: (error) => console.error('错误:', error),
 * });
 *
 * // 关闭连接
 * eventSource.close();
 * ```
 */
export function streamEngine(options: StreamEngineOptions): EventSource {
  const {
    engineId,
    projectId,
    taskType = "generate",
    onProgress,
    onComplete,
    onError,
  } = options;

  const queryParams = new URLSearchParams();
  queryParams.append("project_id", projectId);
  if (taskType) queryParams.append("task_type", taskType);

  const url = `/engines/${engineId}/stream?${queryParams.toString()}`;
  const fullUrl = `${getApiBase()}${url}`;

  const eventSource = new EventSource(fullUrl);

  eventSource.addEventListener("start", (e) => {
    try {
      const data = JSON.parse(e.data);
      console.log("Task started:", data);
    } catch {
      console.warn("Failed to parse start event data");
    }
  });

  eventSource.addEventListener("progress", (e) => {
    if (onProgress) {
      try {
        const data = JSON.parse(e.data) as SSEProgressData;
        onProgress(data);
      } catch {
        console.warn("Failed to parse progress event data");
      }
    }
  });

  eventSource.addEventListener("complete", (e) => {
    if (onComplete) {
      try {
        const data = JSON.parse(e.data) as SSECompleteData;
        onComplete(data);
      } catch {
        console.warn("Failed to parse complete event data");
      }
    }
    eventSource.close();
  });

  eventSource.addEventListener("error", (e) => {
    if (onError) {
      // 尝试解析错误信息
      let errorMessage = "Stream error";
      if (e instanceof MessageEvent && e.data) {
        try {
          const errorData = JSON.parse(e.data);
          errorMessage = errorData.message || errorData.error || errorMessage;
        } catch {
          // 使用默认错误消息
        }
      }
      onError(new Error(errorMessage));
    }
    eventSource.close();
  });

  return eventSource;
}
