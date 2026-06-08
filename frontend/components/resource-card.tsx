"use client";

import { Download, FileText, Flag } from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { apiBase } from "@/lib/api";
import type { Resource } from "@/lib/types";
import { formatBytes } from "@/lib/utils";

export function ResourceCard({ resource }: { resource: Resource }) {
  const [loading, setLoading] = useState(false);
  const [reported, setReported] = useState(false);
  const [reportOpen, setReportOpen] = useState(false);
  const [reason, setReason] = useState("incorrect_subject");
  const [details, setDetails] = useState("");

  async function download() {
    setLoading(true);
    try {
      const response = await fetch(`${apiBase}/resources/${resource.id}/download`, {
        method: "POST",
      });
      if (!response.ok) throw new Error("Download unavailable");
      const data = (await response.json()) as { url: string };
      window.location.assign(data.url);
    } finally {
      setLoading(false);
    }
  }

  async function report() {
    const response = await fetch(`${apiBase}/resources/${resource.id}/reports`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reason, details: details || null }),
    });
    if (response.ok) {
      setReported(true);
      setReportOpen(false);
    }
  }

  return (
    <article className="flex min-h-48 flex-col rounded-md border border-stone-200 bg-white p-4 shadow-sm transition-shadow hover:shadow-md">
      <div className="flex items-start gap-3">
        <div className="flex size-10 shrink-0 items-center justify-center rounded bg-red-50 text-red-700">
          <FileText className="size-5" aria-hidden />
        </div>
        <div className="min-w-0">
          <h2 className="line-clamp-2 text-sm font-semibold leading-5 text-stone-900">
            {resource.title}
          </h2>
          <p className="mt-1 truncate text-xs text-stone-500">
            {resource.subject?.name ?? resource.resource_type.name}
          </p>
        </div>
      </div>
      <div className="mt-4 flex flex-wrap gap-1.5">
        <Badge>{resource.branch.code}</Badge>
        <Badge>Semester {resource.semester_id}</Badge>
        {resource.year && <Badge>{resource.year}</Badge>}
        {resource.college && <Badge>{resource.college.code}</Badge>}
      </div>
      <div className="mt-auto flex items-end justify-between gap-3 pt-5">
        <span className="text-xs text-stone-500">
          {resource.page_count ? `${resource.page_count} pages · ` : ""}
          {formatBytes(resource.file_size)}
        </span>
        <div className="flex gap-1">
          <Dialog.Root open={reportOpen} onOpenChange={setReportOpen}>
            <Dialog.Trigger asChild>
              <Button
                size="icon"
                variant="ghost"
                aria-label={reported ? "Reported" : `Report ${resource.title}`}
                disabled={reported}
              >
                <Flag className="size-4" />
              </Button>
            </Dialog.Trigger>
            <Dialog.Portal>
              <Dialog.Overlay className="fixed inset-0 z-50 bg-stone-950/30" />
              <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[calc(100%-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 rounded-md border bg-white p-5 shadow-xl">
                <Dialog.Title className="text-base font-semibold text-stone-950">
                  Report this file
                </Dialog.Title>
                <Dialog.Description className="mt-1 text-sm text-stone-500">
                  Help administrators keep the archive accurate.
                </Dialog.Description>
                <label className="mt-5 grid gap-1.5 text-sm font-medium">
                  Reason
                  <Select value={reason} onChange={(event) => setReason(event.target.value)}>
                    <option value="incorrect_subject">Incorrect subject</option>
                    <option value="duplicate">Duplicate file</option>
                    <option value="wrong_year">Wrong year</option>
                    <option value="corrupted">Corrupted file</option>
                    <option value="spam">Spam</option>
                  </Select>
                </label>
                <label className="mt-4 grid gap-1.5 text-sm font-medium">
                  Details
                  <textarea
                    value={details}
                    onChange={(event) => setDetails(event.target.value)}
                    maxLength={1000}
                    rows={4}
                    className="rounded-md border border-stone-300 p-3 text-sm outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-100"
                    placeholder="Optional context for the reviewer"
                  />
                </label>
                <div className="mt-5 flex justify-end gap-2">
                  <Dialog.Close asChild><Button variant="ghost">Cancel</Button></Dialog.Close>
                  <Button onClick={() => void report()}>Submit report</Button>
                </div>
              </Dialog.Content>
            </Dialog.Portal>
          </Dialog.Root>
          <Button size="sm" onClick={download} disabled={loading}>
            <Download className="size-4" />
            {loading ? "Opening" : "PDF"}
          </Button>
        </div>
      </div>
    </article>
  );
}
