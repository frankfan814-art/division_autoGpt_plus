/**
 * 章节生成进度显示组件
 *
 * 实时显示章节生成的各个阶段和进度
 */

"use client";

import { useGenerationStore } from "@/lib/stores/generation-store";
import { useEffect } from "react";
import { useSSEProgress } from "@/lib/hooks/useSSEProgress";

// ========== 阶段配置 ==========

interface StageConfig {
  label: string;
  description: string;
  icon: string;
  color: string;
}

const STAGE_CONFIG: Record<string, StageConfig> = {
  idle: {
    label: "准备就绪",
    description: "等待开始生成",
    icon: "○",
    color: "text-gray-500",
  },
  validating: {
    label: "验证输入",
    description: "正在验证生成参数",
    icon: "◔",
    color: "text-blue-500",
  },
  submitting: {
    label: "提交任务",
    description: "正在提交生成任务",
    icon: "◑",
    color: "text-blue-500",
  },
  submitted: {
    label: "任务已提交",
    description: "任务已加入队列",
    icon: "●",
    color: "text-blue-500",
  },
  m12_spec: {
    label: "章节规格生成",
    description: "M12 引擎正在生成章节大纲和规格",
    icon: "◐",
    color: "text-indigo-500",
  },
  m13_generating: {
    label: "章节内容生成",
    description: "M13 引擎正在生成章节内容",
    icon: "◕",
    color: "text-purple-500",
  },
  m14_quality: {
    label: "质量审核",
    description: "M14 引擎正在进行质量审核",
    icon: "◎",
    color: "text-pink-500",
  },
  m10_state: {
    label: "人物状态更新",
    description: "M10 引擎正在更新人物状态",
    icon: "◌",
    color: "text-orange-500",
  },
  dual_track: {
    label: "双轨校验",
    description: "正在进行内容连贯性和人物一致性校验",
    icon: "◍",
    color: "text-amber-500",
  },
  rewriting: {
    label: "内容重写",
    description: "根据质量反馈进行内容重写",
    icon: "◎",
    color: "text-rose-500",
  },
  completed: {
    label: "生成完成",
    description: "章节已成功生成",
    icon: "●",
    color: "text-green-500",
  },
  error: {
    label: "生成失败",
    description: "生成过程中出现错误",
    icon: "✖",
    color: "text-red-500",
  },
  cancelled: {
    label: "已取消",
    description: "生成任务已取消",
    icon: "⊘",
    color: "text-gray-500",
  },
};

// ========== 主组件 ==========

export default function ChapterGenerateProgress() {
  const {
    chapter: state,
    resetChapterGeneration,
  } = useGenerationStore();

  const currentStageConfig = STAGE_CONFIG[state.stage] || STAGE_CONFIG.idle;

  // 当有 taskId 时启用 SSE
  const { isConnected, connectionError } = useSSEProgress({
    enabled: state.isGenerating,
    projectId: "", // 从上下文获取
    chapterNumber: state.chapterNumber || undefined,
    taskId: state.taskId || undefined,
  });

  // ========== 渲染 ==========

  return (
    <div className="surface-card rounded-2xl p-6 shadow-card">
      {/* 标题 */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-lg font-semibold">生成进度</h3>
          {state.chapterNumber && (
            <p className="text-sm text-muted">第 {state.chapterNumber} 章</p>
          )}
        </div>

        {/* 重置按钮 */}
        {state.stage === "completed" || state.stage === "error" || state.stage === "cancelled" ? (
          <button
            onClick={resetChapterGeneration}
            className="px-4 py-2 text-sm bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
          >
            开始新章节
          </button>
        ) : null}
      </div>

      {/* 当前阶段 */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-2">
          <span className={`text-2xl ${currentStageConfig.color}`}>
            {currentStageConfig.icon}
          </span>
          <div>
            <h4 className="font-semibold">{currentStageConfig.label}</h4>
            <p className="text-sm text-muted">{currentStageConfig.description}</p>
          </div>
        </div>

        {/* 进度条 */}
        <div className="mt-4">
          <div className="flex justify-between text-sm mb-2">
            <span>总体进度</span>
            <span>{state.progress.toFixed(0)}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className="bg-primary h-2 rounded-full transition-all duration-300"
              style={{ width: `${state.progress}%` }}
            />
          </div>
        </div>

        {/* 当前消息 */}
        {state.message && (
          <p className="mt-2 text-sm text-primary">{state.message}</p>
        )}
      </div>

      {/* 阶段流程图 */}
      <div className="mb-6">
        <h5 className="text-sm font-medium mb-3 text-muted uppercase tracking-wider">
          生成流程
        </h5>
        <div className="flex items-center justify-between text-xs">
          {[
            "m12_spec",
            "m13_generating",
            "m14_quality",
            "m10_state",
            "dual_track",
            "completed",
          ].map((stage, idx) => {
            const config = STAGE_CONFIG[stage] as StageConfig;
            const isActive = stage === state.stage;
            const isCompleted = getStageOrder(stage) < getStageOrder(state.stage);
            const isPending = getStageOrder(stage) > getStageOrder(state.stage);

            return (
              <div key={stage} className="flex-1 flex items-center">
                {/* 阶段节点 */}
                <div className="flex flex-col items-center flex-1">
                  <div
                    className={`w-8 h-8 rounded-full flex items-center justify-center text-xs mb-1 ${
                      isCompleted
                        ? "bg-green-500 text-white"
                        : isActive
                        ? "bg-primary text-white"
                        : "bg-gray-200 text-gray-500"
                    }`}
                  >
                    {isCompleted ? "✓" : idx + 1}
                  </div>
                  <span
                    className={`text-center ${
                      isActive ? "text-primary font-medium" : "text-muted"
                    }`}
                  >
                    {config.label}
                  </span>
                </div>

                {/* 连接线 */}
                {idx < 5 && (
                  <div
                    className={`flex-1 h-0.5 mx-1 ${
                      isCompleted ? "bg-green-500" : "bg-gray-200"
                    }`}
                  />
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 生成结果（完成时显示） */}
      {state.stage === "completed" && state.result && (
        <div className="space-y-4 p-4 bg-green-50 border border-green-200 rounded-lg">
          <h5 className="font-medium text-green-800">生成成功</h5>

          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-muted">字数：</span>
              <span className="font-medium">{state.result.wordCount}</span>
            </div>
            <div>
              <span className="text-muted">质量分数：</span>
              <span className="font-medium">{state.result.qualityScore}</span>
            </div>
            <div>
              <span className="text-muted">重写次数：</span>
              <span className="font-medium">{state.result.rewriteCount}</span>
            </div>
            <div>
              <span className="text-muted">状态：</span>
              <span
                className={`font-medium ${
                  state.result.isPassed ? "text-green-600" : "text-amber-600"
                }`}
              >
                {state.result.isPassed ? "通过" : "需审核"}
              </span>
            </div>
          </div>

          {/* 双轨校验结果 */}
          {state.dualTrackValidation && (
            <div className="mt-4 pt-4 border-t border-green-200">
              <h6 className="text-sm font-medium mb-2">双轨校验结果</h6>

              <div className="space-y-2 text-sm">
                <div className="flex items-center justify-between">
                  <span>内容连贯性</span>
                  <span
                    className={`font-medium ${
                      state.dualTrackValidation.coherencePassed
                        ? "text-green-600"
                        : "text-amber-600"
                    }`}
                  >
                    {state.dualTrackValidation.coherencePassed ? "通过" : "有问题"}
                  </span>
                </div>

                <div className="flex items-center justify-between">
                  <span>人物一致性</span>
                  <span
                    className={`font-medium ${
                      state.dualTrackValidation.characterPassed
                        ? "text-green-600"
                        : "text-amber-600"
                    }`}
                  >
                    {state.dualTrackValidation.characterPassed ? "通过" : "有问题"}
                  </span>
                </div>

                {/* 问题列表 */}
                {state.dualTrackValidation.issues.length > 0 && (
                  <div className="mt-3">
                    <p className="text-xs text-muted mb-1">发现的问题：</p>
                    <ul className="space-y-1">
                      {state.dualTrackValidation.issues.map((issue, idx) => (
                        <li
                          key={idx}
                          className={`text-xs p-2 rounded ${
                            issue.severity === "warning"
                              ? "bg-amber-50 text-amber-700"
                              : "bg-gray-50 text-gray-700"
                          }`}
                        >
                          {issue.description}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* 操作按钮 */}
          <div className="mt-4 flex gap-2">
            <a
              href={`/projects/${state.chapterNumber}/chapters/${state.chapterNumber}`}
              className="px-4 py-2 bg-primary text-white rounded-lg text-sm hover:bg-primary/90 transition-colors"
            >
              查看章节
            </a>
            {state.result.needsManualReview && (
              <a
                href={`/projects/${state.chapterNumber}/quality`}
                className="px-4 py-2 border border-amber-300 text-amber-700 rounded-lg text-sm hover:bg-amber-50 transition-colors"
              >
                查看质量报告
              </a>
            )}
          </div>
        </div>
      )}

      {/* 错误信息 */}
      {state.stage === "error" && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
          <h5 className="font-medium text-red-800 mb-2">生成失败</h5>
          <p className="text-sm text-red-600">{state.error?.message}</p>
          {state.error?.details && (
            <details className="mt-2">
              <summary className="text-xs cursor-pointer text-red-700">
                查看详情
              </summary>
              <pre className="mt-2 text-xs bg-red-100 p-2 rounded overflow-auto">
                {JSON.stringify(state.error.details, null, 2)}
              </pre>
            </details>
          )}
        </div>
      )}

      {/* SSE 连接状态 */}
      {state.isGenerating && (
        <div className="mt-4 flex items-center gap-2 text-xs text-muted">
          <div
            className={`w-2 h-2 rounded-full ${
              isConnected ? "bg-green-500 animate-pulse" : "bg-gray-400"
            }`}
          />
          <span>{isConnected ? "实时连接中" : "连接中..."}</span>
          {connectionError && (
            <span className="text-red-500">连接异常，请刷新页面</span>
          )}
        </div>
      )}

      {/* 进度历史（折叠） */}
      {state.history.length > 1 && (
        <details className="mt-4">
          <summary className="text-xs cursor-pointer text-muted">
            查看详细历史 ({state.history.length} 条)
          </summary>
          <div className="mt-2 space-y-1 max-h-40 overflow-y-auto">
            {state.history.map((item, idx) => (
              <div
                key={idx}
                className="text-xs flex items-center justify-between p-2 bg-white/5 rounded"
              >
                <span>{STAGE_CONFIG[item.stage]?.label || item.stage}</span>
                <span className="text-muted">{item.progress.toFixed(0)}%</span>
              </div>
            ))}
          </div>
        </details>
      )}
    </div>
  );
}

// ========== 辅助函数 ==========

function getStageOrder(stage: string): number {
  const order: Record<string, number> = {
    idle: 0,
    validating: 1,
    submitting: 2,
    submitted: 3,
    m12_spec: 4,
    m13_generating: 5,
    m14_quality: 6,
    m10_state: 7,
    dual_track: 8,
    rewriting: 9,
    completed: 10,
    error: 11,
    cancelled: 12,
  };
  return order[stage] ?? 0;
}
