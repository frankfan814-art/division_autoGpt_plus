import Topbar from "../../../../components/layout/Topbar";
import Section from "../../../../components/common/Section";
import StatCard from "../../../../components/common/StatCard";
import EngineStatusList from "../../../../components/project/EngineStatusList";
import RagMetricsPanel from "../../../../components/project/RagMetricsPanel";
import EngineFailurePanel from "../../../../components/project/EngineFailurePanel";
import EngineTokenChart from "../../../../components/project/EngineTokenChart";
import EngineLatencyChart from "../../../../components/project/EngineLatencyChart";
import ProjectGenerateClient from "../../../../components/project/ProjectGenerateClient";
import { getProjectMetrics } from "../../../../lib/api/projects";
import { getProjectTraces } from "../../../../lib/api/traces";
import { formatNumber, formatPercent } from "../../../../lib/utils/format";
import { Activity, Award, BookOpen, Database } from "lucide-react";

interface PageProps {
  params: { projectId: string };
}

export default async function ProjectOverviewPage({ params }: PageProps) {
  const [metrics, traces] = await Promise.all([
    getProjectMetrics(params.projectId),
    getProjectTraces(params.projectId, 1, 80),
  ]);

  const tokenData = traces
    .filter((trace) => trace.totalTokens && trace.totalTokens > 0)
    .slice(0, 10)
    .map((trace) => ({
      engine: trace.engineId.replace("engine.", ""),
      tokens: trace.totalTokens || 0,
    }));

  const latencyData = traces
    .filter((trace) => trace.durationMs)
    .slice(0, 12)
    .map((trace) => ({
      time: trace.createdAt ? trace.createdAt.slice(11, 19) : "--",
      durationMs: trace.durationMs || 0,
    }));

  // 从 traces 中提取引擎输出
  const engineOutputs: Record<string, any> = {};
  for (const trace of traces) {
    if (trace.outputData) {
      engineOutputs[trace.engineId] = trace.outputData;
    }
  }

  return (
    <div className="space-y-10">
      <Topbar
        title={metrics.project.name}
        subtitle="项目进度、质量与 RAG 检索综合看板。"
      />

      {/* 一键生成区域 */}
      <Section title="内容生成" description="一键执行完整流水线，生成全部目标章节。">
        <ProjectGenerateClient
          projectId={params.projectId}
          totalChapters={metrics.project.targetChapters}
          completedChapters={metrics.project.actualChapters ?? 0}
          engineOutputs={engineOutputs}
        />
      </Section>

      <Section title="关键指标" description="掌握进度、质量与成本的实时信号。">
        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="完成进度"
            value={formatPercent(metrics.project.completionPercentage ?? 0)}
            description={`已完成 ${formatNumber(metrics.project.actualChapters ?? 0)} 章`}
            icon={<Activity className="h-5 w-5" />}
            accent="moss"
          />
          <StatCard
            title="质量均分"
            value={metrics.quality.averageScore.toFixed(1)}
            description={`通过率 ${formatPercent(metrics.quality.passedRate)}`}
            icon={<Award className="h-5 w-5" />}
          />
          <StatCard
            title="字数累计"
            value={formatNumber(metrics.project.actualWords ?? 0)}
            description={`目标 ${formatNumber(metrics.project.targetTotalWords ?? 0)} 字`}
            icon={<BookOpen className="h-5 w-5" />}
            accent="steel"
          />
          <StatCard
            title="RAG 请求"
            value={formatNumber(metrics.rag.requestCount)}
            description={`平均延迟 ${metrics.rag.avgLatencyMs.toFixed(1)} ms`}
            icon={<Database className="h-5 w-5" />}
            accent="moss"
          />
        </div>
      </Section>

      <Section title="RAG 运行" description="检索层稳定性与延迟状况。">
        <RagMetricsPanel metrics={metrics.rag} />
      </Section>

      <Section title="引擎异常" description="引擎失败率与最近异常摘要。">
        <EngineFailurePanel traces={traces} />
      </Section>

      <Section title="引擎消耗" description="最近执行的 token 消耗情况。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {tokenData.length === 0 ? (
            <p className="text-sm text-muted">暂无 token 统计</p>
          ) : (
            <EngineTokenChart data={tokenData} />
          )}
        </div>
      </Section>

      <Section title="引擎耗时" description="最近执行的耗时趋势。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {latencyData.length === 0 ? (
            <p className="text-sm text-muted">暂无耗时数据</p>
          ) : (
            <EngineLatencyChart data={latencyData} />
          )}
        </div>
      </Section>

      <Section title="引擎运行" description="最近一次执行结果与性能概览。">
        <EngineStatusList engines={metrics.engines.engines} />
      </Section>

      <Section title="质量问题" description="常见问题分布，便于快速定位重写原因。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {metrics.quality.commonIssues.length === 0 ? (
            <p className="text-sm text-muted">暂无质量问题记录</p>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {metrics.quality.commonIssues.map((issue) => (
                <div key={issue.type} className="rounded-xl bg-white/5 px-4 py-3">
                  <p className="text-sm text-shell">{issue.type}</p>
                  <p className="text-xs text-muted">{issue.count} 次</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </Section>
    </div>
  );
}
