"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

export default function Pagination({ totalPages }: { totalPages: number }) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const page = Number(searchParams.get("page") ?? "1") || 1;
  const [manualPage, setManualPage] = useState("");

  if (totalPages <= 1) return null;

  function hrefFor(target: number): string {
    const sp = new URLSearchParams(searchParams.toString());
    sp.set("page", String(target));
    return `${pathname}?${sp.toString()}`;
  }

  function goToManualPage() {
    const target = Number(manualPage);
    if (!target || target < 1 || target > totalPages) return;
    router.push(hrefFor(target));
    setManualPage("");
  }

  // Windowed page list: always show first/last plus a +-2 range around the
  // current page, with "…" filling any gaps — avoids a wall of links when
  // there are many pages while still letting you jump near either end.
  const keep = new Set<number>([1, totalPages]);
  for (let p = page - 2; p <= page + 2; p++) {
    if (p >= 1 && p <= totalPages) keep.add(p);
  }
  const sorted = Array.from(keep).sort((a, b) => a - b);
  const items: (number | "gap")[] = [];
  let prev = 0;
  for (const p of sorted) {
    if (prev && p - prev > 1) items.push("gap");
    items.push(p);
    prev = p;
  }

  return (
    <div className="flex flex-wrap items-center justify-center gap-2 py-4 text-sm">
      {page > 1 ? (
        <Link href={hrefFor(page - 1)} className="text-indigo-600 hover:underline">
          ← Anterior
        </Link>
      ) : (
        <span className="text-zinc-300">← Anterior</span>
      )}

      {items.map((item, idx) =>
        item === "gap" ? (
          <span key={`gap-${idx}`} className="px-1 text-zinc-400">
            …
          </span>
        ) : (
          <Link
            key={item}
            href={hrefFor(item)}
            className={
              item === page
                ? "rounded-md bg-indigo-600 px-2.5 py-1 font-medium text-white"
                : "rounded-md px-2.5 py-1 text-indigo-600 transition-colors hover:bg-indigo-50"
            }
          >
            {item}
          </Link>
        ),
      )}

      {page < totalPages ? (
        <Link href={hrefFor(page + 1)} className="text-indigo-600 hover:underline">
          Următor →
        </Link>
      ) : (
        <span className="text-zinc-300">Următor →</span>
      )}

      <span className="ml-2 flex items-center gap-1">
        <input
          type="number"
          min={1}
          max={totalPages}
          value={manualPage}
          onChange={(e) => setManualPage(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              goToManualPage();
            }
          }}
          placeholder="Pagina"
          className="w-20 rounded-md border border-indigo-200 px-2 py-1 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />
        <button
          type="button"
          onClick={goToManualPage}
          className="rounded-md border border-indigo-200 px-2 py-1 text-sm text-indigo-700 transition-colors hover:bg-indigo-50"
        >
          Du-te
        </button>
      </span>
    </div>
  );
}
