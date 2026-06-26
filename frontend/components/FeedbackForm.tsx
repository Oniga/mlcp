"use client";

import { useState } from "react";

export default function FeedbackForm() {
  const [title, setTitle] = useState("");
  const [suggestion, setSuggestion] = useState("");
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<"ok" | "error" | null>(null);

  async function submit() {
    if (!title.trim() || !suggestion.trim() || pending) return;
    setPending(true);
    setResult(null);
    try {
      const res = await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, suggestion }),
      });
      if (!res.ok) {
        setResult("error");
        return;
      }
      setTitle("");
      setSuggestion("");
      setResult("ok");
    } catch {
      setResult("error");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="mx-auto flex max-w-lg flex-col gap-3 rounded-lg border border-indigo-100 bg-white p-4">
      <h1 className="text-lg font-semibold text-zinc-900">Feedback</h1>
      <p className="text-sm text-zinc-500">
        Ai o sugestie sau ai găsit o problemă? Poți trimite feedback cu sau fără cont.
      </p>
      <div className="flex flex-col gap-1">
        <label className="text-sm font-medium text-zinc-700" htmlFor="title">
          Titlu
        </label>
        <input
          id="title"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="rounded-md border border-indigo-200 px-3 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />
      </div>
      <div className="flex flex-col gap-1">
        <label className="text-sm font-medium text-zinc-700" htmlFor="suggestion">
          Mesaj
        </label>
        <textarea
          id="suggestion"
          rows={5}
          value={suggestion}
          onChange={(e) => setSuggestion(e.target.value)}
          className="rounded-md border border-indigo-200 px-3 py-1.5 text-sm outline-none transition-colors focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
        />
      </div>
      <button
        type="button"
        onClick={submit}
        disabled={pending || !title.trim() || !suggestion.trim()}
        className="self-start rounded-md bg-indigo-600 px-4 py-1.5 text-sm font-medium text-white transition-colors hover:bg-indigo-700 disabled:opacity-50"
      >
        {pending ? "Se trimite…" : "Trimite"}
      </button>
      {result === "ok" && <p className="text-sm text-green-600">Mulțumim! Feedback-ul a fost trimis.</p>}
      {result === "error" && <p className="text-sm text-red-600">Nu am putut trimite feedback-ul. Încearcă din nou.</p>}
    </div>
  );
}
