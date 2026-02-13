import Link from "next/link";

const tabs = [
  { href: "", label: "总览" },
  { href: "settings", label: "设定" },
  { href: "timeline", label: "时间轴" },
  { href: "volumes", label: "分卷" },
  { href: "characters", label: "人物" },
  { href: "foreshadowing", label: "伏笔" },
  { href: "chapters", label: "章节" },
  { href: "quality", label: "质量" },
  { href: "export", label: "导出" },
];

export default function ProjectLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: { projectId: string };
}) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-3 rounded-2xl bg-white/5 px-4 py-3">
        {tabs.map((tab) => (
          <Link
            key={tab.label}
            href={`/projects/${params.projectId}/${tab.href}`.replace(/\/$/, "")}
            className="text-sm text-muted hover:text-shell transition"
          >
            {tab.label}
          </Link>
        ))}
      </div>
      {children}
    </div>
  );
}
