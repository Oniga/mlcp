export type ArticleCard = {
  id: string;
  title: string;
  summary: string | null;
  thumbnail_url: string | null;
  author: string | null;
  category: string | null;
  published_at: string;
  source_name: string;
  source_slug: string;
};

export type ArticleDetail = {
  id: string;
  title: string;
  summary: string | null;
  author: string | null;
  category: string | null;
  thumbnail_url: string | null;
  published_at: string;
  url: string;
  source_name: string;
  source_slug: string;
  source_homepage_url: string;
};

export type PaginatedArticles = {
  items: ArticleCard[];
  total: number;
  page: number;
  page_size: number;
};

export type SourceOption = {
  name: string;
  slug: string;
};

export type Tag = {
  id: string;
  name: string;
};

export type Me = {
  id: string;
  email: string | null;
  display_name: string;
  is_guest: boolean;
  is_admin: boolean;
};

export type MySource = {
  id: string;
  name: string;
  slug: string;
  homepage_url: string;
  rss_url: string | null;
};

