"use client";

import { useState } from "react";
import { apiBase } from "../../lib/api/client";
import { createTimelineEvent, deleteTimelineEvent } from "../../lib/api/timeline";
import type { TimelineEventItem } from "../../lib/api/timeline";
import ConfirmDialog from "../common/ConfirmDialog";
import Toast from "../common/Toast";

interface TimelineEditorProps {
  projectId: string;
  items: TimelineEventItem[];
}

export default function TimelineEditor({ projectId, items }: TimelineEditorProps) {
  const [localItems, setLocalItems] = useState(items);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" | "info" } | null>(null);

  async function saveItem(item: TimelineEventItem) {
    if (!item.summary.trim()) {
      setToast({ message: "事件描述不能为空", type: "error" });
      return;
    }
    setSavingId(item.id);
    try {
      await fetch(`${apiBase()}/timeline/${projectId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: item.id,
          chapter: item.chapter,
          summary: item.summary,
          impact_level: item.impactLevel,
          participants: item.participants || [],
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
    const optimisticItem: TimelineEventItem = {
      id: tempId,
      chapter: 1,
      summary: "新事件",
      impactLevel: "",
      participants: [],
    };
    setLocalItems((prev) => [optimisticItem, ...prev]);
    try {
      const response = await createTimelineEvent(projectId, "新事件");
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
      await deleteTimelineEvent(projectId, id);
      setToast({ message: "已删除", type: "info" });
    } catch {
      setLocalItems(previous);
      setToast({ message: "删除失败", type: "error" });
    }
  }

  return (
    <div className="space-y-3">
      <button onClick={addItem} className="badge">新增事件</button>
      {localItems.map((item, index) => (
        <div key={item.id} className="rounded-xl bg-white/5 px-4 py-3 text-sm space-y-3">
          <div className="grid gap-3 md:grid-cols-3">
            <input
              value={item.chapter}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, chapter: Number(event.target.value) };
                setLocalItems(next);
              }}
              className="rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              placeholder="章节"
            />
            <input
              value={item.impactLevel ?? ""}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, impactLevel: event.target.value };
                setLocalItems(next);
              }}
              className="rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              placeholder="影响等级"
            />
            <input
              value={(item.participants || []).join(", ")}
              onChange={(event) => {
                const raw = event.target.value;
                const next = [...localItems];
                const participants = raw.split(",").map((v) => v.trim()).filter(Boolean);
                next[index] = { ...item, participants };
                setLocalItems(next);
              }}
              className="rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              placeholder="参与角色"
            />
          </div>
          <textarea
            value={item.summary}
            onChange={(event) => {
              const next = [...localItems];
              next[index] = { ...item, summary: event.target.value };
              setLocalItems(next);
            }}
            rows={2}
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            placeholder="事件描述"
          />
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
