import Topbar from "../../../../../components/layout/Topbar";
import Section from "../../../../../components/common/Section";
import VolumeEditor from "../../../../../components/volumes/VolumeEditor";
import { getVolumes } from "../../../../../lib/api/volumes";

interface PageProps {
  params: { projectId: string };
}

export default async function VolumesPage({ params }: PageProps) {
  const volumes = await getVolumes(params.projectId);

  return (
    <div className="space-y-10">
      <Topbar title="分卷规划" subtitle="分卷结构与剧情摘要编辑。" />
      <Section title="分卷列表" description="支持编辑卷标题、章节范围与剧情摘要。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {volumes.length === 0 ? (
            <p className="text-sm text-muted">暂无分卷记录</p>
          ) : (
            <VolumeEditor projectId={params.projectId} items={volumes} />
          )}
        </div>
      </Section>
    </div>
  );
}
