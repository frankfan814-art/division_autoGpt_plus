/**
 * 内容预览侧边抽屉组件
 *
 * 提供一键生成内容的预览功能，包括：
 * - Tab 切换：基础设定 / 规划 / 章节 / 质量
 * - 各引擎输出内容预览
 * - Prompt 预览功能
 */

"use client";

import { useState, useCallback, useEffect } from "react";
import { getEnginePrompt } from "@/lib/api/pipeline";
import type { EnginePromptPreview } from "@/lib/api/types";

// ========== 类型定义 ==========

interface ContentPreviewDrawerProps {
  projectId: string;
  isOpen: boolean;
  onClose: () => void;
  /** 已完成的章节数 */
  completedChapters?: number;
  /** 引擎输出数据（从外部传入） */
  engineOutputs?: Record<string, any>;
}

type TabType = "settings" | "planning" | "chapters" | "quality";

// ========== 引擎 ID 映射 ==========

const FOUNDATION_ENGINES = [
  { id: "engine.project-position", name: "M01 项目定位" },
  { id: "engine.theme", name: "M02 故事主题" },
  { id: "engine.world-rule", name: "M03 世界规则" },
  { id: "engine.cultivation", name: "M04 修炼体系" },
  { id: "engine.golden-finger", name: "M05 金手指" },
  { id: "engine.treasure", name: "M06 法宝体系" },
  { id: "engine.faction", name: "M07 势力配置" },
];

const PLANNING_ENGINES = [
  { id: "engine.timeline", name: "M08 时间轴" },
  { id: "engine.volume-structure", name: "M09 分卷结构" },
  { id: "engine.character-state", name: "M10 人物状态" },
  { id: "engine.foreshadowing", name: "M11 伏笔" },
  { id: "engine.chapter-spec", name: "M12 章节规格" },
];

// ========== 主组件 ==========

export default function ContentPreviewDrawer({
  projectId,
  isOpen,
  onClose,
  completedChapters = 0,
  engineOutputs = {},
}: ContentPreviewDrawerProps) {
  const [activeTab, setActiveTab] = useState<TabType>("settings");
  const [selectedEngine, setSelectedEngine] = useState<string | null>(null);
  const [promptPreview, setPromptPreview] = useState<EnginePromptPreview | null>(null);
  const [isLoadingPrompt, setIsLoadingPrompt] = useState(false);

  // 加载 Prompt 预览
  const loadPromptPreview = useCallback(async (engineId: string) => {
    setIsLoadingPrompt(true);
    try {
      const response = await getEnginePrompt(projectId, engineId);
      if (response.success) {
        setPromptPreview(response.data);
        setSelectedEngine(engineId);
      }
    } catch (error) {
      console.error("Failed to load prompt preview:", error);
    } finally {
      setIsLoadingPrompt(false);
    }
  }, [projectId]);

  // 关闭 Prompt 预览
  const closePromptPreview = useCallback(() => {
    setSelectedEngine(null);
    setPromptPreview(null);
  }, []);

  // ESC 键关闭
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (selectedEngine) {
          closePromptPreview();
        } else if (isOpen) {
          onClose();
        }
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, selectedEngine, onClose, closePromptPreview]);

  if (!isOpen) return null;

  // ========== 渲染 ==========

  return (
    <>
      {/* 遮罩层 */}
      <div
        className="fixed inset-0 bg-black/50 z-40"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* 抽屉 */}
      <div
        className="fixed right-0 top-0 h-full w-full max-w-2xl bg-white shadow-xl z-50 flex flex-col"
        role="dialog"
        aria-modal="true"
        aria-label="内容预览"
      >
        {/* 头部 */}
        <div className="flex items-center justify-between p-4 border-b">
          <h2 className="text-lg font-semibold">内容预览</h2>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 rounded-lg"
            aria-label="关闭"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {/* Tab 导航 */}
        <div className="flex border-b">
          {[
            { id: "settings" as TabType, label: "基础设定" },
            { id: "planning" as TabType, label: "规划" },
            { id: "chapters" as TabType, label: "章节" },
            { id: "quality" as TabType, label: "质量" },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-3 text-sm font-medium transition-colors ${
                activeTab === tab.id
                  ? "border-b-2 border-primary text-primary"
                  : "text-muted hover:text-foreground"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* 内容区域 */}
        <div className="flex-1 overflow-y-auto p-4">
          {activeTab === "settings" && (
            <EnginePreviewList
              engines={FOUNDATION_ENGINES}
              engineOutputs={engineOutputs}
              onSelectPrompt={loadPromptPreview}
            />
          )}
          {activeTab === "planning" && (
            <EnginePreviewList
              engines={PLANNING_ENGINES}
              engineOutputs={engineOutputs}
              onSelectPrompt={loadPromptPreview}
            />
          )}
          {activeTab === "chapters" && (
            <ChapterPreviewList
              projectId={projectId}
              completedChapters={completedChapters}
            />
          )}
          {activeTab === "quality" && (
            <QualityPreviewList projectId={projectId} />
          )}
        </div>
      </div>

      {/* Prompt 预览弹窗 */}
      {selectedEngine && promptPreview && (
        <PromptPreviewModal
          preview={promptPreview}
          isLoading={isLoadingPrompt}
          onClose={closePromptPreview}
        />
      )}
    </>
  );
}

// ========== 引擎预览列表组件 ==========

interface EnginePreviewListProps {
  engines: Array<{ id: string; name: string }>;
  engineOutputs: Record<string, any>;
  onSelectPrompt: (engineId: string) => void;
}

function EnginePreviewList({
  engines,
  engineOutputs,
  onSelectPrompt,
}: EnginePreviewListProps) {
  return (
    <div className="space-y-4">
      {engines.map((engine) => {
        const output = engineOutputs[engine.id];
        const hasOutput = output && Object.keys(output).length > 0;

        return (
          <div
            key={engine.id}
            className="border rounded-lg overflow-hidden"
          >
            {/* 引擎头部 */}
            <div className="flex items-center justify-between p-3 bg-gray-50">
              <span className="font-medium">{engine.name}</span>
              <button
                onClick={() => onSelectPrompt(engine.id)}
                className="text-sm text-primary hover:underline"
              >
                查看 Prompt
              </button>
            </div>

            {/* 引擎输出内容 */}
            <div className="p-3">
              {hasOutput ? (
                <pre className="text-sm whitespace-pre-wrap overflow-x-auto max-h-60 overflow-y-auto">
                  {typeof output === "string"
                    ? output
                    : JSON.stringify(output, null, 2)}
                </pre>
              ) : (
                <p className="text-sm text-muted">尚未生成内容</p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ========== 章节预览列表组件 ==========

interface ChapterPreviewListProps {
  projectId: string;
  completedChapters: number;
}

function ChapterPreviewList({ projectId, completedChapters }: ChapterPreviewListProps) {
  // 这里可以扩展为从 API 获取章节列表
  const chapters = Array.from({ length: completedChapters }, (_, i) => ({
    number: i + 1,
    title: `第 ${i + 1} 章`,
    wordCount: Math.floor(Math.random() * 1000) + 2000,
    qualityScore: Math.floor(Math.random() * 30) + 60,
  }));

  if (chapters.length === 0) {
    return (
      <div className="text-center py-8 text-muted">
        尚未生成任何章节
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <p className="text-sm text-muted mb-4">
        已生成 {completedChapters} 章
      </p>
      <ul className="space-y-2">
        {chapters.map((chapter) => (
          <li
            key={chapter.number}
            className="flex items-center justify-between p-3 border rounded-lg hover:bg-gray-50"
          >
            <div>
              <span className="font-medium">{chapter.title}</span>
              <span className="text-sm text-muted ml-2">
                {chapter.wordCount} 字
              </span>
            </div>
            <div className="flex items-center gap-3">
              <span
                className={`text-sm ${
                  chapter.qualityScore >= 70
                    ? "text-green-600"
                    : chapter.qualityScore >= 50
                    ? "text-yellow-600"
                    : "text-red-600"
                }`}
              >
                {chapter.qualityScore} 分
              </span>
              <button className="text-sm text-primary hover:underline">
                预览
              </button>
              <button className="text-sm text-primary hover:underline">
                Prompt
              </button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ========== 质量预览列表组件 ==========

interface QualityPreviewListProps {
  projectId: string;
}

function QualityPreviewList({ projectId }: QualityPreviewListProps) {
  // 这里可以扩展为从 API 获取质量报告
  return (
    <div className="space-y-4">
      <div className="text-center py-8 text-muted">
        <p>质量报告预览功能开发中</p>
        <p className="text-sm mt-2">
          将显示各章节的质量评分、问题列表、改进建议
        </p>
      </div>
    </div>
  );
}

// ========== Prompt 预览弹窗组件 ==========

interface PromptPreviewModalProps {
  preview: EnginePromptPreview | null;
  isLoading: boolean;
  onClose: () => void;
}

function PromptPreviewModal({
  preview,
  isLoading,
  onClose,
}: PromptPreviewModalProps) {
  const [activeSection, setActiveSection] = useState<"template" | "variables" | "output">("template");

  if (!preview && !isLoading) return null;

  return (
    <div className="fixed inset-0 bg-black/50 z-60 flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-3xl max-h-[80vh] flex flex-col">
        {/* 头部 */}
        <div className="flex items-center justify-between p-4 border-b">
          <h3 className="font-semibold">
            {preview?.engineName || "Prompt 预览"}
          </h3>
          <button
            onClick={onClose}
            className="p-2 hover:bg-gray-100 rounded-lg"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {/* Tab */}
        <div className="flex border-b">
          {[
            { id: "template" as const, label: "模板" },
            { id: "variables" as const, label: "变量" },
            { id: "output" as const, label: "输出" },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveSection(tab.id)}
              className={`px-4 py-2 text-sm ${
                activeSection === tab.id
                  ? "border-b-2 border-primary text-primary"
                  : "text-muted"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* 内容 */}
        <div className="flex-1 overflow-y-auto p-4">
          {isLoading ? (
            <div className="text-center py-8 text-muted">加载中...</div>
          ) : (
            <>
              {activeSection === "template" && (
                <div>
                  {preview?.templateContent ? (
                    <pre className="text-sm whitespace-pre-wrap bg-gray-50 p-4 rounded-lg overflow-x-auto">
                      {preview.templateContent}
                    </pre>
                  ) : (
                    <p className="text-muted">模板内容不可用</p>
                  )}
                </div>
              )}
              {activeSection === "variables" && (
                <div>
                  {preview?.variables ? (
                    <pre className="text-sm whitespace-pre-wrap bg-gray-50 p-4 rounded-lg overflow-x-auto">
                      {JSON.stringify(preview.variables, null, 2)}
                    </pre>
                  ) : (
                    <p className="text-muted">变量信息不可用</p>
                  )}
                </div>
              )}
              {activeSection === "output" && (
                <div>
                  {preview?.lastOutputData ? (
                    <pre className="text-sm whitespace-pre-wrap bg-gray-50 p-4 rounded-lg overflow-x-auto">
                      {JSON.stringify(preview.lastOutputData, null, 2)}
                    </pre>
                  ) : (
                    <p className="text-muted">尚无输出数据</p>
                  )}
                </div>
              )}
            </>
          )}
        </div>

        {/* 底部信息 */}
        {preview?.lastExecutedAt && (
          <div className="p-3 border-t text-xs text-muted">
            最近执行: {new Date(preview.lastExecutedAt).toLocaleString()}
          </div>
        )}
      </div>
    </div>
  );
}
