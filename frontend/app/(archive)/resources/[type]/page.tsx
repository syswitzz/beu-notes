import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { ArchiveFilters } from "@/components/archive-filters";
import { ResourceGrid } from "@/components/resource-grid";
import { getMeta, getResources } from "@/lib/api";

const labels: Record<string, { title: string; description: string }> = {
  pyq: { title: "Previous Year Questions", description: "BEU final examination papers by branch, semester, subject, and year." },
  midsem: { title: "Midsem Papers", description: "College-specific internal examination papers." },
  notes: { title: "Notes", description: "Subject-wise notes reviewed before publication." },
  practical: { title: "Practical Files", description: "Lab records and practical references by subject." },
  syllabus: { title: "Syllabus", description: "The latest available BEU curriculum PDFs." },
};

export async function generateMetadata({
  params,
}: {
  params: Promise<{ type: string }>;
}): Promise<Metadata> {
  const { type } = await params;
  return { title: labels[type]?.title ?? "Archive" };
}

export default async function ResourceTypePage({
  params,
  searchParams,
}: {
  params: Promise<{ type: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { type } = await params;
  if (!labels[type]) notFound();
  const filters = await searchParams;
  const query = new URLSearchParams({ type });
  for (const key of ["branch", "semester", "college", "year"]) {
    const value = filters[key];
    if (typeof value === "string" && value) query.set(key, value);
  }
  const [meta, resources] = await Promise.all([
    getMeta(),
    getResources(`?${query.toString()}`),
  ]);
  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:py-12">
      <header className="max-w-2xl">
        <p className="text-xs font-semibold uppercase text-teal-800">Archive</p>
        <h1 className="mt-2 font-[var(--font-serif)] text-3xl font-bold text-stone-950 sm:text-4xl">
          {labels[type].title}
        </h1>
        <p className="mt-3 text-sm leading-6 text-stone-600">{labels[type].description}</p>
      </header>
      <div className="mt-7">
        <ArchiveFilters
          meta={meta}
          includeCollege={type === "midsem"}
          includeYear={type === "pyq" || type === "midsem"}
        />
      </div>
      <div className="mb-4 mt-6 text-sm text-stone-500">
        {resources.total} {resources.total === 1 ? "resource" : "resources"}
      </div>
      <ResourceGrid resources={resources.items} />
    </div>
  );
}
