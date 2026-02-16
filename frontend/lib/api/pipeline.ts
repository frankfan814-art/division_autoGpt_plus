/**
 * 一键生成流水线 API
 *
 * 提供完整流水线执行、状态查询、取消等功能
 */

import { apiGet, apiPost } from "./client";
import type {
  ApiResponse,
  FullPipelineStatus,
  FullPipelineRequest,
  EnginePromptPreview,
} from "./types";

// ========== 流水线 API ==========

/**
 * 启动完整流水线
 *
 * 一键执行所有引擎（M01→M14），生成全部目标章节
 *
 * @param projectId 项目 ID
 * @param request 请求参数（可选）
 * @returns 任务信息
 */
export async function startFullPipeline(
  projectId: string,
  request?: FullPipelineRequest
): Promise<ApiResponse<{ taskId: string; projectId: string; status: string; message: string }>> {
  return apiPost(`/api/v1/pipeline/projects/${projectId}/full`, request || {});
}

/**
 * 获取完整流水线状态
 *
 * @param projectId 项目 ID
 * @returns 流水线状态
 */
export async function getFullPipelineStatus(
  projectId: string
): Promise<ApiResponse<FullPipelineStatus>> {
  return apiGet(`/api/v1/pipeline/projects/${projectId}/full/status`);
}

/**
 * 取消完整流水线
 *
 * @param projectId 项目 ID
 * @returns 取消结果
 */
export async function cancelFullPipeline(
  projectId: string
): Promise<ApiResponse<{ projectId: string; status: string; message: string }>> {
  return apiPost(`/api/v1/pipeline/projects/${projectId}/full/cancel`, {});
}

/**
 * 获取引擎 Prompt 预览
 *
 * 用于在预览面板中显示引擎将要使用的 Prompt
 *
 * @param projectId 项目 ID
 * @param engineId 引擎 ID
 * @param chapterNumber 章节号（可选）
 * @returns Prompt 预览数据
 */
export async function getEnginePrompt(
  projectId: string,
  engineId: string,
  chapterNumber?: number
): Promise<ApiResponse<EnginePromptPreview>> {
  const params = chapterNumber ? `?chapter_number=${chapterNumber}` : "";
  return apiGet(`/api/v1/engines/projects/${projectId}/engines/${engineId}/prompt${params}`);
}

// ========== 轮询工具 ==========

/**
 * 轮询流水线状态
 *
 * @param projectId 项目 ID
 * @param onProgress 进度回调
 * @param onComplete 完成回调
 * @param onError 错误回调
 * @param interval 轮询间隔（毫秒），默认 2000ms
 * @returns 停止轮询函数
 */
export function pollPipelineStatus(
  projectId: string,
  onProgress?: (status: FullPipelineStatus) => void,
  onComplete?: (status: FullPipelineStatus) => void,
  onError?: (error: Error) => void,
  interval: number = 2000
): () => void {
  let stopped = false;
  let timeoutId: NodeJS.Timeout | null = null;

  const poll = async () => {
    if (stopped) return;

    try {
      const response = await getFullPipelineStatus(projectId);

      if (response.success) {
        const status = response.data;

        // 调用进度回调
        onProgress?.(status);

        // 检查是否完成
        if (status.status === "completed") {
          onComplete?.(status);
          return;
        }

        // 检查是否失败
        if (status.status === "failed" || status.status === "cancelled") {
          onError?.(new Error(status.error || `流水线${status.status}`));
          return;
        }
      }

      // 继续轮询
      if (!stopped) {
        timeoutId = setTimeout(poll, interval);
      }
    } catch (error) {
      onError?.(error instanceof Error ? error : new Error(String(error)));
    }
  };

  // 开始轮询
  poll();

  // 返回停止函数
  return () => {
    stopped = true;
    if (timeoutId) {
      clearTimeout(timeoutId);
    }
  };
}
