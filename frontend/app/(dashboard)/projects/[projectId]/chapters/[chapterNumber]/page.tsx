import Topbar from "../../../../../../components/layout/Topbar";
import Section from "../../../../../../components/common/Section";
import ChapterEditor from "../../../../../../components/chapter/ChapterEditor";
import QualityReportSummary from "../../../../../../components/quality/QualityReportSummary";
import { getChapterByNumber, getChapterVersions } from "../../../../../../lib/api/chapters";
import { getQualityReportByChapter } from "../../../../../../lib/api/quality";
import { clampText, formatNumber } from "../../../../../../lib/utils/format";

interface PageProps {
  params: { projectId: string; chapterNumber: string };
}

export default async function ChapterDetailPage({ params }: PageProps) {
  const chapterNumber = Number(params.chapterNumber);
  const chapter = await getChapterByNumber(params.projectId, chapterNumber);

  if (!chapter) {
    return (
      <div className="space-y-10">
        <Topbar title="章节详情" subtitle="未找到章节记录。" />
      </div>
    );
  }

  const [versions, qualityReport] = await Promise.all([
    getChapterVersions(chapter.id),
    getQualityReportByChapter(params.projectId, chapterNumber),
  ]);

  return (
    <div className="space-y-10">
      <Topbar
        title={`第 ${chapter.chapterNumber} 章 · ${chapter.title ?? "未命名"}`}
        subtitle={`状态：${chapter.status ?? "draft"} · 字数 ${formatNumber(chapter.wordCount ?? 0)}`}
      />

      <Section title="章节编辑" description="直接修改正文并保存生成新版本。">
        <ChapterEditor chapter={chapter} />
      </Section>

      <Section title="质量报告" description="章节最近一次审核结果与导出。">
        <QualityReportSummary
          reportId={qualityReport?.id ?? null}
          score={qualityReport?.overallScore ?? null}
          passed={qualityReport?.isPassed ?? null}
          needsRewrite={qualityReport?.needsRewrite ?? null}
        />
      </Section>

      <Section title="版本历史" description="记录 AI 生成与人工修改的演进。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {versions.length === 0 ? (
            <p className="text-sm text-muted">暂无版本记录</p>
          ) : (
            <div className="space-y-3">
              {versions.map((version) => (
                <div key={version.id} className="rounded-xl bg-white/5 px-4 py-3 text-sm">
                  <div className="flex items-center justify-between">
                    <p className="text-shell">
                      v{version.versionNumber} · {version.generationMethod}
                    </p>
                    <span className="badge">{version.isCurrent ? "当前" : "历史"}</span>
                  </div>
                  <p className="text-xs text-muted mt-2">字数 {formatNumber(version.wordCount)}</p>
                  {version.changeNotes ? (
                    <p className="text-xs text-muted mt-2">{clampText(version.changeNotes, 120)}</p>
                  ) : null}
                </div>
              ))}
            </div>
          )}
        </div>
      </Section>
    </div>
  );
}
