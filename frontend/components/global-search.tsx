"use client";

import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

export function GlobalSearch({ compact = false }: { compact?: boolean }) {
  const [query, setQuery] = useState("");
  const router = useRouter();

  function submit(event: FormEvent) {
    event.preventDefault();
    const value = query.trim();
    if (value.length >= 2) router.push(`/search?q=${encodeURIComponent(value)}`);
  }

  return (
    <form onSubmit={submit} role="search" className="relative">
      <Search
        className={cn("absolute left-3 top-1/2 -translate-y-1/2 text-stone-400", compact ? "size-4" : "size-5")}
        aria-hidden
      />
      <Input
        type="search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Search subjects, branches, years..."
        aria-label="Search the archive"
        className={cn("pl-9", !compact && "h-12 bg-white text-base shadow-sm")}
      />
    </form>
  );
}
