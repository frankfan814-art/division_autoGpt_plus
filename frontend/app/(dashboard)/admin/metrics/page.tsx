import Topbar from "../../../../components/layout/Topbar";
import Section from "../../../../components/common/Section";
import AdminMetricsTable from "../../../../components/project/AdminMetricsTable";
import { getProjects, getProjectMetrics } from "../../../../lib/api/projects";

export default async function AdminMetricsPage() {
  const projects = await getProjects();

  const metricsList = await Promise.all(
    projects.map((project) => getProjectMetrics(project.id))
  );

  return (
    <div className="space-y-10">
      <Topbar title="系统指标" subtitle="各项目的质量与进度快照。" />

      <Section title="项目汇总" description="快速定位风险项目与瓶颈。">
        <AdminMetricsTable metricsList={metricsList} />
      </Section>
    </div>
  );
}
