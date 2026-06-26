"use client";

import { useEffect, useState } from "react";

type Props = {
  articleId: string;
  kind: "favorites" | "saved";
  activeLabel: string;
  inactiveLabel: string;
  activeIcon: string;
  inactiveIcon: string;
  /** Skips the self-fetch status check when the caller already knows the
   * state (e.g. a listing page that batch-fetched favorite/saved ids). */
  initialActive?: boolean;
  /** Icon-only styling for tight spaces like a card footer. */
  compact?: boolean;
};

export default function CollectionButton({
  articleId,
  kind,
  activeLabel,
  inactiveLabel,
  activeIcon,
  inactiveIcon,
  initialActive,
  compact,
}: Props) {
  const [active, setActive] = useState(initialActive ?? false);
  const [loaded, setLoaded] = useState(initialActive !== undefined);
  const [pending, setPending] = useState(false);

  useEffect(() => {
    if (initialActive !== undefined) return;
    let cancelled = false;
    fetch(`/api/${kind}/${articleId}`)
      .then((res) => res.json())
      .then((data: { active?: boolean }) => {
        if (!cancelled) setActive(Boolean(data?.active));
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoaded(true);
      });
    return () => {
      cancelled = true;
    };
  }, [articleId, kind, initialActive]);

  async function toggle() {
    if (pending) return;
    setPending(true);
    try {
      const res = await fetch(`/api/${kind}/${articleId}`, { method: active ? "DELETE" : "POST" });
      const data = (await res.json()) as { active?: boolean };
      setActive(Boolean(data?.active));
    } catch {
      // network failure: leave state as-is rather than show a wrong toggle
    } finally {
      setPending(false);
    }
  }

  const activeColor = kind === "favorites" ? "red" : "indigo";

  if (compact) {
    return (
      <button
        type="button"
        onClick={toggle}
        disabled={!loaded || pending}
        aria-pressed={active}
        aria-label={active ? activeLabel : inactiveLabel}
        title={active ? activeLabel : inactiveLabel}
        className={
          active
            ? activeColor === "red"
              ? "text-red-500 transition-colors disabled:opacity-60"
              : "text-indigo-600 transition-colors disabled:opacity-60"
            : "text-zinc-400 transition-colors hover:text-indigo-500 disabled:opacity-60"
        }
      >
        {active ? activeIcon : inactiveIcon}
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={toggle}
      disabled={!loaded || pending}
      aria-pressed={active}
      title={active ? activeLabel : inactiveLabel}
      className={
        active
          ? activeColor === "red"
            ? "inline-flex items-center gap-2 rounded-md border border-red-300 bg-red-50 px-4 py-2 text-sm font-medium text-red-600 transition-colors disabled:opacity-60"
            : "inline-flex items-center gap-2 rounded-md border border-indigo-600 bg-indigo-50 px-4 py-2 text-sm font-medium text-indigo-700 transition-colors disabled:opacity-60"
          : "inline-flex items-center gap-2 rounded-md border border-indigo-200 bg-white px-4 py-2 text-sm font-medium text-zinc-700 transition-colors hover:bg-indigo-50 disabled:opacity-60"
      }
    >
      <span aria-hidden>{active ? activeIcon : inactiveIcon}</span>
      {active ? activeLabel : inactiveLabel}
    </button>
  );
}
