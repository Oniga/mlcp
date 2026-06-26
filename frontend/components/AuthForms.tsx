"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export default function AuthForms() {
  const router = useRouter();
  const [mode, setMode] = useState<"signin" | "signup">("signup");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    if (pending) return;
    setPending(true);
    setError(null);
    try {
      const path = mode === "signup" ? "/api/auth/signup" : "/api/auth/signin";
      const body = mode === "signup" ? { email, password, display_name: displayName } : { email, password };
      const res = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        setError(data?.detail ?? "A apărut o eroare.");
        return;
      }
      router.refresh();
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="max-w-sm rounded-lg border border-indigo-100 bg-white p-4">
      <div className="mb-3 flex gap-3 text-sm">
        <button
          type="button"
          onClick={() => setMode("signup")}
          className={
            mode === "signup"
              ? "font-semibold text-indigo-700 underline"
              : "text-zinc-500 transition-colors hover:text-indigo-600"
          }
        >
          Creează cont
        </button>
        <button
          type="button"
          onClick={() => setMode("signin")}
          className={
            mode === "signin"
              ? "font-semibold text-indigo-700 underline"
              : "text-zinc-500 transition-colors hover:text-indigo-600"
          }
        >
          Autentificare
        </button>
      </div>
      <div className="flex flex-col gap-2">
        {mode === "signup" && (
          <input
            type="text"
            placeholder="Nume"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            className="rounded-md border border-indigo-200 px-3 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          />
        )}
        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="rounded-md border border-indigo-200 px-3 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />
        <input
          type="password"
          placeholder="Parolă"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              submit();
            }
          }}
          className="rounded-md border border-indigo-200 px-3 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />
        {error && <p className="text-sm text-red-600">{error}</p>}
        <button
          type="button"
          onClick={submit}
          disabled={pending || !email || !password || (mode === "signup" && !displayName)}
          className="rounded-md bg-indigo-600 px-3 py-1.5 text-sm font-medium text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
        >
          {pending ? "Se procesează…" : mode === "signup" ? "Creează cont" : "Autentificare"}
        </button>
      </div>
    </div>
  );
}
