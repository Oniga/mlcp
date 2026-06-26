"use client";

import { useEffect, useState } from "react";

import type { Tag } from "@/lib/types";

export default function ArticleTagPicker({ articleId }: { articleId: string }) {
  const [allTags, setAllTags] = useState<Tag[]>([]);
  const [assignedIds, setAssignedIds] = useState<Set<string>>(new Set());
  const [loaded, setLoaded] = useState(false);
  const [newTagName, setNewTagName] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetch("/api/tags").then((res) => res.json() as Promise<Tag[]>),
      fetch(`/api/tags/article/${articleId}`).then((res) => res.json() as Promise<Tag[]>),
    ]).then(([tags, assigned]) => {
      if (cancelled) return;
      setAllTags(tags ?? []);
      setAssignedIds(new Set((assigned ?? []).map((t) => t.id)));
      setLoaded(true);
    });
    return () => {
      cancelled = true;
    };
  }, [articleId]);

  async function toggleTag(tagId: string) {
    const isAssigned = assignedIds.has(tagId);
    setAssignedIds((prev) => {
      const next = new Set(prev);
      if (isAssigned) next.delete(tagId);
      else next.add(tagId);
      return next;
    });
    await fetch(`/api/tags/article/${articleId}/${tagId}`, { method: isAssigned ? "DELETE" : "POST" });
  }

  async function createAndAssign() {
    const name = newTagName.trim();
    if (!name || pending) return;
    setPending(true);
    try {
      const res = await fetch("/api/tags", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      const tag = (await res.json()) as Tag;
      setAllTags((prev) => (prev.some((t) => t.id === tag.id) ? prev : [...prev, tag].sort((a, b) => a.name.localeCompare(b.name))));
      setAssignedIds((prev) => new Set(prev).add(tag.id));
      setNewTagName("");
      await fetch(`/api/tags/article/${articleId}/${tag.id}`, { method: "POST" });
    } finally {
      setPending(false);
    }
  }

  return (
    <details className="relative">
      <summary className="cursor-pointer list-none text-xs font-medium text-indigo-700 hover:underline">
        Etichete {assignedIds.size > 0 ? `(${assignedIds.size})` : ""}
      </summary>
      <div className="absolute z-10 mt-1 w-56 rounded-md border border-indigo-100 bg-white p-2 shadow-lg">
        {!loaded ? (
          <p className="px-1 py-1 text-xs text-zinc-400">Se încarcă…</p>
        ) : (
          <>
            {allTags.length === 0 && <p className="px-1 py-1 text-xs text-zinc-400">Nicio etichetă încă.</p>}
            {allTags.map((tag) => (
              <label key={tag.id} className="flex items-center gap-2 px-1 py-1 text-sm">
                <input type="checkbox" checked={assignedIds.has(tag.id)} onChange={() => toggleTag(tag.id)} className="accent-indigo-600" />
                <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-xs font-medium text-indigo-700">
                  {tag.name}
                </span>
              </label>
            ))}
            <div className="mt-2 flex gap-1 border-t border-indigo-100 pt-2">
              <input
                type="text"
                value={newTagName}
                onChange={(e) => setNewTagName(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    createAndAssign();
                  }
                }}
                placeholder="Etichetă nouă…"
                className="min-w-0 flex-1 rounded-md border border-indigo-200 px-2 py-1 text-xs outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              />
              <button
                type="button"
                onClick={createAndAssign}
                disabled={pending || !newTagName.trim()}
                className="rounded-md bg-indigo-600 px-2 py-1 text-xs font-medium text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
              >
                Adaugă
              </button>
            </div>
          </>
        )}
      </div>
    </details>
  );
}
