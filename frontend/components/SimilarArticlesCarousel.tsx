"use client";

import { useRef } from "react";

import ArticleCard from "@/components/ArticleCard";
import type { ArticleCard as ArticleCardType } from "@/lib/types";

export default function SimilarArticlesCarousel({
  articles,
  favoriteIds,
  savedIds,
}: {
  articles: ArticleCardType[];
  favoriteIds: string[];
  savedIds: string[];
}) {
  const scrollerRef = useRef<HTMLDivElement>(null);

  function scrollByAmount(amount: number) {
    scrollerRef.current?.scrollBy({ left: amount, behavior: "smooth" });
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => scrollByAmount(-320)}
        aria-label="Derulează la stânga"
        className="absolute left-0 top-1/2 z-10 -translate-x-1/2 -translate-y-1/2 rounded-full border border-indigo-100 bg-white p-2 text-indigo-600 shadow transition-colors hover:bg-indigo-50"
      >
        ←
      </button>
      <div
        ref={scrollerRef}
        className="flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-smooth px-2 pb-2"
      >
        {articles.map((item) => (
          <div key={item.id} className="w-72 shrink-0 snap-start">
            <ArticleCard
              article={item}
              isFavorited={favoriteIds.includes(item.id)}
              isSaved={savedIds.includes(item.id)}
            />
          </div>
        ))}
      </div>
      <button
        type="button"
        onClick={() => scrollByAmount(320)}
        aria-label="Derulează la dreapta"
        className="absolute right-0 top-1/2 z-10 -translate-y-1/2 translate-x-1/2 rounded-full border border-indigo-100 bg-white p-2 text-indigo-600 shadow transition-colors hover:bg-indigo-50"
      >
        →
      </button>
    </div>
  );
}
