import Link from "next/link";
import { Search, Bell } from "lucide-react";

interface TopbarProps {
  title: string;
  subtitle?: string;
}

export default function Topbar({ title, subtitle }: TopbarProps) {
  return (
    <header className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
      <div>
        <p className="text-sm uppercase tracking-widest text-muted">控制台</p>
        <h1 className="text-3xl font-semibold text-shell">{title}</h1>
        {subtitle ? <p className="text-sm text-muted mt-2">{subtitle}</p> : null}
      </div>
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2 rounded-full bg-white/5 px-4 py-2">
          <Search className="h-4 w-4 text-muted" />
          <input
            placeholder="搜索项目、章节或引擎"
            className="bg-transparent text-sm text-shell placeholder:text-muted outline-none"
          />
        </div>
        <button className="h-10 w-10 rounded-full bg-white/5 flex items-center justify-center">
          <Bell className="h-4 w-4" />
        </button>
        <Link href="/profile" className="h-10 w-10 rounded-full bg-ember/30 flex items-center justify-center">
          <span className="text-sm font-semibold">AI</span>
        </Link>
      </div>
    </header>
  );
}
