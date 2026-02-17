import { safeApiFetch, unwrapList } from "./client";
import type { PaginatedResponse, ApiResponse } from "./types";

export interface TimelineEventItem {
  id: string;
  chapter: number;
  summary: string;
  impactLevel?: string | null;
  participants?: string[] | null;
}

export async function getTimeline(projectId: string) {
  const fallback: PaginatedResponse<TimelineEventItem> = {
    success: true,
    items: [],
    total: 0,
    page: 1,
    pageSize: 50,
  };
  const response = await safeApiFetch<PaginatedResponse<TimelineEventItem>>(
    `/timeline/${projectId}?page=1&page_size=50`,
    fallback,
  );
  return unwrapList(response);
}

export async function createTimelineEvent(projectId: string, summary: string) {
  const fallback: ApiResponse<TimelineEventItem> = {
    success: true,
    data: {
      id: "",
      chapter: 1,
      summary,
      impactLevel: null,
      participants: [],
    },
  };
  return safeApiFetch<ApiResponse<TimelineEventItem>>(
    `/timeline/${projectId}`,
    fallback,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ summary, chapter: 1 }),
    },
  );
}

export async function deleteTimelineEvent(projectId: string, id: string) {
  const fallback: ApiResponse<{ deleted: boolean; id: string }> = {
    success: true,
    data: { deleted: true, id },
  };
  return safeApiFetch<ApiResponse<{ deleted: boolean; id: string }>>(
    `/timeline/${projectId}/${id}`,
    fallback,
    { method: "DELETE" },
  );
}
