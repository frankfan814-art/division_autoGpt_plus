import Topbar from "../layout/Topbar";

interface PlaceholderProps {
  title: string;
  description: string;
}

export default function Placeholder({ title, description }: PlaceholderProps) {
  return (
    <div className="space-y-10">
      <Topbar title={title} subtitle={description} />
      <div className="surface-card rounded-2xl p-10 text-sm text-muted">
        页面骨架已就绪，可继续补充业务组件与 API 对接。
      </div>
    </div>
  );
}
