/**
 * 质量报告详情组件
 *
 * 显示质量报告的完整信息，包括各项评分、问题列表和建议
 */

"use client";

import { type QualityReportDetail } from "@/lib/api/quality-review";

interface QualityReportDetailProps {
  report: QualityReportDetail;
  projectId: string;
}

export default function QualityReportDetailComponent({
  report,
  projectId,
}: QualityReportDetailProps) {
  // ========== 辅助函数 ==========

  const getScoreColor = (score: number) => {
    if (score >= 80) return "text-green-600";
    if (score >= 60) return "text-amber-600";
    return "text-red-600";
  };

  const getScoreBackground = (score: number) => {
    if (score >= 80) return "bg-green-50 border-green-200";
    if (score >= 60) return "bg-amber-50 border-amber-200";
    return "bg-red-50 border-red-200";
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "critical":
        return "bg-red-100 text-red-800 border-red-200";
      case "warning":
        return "bg-amber-100 text-amber-800 border-amber-200";
      case "info":
        return "bg-blue-100 text-blue-800 border-blue-200";
      default:
        return "bg-gray-100 text-gray-800 border-gray-200";
    }
  };

  // ========== 渲染 ==========

  return (
    <div className="space-y-6">
      {/* 总体评分 */}
      <div className={`p-6 rounded-xl border ${getScoreBackground(report.overallScore)}`}>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold">总体评分</h3>
          <div
            className={`text-4xl font-bold ${getScoreColor(report.overallScore)}`}
          >
            {report.overallScore.toFixed(1)}
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-sm">状态:</span>
          <span
            className={`px-3 py-1 rounded-full text-sm font-medium ${
              report.isPassed
                ? "bg-green-100 text-green-700"
                : "bg-red-100 text-red-700"
            }`}
          >
            {report.isPassed ? "✓ 通过" : "✗ 未通过"}
          </span>

          {report.needsRewrite && (
            <span className="px-3 py-1 rounded-full text-sm font-medium bg-amber-100 text-amber-700">
              需要重写
            </span>
          )}
        </div>
      </div>

      {/* 维度评分 */}
      {report.dimensionScores && Object.keys(report.dimensionScores).length > 0 && (
        <div className="surface-card rounded-2xl p-6 shadow-card">
          <h3 className="text-lg font-semibold mb-4">维度评分</h3>

          <div className="space-y-4">
            {Object.entries(report.dimensionScores).map(([dimension, score]) => (
              <div key={dimension}>
                <div className="flex items-center justify-between text-sm mb-2">
                  <span className="font-medium">{dimension}</span>
                  <span className={`font-bold ${getScoreColor(score as number)}`}>
                    {(score as number).toFixed(1)}
                  </span>
                </div>
                <div className="w-full bg-gray-200 rounded-full h-2">
                  <div
                    className={`h-2 rounded-full transition-all duration-300 ${
                      (score as number) >= 80
                        ? "bg-green-500"
                        : (score as number) >= 60
                        ? "bg-amber-500"
                        : "bg-red-500"
                    }`}
                    style={{ width: `${score}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 问题列表 */}
      {report.issues && report.issues.length > 0 && (
        <div className="surface-card rounded-2xl p-6 shadow-card">
          <h3 className="text-lg font-semibold mb-4">
            发现的问题 ({report.issues.length})
          </h3>

          <div className="space-y-3">
            {report.issues.map((issue, idx) => (
              <div
                key={idx}
                className={`p-4 rounded-lg border ${getSeverityColor(issue.severity)}`}
              >
                <div className="flex items-start justify-between mb-2">
                  <div>
                    <span className="font-medium">{issue.type}</span>
                    {issue.location && (
                      <span className="ml-2 text-sm opacity-75">
                        位置: {issue.location}
                      </span>
                    )}
                  </div>
                  <span className="text-xs px-2 py-1 rounded bg-white/50">
                    {issue.severity}
                  </span>
                </div>
                <p className="text-sm">{issue.description}</p>
                {issue.suggestion && (
                  <div className="mt-2 text-sm p-2 bg-white/50 rounded">
                    <span className="font-medium">建议：</span>
                    {issue.suggestion}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 违规规则 */}
      {report.violatedRules && report.violatedRules.length > 0 && (
        <div className="surface-card rounded-2xl p-6 shadow-card">
          <h3 className="text-lg font-semibold mb-4">
            违规规则 ({report.violatedRules.length})
          </h3>

          <ul className="space-y-2">
            {report.violatedRules.map((rule, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700"
              >
                <span className="text-red-500">✗</span>
                <span>{rule}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* 改进建议 */}
      {report.suggestions && report.suggestions.length > 0 && (
        <div className="surface-card rounded-2xl p-6 shadow-card">
          <h3 className="text-lg font-semibold mb-4">
            改进建议 ({report.suggestions.length})
          </h3>

          <ul className="space-y-2">
            {report.suggestions.map((suggestion, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2 p-3 bg-blue-50 border border-blue-200 rounded-lg text-sm text-blue-700"
              >
                <span className="text-blue-500">💡</span>
                <span>{suggestion}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* 一致性检查结果 */}
      {report.consistencyCheck && (
        <div className="surface-card rounded-2xl p-6 shadow-card">
          <h3 className="text-lg font-semibold mb-4">一致性检查</h3>

          <div className="space-y-4">
            {/* 内容连贯性 */}
            {report.consistencyCheck.coherence && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="font-medium">内容连贯性</span>
                  <span
                    className={`px-3 py-1 rounded-full text-sm font-medium ${
                      report.consistencyCheck.coherence.passed
                        ? "bg-green-100 text-green-700"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    {report.consistencyCheck.coherence.passed ? "通过" : "未通过"}
                  </span>
                </div>
                {report.consistencyCheck.coherence.issues &&
                  report.consistencyCheck.coherence.issues.length > 0 && (
                    <ul className="mt-2 space-y-1 text-sm">
                      {report.consistencyCheck.coherence.issues.map(
                        (issue: any, idx: number) => (
                          <li
                            key={idx}
                            className="text-muted p-2 bg-white/5 rounded"
                          >
                            {issue.description}
                          </li>
                        )
                      )}
                    </ul>
                  )}
              </div>
            )}

            {/* 人物一致性 */}
            {report.consistencyCheck.character && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="font-medium">人物一致性</span>
                  <span
                    className={`px-3 py-1 rounded-full text-sm font-medium ${
                      report.consistencyCheck.character.passed
                        ? "bg-green-100 text-green-700"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    {report.consistencyCheck.character.passed ? "通过" : "未通过"}
                  </span>
                </div>
                {report.consistencyCheck.character.issues &&
                  report.consistencyCheck.character.issues.length > 0 && (
                    <ul className="mt-2 space-y-1 text-sm">
                      {report.consistencyCheck.character.issues.map(
                        (issue: any, idx: number) => (
                          <li
                            key={idx}
                            className="text-muted p-2 bg-white/5 rounded"
                          >
                            {issue.description}
                          </li>
                        )
                      )}
                    </ul>
                  )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* 元信息 */}
      <div className="surface-card rounded-2xl p-6 shadow-card">
        <h3 className="text-lg font-semibold mb-4">元信息</h3>

        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <span className="text-muted">章节：</span>
            <span className="font-medium">第 {report.chapterNumber} 章</span>
          </div>
          <div>
            <span className="text-muted">版本：</span>
            <span className="font-medium">v{report.version}</span>
          </div>
          <div>
            <span className="text-muted">重写次数：</span>
            <span className="font-medium">{report.rewriteCount || 0}</span>
          </div>
          <div>
            <span className="text-muted">创建时间：</span>
            <span className="font-medium">
              {new Date(report.createdAt).toLocaleString()}
            </span>
          </div>
          {report.traceId && (
            <div className="col-span-2">
              <span className="text-muted">追踪 ID：</span>
              <span className="font-medium font-mono text-xs">
                {report.traceId}
              </span>
            </div>
          )}
          {report.model && (
            <div>
              <span className="text-muted">模型：</span>
              <span className="font-medium">{report.model}</span>
            </div>
          )}
          {report.durationMs && (
            <div>
              <span className="text-muted">耗时：</span>
              <span className="font-medium">
                {(report.durationMs / 1000).toFixed(1)} 秒
              </span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
