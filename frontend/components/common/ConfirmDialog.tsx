"use client";

import { useState } from "react";

interface ConfirmDialogProps {
  label?: string;
  onConfirm: () => Promise<void> | void;
  confirmText?: string;
  variant?: "danger" | "default";
}

export default function ConfirmDialog({
  label = "删除",
  onConfirm,
  confirmText = "确认删除？",
  variant = "danger",
}: ConfirmDialogProps) {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  async function handleConfirm() {
    setLoading(true);
    try {
      await onConfirm();
      setOpen(false);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="relative">
      <button
        className="badge"
        onClick={() => setOpen(true)}
      >
        {label}
      </button>
      {open ? (
        <div className="absolute right-0 mt-2 w-48 rounded-xl bg-ash p-3 shadow-card border border-white/10">
          <p className="text-xs text-shell">{confirmText}</p>
          <div className="mt-3 flex items-center gap-2">
            <button
              className={`badge ${variant === "danger" ? "text-ember" : "text-shell"}`}
              onClick={handleConfirm}
              disabled={loading}
            >
              {loading ? "处理中" : "确认"}
            </button>
            <button className="badge" onClick={() => setOpen(false)}>
              取消
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
