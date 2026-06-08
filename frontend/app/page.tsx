import Link from "next/link";
import {
  BookOpen,
  ClipboardList,
  FileCheck2,
  FlaskConical,
  GraduationCap,
  MoveRight,
} from "lucide-react";

import { GlobalSearch } from "@/components/global-search";
import { ResourceGrid } from "@/components/resource-grid";
import { getResources } from "@/lib/api";

const sections = [
  { name: "PYQs", slug: "pyq", description: "BEU final examination papers", icon: GraduationCap },
  { name: "Midsem Papers", slug: "midsem", description: "College internal examinations", icon: ClipboardList },
  { name: "Notes", slug: "notes", description: "Subject-wise study material", icon: BookOpen },
  { name: "Practical Files", slug: "practical", description: "Lab records and practicals", icon: FlaskConical },
  { name: "Syllabus", slug: "syllabus", description: "Latest branch-wise curriculum", icon: FileCheck2 },
];

export default async function Home() {
  const recent = await getResources("?page_size=8");
  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:py-14">
      <section aria-labelledby="archive-heading" className="max-w-3xl">
        <p className="mb-2 text-sm font-semibold text-teal-800">Bihar Engineering University</p>
        <h1
          id="archive-heading"
          className="font-[var(--font-serif)] text-4xl font-bold leading-tight text-stone-950 sm:text-5xl"
        >
          Find the paper. Start studying.
        </h1>
        <p className="mt-4 max-w-2xl text-base leading-7 text-stone-600">
          A focused archive of question papers, notes, practical files, and syllabi for BEU
          students.
        </p>
        <div className="mt-7 max-w-2xl">
          <GlobalSearch />
        </div>
      </section>

      <section aria-labelledby="browse-heading" className="mt-12">
        <div className="mb-4 flex items-end justify-between">
          <div>
            <h2 id="browse-heading" className="text-lg font-semibold text-stone-950">
              Browse the archive
            </h2>
            <p className="mt-1 text-sm text-stone-500">Choose a resource collection.</p>
          </div>
        </div>
        <div className="grid grid-cols-1 border-y border-stone-200 sm:grid-cols-2 lg:grid-cols-5">
          {sections.map(({ name, slug, description, icon: Icon }) => (
            <Link
              href={`/resources/${slug}`}
              key={slug}
              className="group border-b border-stone-200 p-4 transition-colors hover:bg-white sm:border-r lg:border-b-0"
            >
              <Icon className="size-5 text-teal-700" aria-hidden />
              <h3 className="mt-4 text-sm font-semibold text-stone-900">{name}</h3>
              <p className="mt-1 min-h-10 text-xs leading-5 text-stone-500">{description}</p>
              <MoveRight className="mt-4 size-4 text-stone-400 transition-transform group-hover:translate-x-1 group-hover:text-teal-700" />
            </Link>
          ))}
        </div>
      </section>

      <section aria-labelledby="recent-heading" className="mt-12">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 id="recent-heading" className="text-lg font-semibold text-stone-950">
              Recently added
            </h2>
            <p className="mt-1 text-sm text-stone-500">{recent.total} approved resources</p>
          </div>
        </div>
        <ResourceGrid resources={recent.items} />
      </section>
    </div>
  );
}
