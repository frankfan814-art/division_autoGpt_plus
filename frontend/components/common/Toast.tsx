"use client";

import { useEffect } from "react";

interface ToastProps {
  message: string;
  type?: "success" | "error" | "info";
  onClose: () => void;
}

export default function Toast({ message, type = "info", onClose }: ToastProps) {
  useEffect(() => {
    const timer = setTimeout(onClose, 2000);
    return () => clearTimeout(timer);
  }, [onClose]);

  return (
    <div
      className={`fixed bottom-6 right-6 rounded-xl px-4 py-3 text-sm shadow-card ${
        type === "success" ? "bg-moss/80" : type === "error" ? "bg-ember/80" : "bg-ash"
      }`}
    >
      {message}
    </div>
  );
}
