import { safeApiFetch, unwrap, unwrapList } from "./client";
import type { ApiResponse, PaginatedResponse, ChapterSummary } from "./types";

export interface ChapterDetail extends ChapterSummary {
  projectId: string;
  content?: string | null;
  metadata?: Record<string, unknown> | null;
  citations?: string[] | null;
  version?: number | null;
  editHistory?: Array<Record<string, unknown>> | null;
  createdAt?: string | null;
  updatedAt?: string | null;
}

export interface ChapterVersion {
  id: string;
  projectId: string;
  chapterId: string;
  versionNumber: number;
  wordCount: number;
  generationMethod: string;
  qualityReportId?: string | null;
  changeNotes?: string | null;
  isCurrent: boolean;
  createdAt?: string | null;
}

export async function getChapters(projectId: string): Promise<ChapterSummary[]> {
  const fallback: PaginatedResponse<ChapterSummary> = {
    success: true,
    items: [],
    total: 0,
    page: 1,
    pageSize: 50,
  };
  const response = await safeApiFetch<PaginatedResponse<ChapterSummary>>(
    `/chapters/projects/${projectId}?skip=0&limit=50`,
    fallback,
  );
  return unwrapList(response);
}

export async function getChapter(chapterId: string): Promise<ChapterDetail | null> {
  const fallback: ApiResponse<ChapterDetail> = {
    success: true,
    data: {
      id: chapterId,
      projectId: "",
      chapterNumber: 0,
      title: null,
      status: null,
      wordCount: 0,
      content: null,
      version: 1,
    },
  };
  const response = await safeApiFetch<ApiResponse<ChapterDetail>>(
    `/chapters/${chapterId}`,
    fallback,
  );
  const detail = unwrap(response);
  return detail.chapterNumber === 0 ? null : detail;
}

export async function getChapterByNumber(projectId: string, chapterNumber: number): Promise<ChapterDetail | null> {
  const chapters = await getChapters(projectId);
  const match = chapters.find((c) => c.chapterNumber === chapterNumber);
  if (!match) return null;
  return getChapter(match.id);
}

export async function getChapterVersions(chapterId: string): Promise<ChapterVersion[]> {
  const fallback: PaginatedResponse<ChapterVersion> = {
    success: true,
    items: [],
    total: 0,
    page: 1,
    pageSize: 10,
  };
  const response = await safeApiFetch<PaginatedResponse<ChapterVersion>>(
    `/chapters/${chapterId}/versions?page=1&page_size=20`,
    fallback,
  );
  return unwrapList(response);
}
