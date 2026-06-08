"use client";

import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { authorizedFetch, getAccessToken, startGoogleLogin } from "@/lib/auth";

type Upload = {
  id: string;
  title: string;
  status: string;
  created_at: string;
  rejection_reason: string | null;
};

export function MyUploads() {
  const [items, setItems] = useState<Upload[]>([]);
  const [authenticated, setAuthenticated] = useState(false);
  useEffect(() => {
    const signedIn = Boolean(getAccessToken());
    queueMicrotask(() => setAuthenticated(signedIn));
    if (signedIn) {
      authorizedFetch("/uploads/mine")
        .then((response) => (response.ok ? response.json() : []))
        .then((data) => setItems(data as Upload[]));
    }
  }, []);
  if (!authenticated) {
    return <Button onClick={() => void startGoogleLogin()}>Continue with Google</Button>;
  }
  return (
    <div className="border-y border-stone-200">
      {items.map((item) => (
        <article key={item.id} className="flex flex-col gap-2 border-b border-stone-100 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-sm font-semibold text-stone-900">{item.title}</h2>
            <p className="mt-1 text-xs text-stone-500">{new Date(item.created_at).toLocaleDateString()}</p>
            {item.rejection_reason && <p className="mt-2 text-xs text-red-700">{item.rejection_reason}</p>}
          </div>
          <Badge className={item.status === "approved" ? "border-teal-200 bg-teal-50 text-teal-800" : ""}>{item.status}</Badge>
        </article>
      ))}
      {!items.length && <p className="py-10 text-sm text-stone-500">No uploads yet.</p>}
    </div>
  );
}
