import ArticleCard from "@/components/ArticleCard";
import ErrorState from "@/components/ErrorState";
import type { ArticleCard as ArticleCardType } from "@/lib/types";
import { fetchFavorites, fetchSavedIds } from "@/lib/api";
import { getGuestTokenIfExists } from "@/lib/guestSession";

export default async function FavoritesPage() {
  const token = await getGuestTokenIfExists();

  let favorites: ArticleCardType[], savedIds: string[];
  try {
    [favorites, savedIds] = token
      ? await Promise.all([fetchFavorites(token), fetchSavedIds(token).catch((): string[] => [])])
      : [[], []];
  } catch {
    return <ErrorState message="Nu am putut încărca favoritele. Încearcă din nou în câteva momente." />;
  }

  if (favorites.length === 0) {
    return (
      <p className="text-center text-zinc-500">
        Nu ai nicio știre favorită încă. Apasă pe ♡ pe un articol pentru a-l adăuga.
      </p>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {favorites.map((article) => (
        <ArticleCard key={article.id} article={article} isFavorited isSaved={savedIds.includes(article.id)} />
      ))}
    </div>
  );
}
