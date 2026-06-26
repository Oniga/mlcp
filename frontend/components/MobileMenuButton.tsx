"use client";

import { useMobileSidebar } from "@/components/MobileSidebarContext";

export default function MobileMenuButton() {
  const { open } = useMobileSidebar();

  return (
    <button
      type="button"
      onClick={open}
      aria-label="Deschide meniul"
      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-indigo-200 text-indigo-700 transition-colors hover:bg-indigo-50 sm:hidden"
    >
      ☰
    </button>
  );
}
