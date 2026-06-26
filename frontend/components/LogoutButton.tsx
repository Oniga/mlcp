"use client";

import { useRouter } from "next/navigation";

export default function LogoutButton() {
  const router = useRouter();

  async function logout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.refresh();
  }

  return (
    <button
      type="button"
      onClick={logout}
      className="rounded-md border border-indigo-200 px-3 py-1.5 text-sm text-indigo-700 transition-colors hover:bg-indigo-50"
    >
      Deconectare
    </button>
  );
}
