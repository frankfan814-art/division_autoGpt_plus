/**
 * SSE (Server-Sent Events) 进度更新 Hook
 *
 * 用于实时接收章节生成的进度更新
 */

import { useEffect, useRef, useCallback, useState, useMemo } from "react";
import { useGenerationStore } from "../stores/generation-store";

// ========== 类型定义 ==========

export interface SSEProgressOptions {
  projectId: string;
  chapterNumber?: number;
  taskId?: string;
  enabled?: boolean;
  onProgress?: (stage: string, progress: number, message?: string) => void;
  onComplete?: (data: SSECompleteData) => void;
  onError?: (error: Error) => void;
}

export interface SSECompleteData {
  taskId: string;
  status: "success" | "error";
  traceId?: string;
  output?: {
    chapterNumber: number;
    chapterId: string;
    title?: string;
    wordCount: number;
    qualityScore: number;
    isPassed: boolean;
    needsRewrite: boolean;
    rewriteCount: number;
    needsManualReview: boolean;
    dualTrackValidation?: {
      overall_passed: boolean;
      track1_coherence: { passed: boolean; issues: Array<{ type: string; severity: string; description: string }> };
      track2_character_consistency: { passed: boolean; issues: Array<{ type: string; severity: string; description: string }> };
    };
  };
  progress: number;
  error?: string;
}

export interface SSEProgressData {
  stage: string;
  progress: number;
  message?: string;
}

export interface SSEStartData {
  taskId: string;
  engineId: string;
  traceId: string;
}

export type SSEEvent = {
  type: "start" | "progress" | "complete" | "error";
  data: SSEStartData | SSEProgressData | SSECompleteData;
};

// ========== 常量 ==========

const MAX_RETRIES = 3;
const BASE_RETRY_DELAY = 1000;

// ========== 主 Hook ==========

export function useSSEProgress(options: SSEProgressOptions) {
  const {
    projectId,
    chapterNumber,
    taskId,
    enabled = true,
    onProgress,
    onComplete,
    onError,
  } = options;

  // Refs
  const eventSourceRef = useRef<EventSource | null>(null);
  const retryCountRef = useRef(0);

  // State
  const [isConnected, setIsConnected] = useState(false);
  const [connectionError, setConnectionError] = useState<Error | null>(null);

  // Store actions - 使用 selector 避免不必要的重渲染
  const setChapterStage = useGenerationStore((state) => state.setChapterStage);
  const setChapterProgress = useGenerationStore((state) => state.setChapterProgress);
  const setChapterResult = useGenerationStore((state) => state.setChapterResult);
  const setChapterError = useGenerationStore((state) => state.setChapterError);

  // ========== URL 构建（使用 useMemo 优化）==========

  const sseUrl = useMemo(() => {
    const baseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000/api/v1";
    const url = new URL(`${baseUrl}/pipeline/chapters/stream`);

    url.searchParams.append("project_id", projectId);
    if (chapterNumber !== undefined) {
      url.searchParams.append("chapter_number", chapterNumber.toString());
    }
    if (taskId !== undefined) {
      url.searchParams.append("task_id", taskId);
    }

    return url.toString();
  }, [projectId, chapterNumber, taskId]);

  // ========== 回调函数（使用 useCallback 优化）==========

  /**
   * 关闭 SSE 连接
   */
  const closeConnection = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    setIsConnected(false);
  }, []);

  /**
   * 处理开始事件
   */
  const handleStart = useCallback((data: SSEStartData) => {
    console.log("SSE: Task started", data);
    setIsConnected(true);
    setConnectionError(null);
    retryCountRef.current = 0;

    // 更新状态
    setChapterStage("submitting");
  }, [setChapterStage]);

  /**
   * 处理进度事件
   */
  const handleProgress = useCallback((data: SSEProgressData) => {
    console.log("SSE: Progress", data);

    // 映射阶段到内部状态
    const stageMap: Record<string, "m12_spec" | "m13_generating" | "m14_quality" | "m10_state" | "dual_track"> = {
      "validating": "m12_spec",
      "spec_generation": "m12_spec",
      "content_generation": "m13_generating",
      "quality_check": "m14_quality",
      "character_state_update": "m10_state",
      "dual_track_validation": "dual_track",
    };

    const mappedStage = stageMap[data.stage] || "m12_spec";
    setChapterStage(mappedStage);
    setChapterProgress(data.progress, data.message);

    // 触发外部回调
    onProgress?.(data.stage, data.progress, data.message);
  }, [setChapterStage, setChapterProgress, onProgress]);

  /**
   * 处理完成事件
   */
  const handleComplete = useCallback((data: SSECompleteData) => {
    console.log("SSE: Complete", data);

    if (data.status === "success" && data.output) {
      // 设置结果
      setChapterResult({
        chapterId: data.output.chapterId,
        wordCount: data.output.wordCount,
        qualityScore: data.output.qualityScore,
        isPassed: data.output.isPassed,
        rewriteCount: data.output.rewriteCount,
        needsManualReview: data.output.needsManualReview,
      });

      // 设置双轨校验结果
      if (data.output?.dualTrackValidation) {
        const dualTrack = data.output.dualTrackValidation;
        useGenerationStore.setState((state) => ({
          chapter: {
            ...state.chapter,
            dualTrackValidation: {
              overallPassed: dualTrack.overall_passed ?? null,
              coherencePassed: dualTrack.track1_coherence.passed ?? null,
              characterPassed: dualTrack.track2_character_consistency.passed ?? null,
              issues: [
                ...(dualTrack.track1_coherence.issues || []),
                ...(dualTrack.track2_character_consistency.issues || []),
              ],
            },
          },
        }));
      }

      setChapterStage("completed");
    } else {
      setChapterError({
        message: data.error || "生成失败",
      });
    }

    setIsConnected(false);
    closeConnection();

    // 触发外部回调
    onComplete?.(data);
  }, [setChapterResult, setChapterStage, setChapterError, closeConnection, onComplete]);

  /**
   * 处理错误事件
   */
  const handleError = useCallback((data: { message?: string }) => {
    console.error("SSE: Error", data);

    const error = new Error(data.message || "SSE 连接错误");
    setConnectionError(error);
    setChapterError({
      message: data.message || "生成失败",
    });

    setIsConnected(false);
    closeConnection();

    // 触发外部回调
    onError?.(error);
  }, [setChapterError, closeConnection, onError]);

  /**
   * 处理 SSE 消息
   */
  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const data = JSON.parse(event.data);

      switch (event.type) {
        case "start":
          handleStart(data as SSEStartData);
          break;
        case "progress":
          handleProgress(data as SSEProgressData);
          break;
        case "complete":
          handleComplete(data as SSECompleteData);
          break;
        case "error":
          handleError(data);
          break;
      }
    } catch (error) {
      console.error("Failed to parse SSE message:", error);
      setConnectionError(error as Error);
      onError?.(error as Error);
    }
  }, [handleStart, handleProgress, handleComplete, handleError, onError]);

  /**
   * 建立连接
   */
  const connect = useCallback(() => {
    if (!enabled) return;

    // 关闭现有连接
    closeConnection();

    try {
      console.log("Connecting to SSE:", sseUrl);

      const eventSource = new EventSource(sseUrl);

      // 设置事件监听器
      eventSource.addEventListener("start", handleMessage as EventListener);
      eventSource.addEventListener("progress", handleMessage as EventListener);
      eventSource.addEventListener("complete", handleMessage as EventListener);
      eventSource.addEventListener("error", handleMessage as EventListener);

      // 处理连接错误
      eventSource.onerror = () => {
        console.error("SSE connection error");

        // 尝试重连
        if (retryCountRef.current < MAX_RETRIES) {
          retryCountRef.current++;
          const delay = BASE_RETRY_DELAY * retryCountRef.current;
          setTimeout(() => {
            console.log(`SSE retry ${retryCountRef.current}/${MAX_RETRIES}`);
            connect();
          }, delay);
        } else {
          const connError = new Error("SSE 连接失败，已达到最大重试次数");
          setConnectionError(connError);
          setIsConnected(false);
          onError?.(connError);
        }
      };

      eventSourceRef.current = eventSource;
      setIsConnected(true);
      setConnectionError(null);

    } catch (error) {
      console.error("Failed to create SSE connection:", error);
      setConnectionError(error as Error);
      onError?.(error as Error);
    }
  }, [enabled, sseUrl, handleMessage, closeConnection, onError]);

  /**
   * 手动重连
   */
  const reconnect = useCallback(() => {
    retryCountRef.current = 0;
    connect();
  }, [connect]);

  // ========== 生命周期 ==========

  useEffect(() => {
    if (enabled) {
      connect();
    }

    return () => {
      closeConnection();
    };
  }, [enabled, connect, closeConnection]);

  return {
    isConnected,
    connectionError,
    reconnect,
    close: closeConnection,
  };
}

// ========== 批量生成 SSE Hook ==========

export function useBatchSSEProgress(options: {
  taskId: string;
  enabled?: boolean;
  onProgress?: (completedChapters: number, progressPercentage: number) => void;
  onComplete?: () => void;
  onError?: (error: Error) => void;
}) {
  const { taskId, enabled = true, onProgress, onComplete, onError } = options;

  const eventSourceRef = useRef<EventSource | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [connectionError, setConnectionError] = useState<Error | null>(null);

  const updateBatchProgress = useGenerationStore((state) => state.updateBatchProgress);
  const setBatchStatus = useGenerationStore((state) => state.setBatchStatus);
  const addBatchResult = useGenerationStore((state) => state.addBatchResult);

  // 使用 useMemo 优化 URL
  const batchSSEUrl = useMemo(() => {
    const baseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000/api/v1";
    return `${baseUrl}/pipeline/batch/stream?task_id=${taskId}`;
  }, [taskId]);

  // 使用 useCallback 优化事件处理器
  const handleProgress = useCallback((e: MessageEvent) => {
    const data = JSON.parse(e.data);
    updateBatchProgress(data.completed_chapters, data.progress_percentage);
    onProgress?.(data.completed_chapters, data.progress_percentage);
  }, [updateBatchProgress, onProgress]);

  const handleChapterComplete = useCallback((e: MessageEvent) => {
    const data = JSON.parse(e.data);
    addBatchResult({
      chapterNumber: data.chapter_number,
      success: data.success,
      qualityScore: data.quality_score,
      error: data.error,
    });
  }, [addBatchResult]);

  const handleComplete = useCallback(() => {
    setBatchStatus("completed");
    setIsConnected(false);
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }
    onComplete?.();
  }, [setBatchStatus, onComplete]);

  const handleError = useCallback((e: MessageEvent) => {
    const data = JSON.parse(e.data);
    const error = new Error(data.message || "批量生成失败");
    setConnectionError(error);
    setIsConnected(false);
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }
    onError?.(error);
  }, [onError]);

  useEffect(() => {
    if (!enabled || !taskId) return;

    const eventSource = new EventSource(batchSSEUrl);

    eventSource.addEventListener("progress", handleProgress as EventListener);
    eventSource.addEventListener("chapter_complete", handleChapterComplete as EventListener);
    eventSource.addEventListener("complete", handleComplete as EventListener);
    eventSource.addEventListener("error", handleError as EventListener);

    eventSourceRef.current = eventSource;
    setIsConnected(true);

    return () => {
      eventSource.close();
    };
  }, [taskId, enabled, batchSSEUrl, handleProgress, handleChapterComplete, handleComplete, handleError]);

  return {
    isConnected,
    connectionError,
  };
}
