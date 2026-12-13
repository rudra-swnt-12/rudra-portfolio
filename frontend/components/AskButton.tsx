"use client";

import { API_URL } from "@/lib/env";

export type AskDetail = { slug?: string; name?: string };

export function AskButton({ slug, name, className = "btn", children }: AskDetail & { className?: string; children: React.ReactNode }) {
  if (!API_URL) return null;
  return (
    <button
      type="button"
      className={className}
      aria-haspopup="dialog"
      onClick={() => window.dispatchEvent(new CustomEvent<AskDetail>("ask", { detail: { slug, name } }))}
    >
      {children}
    </button>
  );
}
