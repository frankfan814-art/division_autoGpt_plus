/**
 * 质量审核相关 API
 *
 * 提供质量报告查询、批准/拒绝操作、统计信息等功能
 */

import { apiFetch } from "./client";
import type { ApiResponse, QualityReport } from "./types";

// ========== 类型定义 ==========

export interface QualityReportDetail extends QualityReport {
  dimensionScoresDetail?: Record<string, {
    score: number;
    weight: number;
    issues: string[];
  }>;
}

export interface QualityStatistics {
  projectId: string;
  totalReports: number;
  passedReports: number;
  passRate: number;
  averageScore: number;
  byStatus: {
    approved: number;
    rejected: number;
    pending: number;
  };
  commonIssues: Array<[string, number]>;
  commonViolations: Array<[string, number]>;
}

export interface ApprovalRequest {
  notes?: string;
}

export interface RejectionRequest {
  reason: string;
}

// ========== 质量报告查询 ==========

/**
 * 获取项目的质量报告列表
 */
export async function listQualityReports(
  projectId: string,
  options: {
    chapterId?: string;
    status?: string;
    limit?: number;
    offset?: number;
  } = {}
): Promise<QualityReport[]> {
  const params = new URLSearchParams();
  params.append("project_id", projectId);
  if (options.chapterId) params.append("chapter_id", options.chapterId);
  if (options.status) params.append("status", options.status);
  if (options.limit) params.append("limit", options.limit.toString());
  if (options.offset) params.append("offset", options.offset.toString());

  const response = await apiFetch<ApiResponse<QualityReport[]>>(
    `/quality-review/reports?${params.toString()}`
  );

  if (!response.success) {
    throw new Error(response.message || "获取质量报告失败");
  }

  return response.data;
}

/**
 * 获取单个质量报告详情
 */
export async function getQualityReport(reportId: string): Promise<QualityReportDetail> {
  const response = await apiFetch<ApiResponse<QualityReportDetail>>(
    `/quality-review/reports/${reportId}`
  );

  if (!response.success) {
    throw new Error(response.message || "获取质量报告详情失败");
  }

  return response.data;
}

// ========== 审批操作 ==========

/**
 * 批准质量报告
 */
export async function approveQualityReport(
  reportId: string,
  request: ApprovalRequest = {}
): Promise<QualityReport> {
  const params = new URLSearchParams();
  if (request.notes) params.append("notes", request.notes);

  const response = await apiFetch<ApiResponse<QualityReport>>(
    `/quality-review/reports/${reportId}/approve?${params.toString()}`,
    {
      method: "POST",
    }
  );

  if (!response.success) {
    throw new Error(response.message || "批准报告失败");
  }

  return response.data;
}

/**
 * 拒绝质量报告
 */
export async function rejectQualityReport(
  reportId: string,
  request: RejectionRequest
): Promise<QualityReport> {
  const params = new URLSearchParams();
  params.append("reason", request.reason);

  const response = await apiFetch<ApiResponse<QualityReport>>(
    `/quality-review/reports/${reportId}/reject?${params.toString()}`,
    {
      method: "POST",
    }
  );

  if (!response.success) {
    throw new Error(response.message || "拒绝报告失败");
  }

  return response.data;
}

// ========== 统计信息 ==========

/**
 * 获取项目质量统计信息
 */
export async function getQualityStatistics(projectId: string): Promise<QualityStatistics> {
  const response = await apiFetch<ApiResponse<QualityStatistics>>(
    `/quality-review/statistics?project_id=${projectId}`
  );

  if (!response.success) {
    throw new Error(response.message || "获取质量统计失败");
  }

  return response.data;
}

// ========== 导出功能 ==========

/**
 * 导出结果类型
 */
export interface ExportResult {
  /** 下载 URL（对于非 JSON 格式） */
  url: string;
  /** 文件名 */
  filename: string;
  /** 数据（对于 JSON 格式） */
  data?: QualityReport[];
}

/**
 * 导出质量报告
 */
export async function exportQualityReports(
  projectId: string,
  options: {
    format?: "json" | "csv" | "markdown";
    chapterId?: string;
  } = {}
): Promise<ExportResult> {
  const params = new URLSearchParams();
  params.append("project_id", projectId);
  params.append("format", options.format || "json");
  if (options.chapterId) params.append("chapter_id", options.chapterId);

  const baseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000/api/v1";
  const url = `${baseUrl}/quality-review/reports/export?${params.toString()}`;

  // 对于 JSON 格式，直接返回数据
  if (options.format === "json") {
    const response = await apiFetch<ApiResponse<QualityReport[]>>(url);
    return {
      url: "",
      filename: "",
      data: response.data,
    };
  }

  // 对于 CSV 和 Markdown，返回下载 URL
  return {
    url,
    filename: `quality_reports_${projectId}${options.chapterId ? `_ch${options.chapterId}` : ""}.${options.format || "json"}`,
  };
}
