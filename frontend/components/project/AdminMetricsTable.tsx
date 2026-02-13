"use client";

import { useMemo, useState } from "react";
import { formatPercent } from "../../lib/utils/format";
import type { ProjectMetrics } from "../../lib/api/types";

interface AdminMetricsTableProps {
  metricsList: ProjectMetrics[];
}

type SortKey = "name" | "completion" | "quality" | "rag";

export default function AdminMetricsTable({ metricsList }: AdminMetricsTableProps) {
  const [query, setQuery] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("completion");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("desc");

  const filtered = useMemo(() => {
    const lower = query.trim().toLowerCase();
    const items = lower
      ? metricsList.filter((item) =>
          item.project.name.toLowerCase().includes(lower)
        )
      : metricsList.slice();

    const sorted = items.sort((a, b) => {
      const dir = sortDir === "desc" ? -1 : 1;
      switch (sortKey) {
        case "name":
          return a.project.name.localeCompare(b.project.name) * dir;
        case "quality":
          return (a.quality.averageScore - b.quality.averageScore) * dir;
        case "rag":
          return (a.rag.requestCount - b.rag.requestCount) * dir;
        case "completion":
        default:
          return (
            (a.project.completionPercentage ?? 0) -
            (b.project.completionPercentage ?? 0)
          ) * dir;
      }
    });

    return sorted;
  }, [metricsList, query, sortKey, sortDir]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="搜索项目"
          className="rounded-full bg-white/5 border border-white/10 px-4 py-2 text-sm text-shell"
        />
        <select
          value={sortKey}
          onChange={(event) => setSortKey(event.target.value as SortKey)}
          className="rounded-full bg-white/5 border border-white/10 px-4 py-2 text-sm text-shell"
        >
          <option value="completion">完成率</option>
          <option value="quality">质量均分</option>
          <option value="rag">RAG 请求</option>
          <option value="name">名称</option>
        </select>
        <button
          onClick={() => setSortDir(sortDir === "desc" ? "asc" : "desc")}
          className="badge"
        >
          {sortDir === "desc" ? "降序" : "升序"}
        </button>
      </div>

      {filtered.length === 0 ? (
        <div className="surface-card rounded-2xl p-6 shadow-card text-sm text-muted">
          暂无符合条件的项目
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((item) => (
            <a
              key={item.project.id}
              href={`/projects/${item.project.id}`}
              className="surface-card rounded-2xl p-5 shadow-card flex flex-col gap-3 md:flex-row md:items-center md:justify-between"
            >
              <div>
                <p className="text-lg font-semibold text-shell">{item.project.name}</p>
                <p className="text-xs text-muted">状态：{item.project.status}</p>
              </div>
              <div className="flex flex-wrap gap-4 text-sm text-muted">
                <span>完成率 {formatPercent(item.project.completionPercentage ?? 0)}</span>
                <span>质量均分 {item.quality.averageScore.toFixed(1)}</span>
                <span>RAG 请求 {item.rag.requestCount}</span>
              </div>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
