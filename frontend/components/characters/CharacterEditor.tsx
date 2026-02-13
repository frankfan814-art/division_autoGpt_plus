"use client";

import { useState } from "react";
import { createCharacter, deleteCharacter } from "../../lib/api/characters";
import { apiBase } from "../../lib/api/client";
import type { CharacterItem } from "../../lib/api/characters";
import ConfirmDialog from "../common/ConfirmDialog";
import Toast from "../common/Toast";

interface CharacterEditorProps {
  projectId: string;
  items: CharacterItem[];
}

export default function CharacterEditor({ projectId, items }: CharacterEditorProps) {
  const [localItems, setLocalItems] = useState(items);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ message: string; type: "success" | "error" | "info" } | null>(null);

  async function saveItem(item: CharacterItem) {
    if (!item.name.trim()) {
      setToast({ message: "姓名不能为空", type: "error" });
      return;
    }
    setSavingId(item.id);
    try {
      await fetch(`${apiBase()}/characters/${item.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: item.name,
          description: item.description,
          role: item.role,
          background: item.background,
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
    const optimisticItem: CharacterItem = {
      id: tempId,
      projectId,
      name: "新角色",
      role: "supporting",
      description: "",
      background: "",
    };
    setLocalItems((prev) => [optimisticItem, ...prev]);
    try {
      const response = await createCharacter(projectId, "新角色");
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
      await deleteCharacter(id);
      setToast({ message: "已删除", type: "info" });
    } catch {
      setLocalItems(previous);
      setToast({ message: "删除失败", type: "error" });
    }
  }

  return (
    <div className="space-y-4">
      <button onClick={addItem} className="badge">新增角色</button>
      <div className="grid gap-4 md:grid-cols-2">
        {localItems.map((item, index) => (
          <div key={item.id} className="rounded-xl bg-white/5 px-4 py-3 space-y-3">
            <div className="flex items-center gap-3">
              <input
                value={item.name}
                onChange={(event) => {
                  const next = [...localItems];
                  next[index] = { ...item, name: event.target.value };
                  setLocalItems(next);
                }}
                className="flex-1 rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              />
              <select
                value={item.role}
                onChange={(event) => {
                  const next = [...localItems];
                  next[index] = { ...item, role: event.target.value };
                  setLocalItems(next);
                }}
                className="rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              >
                <option value="main">main</option>
                <option value="supporting">supporting</option>
                <option value="antagonist">antagonist</option>
              </select>
            </div>
            <textarea
              value={item.description ?? ""}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, description: event.target.value };
                setLocalItems(next);
              }}
              rows={3}
              className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              placeholder="角色描述"
            />
            <textarea
              value={item.background ?? ""}
              onChange={(event) => {
                const next = [...localItems];
                next[index] = { ...item, background: event.target.value };
                setLocalItems(next);
              }}
              rows={2}
              className="w-full rounded-lg bg-white/5 border border-white/10 px-3 py-2 text-shell"
              placeholder="背景设定"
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
      </div>
      {toast ? (
        <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />
      ) : null}
    </div>
  );
}
