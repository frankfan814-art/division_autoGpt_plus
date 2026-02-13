"use client";

import { useState } from "react";
import { updateFactions } from "../../lib/api/factions";
import type { FactionItem } from "../../lib/api/factions";
import ConfirmDialog from "../common/ConfirmDialog";
import Toast from "../common/Toast";

interface FactionEditorProps {
  projectId: string;
  factions: FactionItem[];
  powerStructure: Record<string, unknown> | null;
}

export default function FactionEditor({ projectId, factions, powerStructure }: FactionEditorProps) {
  const [localFactions, setLocalFactions] = useState(factions);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" | "info" } | null>(null);

  async function saveAll() {
    if (localFactions.some((faction) => !faction.name || faction.name.trim() === "")) {
      setToast({ message: "势力名称不能为空", type: "error" });
      return;
    }
    setSaving(true);
    try {
      await updateFactions(projectId, localFactions, powerStructure ?? null);
      setToast({ message: "已保存", type: "success" });
    } catch {
      setToast({ message: "保存失败", type: "error" });
    } finally {
      setSaving(false);
    }
  }

  function addFaction() {
    setLocalFactions((prev) => [
      { name: "新势力", description: "", territory: [] },
      ...prev,
    ]);
  }

  function removeFaction(index: number) {
    setLocalFactions((prev) => prev.filter((_, i) => i !== index));
    setToast({ message: "已删除", type: "info" });
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <button onClick={addFaction} className="badge">新增势力</button>
        <button onClick={saveAll} disabled={saving} className="badge">
          {saving ? "保存中" : "保存全部"}
        </button>
      </div>
      {localFactions.length === 0 ? (
        <p className="text-sm text-muted">暂无势力记录</p>
      ) : (
        localFactions.map((item, index) => (
          <div key={index} className="rounded-xl bg-white/5 px-4 py-3 space-y-3">
            <input
              value={item.name}
              onChange={(event) => {
                const next = [...localFactions];
                next[index] = { ...item, name: event.target.value };
                setLocalFactions(next);
              }}
              className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              placeholder="势力名称"
            />
            <textarea
              value={item.description ?? ""}
              onChange={(event) => {
                const next = [...localFactions];
                next[index] = { ...item, description: event.target.value };
                setLocalFactions(next);
              }}
              rows={2}
              className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              placeholder="势力描述"
            />
            <input
              value={(item.territory || []).join(", ")}
              onChange={(event) => {
                const next = [...localFactions];
                next[index] = { ...item, territory: event.target.value.split(",").map((v) => v.trim()).filter(Boolean) };
                setLocalFactions(next);
              }}
              className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              placeholder="势力领地"
            />
            <ConfirmDialog label="删除" onConfirm={() => removeFaction(index)} />
          </div>
        ))
      )}
      {toast ? (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      ) : null}
    </div>
  );
}
