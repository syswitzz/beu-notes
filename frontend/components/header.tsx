"use client";

import Link from "next/link";
import { Menu, Upload, X } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { GlobalSearch } from "@/components/global-search";
import { cn } from "@/lib/utils";

const links = [
  ["PYQs", "pyq"],
  ["Midsem Papers", "midsem"],
  ["Notes", "notes"],
  ["Practical Files", "practical"],
  ["Syllabus", "syllabus"],
];

export function Header() {
  const [open, setOpen] = useState(false);
  return (
    <header className="sticky top-0 z-40 border-b border-stone-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center gap-3 px-4">
        <Link href="/" className="shrink-0 font-[var(--font-serif)] text-xl font-bold text-stone-950">
          ExamVault
        </Link>
        <nav aria-label="Main navigation" className="ml-5 hidden items-center gap-1 lg:flex">
          {links.map(([label, slug]) => (
            <Link
              key={slug}
              href={`/resources/${slug}`}
              className="rounded px-3 py-2 text-sm text-stone-600 hover:bg-stone-100 hover:text-stone-950"
            >
              {label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto hidden w-full max-w-sm md:block">
          <GlobalSearch compact />
        </div>
        <Button asChild size="sm" className="hidden sm:inline-flex">
          <Link href="/contribute">
            <Upload className="size-4" aria-hidden />
            Contribute
          </Link>
        </Button>
        <Button
          variant="ghost"
          size="icon"
          className="lg:hidden"
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
          onClick={() => setOpen((value) => !value)}
        >
          {open ? <X className="size-5" /> : <Menu className="size-5" />}
        </Button>
      </div>
      <div className={cn("border-t bg-white px-4 py-3 lg:hidden", !open && "hidden")}>
        <div className="mb-3 md:hidden">
          <GlobalSearch compact />
        </div>
        <nav aria-label="Mobile navigation" className="grid gap-1">
          {links.map(([label, slug]) => (
            <Link
              key={slug}
              href={`/resources/${slug}`}
              onClick={() => setOpen(false)}
              className="rounded px-3 py-2.5 text-sm font-medium text-stone-700 hover:bg-stone-100"
            >
              {label}
            </Link>
          ))}
          <Link
            href="/contribute"
            onClick={() => setOpen(false)}
            className="rounded px-3 py-2.5 text-sm font-medium text-teal-800 hover:bg-teal-50"
          >
            Contribute a resource
          </Link>
        </nav>
      </div>
    </header>
  );
}
