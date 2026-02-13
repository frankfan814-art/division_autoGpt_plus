/**
 * 章节生成面板组件
 *
 * 提供单章节和批量章节生成功能的 UI
 */

"use client";

import { useState, useCallback } from "react";
import { useGenerationStore } from "@/lib/stores/generation-store";
import { generateChapter, batchGenerateChapters } from "@/lib/api/generation";
import type { ChapterGenerationConfig } from "@/lib/api/generation";
import ChapterGenerateProgress from "./ChapterGenerateProgress";
import ChapterGenerateBatch, { type BatchConfig } from "./ChapterGenerateBatch";

// ========== 类型定义 ==========

interface ChapterGeneratePanelProps {
  projectId: string;
  currentChapter?: number;
  totalChapters?: number;
}

type TabType = "single" | "batch";

// ========== 主组件 ==========

export default function ChapterGeneratePanel({
  projectId,
  currentChapter = 1,
  totalChapters = 2000,
}: ChapterGeneratePanelProps) {
  const [activeTab, setActiveTab] = useState<TabType>("single");
  const [chapterNumber, setChapterNumber] = useState(currentChapter);

  // 从 store 获取状态和方法
  const {
    chapter: chapterState,
    batch: batchState,
    setChapterStage,
    setChapterProgress,
    setChapterResult,
    setChapterError,
    resetChapterGeneration,
    resetBatchGeneration,
  } = useGenerationStore();

  const isGenerating = chapterState.isGenerating || batchState.isActive;

  // ========== 单章节生成 ==========

  /**
   * 处理单章节生成
   */
  const handleSingleGenerate = useCallback(async () => {
    try {
      resetChapterGeneration();
      setChapterStage("validating");

      // 生成配置
      const config: ChapterGenerationConfig = {
        maxRewrites: 3,
        minQualityScore: 60,
      };

      const result = await generateChapter(projectId, {
        chapterNumber,
        includeQuality: true,
        config,
      });

      // 使用 store 的 action 来更新状态，而不是直接调用 setState
      setChapterResult({
        chapterId: result.chapterId,
        wordCount: result.wordCount,
        qualityScore: result.qualityScore,
        isPassed: result.isPassed,
        rewriteCount: result.rewriteCount,
        needsManualReview: result.needsManualReview,
      });

      // 更新双轨校验结果 - 使用 store action
      useGenerationStore.setState((state) => ({
        chapter: {
          ...state.chapter,
          dualTrackValidation: {
            overallPassed: result.dualTrackValidation.overall_passed,
            coherencePassed: result.dualTrackValidation.track1_coherence.passed,
            characterPassed: result.dualTrackValidation.track2_character_consistency.passed,
            issues: [
              ...result.dualTrackValidation.track1_coherence.issues,
              ...result.dualTrackValidation.track2_character_consistency.issues,
            ],
          },
          stage: "completed",
          progress: 100,
          isGenerating: false,
        },
      }));

    } catch (error) {
      console.error("Generation failed:", error);
      setChapterError({
        message: error instanceof Error ? error.message : "生成失败",
      });
    }
  }, [projectId, chapterNumber, resetChapterGeneration, setChapterStage, setChapterResult, setChapterError]);

  // ========== 批量生成 ==========

  /**
   * 处理批量生成
   */
  const handleBatchGenerate = useCallback(async (
    startChapter: number,
    endChapter: number,
    config: BatchConfig
  ) => {
    try {
      resetBatchGeneration();

      const result = await batchGenerateChapters(projectId, {
        startChapter,
        endChapter,
        includeQuality: true,
        config: {
          maxRewrites: config.maxRewrites || 3,
          minQualityScore: config.minQualityScore || 60,
        },
      });

      // 使用 store action 启动批量生成
      useGenerationStore.getState().startBatchGeneration(
        result.taskId,
        startChapter,
        endChapter
      );
    } catch (error) {
      console.error("Batch generation failed:", error);
      useGenerationStore.getState().setBatchError(
        error instanceof Error ? error.message : "批量生成失败"
      );
    }
  }, [projectId, resetBatchGeneration]);

  // ========== Tab 切换 ==========

  const handleTabChange = useCallback((tab: TabType) => {
    if (!isGenerating) {
      setActiveTab(tab);
    }
  }, [isGenerating]);

  // ========== 章节号变更 ==========

  const handleChapterNumberChange = useCallback((value: string) => {
    const num = parseInt(value, 10);
    if (!isNaN(num) && num >= 1 && num <= totalChapters) {
      setChapterNumber(num);
    }
  }, [totalChapters]);

  // ========== 渲染 ==========

  return (
    <div className="space-y-6">
      {/* 标签切换 */}
      <div className="flex border-b border-gray-200">
        <button
          onClick={() => handleTabChange("single")}
          className={`px-6 py-3 font-medium text-sm transition-colors ${
            activeTab === "single"
              ? "border-b-2 border-primary text-primary"
              : "text-muted hover:text-foreground"
          }`}
          disabled={isGenerating}
          aria-selected={activeTab === "single"}
          role="tab"
        >
          单章节生成
        </button>
        <button
          onClick={() => handleTabChange("batch")}
          className={`px-6 py-3 font-medium text-sm transition-colors ${
            activeTab === "batch"
              ? "border-b-2 border-primary text-primary"
              : "text-muted hover:text-foreground"
          }`}
          disabled={isGenerating}
          aria-selected={activeTab === "batch"}
          role="tab"
        >
          批量生成
        </button>
      </div>

      {/* 内容区域 */}
      {activeTab === "single" ? (
        <div className="space-y-6">
          {/* 单章节生成表单 */}
          <div className="surface-card rounded-2xl p-6 shadow-card">
            <h3 className="text-lg font-semibold mb-4">生成章节</h3>

            <div className="space-y-4">
              {/* 章节号输入 */}
              <div>
                <label htmlFor="chapter-number" className="block text-sm font-medium mb-2">
                  章节号
                </label>
                <input
                  id="chapter-number"
                  type="number"
                  min="1"
                  max={totalChapters}
                  value={chapterNumber}
                  onChange={(e) => handleChapterNumberChange(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary focus:border-transparent"
                  disabled={isGenerating}
                />
                <p className="text-xs text-muted mt-1">
                  当前项目共 {totalChapters} 章
                </p>
              </div>

              {/* 生成配置（可选） */}
              <details className="text-sm">
                <summary className="cursor-pointer font-medium mb-2 hover:text-primary">
                  高级配置
                </summary>
                <div className="space-y-3 pl-4 border-l-2 border-gray-200">
                  <div>
                    <label htmlFor="max-rewrites" className="block mb-1">最大重写次数</label>
                    <select
                      id="max-rewrites"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                      disabled={isGenerating}
                      defaultValue="3"
                    >
                      <option value="1">1 次</option>
                      <option value="2">2 次</option>
                      <option value="3">3 次（推荐）</option>
                      <option value="5">5 次</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="min-quality" className="block mb-1">最低质量分数</label>
                    <input
                      id="min-quality"
                      type="number"
                      min="0"
                      max="100"
                      defaultValue="60"
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm"
                      disabled={isGenerating}
                    />
                  </div>
                </div>
              </details>

              {/* 生成按钮 */}
              <button
                onClick={handleSingleGenerate}
                disabled={isGenerating}
                className="w-full py-3 px-4 bg-primary text-white rounded-lg font-medium hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {isGenerating ? "生成中..." : "开始生成"}
              </button>
            </div>
          </div>

          {/* 生成进度 */}
          {chapterState.stage !== "idle" && (
            <ChapterGenerateProgress />
          )}
        </div>
      ) : (
        <div className="space-y-6">
          {/* 批量生成组件 */}
          <ChapterGenerateBatch
            projectId={projectId}
            totalChapters={totalChapters}
            onGenerate={handleBatchGenerate}
          />

          {/* 批量进度 */}
          {batchState.isActive && (
            <BatchProgressDisplay batchState={batchState} />
          )}
        </div>
      )}
    </div>
  );
}

// ========== 批量进度显示组件 ==========

interface BatchProgressDisplayProps {
  batchState: {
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

function BatchProgressDisplay({ batchState }: BatchProgressDisplayProps) {
  return (
    <div className="surface-card rounded-2xl p-6 shadow-card">
      <h3 className="text-lg font-semibold mb-4">批量生成进度</h3>
      <div className="space-y-4">
        {/* 进度条 */}
        <div>
          <div className="flex justify-between text-sm mb-2">
            <span>完成进度</span>
            <span>{batchState.progressPercentage.toFixed(1)}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className="bg-primary h-2 rounded-full transition-all duration-300"
              style={{ width: `${batchState.progressPercentage}%` }}
              role="progressbar"
              aria-valuenow={batchState.progressPercentage}
              aria-valuemin={0}
              aria-valuemax={100}
            />
          </div>
        </div>

        {/* 状态信息 */}
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <span className="text-muted">已完成：</span>
            <span className="font-medium">
              {batchState.completedChapters} / {batchState.totalChapters} 章
            </span>
          </div>
          <div>
            <span className="text-muted">状态：</span>
            <BatchStatusBadge status={batchState.status} />
          </div>
        </div>

        {/* 错误信息 */}
        {batchState.error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
            {batchState.error}
          </div>
        )}

        {/* 结果列表 */}
        {batchState.results.length > 0 && (
          <BatchResultsList results={batchState.results} />
        )}
      </div>
    </div>
  );
}

// ========== 批量状态徽章 ==========

type BatchStatus = "running" | "completed" | "partial" | "failed" | "pending" | null;

function BatchStatusBadge({ status }: { status: BatchStatus }) {
  const statusConfig: Record<NonNullable<BatchStatus>, { label: string; className: string }> = {
    pending: { label: "等待中", className: "text-gray-600" },
    running: { label: "进行中", className: "text-blue-600" },
    completed: { label: "已完成", className: "text-green-600" },
    partial: { label: "部分完成", className: "text-yellow-600" },
    failed: { label: "失败", className: "text-red-600" },
  };

  if (!status) return null;

  const config = statusConfig[status];
  return <span className={`font-medium ${config.className}`}>{config.label}</span>;
}

// ========== 批量结果列表 ==========

interface BatchResult {
  chapterNumber: number;
  success: boolean;
  qualityScore?: number;
  error?: string;
}

function BatchResultsList({ results }: { results: BatchResult[] }) {
  return (
    <div>
      <h4 className="font-medium text-sm mb-2">最近结果</h4>
      <ul className="space-y-2 max-h-60 overflow-y-auto" role="list">
        {results.slice(-10).reverse().map((result, idx) => (
          <li
            key={`${result.chapterNumber}-${idx}`}
            className="flex items-center justify-between p-2 bg-white/5 rounded-lg text-sm"
          >
            <span>第 {result.chapterNumber} 章</span>
            <div className="flex items-center gap-2">
              {result.success ? (
                <>
                  <span className="text-green-600" aria-label="成功">✓</span>
                  {result.qualityScore !== undefined && (
                    <span className="text-muted">{result.qualityScore}分</span>
                  )}
                </>
              ) : (
                <span className="text-red-600">✗ {result.error}</span>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
