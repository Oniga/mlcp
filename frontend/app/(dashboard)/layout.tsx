import FilterBar from "@/components/FilterBar";
import { MobileSidebarProvider } from "@/components/MobileSidebarContext";
import Sidebar from "@/components/Sidebar";
import { fetchCategories, fetchMe, fetchSources, fetchTags } from "@/lib/api";
import { getGuestTokenIfExists } from "@/lib/guestSession";

export default async function DashboardLayout({ children }: { children: React.ReactNode }) {
  const token = await getGuestTokenIfExists();
  // Categories/sources/tags are supplementary (filter options) — if the
  // backend hiccups, every page using this layout should still render with
  // an empty filter bar rather than crashing outright.
  const [categories, sources, tags, me] = await Promise.all([
    fetchCategories().catch(() => []),
    fetchSources(token).catch(() => []),
    token ? fetchTags(token).catch(() => []) : Promise.resolve([]),
    token ? fetchMe(token).catch(() => null) : Promise.resolve(null),
  ]);

  return (
    <MobileSidebarProvider>
      <div className="flex min-h-screen">
        <Sidebar isAdmin={me?.is_admin ?? false} adminUrl={`${process.env.BACKEND_URL ?? "http://localhost:8000"}/admin-ui`} />
        <div className="flex flex-1 flex-col">
          <FilterBar categories={categories} sources={sources} tags={tags} />
          <main className="flex-1 bg-indigo-50/40 p-4">{children}</main>
        </div>
      </div>
    </MobileSidebarProvider>
  );
}
