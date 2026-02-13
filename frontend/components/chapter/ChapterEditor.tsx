"use client";

import { useMemo, useState } from "react";
import { apiBase } from "../../lib/api/client";
import { formatNumber } from "../../lib/utils/format";
import type { ChapterDetail } from "../../lib/api/chapters";

interface ChapterEditorProps {
  chapter: ChapterDetail;
}

export default function ChapterEditor({ chapter }: ChapterEditorProps) {
  const [title, setTitle] = useState(chapter.title ?? "");
  const [content, setContent] = useState(chapter.content ?? "");
  const [changeNotes, setChangeNotes] = useState("");
  const [status, setStatus] = useState(chapter.status ?? "draft");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const wordCount = useMemo(() => content.length, [content]);

  async function handleSave() {
    setSaving(true);
    setMessage(null);
    try {
      const res = await fetch(`${apiBase()}/chapters/${chapter.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          content,
          status,
          changeNotes: changeNotes || undefined,
        }),
      });

      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `保存失败: ${res.status}`);
      }

      setMessage("已保存并生成新版本");
      setChangeNotes("");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "保存失败");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="surface-card rounded-2xl p-6 shadow-card space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm text-muted">当前字数</p>
          <p className="text-xl font-semibold text-shell">{formatNumber(wordCount)}</p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={status}
            onChange={(event) => setStatus(event.target.value)}
            className="rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm text-shell"
          >
            <option value="draft">draft</option>
            <option value="completed">completed</option>
            <option value="review">review</option>
          </select>
          <button
            onClick={handleSave}
            disabled={saving}
            className="rounded-full bg-ember px-5 py-2 text-sm font-semibold text-ink disabled:opacity-60"
          >
            {saving ? "保存中..." : "保存"}
          </button>
        </div>
      </div>

      <div className="space-y-2">
        <label className="text-xs uppercase tracking-widest text-muted">标题</label>
        <input
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell"
          placeholder="章节标题"
        />
      </div>

      <div className="space-y-2">
        <label className="text-xs uppercase tracking-widest text-muted">正文</label>
        <textarea
          value={content}
          onChange={(event) => setContent(event.target.value)}
          rows={18}
          className="w-full rounded-2xl bg-white/5 border border-white/10 px-4 py-3 text-shell"
        />
      </div>

      <div className="space-y-2">
        <label className="text-xs uppercase tracking-widest text-muted">变更说明</label>
        <input
          value={changeNotes}
          onChange={(event) => setChangeNotes(event.target.value)}
          className="w-full rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-shell"
          placeholder="记录本次修改原因或目标"
        />
      </div>

      {message ? <p className="text-sm text-muted">{message}</p> : null}
    </div>
  );
}
