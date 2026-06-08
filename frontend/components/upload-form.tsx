"use client";

import { FileUp, LoaderCircle, LogIn } from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { authorizedFetch, getAccessToken, startGoogleLogin } from "@/lib/auth";
import type { Meta } from "@/lib/types";

export function UploadForm({ meta }: { meta: Meta }) {
  const [branch, setBranch] = useState("");
  const [semester, setSemester] = useState("");
  const [type, setType] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [authenticated, setAuthenticated] = useState(false);
  useEffect(() => {
    queueMicrotask(() => setAuthenticated(Boolean(getAccessToken())));
  }, []);
  const selectedType = meta.resource_types.find((item) => String(item.id) === type);
  const subjects = useMemo(
    () =>
      meta.subjects.filter(
        (subject) =>
          subject.branch_id === branch && String(subject.semester_id) === semester,
      ),
    [branch, meta.subjects, semester],
  );

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    const data = new FormData(event.currentTarget);
    try {
      const response = await authorizedFetch("/uploads", { method: "POST", body: data });
      const body = (await response.json()) as { message?: string; detail?: string };
      if (!response.ok) throw new Error(body.detail ?? "Upload failed");
      event.currentTarget.reset();
      setMessage(body.message ?? "Upload queued for review.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  if (!authenticated) {
    return (
      <div className="border-y border-stone-200 py-10">
        <h2 className="text-base font-semibold text-stone-900">Sign in to contribute</h2>
        <p className="mt-2 max-w-lg text-sm leading-6 text-stone-600">
          Google sign-in is used only for moderation and abuse prevention. Your identity is never
          shown with a resource.
        </p>
        <Button className="mt-5" onClick={() => void startGoogleLogin()}>
          <LogIn className="size-4" /> Continue with Google
        </Button>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="grid max-w-3xl gap-5 border-y border-stone-200 py-8">
      <label className="grid gap-1.5 text-sm font-medium">
        Title
        <Input name="title" required minLength={3} maxLength={240} placeholder="Mathematics III - 2024" />
      </label>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="grid gap-1.5 text-sm font-medium">
          Resource type
          <Select name="resource_type_id" required value={type} onChange={(e) => setType(e.target.value)}>
            <option value="">Select type</option>
            {meta.resource_types.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </Select>
        </label>
        <label className="grid gap-1.5 text-sm font-medium">
          Branch
          <Select name="branch_id" required value={branch} onChange={(e) => setBranch(e.target.value)}>
            <option value="">Select branch</option>
            {meta.branches.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </Select>
        </label>
        <label className="grid gap-1.5 text-sm font-medium">
          Semester
          <Select name="semester_id" required value={semester} onChange={(e) => setSemester(e.target.value)}>
            <option value="">Select semester</option>
            {meta.semesters.map((item) => <option key={item} value={item}>Semester {item}</option>)}
          </Select>
        </label>
        {selectedType?.slug !== "syllabus" && (
          <label className="grid gap-1.5 text-sm font-medium">
            Subject
            <Select name="subject_id" required>
              <option value="">Select subject</option>
              {subjects.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </Select>
          </label>
        )}
        {selectedType?.slug === "midsem" && (
          <label className="grid gap-1.5 text-sm font-medium">
            College
            <Select name="college_id" required>
              <option value="">Select college</option>
              {meta.colleges.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
            </Select>
          </label>
        )}
        {(selectedType?.slug === "pyq" || selectedType?.slug === "midsem") && (
          <label className="grid gap-1.5 text-sm font-medium">
            Year
            <Input name="year" type="number" required min={2000} max={new Date().getFullYear() + 1} />
          </label>
        )}
      </div>
      <label className="grid gap-1.5 text-sm font-medium">
        PDF or images
        <Input name="files" type="file" accept=".pdf,image/jpeg,image/png,image/webp,image/tiff" multiple required className="pt-2" />
        <span className="text-xs font-normal text-stone-500">
          Up to 50 MB. Multiple images are combined into one PDF in selection order.
        </span>
      </label>
      <div className="flex items-center gap-4">
        <Button type="submit" disabled={busy}>
          {busy ? <LoaderCircle className="size-4 animate-spin" /> : <FileUp className="size-4" />}
          Submit for review
        </Button>
        {message && <p role="status" className="text-sm text-stone-600">{message}</p>}
      </div>
    </form>
  );
}
