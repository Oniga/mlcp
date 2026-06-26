import ArticleCard from "@/components/ArticleCard";
import ErrorState from "@/components/ErrorState";
import Pagination from "@/components/Pagination";
import { fetchArticles, fetchFavoriteIds, fetchSavedIds } from "@/lib/api";
import { getGuestTokenIfExists } from "@/lib/guestSession";

type SearchParams = { [key: string]: string | string[] | undefined };

function toArray(value: string | string[] | undefined): string[] | undefined {
  if (value === undefined) return undefined;
  return Array.isArray(value) ? value : [value];
}

function toStr(value: string | string[] | undefined): string | undefined {
  if (Array.isArray(value)) return value[0];
  return value;
}

export default async function DashboardPage({
  searchParams,
}: {
  searchParams: Promise<SearchParams>;
}) {
  const params = await searchParams;
  const page = Number(toStr(params.page) ?? "1") || 1;
  const token = await getGuestTokenIfExists();

  let data;
  try {
    data = await fetchArticles(
      {
        category: toArray(params.category),
        tag: toArray(params.tag),
        source: toArray(params.source),
        author: toStr(params.author),
        date_from: toStr(params.date_from),
        date_to: toStr(params.date_to),
        q: toStr(params.q),
        page,
      },
      token,
    );
  } catch {
    return <ErrorState message="Nu am putut încărca știrile. Încearcă din nou în câteva momente." />;
  }

  const [favoriteIds, savedIds] = token
    ? await Promise.all([
        fetchFavoriteIds(token).catch((): string[] => []),
        fetchSavedIds(token).catch((): string[] => []),
      ])
    : [[] as string[], [] as string[]];

  const totalPages = Math.max(1, Math.ceil(data.total / data.page_size));

  return (
    <div className="flex flex-col gap-4">
      {data.items.length === 0 ? (
        <p className="text-center text-zinc-500">Nicio știre găsită pentru filtrele selectate.</p>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {data.items.map((article) => (
            <ArticleCard
              key={article.id}
              article={article}
              isFavorited={favoriteIds.includes(article.id)}
              isSaved={savedIds.includes(article.id)}
            />
          ))}
        </div>
      )}

      <Pagination totalPages={totalPages} />
    </div>
  );
}
