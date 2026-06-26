"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import ArticleCard from "@/components/ArticleCard";
import ArticleTagPicker from "@/components/ArticleTagPicker";
import type { ArticleCard as ArticleCardType, Tag } from "@/lib/types";

export default function SavedManager({
  articles,
  favoriteIds,
  tags,
}: {
  articles: ArticleCardType[];
  favoriteIds: string[];
  tags: Tag[];
}) {
  const router = useRouter();
  const [selectionMode, setSelectionMode] = useState(false);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [pending, setPending] = useState(false);
  const [showTagMenu, setShowTagMenu] = useState(false);
  const [newTagName, setNewTagName] = useState("");

  function toggleSelected(id: string) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function exitSelectionMode() {
    setSelectionMode(false);
    setSelectedIds(new Set());
    setShowTagMenu(false);
    setNewTagName("");
  }

  async function deleteSelected() {
    if (selectedIds.size === 0 || pending) return;
    if (!window.confirm(`Ștergi ${selectedIds.size} știri salvate?`)) return;
    setPending(true);
    try {
      await Promise.all(Array.from(selectedIds).map((id) => fetch(`/api/saved/${id}`, { method: "DELETE" })));
      exitSelectionMode();
      router.refresh();
    } finally {
      setPending(false);
    }
  }

  async function assignTagToSelected(tagId: string) {
    if (selectedIds.size === 0 || pending) return;
    setPending(true);
    try {
      await Promise.all(
        Array.from(selectedIds).map((id) => fetch(`/api/tags/article/${id}/${tagId}`, { method: "POST" }))
      );
      exitSelectionMode();
      router.refresh();
    } finally {
      setPending(false);
    }
  }

  async function createTagAndAssignToSelected() {
    const name = newTagName.trim();
    if (!name || selectedIds.size === 0 || pending) return;
    setPending(true);
    try {
      const res = await fetch("/api/tags", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      const tag = (await res.json()) as Tag;
      await Promise.all(
        Array.from(selectedIds).map((id) => fetch(`/api/tags/article/${id}/${tag.id}`, { method: "POST" }))
      );
      exitSelectionMode();
      router.refresh();
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={() => (selectionMode ? exitSelectionMode() : setSelectionMode(true))}
          className="rounded-md border border-indigo-200 px-3 py-1.5 text-sm text-indigo-700 transition-colors hover:bg-indigo-50"
        >
          {selectionMode ? "Anulează selecția" : "Selectează carduri"}
        </button>

        {selectionMode && (
          <>
            <button
              type="button"
              onClick={() => setSelectedIds(new Set(articles.map((a) => a.id)))}
              className="text-sm text-indigo-600 hover:underline"
            >
              Selectează tot
            </button>
            <button
              type="button"
              onClick={() => setSelectedIds(new Set())}
              className="text-sm text-indigo-600 hover:underline"
            >
              Deselectează tot
            </button>
            <span className="text-sm text-zinc-500">{selectedIds.size} selectate</span>
            <button
              type="button"
              onClick={deleteSelected}
              disabled={selectedIds.size === 0 || pending}
              className="rounded-md border border-red-300 px-3 py-1.5 text-sm text-red-600 transition-colors hover:bg-red-50 disabled:opacity-50"
            >
              Șterge
            </button>
            <div className="relative">
              <button
                type="button"
                onClick={() => setShowTagMenu((v) => !v)}
                disabled={selectedIds.size === 0 || pending}
                className="rounded-md border border-indigo-300 px-3 py-1.5 text-sm text-indigo-700 transition-colors hover:bg-indigo-50 disabled:opacity-50"
              >
                🏷️ Adaugă la etichetă
              </button>
              {showTagMenu && (
                <div className="absolute left-0 top-full z-20 mt-1 w-56 rounded-md border border-indigo-100 bg-white p-2 shadow-lg">
                  {tags.length === 0 && <p className="px-1 py-1 text-xs text-zinc-400">Nicio etichetă încă.</p>}
                  {tags.map((tag) => (
                    <button
                      key={tag.id}
                      type="button"
                      onClick={() => assignTagToSelected(tag.id)}
                      disabled={pending}
                      className="block w-full rounded-md px-2 py-1 text-left text-sm transition-colors hover:bg-indigo-50 disabled:opacity-50"
                    >
                      <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-xs font-medium text-indigo-700">
                        {tag.name}
                      </span>
                    </button>
                  ))}
                  <div className="mt-2 flex gap-1 border-t border-indigo-100 pt-2">
                    <input
                      type="text"
                      value={newTagName}
                      onChange={(e) => setNewTagName(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          createTagAndAssignToSelected();
                        }
                      }}
                      placeholder="Etichetă nouă…"
                      className="min-w-0 flex-1 rounded-md border border-indigo-200 px-2 py-1 text-xs outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
                    />
                    <button
                      type="button"
                      onClick={createTagAndAssignToSelected}
                      disabled={pending || !newTagName.trim()}
                      className="rounded-md bg-indigo-600 px-2 py-1 text-xs font-medium text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
                    >
                      Adaugă
                    </button>
                  </div>
                </div>
              )}
            </div>
          </>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {articles.map((article) => (
          <div key={article.id} className="flex flex-col gap-1">
            <div className="relative">
              {selectionMode && (
                <label className="absolute left-2 top-2 z-10 flex h-6 w-6 items-center justify-center rounded-md bg-white/90 shadow">
                  <input
                    type="checkbox"
                    checked={selectedIds.has(article.id)}
                    onChange={() => toggleSelected(article.id)}
                    className="h-4 w-4"
                  />
                </label>
              )}
              <ArticleCard article={article} isFavorited={favoriteIds.includes(article.id)} isSaved />
            </div>
            <ArticleTagPicker articleId={article.id} />
          </div>
        ))}
      </div>
    </div>
  );
}
