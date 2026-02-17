import { safeApiFetch, unwrap, unwrapList } from "./client";
import type { ApiResponse, PaginatedResponse, QualityMetrics } from "./types";

export interface QualityReportSummary {
  id: string;
  projectId: string;
  chapterId: string;
  chapterNumber: number;
  overallScore: number;
  isPassed: boolean;
  needsRewrite: boolean;
  createdAt?: string | null;
}

export async function getQualityMetrics(projectId: string): Promise<QualityMetrics> {
  const fallback: ApiResponse<QualityMetrics> = {
    success: true,
    data: {
      projectId,
      totalChapters: 0,
      reviewedChapters: 0,
      averageScore: 0,
      passedRate: 0,
      commonIssues: [],
    },
  };
  const response = await safeApiFetch<ApiResponse<QualityMetrics>>(
    `/quality/projects/${projectId}/metrics`,
    fallback,
  );
  return unwrap(response);
}

export async function getQualityReports(projectId: string): Promise<QualityReportSummary[]> {
  const fallback: PaginatedResponse<QualityReportSummary> = {
    success: true,
    items: [],
    total: 0,
    page: 1,
    pageSize: 20,
  };
  const response = await safeApiFetch<PaginatedResponse<QualityReportSummary>>(
    `/quality/projects/${projectId}/reports?page=1&page_size=20`,
    fallback,
  );
  return unwrapList(response);
}

export async function getQualityReportByChapter(projectId: string, chapterNumber: number) {
  const reports = await getQualityReports(projectId);
  return reports.find((report) => report.chapterNumber === chapterNumber) || null;
}

export async function exportQualityReport(reportId: string, format: "json" | "markdown" | "text") {
  return safeApiFetch(`/quality/reports/${reportId}/export?format=${format}`, "");
}
