"use client";

import { exportQualityReport, QualityReportSummary } from "../../lib/api/quality";

interface QualityReportListProps {
  reports: QualityReportSummary[];
}

export default function QualityReportList({ reports }: QualityReportListProps) {
  async function handleExport(reportId: string, format: "json" | "markdown" | "text") {
    try {
      const result = await exportQualityReport(reportId, format);
      if (typeof result === "string") {
        const blob = new Blob([result], { type: format === "markdown" ? "text/markdown" : "text/plain" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `report_${reportId}.${format === "markdown" ? "md" : "txt"}`;
        link.click();
        URL.revokeObjectURL(url);
      } else {
        const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `report_${reportId}.json`;
        link.click();
        URL.revokeObjectURL(url);
      }
    } catch (error) {
      console.error("导出失败", error);
    }
  }

  return (
    <div className="space-y-3">
      {reports.map((report) => (
        <div
          key={report.id}
          className="flex flex-col gap-3 rounded-xl bg-white/5 px-4 py-3 text-sm md:flex-row md:items-center md:justify-between"
        >
          <div>
            <p className="text-shell">
              第 {report.chapterNumber} 章 · 评分 {report.overallScore.toFixed(1)}
            </p>
            <p className="text-xs text-muted">
              {report.isPassed ? "通过" : "未通过"} · {report.needsRewrite ? "需要重写" : "无需重写"}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              className="badge"
              onClick={() => handleExport(report.id, "json")}
            >
              JSON
            </button>
            <button
              className="badge"
              onClick={() => handleExport(report.id, "markdown")}
            >
              MD
            </button>
            <button
              className="badge"
              onClick={() => handleExport(report.id, "text")}
            >
              TXT
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
