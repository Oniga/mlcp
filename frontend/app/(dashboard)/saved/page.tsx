import ErrorState from "@/components/ErrorState";
import SavedManager from "@/components/SavedManager";
import TagFilterChips from "@/components/TagFilterChips";
import { fetchFavoriteIds, fetchSaved, fetchTagArticles, fetchTags } from "@/lib/api";
import { getGuestTokenIfExists } from "@/lib/guestSession";

export default async function SavedPage({
  searchParams,
}: {
  searchParams: Promise<{ tag?: string }>;
}) {
  const { tag } = await searchParams;
  const token = await getGuestTokenIfExists();

  if (!token) {
    return (
      <p className="text-center text-zinc-500">
        Nu ai nicio știre salvată încă. Apasă pe ⬇ pe un articol pentru a-l salva.
      </p>
    );
  }

  let tags, saved, favoriteIds;
  try {
    tags = await fetchTags(token);
    [saved, favoriteIds] = await Promise.all([
      tag ? fetchTagArticles(token, tag).catch(() => []) : fetchSaved(token),
      fetchFavoriteIds(token).catch(() => []),
    ]);
  } catch {
    return <ErrorState message="Nu am putut încărca știrile salvate. Încearcă din nou în câteva momente." />;
  }

  return (
    <div className="flex flex-col gap-4">
      <TagFilterChips tags={tags} activeTagId={tag} />

      {saved.length === 0 ? (
        <p className="text-center text-zinc-500">
          {tag
            ? "Nicio știre salvată cu această etichetă."
            : "Nu ai nicio știre salvată încă. Apasă pe ⬇ pe un articol pentru a-l salva."}
        </p>
      ) : (
        <SavedManager articles={saved} favoriteIds={favoriteIds} tags={tags} />
      )}
    </div>
  );
}
