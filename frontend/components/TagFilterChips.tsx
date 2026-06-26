"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import type { Tag } from "@/lib/types";

export default function TagFilterChips({ tags, activeTagId }: { tags: Tag[]; activeTagId?: string }) {
  const router = useRouter();
  const [newTagName, setNewTagName] = useState("");
  const [pending, setPending] = useState(false);

  async function createTag() {
    const name = newTagName.trim();
    if (!name || pending) return;
    setPending(true);
    try {
      await fetch("/api/tags", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      setNewTagName("");
      router.refresh();
    } finally {
      setPending(false);
    }
  }

  async function deleteTag(tagId: string) {
    await fetch(`/api/tags/${tagId}`, { method: "DELETE" });
    if (activeTagId === tagId) {
      router.push("/saved");
    } else {
      router.refresh();
    }
  }

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Link
        href="/saved"
        className={
          !activeTagId
            ? "rounded-full bg-indigo-600 px-3 py-1 text-xs font-medium text-white"
            : "rounded-full border border-indigo-200 px-3 py-1 text-xs font-medium text-indigo-700 transition-colors hover:bg-indigo-50"
        }
      >
        Toate
      </Link>
      {tags.map((tag) => (
        <span
          key={tag.id}
          className={
            activeTagId === tag.id
              ? "flex items-center gap-1 rounded-full bg-indigo-600 px-3 py-1 text-xs font-medium text-white"
              : "flex items-center gap-1 rounded-full bg-indigo-100 px-3 py-1 text-xs font-medium text-indigo-700"
          }
        >
          <Link href={`/saved?tag=${tag.id}`}>{tag.name}</Link>
          <button
            type="button"
            onClick={() => deleteTag(tag.id)}
            aria-label={`Șterge eticheta ${tag.name}`}
            className="transition-opacity hover:opacity-70"
          >
            ×
          </button>
        </span>
      ))}
      <div className="flex items-center gap-1">
        <input
          type="text"
          value={newTagName}
          onChange={(e) => setNewTagName(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              createTag();
            }
          }}
          placeholder="Etichetă nouă…"
          className="w-32 rounded-md border border-indigo-200 px-2 py-1 text-xs outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />
        <button
          type="button"
          onClick={createTag}
          disabled={pending || !newTagName.trim()}
          className="rounded-md bg-indigo-600 px-2 py-1 text-xs font-medium text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
        >
          + Etichetă
        </button>
      </div>
    </div>
  );
}
