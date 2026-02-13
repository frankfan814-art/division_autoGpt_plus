import Topbar from "../../../../../components/layout/Topbar";
import ChaptersPageContent from "../../../../../components/chapter/ChaptersPageContent";
import { getChapters } from "../../../../../lib/api/chapters";
import { getQualityReports } from "../../../../../lib/api/quality";

interface PageProps {
  params: { projectId: string };
}

export default async function ChaptersPage({ params }: PageProps) {
  const [chapters, reports] = await Promise.all([
    getChapters(params.projectId),
    getQualityReports(params.projectId),
  ]);

  const qualityMap: Record<number, { score: number; passed: boolean }> = {};
  reports.forEach((report) => {
    qualityMap[report.chapterNumber] = {
      score: report.overallScore,
      passed: report.isPassed,
    };
  });

  return (
    <div className="space-y-10">
      <Topbar title="章节管理" subtitle="查看章节状态、质量与版本，或生成新章节。" />

      {/* 客户端内容组件 */}
      <ChaptersPageContent
        projectId={params.projectId}
        chapters={chapters}
        qualityMap={qualityMap}
      />
    </div>
  );
}
