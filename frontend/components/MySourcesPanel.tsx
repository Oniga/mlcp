"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import type { MySource } from "@/lib/types";

export default function MySourcesPanel({ sources }: { sources: MySource[] }) {
  const router = useRouter();
  const [homepageUrl, setHomepageUrl] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function addSource() {
    const url = homepageUrl.trim();
    if (!url || pending) return;
    setPending(true);
    setError(null);
    try {
      const res = await fetch("/api/sources", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ homepage_url: url }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        setError(data?.detail ?? "A apărut o eroare.");
        return;
      }
      setHomepageUrl("");
      router.refresh();
    } finally {
      setPending(false);
    }
  }

  async function deleteSource(id: string) {
    await fetch(`/api/sources/${id}`, { method: "DELETE" });
    router.refresh();
  }

  return (
    <div className="flex max-w-md flex-col gap-3 rounded-lg border border-indigo-100 bg-white p-4">
      <h2 className="text-sm font-semibold text-zinc-900">Sursele mele</h2>
      {sources.length === 0 ? (
        <p className="text-sm text-zinc-500">Nicio sursă privată adăugată încă.</p>
      ) : (
        <ul className="flex flex-col gap-1">
          {sources.map((s) => (
            <li key={s.id} className="flex items-center justify-between gap-2 text-sm">
              <span className="truncate">{s.name}</span>
              <button
                type="button"
                onClick={() => deleteSource(s.id)}
                className="shrink-0 text-xs text-red-600 hover:underline"
              >
                Șterge
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="flex gap-2 border-t border-indigo-100 pt-3">
        <input
          type="text"
          placeholder="https://exemplu.ro"
          value={homepageUrl}
          onChange={(e) => setHomepageUrl(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              addSource();
            }
          }}
          className="min-w-0 flex-1 rounded-md border border-indigo-200 px-2 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />
        <button
          type="button"
          onClick={addSource}
          disabled={pending || !homepageUrl.trim()}
          className="shrink-0 rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
        >
          Adaugă
        </button>
      </div>
      {error && <p className="text-sm text-red-600">{error}</p>}
    </div>
  );
}
