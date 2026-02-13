import Topbar from "../../../../../components/layout/Topbar";
import Section from "../../../../../components/common/Section";
import ForeshadowingEditor from "../../../../../components/foreshadowing/ForeshadowingEditor";
import { getForeshadowing } from "../../../../../lib/api/foreshadowing";

interface PageProps {
  params: { projectId: string };
}

export default async function ForeshadowingPage({ params }: PageProps) {
  const items = await getForeshadowing(params.projectId);

  return (
    <div className="space-y-10">
      <Topbar title="伏笔系统" subtitle="追踪伏笔状态与回收章节。" />
      <Section title="伏笔列表" description="按状态检查伏笔推进情况，可直接编辑。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {items.length === 0 ? (
            <p className="text-sm text-muted">暂无伏笔记录</p>
          ) : (
            <ForeshadowingEditor projectId={params.projectId} items={items} />
          )}
        </div>
      </Section>
    </div>
  );
}
