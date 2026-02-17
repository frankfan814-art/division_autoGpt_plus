import { safeApiFetch, unwrap } from "./client";
import type { ApiResponse } from "./types";

export interface FactionItem {
  name: string;
  description?: string;
  territory?: string[];
  key_members?: string[];
  strength?: string;
  goals?: string[];
  relationships?: Record<string, unknown>;
}

export interface FactionResponse {
  projectId: string;
  factions: FactionItem[] | null;
  powerStructure: Record<string, unknown> | null;
}

export async function getFactions(projectId: string) {
  const fallback: ApiResponse<FactionResponse> = {
    success: true,
    data: {
      projectId,
      factions: [],
      powerStructure: null,
    },
  };
  const response = await safeApiFetch<ApiResponse<FactionResponse>>(
    `/factions/${projectId}`,
    fallback,
  );
  return unwrap(response);
}

export async function updateFactions(projectId: string, factions: FactionItem[] | null, powerStructure: Record<string, unknown> | null) {
  const fallback: ApiResponse<FactionResponse> = {
    success: true,
    data: { projectId, factions, powerStructure },
  };
  return safeApiFetch<ApiResponse<FactionResponse>>(
    `/factions/${projectId}`,
    fallback,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ factions, power_structure: powerStructure }),
    },
  );
}
