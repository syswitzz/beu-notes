"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";

import { Select } from "@/components/ui/select";
import type { Meta } from "@/lib/types";

export function ArchiveFilters({
  meta,
  includeCollege,
  includeYear,
}: {
  meta: Meta;
  includeCollege: boolean;
  includeYear: boolean;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  function update(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    router.push(`${pathname}?${next.toString()}`);
  }

  return (
    <div className="grid grid-cols-2 gap-2 border-y border-stone-200 py-4 md:flex md:flex-wrap">
      <Select
        aria-label="Filter by branch"
        className="md:w-44"
        value={params.get("branch") ?? ""}
        onChange={(event) => update("branch", event.target.value)}
      >
        <option value="">All branches</option>
        {meta.branches.map((branch) => (
          <option key={branch.id} value={branch.code}>
            {branch.code}
          </option>
        ))}
      </Select>
      <Select
        aria-label="Filter by semester"
        className="md:w-44"
        value={params.get("semester") ?? ""}
        onChange={(event) => update("semester", event.target.value)}
      >
        <option value="">All semesters</option>
        {meta.semesters.map((semester) => (
          <option key={semester} value={semester}>
            Semester {semester}
          </option>
        ))}
      </Select>
      {includeCollege && (
        <Select
          aria-label="Filter by college"
          className="md:w-56"
          value={params.get("college") ?? ""}
          onChange={(event) => update("college", event.target.value)}
        >
          <option value="">All colleges</option>
          {meta.colleges.map((college) => (
            <option key={college.id} value={college.code}>
              {college.name}
            </option>
          ))}
        </Select>
      )}
      {includeYear && (
        <Select
          aria-label="Filter by year"
          className="md:w-36"
          value={params.get("year") ?? ""}
          onChange={(event) => update("year", event.target.value)}
        >
          <option value="">All years</option>
          {Array.from({ length: 15 }, (_, index) => new Date().getFullYear() + 1 - index).map(
            (year) => (
              <option key={year} value={year}>
                {year}
              </option>
            ),
          )}
        </Select>
      )}
    </div>
  );
}
