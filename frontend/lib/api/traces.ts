import { safeApiFetch, unwrapList } from "./client";
import type { PaginatedResponse } from "./types";

export interface EngineTrace {
  id: string;
  projectId: string;
  engineId: string;
  taskId: string;
  status: string;
  success: boolean;
  error?: { message: string } | null;
  durationMs?: number | null;
  totalTokens?: number | null;
  createdAt?: string | null;
}

export async function getProjectTraces(projectId: string, page = 1, pageSize = 50) {
  const fallback: PaginatedResponse<EngineTrace> = {
    success: true,
    items: [],
    total: 0,
    page,
    pageSize,
  };
  const response = await safeApiFetch<PaginatedResponse<EngineTrace>>(
    `/traces/projects/${projectId}?page=${page}&page_size=${pageSize}`,
    fallback,
  );
  return unwrapList(response);
}
