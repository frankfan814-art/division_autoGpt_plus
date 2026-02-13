import { formatNumber } from "../../lib/utils/format";

interface RagMetricsPanelProps {
  metrics: {
    requestCount: number;
    errorCount: number;
    emptyCount: number;
    fallbackCount: number;
    avgLatencyMs: number;
    lastLatencyMs: number;
    levelCounts: { l1: number; l2: number; l3: number };
  };
}

export default function RagMetricsPanel({ metrics }: RagMetricsPanelProps) {
  const errorRate = metrics.requestCount > 0 ? (metrics.errorCount / metrics.requestCount) * 100 : 0;
  const emptyRate = metrics.requestCount > 0 ? (metrics.emptyCount / metrics.requestCount) * 100 : 0;
  const fallbackRate = metrics.requestCount > 0 ? (metrics.fallbackCount / metrics.requestCount) * 100 : 0;

  return (
    <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">RAG 运行指标</h3>
        <span className="badge">P95 关注</span>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <div>
          <p className="text-xs uppercase tracking-widest text-muted">请求量</p>
          <p className="text-xl font-semibold text-shell">{formatNumber(metrics.requestCount)}</p>
          <p className="text-xs text-muted">平均 {metrics.avgLatencyMs.toFixed(1)} ms</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-widest text-muted">错误率</p>
          <p className="text-xl font-semibold text-shell">{errorRate.toFixed(1)}%</p>
          <p className="text-xs text-muted">空结果 {emptyRate.toFixed(1)}%</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-widest text-muted">回退率</p>
          <p className="text-xl font-semibold text-shell">{fallbackRate.toFixed(1)}%</p>
          <p className="text-xs text-muted">最近 {metrics.lastLatencyMs.toFixed(1)} ms</p>
        </div>
      </div>
      <div className="flex flex-wrap gap-3 text-sm text-muted">
        <span className="badge">L1 {formatNumber(metrics.levelCounts.l1)}</span>
        <span className="badge">L2 {formatNumber(metrics.levelCounts.l2)}</span>
        <span className="badge">L3 {formatNumber(metrics.levelCounts.l3)}</span>
      </div>
    </div>
  );
}
