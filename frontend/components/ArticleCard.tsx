import Image from "next/image";
import Link from "next/link";

import CollectionButton from "@/components/CollectionButton";
import type { ArticleCard as ArticleCardType } from "@/lib/types";

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("ro-RO", { year: "numeric", month: "short", day: "numeric" });
}

export default function ArticleCard({
  article,
  isFavorited,
  isSaved,
}: {
  article: ArticleCardType;
  isFavorited?: boolean;
  isSaved?: boolean;
}) {
  return (
    <article className="flex flex-col overflow-hidden rounded-lg border border-zinc-200 bg-white shadow-sm transition-all hover:border-indigo-200 hover:shadow-md">
      <Link href={`/article/${article.id}`} className="relative block aspect-[16/9] bg-zinc-100">
        {article.thumbnail_url ? (
          <Image
            src={article.thumbnail_url}
            alt={article.title}
            fill
            unoptimized
            className="object-cover"
          />
        ) : (
          <div className="flex h-full items-center justify-center text-sm text-zinc-400">MLCP</div>
        )}
      </Link>
      <div className="flex flex-1 flex-col gap-2 p-4">
        <div className="flex items-center gap-2 text-xs font-medium text-zinc-500">
          <span>{article.source_name}</span>
          <span aria-hidden>·</span>
          <span>{formatDate(article.published_at)}</span>
        </div>
        <Link href={`/article/${article.id}`} className="line-clamp-3 text-base font-semibold text-zinc-900 hover:underline">
          {article.title}
        </Link>
        {article.summary && (
          <p className="line-clamp-3 text-sm text-zinc-600">{article.summary}</p>
        )}
        <div className="mt-auto flex items-center justify-between pt-2">
          <Link href={`/article/${article.id}`} className="text-sm font-medium text-indigo-600 hover:text-indigo-700 hover:underline">
            Citește mai mult
          </Link>
          <div className="flex gap-2">
            <CollectionButton
              articleId={article.id}
              kind="favorites"
              activeIcon="♥"
              inactiveIcon="♡"
              activeLabel="Favorit"
              inactiveLabel="Adaugă la favorite"
              initialActive={isFavorited}
              compact
            />
            <CollectionButton
              articleId={article.id}
              kind="saved"
              activeIcon="✔"
              inactiveIcon="⬇"
              activeLabel="Salvat"
              inactiveLabel="Salvează"
              initialActive={isSaved}
              compact
            />
          </div>
        </div>
      </div>
    </article>
  );
}
