import { safeApiFetch, unwrap } from "./client";
import type { ApiResponse } from "./types";

export interface ProjectPositioning {
  projectId: string;
  targetAudience?: Record<string, unknown> | null;
  scale?: Record<string, unknown> | null;
  restrictions?: Record<string, unknown> | null;
  style?: Record<string, unknown> | null;
  qualityConstraints?: Record<string, unknown> | null;
}

export interface StoryTheme {
  projectId: string;
  themeMain?: string | null;
  themeSub?: string[] | null;
  coreConflict?: string | null;
  storyTone?: string | null;
  thematicElements?: string[] | null;
}

export interface WorldRules {
  projectId: string;
  worldOverview?: string | null;
  worldRules?: Record<string, unknown> | null;
  geography?: Record<string, unknown> | null;
  powerSystem?: Record<string, unknown> | null;
}

export interface CultivationSystem {
  projectId: string;
  cultivationLevels?: unknown[] | null;
  cultivationMethods?: Record<string, unknown> | null;
  cultivationResources?: Record<string, unknown> | null;
}

export interface GoldenFinger {
  projectId: string;
  goldenFingerType?: string | null;
  goldenFingerDescription?: string | null;
  goldenFingerOrigin?: string | null;
  goldenFingerAbilities?: unknown[] | null;
  goldenFingerGrowthSystem?: Record<string, unknown> | null;
}

export interface Artifacts {
  projectId: string;
  artifacts?: unknown[] | null;
  artifactCategories?: Record<string, unknown> | null;
}

export interface FactionsSetting {
  projectId: string;
  factions?: unknown[] | null;
  powerStructure?: Record<string, unknown> | null;
}

export async function getProjectPositioning(projectId: string) {
  const fallback: ApiResponse<ProjectPositioning> = {
    success: true,
    data: { projectId },
  };
  const response = await safeApiFetch<ApiResponse<ProjectPositioning>>(
    `/project-positioning/${projectId}`,
    fallback,
  );
  return unwrap(response);
}

export async function updateProjectPositioning(projectId: string, payload: Partial<ProjectPositioning>) {
  const fallback: ApiResponse<ProjectPositioning> = {
    success: true,
    data: { projectId, ...payload },
  };
  return safeApiFetch<ApiResponse<ProjectPositioning>>(
    `/project-positioning/${projectId}`,
    fallback,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        target_audience: payload.targetAudience,
        scale: payload.scale,
        restrictions: payload.restrictions,
        style: payload.style,
        quality_constraints: payload.qualityConstraints,
      }),
    },
  );
}

export async function getStoryTheme(projectId: string) {
  const fallback: ApiResponse<StoryTheme> = {
    success: true,
    data: { projectId },
  };
  const response = await safeApiFetch<ApiResponse<StoryTheme>>(
    `/story-theme/${projectId}`,
    fallback,
  );
  return unwrap(response);
}

export async function updateStoryTheme(projectId: string, payload: Partial<StoryTheme>) {
  const fallback: ApiResponse<StoryTheme> = {
    success: true,
    data: { projectId, ...payload },
  };
  return safeApiFetch<ApiResponse<StoryTheme>>(
    `/story-theme/${projectId}`,
    fallback,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        theme_main: payload.themeMain,
        theme_sub: payload.themeSub,
        core_conflict: payload.coreConflict,
        story_tone: payload.storyTone,
        thematic_elements: payload.thematicElements,
      }),
    },
  );
}

export async function getWorldRules(projectId: string) {
  const fallback: ApiResponse<WorldRules> = {
    success: true,
    data: { projectId },
  };
  const response = await safeApiFetch<ApiResponse<WorldRules>>(
    `/world-rules/${projectId}`,
    fallback,
  );
  return unwrap(response);
}

export async function updateWorldRules(projectId: string, payload: Partial<WorldRules>) {
  const fallback: ApiResponse<WorldRules> = {
    success: true,
    data: { projectId, ...payload },
  };
  return safeApiFetch<ApiResponse<WorldRules>>(
    `/world-rules/${projectId}`,
    fallback,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        world_overview: payload.worldOverview,
        world_rules: payload.worldRules,
        geography: payload.geography,
        power_system: payload.powerSystem,
      }),
    },
  );
}

export async function getCultivationSystem(projectId: string) {
  const fallback: ApiResponse<CultivationSystem> = {
    success: true,
    data: { projectId },
  };
  const response = await safeApiFetch<ApiResponse<CultivationSystem>>(
    `/cultivation-system/${projectId}`,
    fallback,
  );
  return unwrap(response);
}

export async function updateCultivationSystem(projectId: string, payload: Partial<CultivationSystem>) {
  const fallback: ApiResponse<CultivationSystem> = {
    success: true,
    data: { projectId, ...payload },
  };
  return safeApiFetch<ApiResponse<CultivationSystem>>(
    `/cultivation-system/${projectId}`,
    fallback,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cultivation_levels: payload.cultivationLevels,
        cultivation_methods: payload.cultivationMethods,
        cultivation_resources: payload.cultivationResources,
      }),
    },
  );
}

export async function getGoldenFinger(projectId: string) {
  const fallback: ApiResponse<GoldenFinger> = {
    success: true,
    data: { projectId },
  };
  const response = await safeApiFetch<ApiResponse<GoldenFinger>>(
    `/golden-finger/${projectId}`,
    fallback,
  );
  return unwrap(response);
}

export async function updateGoldenFinger(projectId: string, payload: Partial<GoldenFinger>) {
  const fallback: ApiResponse<GoldenFinger> = {
    success: true,
    data: { projectId, ...payload },
  };
  return safeApiFetch<ApiResponse<GoldenFinger>>(
    `/golden-finger/${projectId}`,
    fallback,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        golden_finger_type: payload.goldenFingerType,
        golden_finger_description: payload.goldenFingerDescription,
        golden_finger_origin: payload.goldenFingerOrigin,
        golden_finger_abilities: payload.goldenFingerAbilities,
        golden_finger_growth_system: payload.goldenFingerGrowthSystem,
      }),
    },
  );
}

export async function getArtifacts(projectId: string) {
  const fallback: ApiResponse<Artifacts> = {
    success: true,
    data: { projectId },
  };
  const response = await safeApiFetch<ApiResponse<Artifacts>>(
    `/artifacts/${projectId}`,
    fallback,
  );
  return unwrap(response);
}

export async function updateArtifacts(projectId: string, payload: Partial<Artifacts>) {
  const fallback: ApiResponse<Artifacts> = {
    success: true,
    data: { projectId, ...payload },
  };
  return safeApiFetch<ApiResponse<Artifacts>>(
    `/artifacts/${projectId}`,
    fallback,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        artifacts: payload.artifacts,
        artifact_categories: payload.artifactCategories,
      }),
    },
  );
}

export async function getFactionsSetting(projectId: string) {
  const fallback: ApiResponse<FactionsSetting> = {
    success: true,
    data: { projectId },
  };
  const response = await safeApiFetch<ApiResponse<FactionsSetting>>(
    `/factions/${projectId}`,
    fallback,
  );
  return unwrap(response);
}

export async function updateFactionsSetting(projectId: string, payload: Partial<FactionsSetting>) {
  const fallback: ApiResponse<FactionsSetting> = {
    success: true,
    data: { projectId, ...payload },
  };
  return safeApiFetch<ApiResponse<FactionsSetting>>(
    `/factions/${projectId}`,
    fallback,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        factions: payload.factions,
        power_structure: payload.powerStructure,
      }),
    },
  );
}
