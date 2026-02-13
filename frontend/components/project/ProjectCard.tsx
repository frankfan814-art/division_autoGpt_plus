import Link from "next/link";
import { FolderKanban, Rocket } from "lucide-react";
import { formatNumber, formatPercent } from "../../lib/utils/format";
import type { ProjectSummary } from "../../lib/api/types";

export default function ProjectCard({ project }: { project: ProjectSummary }) {
  return (
    <Link
      href={`/projects/${project.id}`}
      className="surface-card rounded-2xl p-6 shadow-card hover:shadow-glow transition"
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-ember/20 flex items-center justify-center">
            <FolderKanban className="text-ember" />
          </div>
          <div>
            <h3 className="text-lg font-semibold text-shell">{project.name}</h3>
            <p className="text-xs text-muted">状态：{project.status}</p>
          </div>
        </div>
        <div className="badge text-moss">{formatPercent(project.completionPercentage ?? 0)}</div>
      </div>
      <div className="mt-6 grid grid-cols-3 gap-4 text-sm text-muted">
        <div>
          <p className="text-xs uppercase tracking-widest">目标章节</p>
          <p className="text-shell font-semibold">{formatNumber(project.targetChapters)}</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-widest">已完成</p>
          <p className="text-shell font-semibold">{formatNumber(project.actualChapters ?? 0)}</p>
        </div>
        <div>
          <p className="text-xs uppercase tracking-widest">字数</p>
          <p className="text-shell font-semibold">{formatNumber(project.actualWords ?? 0)}</p>
        </div>
      </div>
      <div className="mt-6 flex items-center justify-between text-sm text-muted">
        <span>查看项目详情与引擎状态</span>
        <Rocket className="h-4 w-4" />
      </div>
    </Link>
  );
}
