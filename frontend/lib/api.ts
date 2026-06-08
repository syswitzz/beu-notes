import type { Meta, ResourcePage } from "@/lib/types";

const publicBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const serverBase = process.env.INTERNAL_API_URL ?? publicBase;

export const apiBase = publicBase;

async function getJson<T>(path: string, fallback: T): Promise<T> {
  try {
    const response = await fetch(`${serverBase}${path}`, {
      next: { revalidate: 60 },
      headers: { Accept: "application/json" },
    });
    if (!response.ok) return fallback;
    return (await response.json()) as T;
  } catch {
    return fallback;
  }
}

export function getMeta() {
  return getJson<Meta>("/meta", {
    branches: [],
    colleges: [],
    semesters: [1, 2, 3, 4, 5, 6, 7, 8],
    resource_types: [],
    subjects: [],
  });
}

export function getResources(query = "") {
  return getJson<ResourcePage>(`/resources${query}`, {
    items: [],
    page: 1,
    page_size: 24,
    total: 0,
  });
}

export function searchResources(query: string) {
  return getJson<ResourcePage>(`/search?q=${encodeURIComponent(query)}`, {
    items: [],
    page: 1,
    page_size: 24,
    total: 0,
  });
}
