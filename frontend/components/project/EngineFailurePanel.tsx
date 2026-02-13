import { formatNumber } from "../../lib/utils/format";
import type { EngineTrace } from "../../lib/api/traces";

interface EngineFailurePanelProps {
  traces: EngineTrace[];
}

export default function EngineFailurePanel({ traces }: EngineFailurePanelProps) {
  const total = traces.length;
  const failed = traces.filter((trace) => trace.status === "error").length;
  const failureRate = total > 0 ? (failed / total) * 100 : 0;
  const recentErrors = traces.filter((trace) => trace.status === "error").slice(0, 5);

  return (
    <div className="surface-card rounded-2xl p-6 shadow-card space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">引擎失败率</h3>
        <span className="badge">{failureRate.toFixed(1)}%</span>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <div>
          <p className="text-xs uppercase tracking-widest text-muted">失败次数</p>
          <p className="text-xl font-semibold text-shell">{formatNumber(failed)}</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-widest text-muted">总请求</p>
          <p className="text-xl font-semibold text-shell">{formatNumber(total)}</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-widest text-muted">错误率</p>
          <p className="text-xl font-semibold text-shell">{failureRate.toFixed(1)}%</p>
        </div>
      </div>
      <div className="space-y-2">
        <p className="text-xs uppercase tracking-widest text-muted">最近异常</p>
        {recentErrors.length === 0 ? (
          <p className="text-sm text-muted">暂无异常记录</p>
        ) : (
          recentErrors.map((trace) => (
            <div key={trace.id} className="rounded-xl bg-white/5 px-4 py-2 text-sm">
              <p className="text-shell">{trace.engineId}</p>
              <p className="text-xs text-muted">{trace.error?.message || "引擎执行失败"}</p>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
