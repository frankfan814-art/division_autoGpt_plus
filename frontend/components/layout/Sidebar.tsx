import Link from "next/link";
import { Compass, FolderKanban, Gauge, Users, Sparkles, ScrollText, Settings } from "lucide-react";

const navItems = [
  { href: "/", label: "项目总览", icon: FolderKanban },
  { href: "/admin/metrics", label: "系统指标", icon: Gauge },
  { href: "/admin/logs", label: "日志追踪", icon: ScrollText },
  { href: "/admin/users", label: "用户权限", icon: Users },
  { href: "/profile", label: "个人设置", icon: Settings },
];

export default function Sidebar() {
  return (
    <aside className="hidden lg:flex flex-col gap-8 w-64 px-6 py-10 bg-ash/80 border-r border-white/5">
      <div className="space-y-2">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-ember/20 flex items-center justify-center">
            <Sparkles className="text-ember" />
          </div>
          <div>
            <p className="text-xs uppercase tracking-widest text-muted">AI Novel Ops</p>
            <p className="text-lg font-semibold">玄幻长篇控制台</p>
          </div>
        </div>
        <p className="text-xs text-muted">
          一体化掌控设定、生成、审核与 RAG 记忆。
        </p>
      </div>

      <nav className="space-y-2">
        {navItems.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="flex items-center gap-3 rounded-xl px-4 py-3 text-sm text-muted hover:text-shell hover:bg-white/5 transition"
          >
            <item.icon className="h-4 w-4" />
            {item.label}
          </Link>
        ))}
      </nav>

      <div className="mt-auto surface-card rounded-2xl p-4 text-sm">
        <p className="text-muted">创作状态</p>
        <div className="mt-2 flex items-center justify-between">
          <span>引擎在线</span>
          <span className="badge text-ember">Live</span>
        </div>
        <div className="mt-2 flex items-center justify-between">
          <span>RAG 召回</span>
          <span className="badge text-moss">稳定</span>
        </div>
      </div>
    </aside>
  );
}
