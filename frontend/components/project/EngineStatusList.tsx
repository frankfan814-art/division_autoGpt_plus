import type { EngineSummary } from "../../lib/api/types";

export default function EngineStatusList({ engines }: { engines: EngineSummary[] }) {
  return (
    <div className="surface-card rounded-2xl p-6 shadow-card">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">引擎状态</h3>
        <span className="badge text-moss">{engines.length} 引擎</span>
      </div>
      <div className="mt-4 space-y-3">
        {engines.length === 0 ? (
          <p className="text-sm text-muted">暂无引擎运行记录</p>
        ) : (
          engines.map((engine) => (
            <div
              key={engine.engineId}
              className="flex items-center justify-between rounded-xl bg-white/5 px-4 py-3"
            >
              <div>
                <p className="text-sm text-shell">{engine.engineId}</p>
                <p className="text-xs text-muted">最近执行：{engine.lastExecuted || "-"}</p>
              </div>
              <span className="badge">
                {engine.status}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
