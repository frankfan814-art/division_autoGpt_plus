import { safeApiFetch, unwrapList } from "./client";
import type { PaginatedResponse, ApiResponse } from "./types";

export interface CharacterItem {
  id: string;
  projectId: string;
  name: string;
  description?: string | null;
  role: string;
  personality?: Record<string, unknown> | null;
  background?: string | null;
  firstAppearanceChapter?: number | null;
}

export async function getCharacters(projectId: string) {
  const fallback: PaginatedResponse<CharacterItem> = {
    success: true,
    items: [],
    total: 0,
    page: 1,
    pageSize: 50,
  };
  const response = await safeApiFetch<PaginatedResponse<CharacterItem>>(
    `/characters/projects/${projectId}?skip=0&limit=50`,
    fallback,
  );
  return unwrapList(response);
}

export async function createCharacter(projectId: string, name: string) {
  const fallback: ApiResponse<CharacterItem> = {
    success: true,
    data: {
      id: "",
      projectId,
      name,
      role: "supporting",
      description: null,
      background: null,
    },
  };
  return safeApiFetch<ApiResponse<CharacterItem>>(
    `/characters/projects/${projectId}`,
    fallback,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, role: "supporting" }),
    },
  );
}

export async function deleteCharacter(id: string) {
  const fallback: ApiResponse<{ deleted: boolean }> = {
    success: true,
    data: { deleted: true },
  };
  return safeApiFetch<ApiResponse<{ deleted: boolean }>>(
    `/characters/${id}`,
    fallback,
    { method: "DELETE" },
  );
}
