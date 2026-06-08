"use client";

import { Check, LoaderCircle, RefreshCw, ShieldAlert, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { authorizedFetch, getAccessToken, startGoogleLogin } from "@/lib/auth";
import { apiBase } from "@/lib/api";
import type { Meta } from "@/lib/types";
import { cn, formatBytes } from "@/lib/utils";

type Tab = "uploads" | "reports" | "resources" | "users" | "branches" | "colleges" | "subjects";
type Row = Record<string, string | number | boolean | null>;
const tabs: { id: Tab; label: string }[] = [
  { id: "uploads", label: "Pending uploads" },
  { id: "reports", label: "Reports" },
  { id: "resources", label: "Resources" },
  { id: "users", label: "Users" },
  { id: "branches", label: "Branches" },
  { id: "colleges", label: "Colleges" },
  { id: "subjects", label: "Subjects" },
];

export function AdminDashboard() {
  const [tab, setTab] = useState<Tab>("uploads");
  const [rows, setRows] = useState<Row[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [authenticated, setAuthenticated] = useState(false);
  const [meta, setMeta] = useState<Meta | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    const endpoint = tab === "resources" ? "/admin/uploads?status=approved" : `/admin/${tab}`;
    try {
      const response = await authorizedFetch(endpoint);
      if (!response.ok) throw new Error(response.status === 403 ? "Admin access is required." : "Could not load data.");
      setRows((await response.json()) as Row[]);
    } catch (value) {
      setError(value instanceof Error ? value.message : "Could not load data.");
      setRows([]);
    } finally {
      setLoading(false);
    }
  }, [tab]);

  useEffect(() => {
    queueMicrotask(() => setAuthenticated(Boolean(getAccessToken())));
    fetch(`${apiBase}/meta`).then((response) => response.json()).then((data) => setMeta(data as Meta));
  }, []);
  useEffect(() => {
    if (authenticated) queueMicrotask(() => void load());
  }, [authenticated, load]);

  async function action(path: string, method = "POST", body?: object) {
    const response = await authorizedFetch(path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!response.ok) {
      const data = (await response.json()) as { detail?: string };
      setError(data.detail ?? "Action failed.");
      return;
    }
    await load();
  }

  async function createTaxonomy(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await action(`/admin/${tab}`, "POST", {
      name: form.get("name"),
      code: form.get("code"),
    });
    event.currentTarget.reset();
  }

  async function createSubject(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    await action("/admin/subjects", "POST", {
      name: form.get("name"),
      code: form.get("code"),
      branch_id: form.get("branch_id"),
      semester_id: Number(form.get("semester_id")),
    });
    event.currentTarget.reset();
  }

  if (!authenticated) {
    return (
      <div className="border-y border-stone-200 py-10">
        <ShieldAlert className="size-6 text-stone-500" />
        <p className="mt-3 text-sm text-stone-600">Sign in with an authorized admin account.</p>
        <Button className="mt-4" onClick={() => void startGoogleLogin()}>Continue with Google</Button>
      </div>
    );
  }

  return (
    <div className="mt-8">
      <div className="flex gap-1 overflow-x-auto border-b border-stone-200" role="tablist">
        {tabs.map((item) => (
          <button
            key={item.id}
            role="tab"
            aria-selected={tab === item.id}
            onClick={() => setTab(item.id)}
            className={cn(
              "shrink-0 border-b-2 px-3 py-3 text-sm font-medium",
              tab === item.id
                ? "border-teal-700 text-teal-800"
                : "border-transparent text-stone-500 hover:text-stone-900",
            )}
          >
            {item.label}
          </button>
        ))}
      </div>
      <div className="flex min-h-14 items-center justify-between py-3">
        <p className="text-sm text-stone-500">{rows.length} items</p>
        <Button variant="ghost" size="icon" onClick={() => void load()} aria-label="Refresh">
          <RefreshCw className="size-4" />
        </Button>
      </div>
      {(tab === "branches" || tab === "colleges") && (
        <form onSubmit={createTaxonomy} className="mb-5 grid gap-2 border-y py-4 sm:grid-cols-[1fr_180px_auto]">
          <Input name="name" placeholder={`${tab === "branches" ? "Branch" : "College"} name`} required />
          <Input name="code" placeholder="Code" required maxLength={30} />
          <Button type="submit">Add</Button>
        </form>
      )}
      {tab === "subjects" && (
        <form onSubmit={createSubject} className="mb-5 grid gap-2 border-y py-4 md:grid-cols-[1fr_140px_180px_150px_auto]">
          <Input name="name" placeholder="Subject name" required />
          <Input name="code" placeholder="Code" required />
          <select name="branch_id" required className="h-10 rounded-md border bg-white px-3 text-sm">
            <option value="">Branch</option>
            {meta?.branches.map((branch) => <option key={branch.id} value={branch.id}>{branch.code}</option>)}
          </select>
          <select name="semester_id" required className="h-10 rounded-md border bg-white px-3 text-sm">
            <option value="">Semester</option>
            {meta?.semesters.map((semester) => <option key={semester} value={semester}>Semester {semester}</option>)}
          </select>
          <Button type="submit">Add</Button>
        </form>
      )}
      {error && <p className="mb-4 rounded bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {loading ? (
        <div className="flex items-center py-14 text-sm text-stone-500"><LoaderCircle className="mr-2 size-4 animate-spin" /> Loading</div>
      ) : (
        <div className="overflow-x-auto border-y border-stone-200 bg-white">
          <table className="w-full min-w-[760px] border-collapse text-left text-sm">
            <thead className="bg-stone-50 text-xs uppercase text-stone-500">
              <tr>
                {Object.keys(rows[0] ?? { item: "" }).filter((key) => !["id", "resource_id"].includes(key)).slice(0, 6).map((key) => (
                  <th key={key} className="px-4 py-3 font-semibold">{key.replaceAll("_", " ")}</th>
                ))}
                <th className="px-4 py-3 text-right font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row, index) => (
                <tr key={String(row.id ?? index)} className="border-t border-stone-100">
                  {Object.entries(row).filter(([key]) => !["id", "resource_id"].includes(key)).slice(0, 6).map(([key, value]) => (
                    <td key={key} className="max-w-64 truncate px-4 py-3 text-stone-700">
                      {key === "file_size" && typeof value === "number" ? formatBytes(value) : String(value ?? "—")}
                    </td>
                  ))}
                  <td className="px-4 py-2">
                    <div className="flex justify-end gap-1">
                      {tab === "uploads" && (
                        <>
                          <Button size="icon" variant="ghost" title="Approve" aria-label="Approve" onClick={() => void action(`/admin/uploads/${row.id}/approve`)}>
                            <Check className="size-4 text-teal-700" />
                          </Button>
                          <Button size="icon" variant="ghost" title="Reject" aria-label="Reject" onClick={() => void action(`/admin/uploads/${row.id}/reject`, "POST", { reason: "Does not meet archive quality requirements." })}>
                            <X className="size-4 text-red-700" />
                          </Button>
                        </>
                      )}
                      {tab === "reports" && (
                        <Button size="sm" variant="secondary" onClick={() => void action(`/admin/reports/${row.id}`, "PATCH", { status: "resolved" })}>Resolve</Button>
                      )}
                      {tab === "resources" && (
                        <Button size="icon" variant="ghost" title="Delete" aria-label="Delete" onClick={() => void action(`/admin/resources/${row.id}`, "DELETE")}>
                          <Trash2 className="size-4 text-red-700" />
                        </Button>
                      )}
                      {tab === "users" && (
                        <Button size="sm" variant="secondary" onClick={() => void action(`/admin/users/${row.id}/ban`, "PATCH", { banned: !row.is_banned })}>
                          {row.is_banned ? "Unban" : "Ban"}
                        </Button>
                      )}
                      {(tab === "branches" || tab === "colleges" || tab === "subjects") && (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => void action(`/admin/${tab}/${row.id}`, "PATCH", { is_active: !row.is_active })}
                        >
                          {row.is_active ? "Disable" : "Enable"}
                        </Button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!rows.length && <p className="p-8 text-center text-sm text-stone-500">Nothing here right now.</p>}
        </div>
      )}
    </div>
  );
}
