import Topbar from "../../../../../components/layout/Topbar";
import Section from "../../../../../components/common/Section";
import FactionEditor from "../../../../../components/factions/FactionEditor";
import { getFactions } from "../../../../../lib/api/factions";

interface PageProps {
  params: { projectId: string };
}

export default async function FactionsPage({ params }: PageProps) {
  const data = await getFactions(params.projectId);

  return (
    <div className="space-y-10">
      <Topbar title="势力结构" subtitle="势力组织与关系矩阵管理。" />
      <Section title="势力列表" description="支持编辑势力名称与描述。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          <FactionEditor
            projectId={params.projectId}
            factions={data.factions || []}
            powerStructure={data.powerStructure}
          />
        </div>
      </Section>
    </div>
  );
}
