/**
 * 章节生成状态管理 Store
 *
 * 使用 Zustand 管理章节生成的状态
 */

import { create } from "zustand";
import { devtools } from "zustand/middleware";

// ========== 类型定义 ==========

export type GenerationStage =
  | "idle"
  | "validating"
  | "submitting"
  | "submitted"
  | "m12_spec"
  | "m13_generating"
  | "m14_quality"
  | "m10_state"
  | "dual_track"
  | "rewriting"
  | "completed"
  | "error"
  | "cancelled";

export interface GenerationProgress {
  stage: GenerationStage;
  progress: number;
  message?: string;
  timestamp: number;
}

export interface GenerationError {
  code?: string;
  message: string;
  details?: Record<string, unknown>;
}

export interface ChapterGenerationState {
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
}

export interface BatchGenerationState {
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
}

export interface GenerationStore {
  // 单章节生成状态
  chapter: ChapterGenerationState;

  // 批量生成状态
  batch: BatchGenerationState;

  // 操作方法
  setChapterStage: (stage: GenerationStage) => void;
  setChapterProgress: (progress: number, message?: string) => void;
  setChapterResult: (result: ChapterGenerationState["result"]) => void;
  setChapterError: (error: GenerationError) => void;
  resetChapterGeneration: () => void;

  startBatchGeneration: (taskId: string, startChapter: number, endChapter: number) => void;
  updateBatchProgress: (completedChapters: number, progressPercentage: number) => void;
  setBatchStatus: (status: BatchGenerationState["status"]) => void;
  addBatchResult: (result: BatchGenerationState["results"][number]) => void;
  setBatchError: (error: string | null) => void;
  resetBatchGeneration: () => void;

  // 跟踪进度历史
  addProgressHistory: (progress: GenerationProgress) => void;
}

// ========== 创建 Store ==========

const initialChapterState: ChapterGenerationState = {
  chapterNumber: null,
  stage: "idle",
  progress: 0,
  message: null,
  result: null,
  error: null,
  dualTrackValidation: null,
  history: [],
  isGenerating: false,
  taskId: null,
  traceId: null,
};

const initialBatchState: BatchGenerationState = {
  isActive: false,
  taskId: null,
  status: null,
  startChapter: null,
  endChapter: null,
  totalChapters: null,
  completedChapters: null,
  progressPercentage: 0,
  error: null,
  results: [],
  startedAt: null,
  completedAt: null,
};

export const useGenerationStore = create<GenerationStore>()(
  devtools(
    (set, get) => ({
      // 初始状态
      chapter: initialChapterState,
      batch: initialBatchState,

      // 单章节生成操作
      setChapterStage: (stage) =>
        set((state) => {
          const progressUpdate = getStageProgress(stage);
          const newProgress: GenerationProgress = {
            stage,
            progress: progressUpdate,
            message: getStageMessage(stage),
            timestamp: Date.now(),
          };

          return {
            chapter: {
              ...state.chapter,
              stage,
              progress: progressUpdate,
              message: getStageMessage(stage),
              isGenerating: stage !== "idle" && stage !== "completed" && stage !== "error" && stage !== "cancelled",
              history: [...state.chapter.history, newProgress],
            },
          };
        }),

      setChapterProgress: (progress, message) =>
        set((state) => {
          const newProgress: GenerationProgress = {
            stage: state.chapter.stage,
            progress,
            message: message || state.chapter.message || undefined,
            timestamp: Date.now(),
          };

          return {
            chapter: {
              ...state.chapter,
              progress,
              message: message || state.chapter.message,
              history: [...state.chapter.history, newProgress],
            },
          };
        }),

      setChapterResult: (result) =>
        set((state) => ({
          chapter: {
            ...state.chapter,
            result,
            stage: "completed",
            progress: 100,
            message: "生成完成",
            isGenerating: false,
          },
        })),

      setChapterError: (error) =>
        set((state) => ({
          chapter: {
            ...state.chapter,
            error,
            stage: "error",
            isGenerating: false,
          },
        })),

      resetChapterGeneration: () =>
        set(() => ({
          chapter: initialChapterState,
        })),

      // 批量生成操作
      startBatchGeneration: (taskId, startChapter, endChapter) =>
        set(() => ({
          batch: {
            ...initialBatchState,
            isActive: true,
            taskId,
            status: "running",
            startChapter,
            endChapter,
            totalChapters: endChapter - startChapter + 1,
            completedChapters: 0,
            progressPercentage: 0,
            startedAt: Date.now(),
          },
        })),

      updateBatchProgress: (completedChapters, progressPercentage) =>
        set((state) => ({
          batch: {
            ...state.batch,
            completedChapters,
            progressPercentage,
          },
        })),

      setBatchStatus: (status) =>
        set((state) => ({
          batch: {
            ...state.batch,
            status,
            isActive: status === "running",
            completedAt: status === "completed" || status === "partial" || status === "failed" ? Date.now() : null,
          },
        })),

      addBatchResult: (result) =>
        set((state) => ({
          batch: {
            ...state.batch,
            results: [...state.batch.results, result],
          },
        })),

      setBatchError: (error) =>
        set((state) => ({
          batch: {
            ...state.batch,
            error,
            status: error ? "failed" : state.batch.status,
          },
        })),

      resetBatchGeneration: () =>
        set(() => ({
          batch: initialBatchState,
        })),

      // 进度历史
      addProgressHistory: (progress) =>
        set((state) => ({
          chapter: {
            ...state.chapter,
            history: [...state.chapter.history, progress],
          },
        })),
    }),
    {
      name: "generation-store",
    }
  )
);

// ========== 辅助函数 ==========

function getStageProgress(stage: GenerationStage): number {
  const progressMap: Record<GenerationStage, number> = {
    idle: 0,
    validating: 5,
    submitting: 10,
    submitted: 15,
    m12_spec: 25,
    m13_generating: 50,
    m14_quality: 75,
    m10_state: 85,
    dual_track: 90,
    rewriting: 95,
    completed: 100,
    error: 0,
    cancelled: 0,
  };
  return progressMap[stage];
}

function getStageMessage(stage: GenerationStage): string {
  const messageMap: Record<GenerationStage, string> = {
    idle: "准备就绪",
    validating: "正在验证输入",
    submitting: "正在提交任务",
    submitted: "任务已提交",
    m12_spec: "正在生成章节规格",
    m13_generating: "正在生成章节内容",
    m14_quality: "正在进行质量审核",
    m10_state: "正在更新人物状态",
    dual_track: "正在执行双轨校验",
    rewriting: "正在重写内容",
    completed: "生成完成",
    error: "生成失败",
    cancelled: "已取消",
  };
  return messageMap[stage];
}

// ========== Selectors ==========

export const selectChapterProgress = (state: GenerationStore) => state.chapter.progress;
export const selectChapterStage = (state: GenerationStore) => state.chapter.stage;
export const selectChapterIsGenerating = (state: GenerationStore) => state.chapter.isGenerating;
export const selectChapterResult = (state: GenerationStore) => state.chapter.result;
export const selectChapterError = (state: GenerationStore) => state.chapter.error;

export const selectBatchProgress = (state: GenerationStore) => state.batch.progressPercentage;
export const selectBatchStatus = (state: GenerationStore) => state.batch.status;
export const selectBatchIsActive = (state: GenerationStore) => state.batch.isActive;
export const selectBatchResults = (state: GenerationStore) => state.batch.results;
