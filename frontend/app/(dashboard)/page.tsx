import Topbar from "../../components/layout/Topbar";
import Section from "../../components/common/Section";
import EmptyState from "../../components/common/EmptyState";
import ProjectCard from "../../components/project/ProjectCard";
import { getProjects } from "../../lib/api/projects";

export default async function DashboardPage() {
  const projects = await getProjects();

  return (
    <div className="space-y-10">
      <Topbar
        title="项目总览"
        subtitle="集中查看各项目进度、质量趋势与引擎运行态势。"
      />

      <Section
        title="活跃项目"
        description="从项目维度快速进入章节管理与质量看板。"
        action={
          <a
            href="/projects/new"
            className="rounded-full bg-ember px-5 py-2 text-sm font-semibold text-ink"
          >
            新建项目
          </a>
        }
      >
        {projects.length === 0 ? (
          <EmptyState
            title="还没有项目"
            description="先创建一个项目，系统会自动生成设定与章节流水线。"
            action={
              <a
                href="/projects/new"
                className="inline-flex rounded-full bg-ember px-5 py-2 text-sm font-semibold text-ink"
              >
                创建第一个项目
              </a>
            }
          />
        ) : (
          <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
            {projects.map((project) => (
              <ProjectCard key={project.id} project={project} />
            ))}
          </div>
        )}
      </Section>
    </div>
  );
}
