import { ResourceGrid } from "@/components/resource-grid";
import { searchResources } from "@/lib/api";

export const metadata = { title: "Search" };

export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string }>;
}) {
  const { q = "" } = await searchParams;
  const results = q.length >= 2 ? await searchResources(q) : { items: [], total: 0 };
  return (
    <div className="mx-auto min-h-[70vh] max-w-7xl px-4 py-10">
      <h1 className="font-[var(--font-serif)] text-3xl font-bold text-stone-950">Search</h1>
      <p className="mb-6 mt-2 text-sm text-stone-500">
        {q ? `${results.total} results for “${q}”` : "Enter at least two characters."}
      </p>
      <ResourceGrid resources={results.items} />
    </div>
  );
}
