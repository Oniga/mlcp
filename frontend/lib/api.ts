import type {
  ArticleCard,
  ArticleDetail,
  Me,
  MySource,
  PaginatedArticles,
  SourceOption,
  Tag,
} from "@/lib/types";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

async function getJson<T>(path: string, headers?: HeadersInit): Promise<T> {
  const res = await fetch(`${BACKEND_URL}${path}`, { cache: "no-store", headers });
  if (!res.ok) {
    throw new Error(`Request to ${path} failed with ${res.status}`);
  }
  return res.json();
}

export type ArticleFilters = {
  category?: string[];
  tag?: string[];
  source?: string[];
  author?: string;
  date_from?: string;
  date_to?: string;
  q?: string;
  page?: number;
};

export function buildArticlesQuery(filters: ArticleFilters): string {
  const params = new URLSearchParams();
  for (const c of filters.category ?? []) params.append("category", c);
  for (const t of filters.tag ?? []) params.append("tag", t);
  if (filters.author) params.set("author", filters.author);
  if (filters.date_from) params.set("date_from", filters.date_from);
  if (filters.date_to) params.set("date_to", filters.date_to);
  if (filters.q) params.set("q", filters.q);
  if (filters.page) params.set("page", String(filters.page));
  for (const slug of filters.source ?? []) {
    params.append("source", slug);
  }
  return params.toString();
}

export function fetchArticles(filters: ArticleFilters, token?: string | null): Promise<PaginatedArticles> {
  const qs = buildArticlesQuery(filters);
  return getJson<PaginatedArticles>(
    `/articles${qs ? `?${qs}` : ""}`,
    token ? authHeader(token) : undefined,
  );
}

export function fetchArticle(id: string): Promise<ArticleDetail> {
  return getJson<ArticleDetail>(`/articles/${id}`);
}

export function fetchSimilarArticles(id: string): Promise<ArticleCard[]> {
  return getJson<ArticleCard[]>(`/articles/${id}/similar`);
}

export function fetchSources(token?: string | null): Promise<SourceOption[]> {
  return getJson<SourceOption[]>("/sources", token ? authHeader(token) : undefined);
}

export function fetchCategories(): Promise<string[]> {
  return getJson<string[]>("/categories");
}

function authHeader(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` };
}

export function fetchFavoriteIds(token: string): Promise<string[]> {
  return getJson<string[]>("/favorites/ids", authHeader(token));
}

export function fetchSavedIds(token: string): Promise<string[]> {
  return getJson<string[]>("/saved/ids", authHeader(token));
}

export function fetchFavorites(token: string): Promise<ArticleCard[]> {
  return getJson<ArticleCard[]>("/favorites", authHeader(token));
}

export function fetchSaved(token: string): Promise<ArticleCard[]> {
  return getJson<ArticleCard[]>("/saved", authHeader(token));
}

export function fetchTags(token: string): Promise<Tag[]> {
  return getJson<Tag[]>("/tags", authHeader(token));
}

export function fetchTagArticles(token: string, tagId: string): Promise<ArticleCard[]> {
  return getJson<ArticleCard[]>(`/tags/${tagId}/articles`, authHeader(token));
}

export function fetchArticleTags(token: string, articleId: string): Promise<Tag[]> {
  return getJson<Tag[]>(`/tags/article/${articleId}`, authHeader(token));
}

export function fetchMe(token: string): Promise<Me> {
  return getJson<Me>("/auth/me", authHeader(token));
}

export function fetchMySources(token: string): Promise<MySource[]> {
  return getJson<MySource[]>("/sources/mine", authHeader(token));
}
