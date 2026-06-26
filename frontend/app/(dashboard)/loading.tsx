export default function Loading() {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {Array.from({ length: 8 }).map((_, i) => (
        <div key={i} className="flex flex-col overflow-hidden rounded-lg border border-indigo-100 bg-white shadow-sm">
          <div className="aspect-[16/9] animate-pulse bg-indigo-50" />
          <div className="flex flex-col gap-2 p-4">
            <div className="h-3 w-1/3 animate-pulse rounded bg-indigo-50" />
            <div className="h-4 w-full animate-pulse rounded bg-indigo-50" />
            <div className="h-4 w-2/3 animate-pulse rounded bg-indigo-50" />
          </div>
        </div>
      ))}
    </div>
  );
}
