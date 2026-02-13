/**
 * 章节页面内容组件（客户端）
 *
 * 包含章节列表和生成面板
 */

"use client";

import { useState } from "react";
import ChapterListTable from "./ChapterListTable";
import ChapterGeneratePanel from "../generation/ChapterGeneratePanel";

interface ChaptersPageContentProps {
  projectId: string;
  chapters: Array<{
    id: string;
    chapterNumber: number;
    title: string | null;
    status: string | null;
    wordCount: number | null;
    rewriteCount?: number;
    qualityScore?: number | null;
    needsManualReview?: boolean;
  }>;
  qualityMap: Record<number, { score: number; passed: boolean }>;
}

export default function ChaptersPageContent({
  projectId,
  chapters,
  qualityMap,
}: ChaptersPageContentProps) {
  const [showGeneratePanel, setShowGeneratePanel] = useState(false);

  const totalChapters = 2000; // 从项目设置获取
  const currentChapter = chapters.length > 0 ? Math.max(...chapters.map((c) => c.chapterNumber)) + 1 : 1;

  return (
    <div className="space-y-10">
      {/* 章节列表 */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-xl font-semibold">章节列表</h2>
            <p className="text-sm text-muted">
              已完成 {chapters.length} 章 / 共 {totalChapters} 章
            </p>
          </div>

          <button
            onClick={() => setShowGeneratePanel(!showGeneratePanel)}
            className="px-4 py-2 bg-primary text-white rounded-lg font-medium hover:bg-primary/90 transition-colors"
          >
            {showGeneratePanel ? "隐藏生成面板" : "生成章节"}
          </button>
        </div>

        {chapters.length === 0 ? (
          <div className="surface-card rounded-2xl p-6 shadow-card">
            <div className="text-center py-8">
              <p className="text-muted mb-4">暂无章节记录</p>
              <button
                onClick={() => setShowGeneratePanel(true)}
                className="px-6 py-2 bg-primary text-white rounded-lg font-medium hover:bg-primary/90 transition-colors"
              >
                开始生成第一章
              </button>
            </div>
          </div>
        ) : (
          <ChapterListTable
            projectId={projectId}
            chapters={chapters}
            qualityMap={qualityMap}
          />
        )}
      </div>

      {/* 生成面板 */}
      {showGeneratePanel && (
        <div>
          <h2 className="text-xl font-semibold mb-4">章节生成</h2>
          <ChapterGeneratePanel
            projectId={projectId}
            currentChapter={currentChapter}
            totalChapters={totalChapters}
          />
        </div>
      )}
    </div>
  );
}
