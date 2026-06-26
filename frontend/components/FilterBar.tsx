"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import MobileMenuButton from "@/components/MobileMenuButton";
import type { SourceOption, Tag } from "@/lib/types";

type Props = {
  categories: string[];
  sources: SourceOption[];
  tags: Tag[];
};

// Sent when the user deliberately unchecks everything in a multi-select —
// distinguishes "show nothing" from "param absent" (which means "show all").
const NONE_SENTINEL = "__none__";

function useDebouncedValue<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);
  return debounced;
}

export default function FilterBar({ categories, sources, tags }: Props) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const allSlugs = useMemo(() => sources.map((s) => s.slug), [sources]);
  const checkedSlugs = useMemo(() => {
    const fromUrl = searchParams.getAll("source");
    if (fromUrl.length === 0) return new Set(allSlugs);
    if (fromUrl.length === 1 && fromUrl[0] === NONE_SENTINEL) return new Set<string>();
    return new Set(fromUrl);
  }, [searchParams, allSlugs]);

  const allTagIds = useMemo(() => tags.map((t) => t.id), [tags]);
  // category and tag share one combined "is this the untouched default" signal:
  // only when BOTH params are absent does "checked" default to everything.
  // Once either is present, the other being absent means "0 checked" (not "all"),
  // because applyCategoryTagSelection always sends both explicitly once touched.
  const isFilterUntouched = !searchParams.has("category") && !searchParams.has("tag");
  const checkedCategories = useMemo(() => {
    if (isFilterUntouched) return new Set(categories);
    return new Set(searchParams.getAll("category").filter((c) => c !== NONE_SENTINEL));
  }, [searchParams, categories, isFilterUntouched]);
  const checkedTagIds = useMemo(() => {
    if (isFilterUntouched) return new Set(allTagIds);
    return new Set(searchParams.getAll("tag"));
  }, [searchParams, allTagIds, isFilterUntouched]);

  const [qInput, setQInput] = useState(searchParams.get("q") ?? "");
  const [authorInput, setAuthorInput] = useState(searchParams.get("author") ?? "");
  const debouncedQ = useDebouncedValue(qInput, 400);
  const debouncedAuthor = useDebouncedValue(authorInput, 400);

  const [categoriesOpen, setCategoriesOpen] = useState(false);
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const [showSaveTagInput, setShowSaveTagInput] = useState(false);
  const [savingTagName, setSavingTagName] = useState("");
  const [saveTagPending, setSaveTagPending] = useState(false);
  const [saveTagMessage, setSaveTagMessage] = useState<string | null>(null);

  function updateParams(updates: Record<string, string | string[] | undefined>) {
    const params = new URLSearchParams(searchParams.toString());
    for (const [key, value] of Object.entries(updates)) {
      params.delete(key);
      if (value === undefined || value === "") continue;
      if (Array.isArray(value)) {
        for (const v of value) params.append(key, v);
      } else {
        params.set(key, value);
      }
    }
    params.delete("page");
    const href = `/?${params.toString()}`;
    if (pathname === "/") {
      router.replace(href, { scroll: false });
    } else {
      router.push(href);
    }
  }

  useEffect(() => {
    if (debouncedQ !== (searchParams.get("q") ?? "")) updateParams({ q: debouncedQ || undefined });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedQ]);

  useEffect(() => {
    if (debouncedAuthor !== (searchParams.get("author") ?? "")) updateParams({ author: debouncedAuthor || undefined });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedAuthor]);

  function applySourceSelection(next: Set<string>) {
    if (next.size === allSlugs.length) {
      updateParams({ source: undefined });
    } else if (next.size === 0) {
      updateParams({ source: [NONE_SENTINEL] });
    } else {
      updateParams({ source: Array.from(next) });
    }
  }

  function toggleSource(slug: string) {
    const next = new Set(checkedSlugs);
    if (next.has(slug)) next.delete(slug);
    else next.add(slug);
    applySourceSelection(next);
  }

  function setAllSources(checked: boolean) {
    applySourceSelection(checked ? new Set(allSlugs) : new Set());
  }

  // Categories and tags live in one merged multi-select (checking a tag adds
  // its saved+tagged articles into the feed via OR, alongside any checked
  // categories), so both dimensions must be sent explicitly together — see
  // NONE_SENTINEL comment above for why "all checked" is the only case that
  // omits both params.
  function applyCategoryTagSelection(nextCategories: Set<string>, nextTagIds: Set<string>) {
    const allChecked = nextCategories.size === categories.length && nextTagIds.size === allTagIds.length;
    if (allChecked) {
      updateParams({ category: undefined, tag: undefined });
      return;
    }
    if (nextCategories.size === 0 && nextTagIds.size === 0) {
      updateParams({ category: [NONE_SENTINEL], tag: undefined });
      return;
    }
    updateParams({
      category: nextCategories.size > 0 ? Array.from(nextCategories) : [NONE_SENTINEL],
      tag: nextTagIds.size > 0 ? Array.from(nextTagIds) : undefined,
    });
  }

  function toggleCategory(name: string) {
    const next = new Set(checkedCategories);
    if (next.has(name)) next.delete(name);
    else next.add(name);
    applyCategoryTagSelection(next, checkedTagIds);
  }

  function toggleTag(id: string) {
    const next = new Set(checkedTagIds);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    applyCategoryTagSelection(checkedCategories, next);
  }

  function setAllCategoriesAndTags(checked: boolean) {
    applyCategoryTagSelection(checked ? new Set(categories) : new Set(), checked ? new Set(allTagIds) : new Set());
  }

  // Reads qInput/authorInput directly (not searchParams) since those two fields
  // are debounced — the URL can lag a few hundred ms behind what's on screen.
  async function saveFilterAsTag() {
    const name = savingTagName.trim();
    if (!name || saveTagPending) return;
    setSaveTagPending(true);
    setSaveTagMessage(null);
    try {
      const res = await fetch("/api/tags/save-filtered", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tag_name: name,
          category: searchParams.getAll("category"),
          tag_ids: searchParams.getAll("tag"),
          source: searchParams.getAll("source"),
          author: authorInput || undefined,
          date_from: searchParams.get("date_from") || undefined,
          date_to: searchParams.get("date_to") || undefined,
          q: qInput || undefined,
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        setSaveTagMessage(data?.detail ?? "Nicio știre nu corespunde filtrelor selectate.");
        return;
      }
      setSaveTagMessage(`Salvat ${data.saved_count} știri sub eticheta „${data.tag.name}”.`);
      setSavingTagName("");
      router.refresh();
    } finally {
      setSaveTagPending(false);
    }
  }

  const totalChecked = checkedCategories.size + checkedTagIds.size;
  const totalOptions = categories.length + allTagIds.length;

  return (
    <header className="sticky top-0 z-10 flex flex-col gap-3 border-b border-indigo-100 bg-white p-4">
      <div className="flex flex-wrap items-center gap-4">
        <MobileMenuButton />
        <Link href="/" className="text-xl font-bold tracking-tight text-indigo-600">
          MLCP
        </Link>
        <input
          type="search"
          placeholder="Caută în știri…"
          value={qInput}
          onChange={(e) => setQInput(e.target.value)}
          className="min-w-48 flex-1 rounded-md border border-indigo-200 px-3 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />

        <div className="relative">
          <button
            type="button"
            onClick={() => {
              setShowSaveTagInput((v) => !v);
              setSaveTagMessage(null);
            }}
            title="Salvează rezultatele căutării/filtrării curente ca etichetă"
            className="shrink-0 whitespace-nowrap rounded-md border border-indigo-200 px-2 py-1.5 text-sm text-indigo-700 transition-colors hover:bg-indigo-50"
          >
            🏷️ Salvează ca etichetă
          </button>
          {showSaveTagInput && (
            <div className="absolute right-0 top-full z-20 mt-1 flex w-64 flex-col gap-2 rounded-md border border-indigo-100 bg-white p-3 shadow-lg">
              <label className="text-xs font-medium text-zinc-600">Nume etichetă</label>
              <input
                type="text"
                autoFocus
                value={savingTagName}
                onChange={(e) => setSavingTagName(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    saveFilterAsTag();
                  }
                }}
                placeholder="ex: Urgent"
                className="rounded-md border border-indigo-200 px-2 py-1 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
              />
              <div className="flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setShowSaveTagInput(false)}
                  className="text-xs text-zinc-500 hover:underline"
                >
                  Anulează
                </button>
                <button
                  type="button"
                  onClick={saveFilterAsTag}
                  disabled={saveTagPending || !savingTagName.trim()}
                  className="rounded-md bg-indigo-600 px-3 py-1 text-xs font-medium text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
                >
                  {saveTagPending ? "Se salvează…" : "Salvează"}
                </button>
              </div>
              {saveTagMessage && <p className="text-xs text-zinc-500">{saveTagMessage}</p>}
            </div>
          )}
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <div
          className="relative"
          onMouseEnter={() => setCategoriesOpen(true)}
          onMouseLeave={() => setCategoriesOpen(false)}
        >
          <button
            type="button"
            onClick={() => setCategoriesOpen((v) => !v)}
            className="cursor-pointer rounded-md border border-indigo-200 px-2 py-1.5 text-sm transition-colors hover:bg-indigo-50"
          >
            Categorii ({totalChecked}/{totalOptions})
          </button>
          {categoriesOpen && (
            <div className="absolute z-10 mt-1 max-h-72 w-64 overflow-y-auto rounded-md border border-indigo-100 bg-white p-2 shadow-lg">
              <div className="mb-2 flex gap-2 border-b border-indigo-100 pb-2 text-xs">
                <button
                  type="button"
                  onClick={() => setAllCategoriesAndTags(true)}
                  className="text-indigo-600 hover:underline"
                >
                  Selectează tot
                </button>
                <button
                  type="button"
                  onClick={() => setAllCategoriesAndTags(false)}
                  className="text-indigo-600 hover:underline"
                >
                  Deselectează tot
                </button>
              </div>
              {categories.map((c) => (
                <label key={c} className="flex items-center gap-2 px-1 py-1 text-sm">
                  <input type="checkbox" checked={checkedCategories.has(c)} onChange={() => toggleCategory(c)} className="accent-indigo-600" />
                  {c}
                </label>
              ))}
              {tags.length > 0 && (
                <>
                  <div className="my-2 border-t border-indigo-100" />
                  {tags.map((t) => (
                    <label key={t.id} className="flex items-center gap-2 px-1 py-1 text-sm">
                      <input type="checkbox" checked={checkedTagIds.has(t.id)} onChange={() => toggleTag(t.id)} className="accent-indigo-600" />
                      <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-xs font-medium text-indigo-700">
                        {t.name}
                      </span>
                    </label>
                  ))}
                </>
              )}
            </div>
          )}
        </div>

        <div
          className="relative"
          onMouseEnter={() => setSourcesOpen(true)}
          onMouseLeave={() => setSourcesOpen(false)}
        >
          <button
            type="button"
            onClick={() => setSourcesOpen((v) => !v)}
            className="cursor-pointer rounded-md border border-indigo-200 px-2 py-1.5 text-sm transition-colors hover:bg-indigo-50"
          >
            Surse ({checkedSlugs.size}/{allSlugs.length})
          </button>
          {sourcesOpen && (
            <div className="absolute z-10 mt-1 max-h-72 w-64 overflow-y-auto rounded-md border border-indigo-100 bg-white p-2 shadow-lg">
              <div className="mb-2 flex gap-2 border-b border-indigo-100 pb-2 text-xs">
                <button type="button" onClick={() => setAllSources(true)} className="text-indigo-600 hover:underline">
                  Selectează tot
                </button>
                <button type="button" onClick={() => setAllSources(false)} className="text-indigo-600 hover:underline">
                  Deselectează tot
                </button>
              </div>
              {sources.map((s) => (
                <label key={s.slug} className="flex items-center gap-2 px-1 py-1 text-sm">
                  <input
                    type="checkbox"
                    checked={checkedSlugs.has(s.slug)}
                    onChange={() => toggleSource(s.slug)}
                    className="accent-indigo-600"
                  />
                  {s.name}
                </label>
              ))}
            </div>
          )}
        </div>

        <input
          type="text"
          placeholder="Autor"
          value={authorInput}
          onChange={(e) => setAuthorInput(e.target.value)}
          className="w-32 rounded-md border border-indigo-200 px-2 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />

        <input
          type="date"
          value={searchParams.get("date_from") ?? ""}
          onChange={(e) => updateParams({ date_from: e.target.value || undefined })}
          className="rounded-md border border-indigo-200 px-2 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />
        <input
          type="date"
          value={searchParams.get("date_to") ?? ""}
          onChange={(e) => updateParams({ date_to: e.target.value || undefined })}
          className="rounded-md border border-indigo-200 px-2 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />

        <select disabled title="Disponibil în v2" className="cursor-not-allowed rounded-md border border-zinc-200 px-2 py-1.5 text-sm text-zinc-400">
          <option>Sentiment (curând)</option>
        </select>
      </div>
    </header>
  );
}
