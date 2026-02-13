"use client";

import { useState } from "react";
import { apiBase } from "../../lib/api/client";
import { createVolume, deleteVolume } from "../../lib/api/volumes";
import type { VolumeItem } from "../../lib/api/volumes";
import ConfirmDialog from "../common/ConfirmDialog";
import Toast from "../common/Toast";

interface VolumeEditorProps {
  projectId: string;
  items: VolumeItem[];
}

export default function VolumeEditor({ projectId, items }: VolumeEditorProps) {
  const [localItems, setLocalItems] = useState(items);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" | "info" } | null>(null);

  async function saveItem(item: VolumeItem) {
    if (!item.title || item.title.trim() === "") {
      setToast({ message: "标题不能为空", type: "error" });
      return;
    }
    setSavingId(item.id);
    try {
      await fetch(`${apiBase()}/volume-structure/${projectId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: item.id,
          volume_number: item.volumeNumber,
          title: item.title,
          description: item.description,
          start_chapter: item.startChapter,
          end_chapter: item.endChapter,
          plot_summary: item.plotSummary,
          main_conflict: item.mainConflict,
          resolution: item.resolution,
          key_characters: item.keyCharacters || [],
          key_locations: item.keyLocations || [],
          key_events: item.keyEvents || [],
          foreshadowing: item.foreshadowing || [],
          estimated_words: item.estimatedWords,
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
    const volumeNumber = localItems.length + 1;
    const tempId = `temp-${Date.now()}`;
    const optimisticItem: VolumeItem = {
      id: tempId,
      volumeNumber,
      title: "未命名卷",
      description: "",
      startChapter: 1,
      endChapter: 1,
      plotSummary: "",
      mainConflict: "",
      resolution: "",
      keyCharacters: [],
      keyLocations: [],
      keyEvents: [],
      foreshadowing: [],
      estimatedWords: null,
    };
    setLocalItems((prev) => [optimisticItem, ...prev]);
    try {
      const response = await createVolume(projectId, volumeNumber);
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
      await deleteVolume(projectId, id);
      setToast({ message: "已删除", type: "info" });
    } catch {
      setLocalItems(previous);
      setToast({ message: "删除失败", type: "error" });
    }
  }

  return (
    <div className="space-y-4">
      <button onClick={addItem} className="badge">新增分卷</button>
      {localItems.map((item, index) => (
        <div key={item.id} className="rounded-xl bg-white/5 px-4 py-3 space-y-3">
          <div className="flex flex-wrap gap-3">
            <input
              value={item.volumeNumber}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, volumeNumber: Number(event.target.value) };
                setLocalItems(next);
              }}
              className="w-24 rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            />
            <input
              value={item.title ?? ""}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, title: event.target.value };
                setLocalItems(next);
              }}
              placeholder="卷标题"
              className="flex-1 rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            />
            <input
              value={item.startChapter ?? ""}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, startChapter: Number(event.target.value) };
                setLocalItems(next);
              }}
              placeholder="起始章"
              className="w-24 rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            />
            <input
              value={item.endChapter ?? ""}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, endChapter: Number(event.target.value) };
                setLocalItems(next);
              }}
              placeholder="结束章"
              className="w-24 rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            />
          </div>
          <textarea
            value={item.description ?? ""}
            onChange={(event) => {
              const next = [...localItems];
              next[index] = { ...item, description: event.target.value };
              setLocalItems(next);
            }}
            rows={2}
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            placeholder="卷描述"
          />
          <textarea
            value={item.plotSummary ?? ""}
            onChange={(event) => {
              const next = [...localItems];
              next[index] = { ...item, plotSummary: event.target.value };
              setLocalItems(next);
            }}
            rows={2}
            className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            placeholder="剧情摘要"
          />
          <div className="flex flex-wrap gap-3">
            <input
              value={(item.keyCharacters || []).join(", ")}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, keyCharacters: event.target.value.split(",").map((v) => v.trim()).filter(Boolean) };
                setLocalItems(next);
              }}
              placeholder="关键角色"
              className="flex-1 rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
            />
            <input
              value={(item.keyEvents || []).join(", ")}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, keyEvents: event.target.value.split(",").map((v) => v.trim()).filter(Boolean) };
                setLocalItems(next);
              }}
              placeholder="关键事件"
              className="flex-1 rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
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
