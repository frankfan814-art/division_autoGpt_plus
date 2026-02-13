import Topbar from "../../../../../components/layout/Topbar";
import Section from "../../../../../components/common/Section";
import StatCard from "../../../../../components/common/StatCard";
import QualityTrendChart from "../../../../../components/quality/QualityTrendChart";
import QualityReportList from "../../../../../components/quality/QualityReportList";
import { getQualityMetrics, getQualityReports } from "../../../../../lib/api/quality";
import { formatPercent } from "../../../../../lib/utils/format";
import { Award, AlertTriangle, BarChart3 } from "lucide-react";

interface PageProps {
  params: { projectId: string };
}

export default async function QualityPage({ params }: PageProps) {
  const [metrics, reports] = await Promise.all([
    getQualityMetrics(params.projectId),
    getQualityReports(params.projectId),
  ]);

  const trendData = reports
    .slice()
    .reverse()
    .map((report) => ({
      chapter: report.chapterNumber,
      score: report.overallScore,
    }));

  return (
    <div className="space-y-10">
      <Topbar title="质量看板" subtitle="评分趋势、冲突分布与重写信号。" />

      <Section title="质量概览" description="项目整体质量与通过率指标。">
        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
          <StatCard
            title="平均评分"
            value={metrics.averageScore.toFixed(1)}
            description={`已评审 ${metrics.reviewedChapters} 章`}
            icon={<Award className="h-5 w-5" />}
          />
          <StatCard
            title="通过率"
            value={formatPercent(metrics.passedRate)}
            description={`总章节 ${metrics.totalChapters}`}
            icon={<BarChart3 className="h-5 w-5" />}
            accent="moss"
          />
          <StatCard
            title="高频问题"
            value={metrics.commonIssues[0]?.type ?? "暂无"}
            description={`出现 ${metrics.commonIssues[0]?.count ?? 0} 次`}
            icon={<AlertTriangle className="h-5 w-5" />}
            accent="steel"
          />
        </div>
      </Section>

      <Section title="质量趋势" description="按章节的评分曲线。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {trendData.length === 0 ? (
            <p className="text-sm text-muted">暂无评审数据</p>
          ) : (
            <QualityTrendChart data={trendData} />
          )}
        </div>
      </Section>

      <Section title="最新评审" description="最近的质量报告与导出入口。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {reports.length === 0 ? (
            <p className="text-sm text-muted">暂无质量报告记录</p>
          ) : (
            <QualityReportList reports={reports} />
          )}
        </div>
      </Section>
    </div>
  );
}
