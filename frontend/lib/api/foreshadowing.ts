import { safeApiFetch, unwrapList } from "./client";
import type { PaginatedResponse, ApiResponse } from "./types";

export interface ForeshadowingItem {
  id: string;
  summary: string;
  status: string;
  relatedChapters?: number[] | null;
  resolutionChapter?: number | null;
}

export async function getForeshadowing(projectId: string) {
  const fallback: PaginatedResponse<ForeshadowingItem> = {
    success: true,
    items: [],
    total: 0,
    page: 1,
    pageSize: 50,
  };
  const response = await safeApiFetch<PaginatedResponse<ForeshadowingItem>>(
    `/foreshadowing/${projectId}?page=1&page_size=50`,
    fallback,
  );
  return unwrapList(response);
}

export async function createForeshadowing(projectId: string, summary: string) {
  const fallback: ApiResponse<ForeshadowingItem> = {
    success: true,
    data: {
      id: "",
      summary,
      status: "planted",
      relatedChapters: [],
      resolutionChapter: null,
    },
  };
  return safeApiFetch<ApiResponse<ForeshadowingItem>>(
    `/foreshadowing/${projectId}`,
    fallback,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ summary, status: "planted" }),
    },
  );
}

export async function deleteForeshadowing(projectId: string, id: string) {
  const fallback: ApiResponse<{ deleted: boolean; id: string }> = {
    success: true,
    data: { deleted: true, id },
  };
  return safeApiFetch<ApiResponse<{ deleted: boolean; id: string }>>(
    `/foreshadowing/${projectId}/${id}`,
    fallback,
    { method: "DELETE" },
  );
}
