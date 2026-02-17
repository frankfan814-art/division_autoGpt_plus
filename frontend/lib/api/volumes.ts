import { safeApiFetch, unwrapList } from "./client";
import type { PaginatedResponse, ApiResponse } from "./types";

export interface VolumeItem {
  id: string;
  volumeNumber: number;
  title: string | null;
  description: string | null;
  startChapter: number | null;
  endChapter: number | null;
  plotSummary: string | null;
  mainConflict: string | null;
  resolution: string | null;
  keyCharacters?: string[] | null;
  keyLocations?: string[] | null;
  keyEvents?: string[] | null;
  foreshadowing?: string[] | null;
  estimatedWords?: number | null;
  actualChapters?: number | null;
  actualWords?: number | null;
}

export async function getVolumes(projectId: string) {
  const fallback: PaginatedResponse<VolumeItem> = {
    success: true,
    items: [],
    total: 0,
    page: 1,
    pageSize: 20,
  };
  const response = await safeApiFetch<PaginatedResponse<VolumeItem>>(
    `/volume-structure/${projectId}?page=1&page_size=20`,
    fallback,
  );
  return unwrapList(response);
}

export async function createVolume(projectId: string, volumeNumber: number) {
  const fallback: ApiResponse<VolumeItem> = {
    success: true,
    data: {
      id: "",
      volumeNumber,
      title: "未命名卷",
      description: null,
      startChapter: 1,
      endChapter: 1,
      plotSummary: null,
      mainConflict: null,
      resolution: null,
      keyCharacters: [],
      keyLocations: [],
      keyEvents: [],
      foreshadowing: [],
      estimatedWords: null,
    },
  };
  return safeApiFetch<ApiResponse<VolumeItem>>(
    `/volume-structure/${projectId}`,
    fallback,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ volume_number: volumeNumber, title: "未命名卷" }),
    },
  );
}

export async function deleteVolume(projectId: string, id: string) {
  const fallback: ApiResponse<{ deleted: boolean; id: string }> = {
    success: true,
    data: { deleted: true, id },
  };
  return safeApiFetch<ApiResponse<{ deleted: boolean; id: string }>>(
    `/volume-structure/${projectId}/${id}`,
    fallback,
    { method: "DELETE" },
  );
}
