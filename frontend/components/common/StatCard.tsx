import { ReactNode } from "react";
import clsx from "clsx";

interface StatCardProps {
  title: string;
  value: string | number;
  description?: string;
  icon?: ReactNode;
  accent?: "ember" | "moss" | "steel";
}

export default function StatCard({
  title,
  value,
  description,
  icon,
  accent = "ember",
}: StatCardProps) {
  return (
    <div className="surface-card rounded-2xl p-6 shadow-card">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm uppercase tracking-widest text-muted">{title}</p>
          <div className="mt-3 text-3xl font-semibold text-shell">{value}</div>
        </div>
        <div
          className={clsx(
            "h-10 w-10 rounded-full flex items-center justify-center",
            accent === "ember" && "bg-ember/20 text-ember",
            accent === "moss" && "bg-moss/20 text-moss",
            accent === "steel" && "bg-steel/20 text-steel",
          )}
        >
          {icon}
        </div>
      </div>
      {description ? <p className="mt-4 text-sm text-muted">{description}</p> : null}
    </div>
  );
}
