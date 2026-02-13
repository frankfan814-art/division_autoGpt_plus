import Topbar from "../../../../../components/layout/Topbar";
import Section from "../../../../../components/common/Section";
import TimelineEditor from "../../../../../components/timeline/TimelineEditor";
import { getTimeline } from "../../../../../lib/api/timeline";

interface PageProps {
  params: { projectId: string };
}

export default async function TimelinePage({ params }: PageProps) {
  const events = await getTimeline(params.projectId);

  return (
    <div className="space-y-10">
      <Topbar title="时间轴" subtitle="全书关键事件与章节映射。" />
      <Section title="时间线事件" description="按章节排序展示关键节点，可直接编辑。">
        <div className="surface-card rounded-2xl p-6 shadow-card">
          {events.length === 0 ? (
            <p className="text-sm text-muted">暂无时间轴数据</p>
          ) : (
            <TimelineEditor projectId={params.projectId} items={events} />
          )}
        </div>
      </Section>
    </div>
  );
}
