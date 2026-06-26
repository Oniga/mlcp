"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect } from "react";

import { useMobileSidebar } from "@/components/MobileSidebarContext";

const NAV_ITEMS = [
  { href: "/", label: "Index" },
  { href: "/favorites", label: "Favorite" },
  { href: "/saved", label: "Salvate" },
  { href: "/feedback", label: "Feedback" },
  { href: "/account", label: "Utilizator" },
];

export default function Sidebar({ isAdmin, adminUrl }: { isAdmin?: boolean; adminUrl?: string }) {
  const pathname = usePathname();
  const { isOpen, close } = useMobileSidebar();

  // Closing on every navigation also covers the initial mount (harmless no-op then).
  useEffect(() => {
    close();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pathname]);

  // Admin is a separate server-rendered tool (FastAPI + Jinja2), not a Next.js
  // route — hence an absolute, cross-origin href instead of an internal path.
  const navItems = isAdmin && adminUrl ? [...NAV_ITEMS, { href: adminUrl, label: "Admin", external: true }] : NAV_ITEMS;

  return (
    <>
      {isOpen && (
        <div onClick={close} aria-hidden className="fixed inset-0 z-40 bg-black/40 sm:hidden" />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 -translate-x-full overflow-y-auto border-r border-indigo-100 bg-white p-4 transition-transform duration-200 ease-out ${
          isOpen ? "translate-x-0" : ""
        } sm:sticky sm:inset-y-auto sm:left-auto sm:top-0 sm:z-auto sm:h-screen sm:w-48 sm:shrink-0 sm:translate-x-0 sm:transition-none`}
      >
        <nav className="flex flex-col gap-1">
          {navItems.map((item) => {
            const isActive =
              !("external" in item) &&
              (item.href === "/" ? pathname === "/" || pathname.startsWith("/article") : pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                {...("external" in item ? { target: "_blank", rel: "noopener noreferrer" } : {})}
                className={
                  isActive
                    ? "rounded-md border-l-2 border-indigo-600 bg-indigo-50 px-3 py-2 text-sm font-semibold text-indigo-700"
                    : "rounded-md border-l-2 border-transparent px-3 py-2 text-sm font-medium text-zinc-600 transition-colors hover:bg-indigo-50 hover:text-indigo-700"
                }
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      </aside>
    </>
  );
}
