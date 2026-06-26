import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";

import CollectionButton from "@/components/CollectionButton";
import SimilarArticlesCarousel from "@/components/SimilarArticlesCarousel";
import { fetchArticle, fetchFavoriteIds, fetchSavedIds, fetchSimilarArticles } from "@/lib/api";
import { getGuestTokenIfExists } from "@/lib/guestSession";

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("ro-RO", {
    year: "numeric",
    month: "long",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default async function ArticlePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;

  let article;
  try {
    article = await fetchArticle(id);
  } catch {
    notFound();
  }

  const similar = await fetchSimilarArticles(id).catch(() => []);

  const token = await getGuestTokenIfExists();
  const [favoriteIds, savedIds] = token
    ? await Promise.all([
        fetchFavoriteIds(token).catch((): string[] => []),
        fetchSavedIds(token).catch((): string[] => []),
      ])
    : [[] as string[], [] as string[]];

  return (
    <div className="rounded-lg bg-white">
      <div className="mx-auto max-w-2xl px-6 py-12">
        <Link href="/" className="text-sm font-medium text-indigo-600 hover:text-indigo-700 hover:underline">
          ← Înapoi la MLCP
        </Link>

        <div className="mt-6 flex items-center gap-2 text-sm text-zinc-500">
          <span className="font-medium text-zinc-700">{article.source_name}</span>
          <span aria-hidden>·</span>
          <span>{formatDate(article.published_at)}</span>
          {article.author && (
            <>
              <span aria-hidden>·</span>
              <span>{article.author}</span>
            </>
          )}
        </div>

        <h1 className="mt-3 text-3xl font-bold leading-tight tracking-tight text-zinc-900 sm:text-4xl">
          {article.title}
        </h1>

        <div className="mt-4 flex gap-3">
          <CollectionButton
            articleId={article.id}
            kind="favorites"
            activeIcon="♥"
            inactiveIcon="♡"
            activeLabel="Favorit"
            inactiveLabel="Adaugă la favorite"
            initialActive={favoriteIds.includes(article.id)}
          />
          <CollectionButton
            articleId={article.id}
            kind="saved"
            activeIcon="✔"
            inactiveIcon="⬇"
            activeLabel="Salvat"
            inactiveLabel="Salvează"
            initialActive={savedIds.includes(article.id)}
          />
        </div>

        {article.thumbnail_url && (
          <div className="relative mt-8 aspect-[16/9] w-full overflow-hidden rounded-lg bg-zinc-100">
            <Image src={article.thumbnail_url} alt={article.title} fill unoptimized className="object-cover" />
          </div>
        )}

        {article.summary && (
          <p className="mt-8 text-xl leading-relaxed text-zinc-700">{article.summary}</p>
        )}

        <a
          href={`${process.env.BACKEND_URL ?? "http://localhost:8000"}/go/${article.id}`}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-10 inline-flex items-center justify-center rounded-md bg-indigo-600 px-6 py-3 text-base font-semibold text-white transition-colors hover:bg-indigo-700"
        >
          Citește tot articolul pe {article.source_name}
        </a>
      </div>

      {similar.length > 0 && (
        <div className="mx-auto max-w-5xl border-t border-indigo-100 px-6 py-12">
          <h2 className="mb-4 text-lg font-semibold text-zinc-900">Știri similare</h2>
          <SimilarArticlesCarousel articles={similar} favoriteIds={favoriteIds} savedIds={savedIds} />
        </div>
      )}
    </div>
  );
}
