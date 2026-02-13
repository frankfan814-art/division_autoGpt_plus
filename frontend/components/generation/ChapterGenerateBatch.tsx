/**
 * 批量生成配置组件
 *
 * 提供批量章节生成的配置界面
 */

"use client";

import { useState, useCallback } from "react";

// ========== 类型定义 ==========

/**
 * 批量生成配置
 */
interface BatchConfig {
  maxRewrites: number;
  minQualityScore: number;
  parallelMode: boolean;
  maxConcurrent: number;
}

/**
 * 组件 Props
 */
interface ChapterGenerateBatchProps {
  projectId: string;
  totalChapters: number;
  onGenerate: (startChapter: number, endChapter: number, config: BatchConfig) => void;
}

/**
 * 预设选项类型
 */
interface PresetOption {
  label: string;
  start: number;
  end: number;
}

// ========== 默认配置 ==========

const DEFAULT_CONFIG: BatchConfig = {
  maxRewrites: 3,
  minQualityScore: 60,
  parallelMode: false,
  maxConcurrent: 3,
};

// ========== 主组件 ==========

export default function ChapterGenerateBatch({
  projectId,
  totalChapters,
  onGenerate,
}: ChapterGenerateBatchProps) {
  const [startChapter, setStartChapter] = useState(1);
  const [endChapter, setEndChapter] = useState(10);
  const [config, setConfig] = useState<BatchConfig>(DEFAULT_CONFIG);
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 预设选项
  const presets: PresetOption[] = [
    { label: "前 10 章", start: 1, end: 10 },
    { label: "前 50 章", start: 1, end: 50 },
    { label: "下一批次", start: 11, end: 20 }, // 动态计算
  ];

  // ========== 事件处理器 ==========

  const handlePresetClick = useCallback((preset: PresetOption) => {
    setError(null);
    if (preset.label === "下一批次") {
      // 从数据库获取已完成的章节数
      // 这里简化处理，实际应从 API 获取
      setStartChapter(11);
      setEndChapter(20);
    } else {
      setStartChapter(preset.start);
      setEndChapter(preset.end);
    }
  }, []);

  const handleStartChapterChange = useCallback((value: string) => {
    const num = parseInt(value, 10);
    if (!isNaN(num)) {
      setStartChapter(num);
      setError(null);
    }
  }, []);

  const handleEndChapterChange = useCallback((value: string) => {
    const num = parseInt(value, 10);
    if (!isNaN(num)) {
      setEndChapter(num);
      setError(null);
    }
  }, []);

  const handleConfigChange = useCallback(<K extends keyof BatchConfig>(
    key: K,
    value: BatchConfig[K]
  ) => {
    setConfig((prev) => ({ ...prev, [key]: value }));
  }, []);

  const handleGenerate = useCallback(() => {
    // 验证输入
    if (startChapter < 1) {
      setError("起始章节必须大于 0");
      return;
    }

    if (endChapter > totalChapters) {
      setError(`结束章节不能超过 ${totalChapters}`);
      return;
    }

    if (startChapter > endChapter) {
      setError("起始章节不能大于结束章节");
      return;
    }

    const chapterCount = endChapter - startChapter + 1;
    if (chapterCount > 50) {
      setError("单次批量生成不能超过 50 章");
      return;
    }

    setError(null);
    onGenerate(startChapter, endChapter, config);
  }, [startChapter, endChapter, totalChapters, config, onGenerate]);

  // ========== 计算值 ==========

  const chapterCount = endChapter - startChapter + 1;
  const estimatedTime = Math.ceil(chapterCount * 2.5); // 假设每章 2.5 分钟

  const formatEstimatedTime = (minutes: number): string => {
    if (minutes > 60) {
      const hours = Math.floor(minutes / 60);
      const mins = minutes % 60;
      return `${hours} 小时 ${mins} 分钟`;
    }
    return `${minutes} 分钟`;
  };

  // ========== 渲染 ==========

  return (
    <div className="surface-card rounded-2xl p-6 shadow-card">
      <h3 className="text-lg font-semibold mb-4">批量生成章节</h3>

      <div className="space-y-6">
        {/* 快速预设 */}
        <div>
          <label className="block text-sm font-medium mb-2">快速预设</label>
          <div className="flex flex-wrap gap-2">
            {presets.map((preset) => (
              <button
                key={preset.label}
                onClick={() => handlePresetClick(preset)}
                className="px-4 py-2 text-sm bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
              >
                {preset.label}
              </button>
            ))}
          </div>
        </div>

        {/* 章节范围 */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label htmlFor="start-chapter" className="block text-sm font-medium mb-2">
              起始章节
            </label>
            <input
              id="start-chapter"
              type="number"
              min="1"
              max={totalChapters}
              value={startChapter}
              onChange={(e) => handleStartChapterChange(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary focus:border-transparent"
            />
          </div>

          <div>
            <label htmlFor="end-chapter" className="block text-sm font-medium mb-2">
              结束章节
            </label>
            <input
              id="end-chapter"
              type="number"
              min="1"
              max={totalChapters}
              value={endChapter}
              onChange={(e) => handleEndChapterChange(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary focus:border-transparent"
            />
          </div>
        </div>

        {/* 错误提示 */}
        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-600">
            {error}
          </div>
        )}

        {/* 范围预览 */}
        <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg" role="status">
          <div className="flex items-center justify-between text-sm">
            <span className="text-blue-800">将生成：</span>
            <span className="font-medium text-blue-900">
              第 {startChapter} 章 - 第 {endChapter} 章
            </span>
          </div>
          <div className="flex items-center justify-between text-sm mt-1">
            <span className="text-blue-800">共：</span>
            <span className="font-medium text-blue-900">
              {chapterCount} 章
            </span>
          </div>
          <div className="flex items-center justify-between text-sm mt-1">
            <span className="text-blue-800">预计耗时：</span>
            <span className="font-medium text-blue-900">
              {formatEstimatedTime(estimatedTime)}
            </span>
          </div>
        </div>

        {/* 高级配置 */}
        <details
          open={showAdvanced}
          onToggle={(e) => setShowAdvanced(e.currentTarget.open)}
        >
          <summary className="cursor-pointer font-medium mb-4 hover:text-primary">
            高级配置
          </summary>

          <div className="space-y-4 pl-4 border-l-2 border-gray-200">
            {/* 最大重写次数 */}
            <div>
              <label htmlFor="max-rewrites" className="block text-sm font-medium mb-2">
                最大重写次数
              </label>
              <select
                id="max-rewrites"
                value={config.maxRewrites}
                onChange={(e) => handleConfigChange("maxRewrites", parseInt(e.target.value, 10))}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg"
              >
                <option value={1}>1 次（快速）</option>
                <option value={2}>2 次</option>
                <option value={3}>3 次（推荐）</option>
                <option value={5}>5 次（高质量）</option>
              </select>
            </div>

            {/* 最低质量分数 */}
            <div>
              <label htmlFor="min-quality" className="block text-sm font-medium mb-2">
                最低质量分数
              </label>
              <div className="flex items-center gap-3">
                <input
                  id="min-quality"
                  type="range"
                  min="0"
                  max="100"
                  step="5"
                  value={config.minQualityScore}
                  onChange={(e) => handleConfigChange("minQualityScore", parseInt(e.target.value, 10))}
                  className="flex-1"
                />
                <span className="w-12 text-center font-medium" aria-live="polite">
                  {config.minQualityScore}
                </span>
              </div>
              <p className="text-xs text-muted mt-1">
                低于此分数的章节将触发重写
              </p>
            </div>

            {/* 并行模式 */}
            <div>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={config.parallelMode}
                  onChange={(e) => handleConfigChange("parallelMode", e.target.checked)}
                  className="w-4 h-4 text-primary rounded"
                />
                <span className="text-sm font-medium">并行生成模式</span>
              </label>
              <p className="text-xs text-muted mt-1 ml-6">
                同时生成多个章节，速度更快但需要更多资源
              </p>

              {config.parallelMode && (
                <div className="mt-3 ml-6">
                  <label htmlFor="max-concurrent" className="block text-sm mb-2">
                    最大并发数
                  </label>
                  <select
                    id="max-concurrent"
                    value={config.maxConcurrent}
                    onChange={(e) => handleConfigChange("maxConcurrent", parseInt(e.target.value, 10))}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg"
                  >
                    <option value={2}>2 个任务</option>
                    <option value={3}>3 个任务</option>
                    <option value={5}>5 个任务</option>
                  </select>
                </div>
              )}
            </div>
          </div>
        </details>

        {/* 生成按钮 */}
        <button
          onClick={handleGenerate}
          className="w-full py-3 px-4 bg-primary text-white rounded-lg font-medium hover:bg-primary/90 transition-colors"
        >
          开始批量生成
        </button>

        {/* 提示信息 */}
        <div className="text-xs text-muted space-y-1" role="note">
          <p>* 批量生成将在后台运行，您可以离开此页面</p>
          <p>* 生成进度可以在"批量任务"中查看</p>
          <p>* 建议单次生成不超过 20 章，以确保质量</p>
        </div>
      </div>
    </div>
  );
}

// 导出类型供其他组件使用
export type { BatchConfig, ChapterGenerateBatchProps };
