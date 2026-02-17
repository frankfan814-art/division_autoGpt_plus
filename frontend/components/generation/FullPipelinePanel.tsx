/**
 * 一键生成面板组件
 *
 * 提供完整流水线执行（M01→M14）的 UI，包括：
 * - 开始生成按钮
 * - 实时进度显示
 * - 引擎执行状态
 * - 章节生成进度
 */

"use client";

import { useState, useCallback, useEffect, useRef } from "react";
import { Loader2, Play, Square, CheckCircle, XCircle, RefreshCw } from "lucide-react";
import {
  startFullPipeline,
  getFullPipelineStatus,
  cancelFullPipeline,
  pollPipelineStatus,
} from "@/lib/api/pipeline";
import type { FullPipelineStatus, EngineProgress } from "@/lib/api/types";

// ========== 类型定义 ==========

interface FullPipelinePanelProps {
  projectId: string;
  totalChapters?: number;
  completedChapters?: number;
  onStart?: () => void;
  onComplete?: (status: FullPipelineStatus) => void;
  onError?: (error: Error) => void;
}

type Phase = "idle" | "foundation" | "planning" | "generation" | "completed" | "failed" | "cancelled";

// ========== 阶段名称映射 ==========

const PHASE_LABELS: Record<Phase, string> = {
  idle: "等待开始",
  foundation: "基础设定",
  planning: "内容规划",
  generation: "章节生成",
  completed: "已完成",
  failed: "失败",
  cancelled: "已取消",
};

// ========== 主组件 ==========

export default function FullPipelinePanel({
  projectId,
  totalChapters = 200,
  completedChapters = 0,
  onStart,
  onComplete,
  onError,
}: FullPipelinePanelProps) {
  const [status, setStatus] = useState<FullPipelineStatus | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isMinimized, setIsMinimized] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const stopPollingRef = useRef<(() => void) | null>(null);

  // 清理轮询
  useEffect(() => {
    return () => {
      if (stopPollingRef.current) {
        stopPollingRef.current();
      }
    };
  }, []);

  // 获取当前状态
  const fetchStatus = useCallback(async () => {
    try {
      const response = await getFullPipelineStatus(projectId);
      if (response.success) {
        setStatus(response.data);
        return response.data;
      }
    } catch (error) {
      console.error("Failed to fetch status:", error);
    }
    return null;
  }, [projectId]);

  // 初始化：获取当前状态
  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  // 开始生成
  const handleStart = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const response = await startFullPipeline(projectId);
      if (response.success) {
        // 开始轮询状态
        stopPollingRef.current = pollPipelineStatus(
          projectId,
          (newStatus) => {
            setStatus(newStatus);
          },
          (finalStatus) => {
            setStatus(finalStatus);
            setIsLoading(false);
            onComplete?.(finalStatus);
          },
          (error) => {
            console.error("Pipeline error:", error);
            setError(error.message);
            setIsLoading(false);
            onError?.(error);
          },
          2000
        );
        onStart?.();
      } else {
        // API 返回错误
        setError(response.message || "启动失败，请稍后重试");
        setIsLoading(false);
      }
    } catch (error) {
      console.error("Failed to start pipeline:", error);
      const errorMessage = error instanceof Error ? error.message : String(error);
      setError(errorMessage);
      setIsLoading(false);
      onError?.(error instanceof Error ? error : new Error(String(error)));
    }
    // 注意：不要在这里 finally setIsLoading(false)
    // 因为轮询开始后，loading 状态应该保持直到完成或失败
  }, [projectId, onStart, onComplete, onError]);

  // 取消生成
  const handleCancel = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      await cancelFullPipeline(projectId);
      if (stopPollingRef.current) {
        stopPollingRef.current();
        stopPollingRef.current = null;
      }
      await fetchStatus();
    } catch (error) {
      console.error("Failed to cancel pipeline:", error);
      const errorMessage = error instanceof Error ? error.message : String(error);
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  }, [projectId, fetchStatus]);

  // 计算进度
  const phase = (status?.status as Phase) || "idle";
  const isRunning = phase === "running" || isLoading;
  const currentPhase = status?.currentPhase || "";
  const chaptersTotal = status?.chaptersTotal || totalChapters;
  const chaptersCompleted = status?.chaptersCompleted || completedChapters;
  const chapterProgress = chaptersTotal > 0 ? (chaptersCompleted / chaptersTotal) * 100 : 0;

  // 如果已最小化且不在运行，则不显示
  if (isMinimized && !isRunning) {
    return null;
  }

  // ========== 渲染 ==========

  return (
    <div className="surface-card rounded-2xl shadow-card overflow-hidden">
      {/* 头部 */}
      <div className="flex items-center justify-between p-4 border-b border-white/10">
        <div className="flex items-center gap-3">
          {isRunning ? (
            <Loader2 className="w-5 h-5 text-ember animate-spin" />
          ) : phase === "completed" ? (
            <CheckCircle className="w-5 h-5 text-green-500" />
          ) : phase === "failed" || phase === "cancelled" ? (
            <XCircle className="w-5 h-5 text-red-500" />
          ) : (
            <Play className="w-5 h-5 text-muted" />
          )}
          <h3 className="font-semibold text-shell">
            {isLoading && phase === "idle"
              ? "正在启动..."
              : isRunning && status?.status === "running"
                ? "正在生成..."
                : phase === "completed"
                  ? "生成完成"
                  : "一键生成"}
          </h3>
        </div>
        {isRunning && status?.status === "running" && (
          <button
            onClick={() => setIsMinimized(!isMinimized)}
            className="text-sm text-muted hover:text-shell transition-colors"
          >
            {isMinimized ? "展开" : "最小化"}
          </button>
        )}
      </div>

      {/* 内容（如果最小化则不显示） */}
      {!isMinimized && (
        <div className="p-4 space-y-4">
          {/* 空闲状态：显示开始按钮 */}
          {(phase === "idle" && !isLoading) && (
            <div className="text-center py-6">
              <p className="text-muted mb-4">
                点击下方按钮开始执行完整流水线（M01→M14），生成全部目标章节。
              </p>
              <button
                onClick={handleStart}
                className="inline-flex items-center gap-2 px-8 py-3 bg-ember text-ink rounded-xl font-semibold hover:bg-ember/90 transition-all duration-200 shadow-lg hover:shadow-xl"
              >
                <Play className="w-5 h-5" />
                开始生成
              </button>
              <p className="text-xs text-muted mt-2">
                目标章节数：{chaptersTotal} 章
              </p>
            </div>
          )}

          {/* 启动中状态：显示加载动画 */}
          {(phase === "idle" && isLoading) && (
            <div className="text-center py-8">
              <div className="inline-flex items-center justify-center w-16 h-16 mb-4 rounded-full bg-ember/10">
                <Loader2 className="w-8 h-8 text-ember animate-spin" />
              </div>
              <p className="font-medium text-shell mb-1">正在启动生成任务...</p>
              <p className="text-sm text-muted">请稍候，正在准备引擎</p>
            </div>
          )}

          {/* 错误提示 */}
          {error && (
            <div className="flex items-center gap-3 p-4 bg-red-500/10 border border-red-500/20 rounded-xl">
              <XCircle className="w-5 h-5 text-red-500 flex-shrink-0" />
              <div className="flex-1">
                <p className="text-sm font-medium text-red-500">发生错误</p>
                <p className="text-xs text-red-400 mt-1">{error}</p>
              </div>
              <button
                onClick={() => setError(null)}
                className="text-red-400 hover:text-red-500"
              >
                ×
              </button>
            </div>
          )}

          {/* 运行中状态：显示进度 */}
          {isRunning && status?.status === "running" && (
            <>
              {/* 当前阶段 */}
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted">当前阶段</span>
                <span className="font-medium flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin text-ember" />
                  {PHASE_LABELS[currentPhase as Phase] || currentPhase}
                </span>
              </div>

              {/* 当前引擎 */}
              {status?.currentEngine && (
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted">当前引擎</span>
                  <EngineName engineId={status.currentEngine} />
                </div>
              )}

              {/* 章节进度 */}
              {currentPhase === "generation" && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-muted">章节进度</span>
                    <span className="font-medium">
                      {chaptersCompleted} / {chaptersTotal} 章
                    </span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-ember h-2 rounded-full transition-all duration-300"
                      style={{ width: `${chapterProgress}%` }}
                      role="progressbar"
                      aria-valuenow={chapterProgress}
                      aria-valuemin={0}
                      aria-valuemax={100}
                    />
                  </div>
                </div>
              )}

              {/* 引擎状态列表 */}
              {status?.engines && status.engines.length > 0 && (
                <EngineStatusList engines={status.engines} />
              )}

              {/* 取消按钮 */}
              <button
                onClick={handleCancel}
                className="w-full inline-flex items-center justify-center gap-2 py-2 px-4 border border-red-300 text-red-600 rounded-xl hover:bg-red-50 transition-colors"
              >
                <Square className="w-4 h-4" />
                取消生成
              </button>
            </>
          )}

          {/* 完成状态 */}
          {phase === "completed" && (
            <div className="text-center py-6">
              <div className="inline-flex items-center justify-center w-16 h-16 mb-4 rounded-full bg-green-500/10">
                <CheckCircle className="w-8 h-8 text-green-500" />
              </div>
              <p className="font-medium text-green-600 text-lg">生成完成！</p>
              <p className="text-sm text-muted mt-1">
                已生成 {chaptersCompleted} 章
              </p>
              <button
                onClick={() => {
                  setStatus(null);
                  setError(null);
                }}
                className="mt-4 inline-flex items-center gap-2 px-4 py-2 text-sm text-ember hover:bg-ember/10 rounded-lg transition-colors"
              >
                <RefreshCw className="w-4 h-4" />
                重新开始
              </button>
            </div>
          )}

          {/* 失败状态 */}
          {(phase === "failed" || phase === "cancelled") && (
            <div className="text-center py-6">
              <div className="inline-flex items-center justify-center w-16 h-16 mb-4 rounded-full bg-red-500/10">
                <XCircle className="w-8 h-8 text-red-500" />
              </div>
              <p className="font-medium text-red-600 text-lg">
                {phase === "cancelled" ? "已取消" : "生成失败"}
              </p>
              {(status?.error || error) && (
                <p className="text-sm text-muted mt-1">{status?.error || error}</p>
              )}
              <button
                onClick={() => {
                  setError(null);
                  handleStart();
                }}
                className="mt-4 inline-flex items-center gap-2 px-6 py-2 bg-ember text-ink rounded-lg font-medium hover:bg-ember/90 transition-colors"
              >
                <RefreshCw className="w-4 h-4" />
                重新开始
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ========== 引擎名称组件 ==========

function EngineName({ engineId }: { engineId: string }) {
  const engineNames: Record<string, string> = {
    "engine.project-position": "M01 项目定位",
    "engine.theme": "M02 故事主题",
    "engine.world-rule": "M03 世界规则",
    "engine.cultivation": "M04 修炼体系",
    "engine.golden-finger": "M05 金手指",
    "engine.treasure": "M06 法宝体系",
    "engine.faction": "M07 势力配置",
    "engine.timeline": "M08 时间轴",
    "engine.volume-structure": "M09 分卷结构",
    "engine.character-state": "M10 人物状态",
    "engine.foreshadowing": "M11 伏笔",
    "engine.chapter-spec": "M12 章节规格",
    "engine.chapter-generation": "M13 章节生成",
    "engine.quality-review": "M14 质量审核",
  };

  return <span>{engineNames[engineId] || engineId}</span>;
}

// ========== 引擎状态列表组件 ==========

function EngineStatusList({ engines }: { engines: EngineProgress[] }) {
  return (
    <div className="space-y-2">
      <h4 className="text-sm font-medium">引擎状态</h4>
      <div className="max-h-40 overflow-y-auto space-y-1">
        {engines.map((engine) => (
          <div
            key={engine.engineId}
            className="flex items-center justify-between py-1 px-2 bg-white/5 rounded text-sm"
          >
            <span className="truncate flex-1">
              {engine.engineName || engine.engineId}
            </span>
            <EngineStatusBadge status={engine.status} />
          </div>
        ))}
      </div>
    </div>
  );
}

// ========== 引擎状态徽章组件 ==========

function EngineStatusBadge({ status }: { status: string }) {
  const config: Record<string, { label: string; className: string }> = {
    pending: { label: "等待", className: "text-gray-500" },
    running: { label: "执行中", className: "text-blue-600" },
    completed: { label: "完成", className: "text-green-600" },
    failed: { label: "失败", className: "text-red-600" },
  };

  const { label, className } = config[status] || { label: status, className: "text-gray-500" };

  return <span className={`text-xs ${className}`}>{label}</span>;
}
