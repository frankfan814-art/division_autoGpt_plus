"use client";

import { exportQualityReport } from "../../lib/api/quality";

interface QualityReportSummaryProps {
  reportId: string | null;
  score: number | null;
  passed: boolean | null;
  needsRewrite: boolean | null;
}

export default function QualityReportSummary({ reportId, score, passed, needsRewrite }: QualityReportSummaryProps) {
  if (!reportId) {
    return (
      <div className="surface-card rounded-2xl p-6 shadow-card text-sm text-muted">
        暂无质量报告
      </div>
    );
  }

  async function handleExport(format: "json" | "markdown" | "text") {
    await exportQualityReport(reportId, format);
  }

  return (
    <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
      <div>
        <p className="text-sm text-muted">综合评分</p>
        <p className="text-3xl font-semibold text-shell">{score?.toFixed(1) ?? "-"}</p>
        <p className="text-xs text-muted">
          {passed ? "通过" : "未通过"} · {needsRewrite ? "需要重写" : "无需重写"}
        </p>
      </div>
      <div className="flex items-center gap-2">
        <button className="badge" onClick={() => handleExport("json")}>JSON</button>
        <button className="badge" onClick={() => handleExport("markdown")}>MD</button>
        <button className="badge" onClick={() => handleExport("text")}>TXT</button>
      </div>
    </div>
  );
}
