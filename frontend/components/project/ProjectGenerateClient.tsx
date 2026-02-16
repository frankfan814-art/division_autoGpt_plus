/**
 * 项目总览页客户端组件
 *
 * 包含一键生成和内容预览功能的客户端交互
 */

"use client";

import { useState, useCallback } from "react";
import FullPipelinePanel from "@/components/generation/FullPipelinePanel";
import ContentPreviewDrawer from "@/components/generation/ContentPreviewDrawer";
import type { FullPipelineStatus } from "@/lib/api/types";

// ========== 类型定义 ==========

interface ProjectGenerateClientProps {
  projectId: string;
  totalChapters: number;
  completedChapters: number;
  engineOutputs?: Record<string, any>;
}

// ========== 主组件 ==========

export default function ProjectGenerateClient({
  projectId,
  totalChapters,
  completedChapters,
  engineOutputs = {},
}: ProjectGenerateClientProps) {
  const [showPreview, setShowPreview] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);

  // 开始生成回调
  const handleStart = useCallback(() => {
    setIsGenerating(true);
  }, []);

  // 生成完成回调
  const handleComplete = useCallback((status: FullPipelineStatus) => {
    setIsGenerating(false);
    // 可以在这里触发刷新或其他操作
  }, []);

  // 生成错误回调
  const handleError = useCallback((error: Error) => {
    setIsGenerating(false);
    console.error("Pipeline error:", error);
  }, []);

  return (
    <>
      {/* 操作按钮区域 */}
      <div className="flex items-center gap-3 mb-6">
        {/* 内容预览按钮 */}
        <button
          onClick={() => setShowPreview(true)}
          className="px-4 py-2 border border-gray-300 rounded-lg text-sm font-medium hover:bg-gray-50 transition-colors"
        >
          预览内容
        </button>

        {/* 状态显示 */}
        {completedChapters > 0 && (
          <span className="text-sm text-muted">
            已生成 {completedChapters} / {totalChapters} 章
          </span>
        )}
      </div>

      {/* 一键生成面板 */}
      <FullPipelinePanel
        projectId={projectId}
        totalChapters={totalChapters}
        completedChapters={completedChapters}
        onStart={handleStart}
        onComplete={handleComplete}
        onError={handleError}
      />

      {/* 内容预览抽屉 */}
      <ContentPreviewDrawer
        projectId={projectId}
        isOpen={showPreview}
        onClose={() => setShowPreview(false)}
        completedChapters={completedChapters}
        engineOutputs={engineOutputs}
      />
    </>
  );
}
