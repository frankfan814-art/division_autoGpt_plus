import { formatNumber } from "../../lib/utils/format";
import type { ChapterSummary } from "../../lib/api/types";

interface ChapterListTableProps {
  projectId: string;
  chapters: ChapterSummary[];
  qualityMap: Record<number, { score: number; passed: boolean }>;
}

export default function ChapterListTable({ projectId, chapters, qualityMap }: ChapterListTableProps) {
  return (
    <div className="surface-card rounded-2xl p-6 shadow-card">
      <div className="grid grid-cols-5 gap-4 text-xs uppercase tracking-widest text-muted">
        <div>章节</div>
        <div>状态</div>
        <div>字数</div>
        <div>质量</div>
        <div>版本</div>
      </div>
      <div className="mt-4 space-y-3">
        {chapters.map((chapter) => {
          const quality = qualityMap[chapter.chapterNumber];
          return (
            <a
              key={chapter.id}
              href={`/projects/${projectId}/chapters/${chapter.chapterNumber}`}
              className="grid grid-cols-5 gap-4 items-center rounded-xl bg-white/5 px-4 py-3 text-sm"
            >
              <div className="text-shell">
                第 {chapter.chapterNumber} 章 {chapter.title || "未命名"}
              </div>
              <div className="text-muted">{chapter.status || "draft"}</div>
              <div className="text-muted">{formatNumber(chapter.wordCount ?? 0)} 字</div>
              <div className="text-muted">
                {quality ? (
                  <span className="badge">
                    {quality.score.toFixed(1)} {quality.passed ? "PASS" : "REVIEW"}
                  </span>
                ) : (
                  "--"
                )}
              </div>
              <div className="text-muted">v{chapter.version ?? 1}</div>
            </a>
          );
        })}
      </div>
    </div>
  );
}
