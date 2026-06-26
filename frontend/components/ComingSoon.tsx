import Link from "next/link";

export default function ComingSoon({ title, description }: { title: string; description: string }) {
  return (
    <div className="mx-auto max-w-xl rounded-lg bg-white px-6 py-16 text-center">
      <h1 className="text-2xl font-bold text-zinc-900">{title}</h1>
      <p className="mt-4 text-base leading-relaxed text-zinc-600">{description}</p>
      <p className="mt-2 text-sm text-zinc-500">Necesită cont — disponibil în curând.</p>
      <Link href="/" className="mt-6 inline-block text-sm font-medium text-indigo-600 hover:underline">
        ← Înapoi la MLCP
      </Link>
    </div>
  );
}
