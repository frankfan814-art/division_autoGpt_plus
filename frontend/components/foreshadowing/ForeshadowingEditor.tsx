"use client";

import { useState } from "react";
import { apiBase } from "../../lib/api/client";
import { createForeshadowing, deleteForeshadowing } from "../../lib/api/foreshadowing";
import type { ForeshadowingItem } from "../../lib/api/foreshadowing";
import ConfirmDialog from "../common/ConfirmDialog";
import Toast from "../common/Toast";

interface ForeshadowingEditorProps {
  projectId: string;
  items: ForeshadowingItem[];
}

export default function ForeshadowingEditor({ projectId, items }: ForeshadowingEditorProps) {
  const [localItems, setLocalItems] = useState(items);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" | "info" } | null>(null);

  async function saveItem(item: ForeshadowingItem) {
    if (!item.summary.trim()) {
      setToast({ message: "摘要不能为空", type: "error" });
      return;
    }
    setSavingId(item.id);
    try {
      await fetch(`${apiBase()}/foreshadowing/${projectId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: item.id,
          summary: item.summary,
          status: item.status,
          related_chapters: item.relatedChapters || [],
          resolution_chapter: item.resolutionChapter ?? null,
        }),
      });
      setToast({ message: "已保存", type: "success" });
    } catch {
      setToast({ message: "保存失败", type: "error" });
    } finally {
      setSavingId(null);
    }
  }

  async function addItem() {
    const tempId = `temp-${Date.now()}`;
    const optimisticItem: ForeshadowingItem = {
      id: tempId,
      summary: "新伏笔",
      status: "planted",
      relatedChapters: [],
      resolutionChapter: null,
    };
    setLocalItems((prev) => [optimisticItem, ...prev]);
    try {
      const response = await createForeshadowing(projectId, "新伏笔");
      if (response.data?.id) {
        setLocalItems((prev) =>
          prev.map((item) => (item.id === tempId ? response.data : item))
        );
        setToast({ message: "已新增", type: "success" });
      } else {
        setLocalItems((prev) => prev.filter((item) => item.id !== tempId));
        setToast({ message: "新增失败", type: "error" });
      }
    } catch {
      setLocalItems((prev) => prev.filter((item) => item.id !== tempId));
      setToast({ message: "新增失败", type: "error" });
    }
  }

  async function removeItem(id: string) {
    const previous = localItems;
    setLocalItems((prev) => prev.filter((item) => item.id !== id));
    try {
      await deleteForeshadowing(projectId, id);
      setToast({ message: "已删除", type: "info" });
    } catch {
      setLocalItems(previous);
      setToast({ message: "删除失败", type: "error" });
    }
  }

  return (
    <div className="space-y-3">
      <button onClick={addItem} className="badge">新增伏笔</button>
      {localItems.map((item, index) => (
        <div key={item.id} className="rounded-xl bg-white/5 px-4 py-3 text-sm space-y-3">
          <div className="flex items-center justify-between">
            <input
              value={item.summary}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, summary: event.target.value };
                setLocalItems(next);
              }}
              className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            />
            <select
              value={item.status}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, status: event.target.value };
                setLocalItems(next);
              }}
              className="ml-3 rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            >
              <option value="planted">planted</option>
              <option value="pending">pending</option>
              <option value="resolved">resolved</option>
            </select>
          </div>
          <div className="grid gap-3 md:grid-cols-2">
            <input
              value={(item.relatedChapters || []).join(", ")}
              onChange={(event) => {
                const raw = event.target.value;
                const next = [...localItems];
                const chapters = raw
                  .split(",")
                  .map((v) => Number(v.trim()))
                  .filter((v) => !Number.isNaN(v));
                next[index] = { ...item, relatedChapters: chapters };
                setLocalItems(next);
              }}
              placeholder="关联章节 (1,2,3)"
              className="rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            />
            <input
              value={item.resolutionChapter ?? ""}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = {
                  ...item,
                  resolutionChapter: event.target.value ? Number(event.target.value) : null,
                };
                setLocalItems(next);
              }}
              placeholder="回收章节"
              className="rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            />
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => saveItem(localItems[index])}
              disabled={savingId === item.id}
              className="badge"
            >
              {savingId === item.id ? "保存中" : "保存"}
            </button>
            <ConfirmDialog label="删除" onConfirm={() => removeItem(item.id)} />
          </div>
        </div>
      ))}
      {toast ? (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      ) : null}
    </div>
  );
}
