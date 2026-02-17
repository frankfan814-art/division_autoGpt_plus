import { apiFetch, safeApiFetch, unwrap, unwrapList } from "./client";
import type { ApiResponse, PaginatedResponse, ProjectSummary, ProjectMetrics } from "./types";

export interface CreateProjectInput {
  name: string;
  genre: string;
  target_chapters: number;
  target_words_per_chapter: number;
  description?: string | null;
  restricted_zones?: string[] | null;
}

export async function getProjects(): Promise<ProjectSummary[]> {
  const fallback: PaginatedResponse<ProjectSummary> = {
    success: true,
    items: [],
    total: 0,
    page: 1,
    pageSize: 20,
  };
  const response = await safeApiFetch<PaginatedResponse<ProjectSummary>>(
    "/projects",
    fallback,
  );
  return unwrapList(response);
}

export async function createProject(input: CreateProjectInput): Promise<ProjectSummary> {
  const response = await apiFetch<ApiResponse<ProjectSummary>>("/projects", {
    method: "POST",
    body: JSON.stringify(input),
  });
  if (!response.success) {
    throw new Error(response.message || "创建项目失败");
  }
  return response.data;
}

export async function getProjectMetrics(projectId: string): Promise<ProjectMetrics> {
  const fallback: ApiResponse<ProjectMetrics> = {
    success: true,
    data: {
      project: {
        id: projectId,
        name: "未命名项目",
        status: "unknown",
        targetChapters: 0,
        targetWordsPerChapter: 0,
        targetTotalWords: 0,
        actualChapters: 0,
        actualWords: 0,
        completionPercentage: 0,
      },
      quality: {
        projectId,
        totalChapters: 0,
        reviewedChapters: 0,
        averageScore: 0,
        passedRate: 0,
        commonIssues: [],
      },
      engines: {
        projectId,
        engines: [],
        totalEngines: 0,
      },
      rag: {
        requestCount: 0,
        errorCount: 0,
        emptyCount: 0,
        fallbackCount: 0,
        lastLatencyMs: 0,
        avgLatencyMs: 0,
        levelCounts: { l1: 0, l2: 0, l3: 0 },
      },
    },
  };
  const response = await safeApiFetch<ApiResponse<ProjectMetrics>>(
    `/metrics/projects/${projectId}`,
    fallback,
  );
  return unwrap(response);
}
