import { apiBase } from "@/lib/api";

const ACCESS_KEY = "examvault_access";
const CSRF_KEY = "examvault_csrf";

export function setAccessToken(token: string) {
  sessionStorage.setItem(ACCESS_KEY, token);
}

export function getAccessToken() {
  return typeof window === "undefined" ? null : sessionStorage.getItem(ACCESS_KEY);
}

export async function getCsrfToken() {
  const existing = sessionStorage.getItem(CSRF_KEY);
  if (existing) return existing;
  const response = await fetch(`${apiBase}/auth/csrf`, { credentials: "include" });
  if (!response.ok) throw new Error("Could not initialize request security");
  const data = (await response.json()) as { csrf_token: string };
  sessionStorage.setItem(CSRF_KEY, data.csrf_token);
  return data.csrf_token;
}

export async function authorizedFetch(path: string, init: RequestInit = {}) {
  const token = getAccessToken();
  const csrf = await getCsrfToken();
  return fetch(`${apiBase}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      ...init.headers,
      Authorization: token ? `Bearer ${token}` : "",
      "X-CSRF-Token": csrf,
    },
  });
}

export async function startGoogleLogin() {
  const response = await fetch(`${apiBase}/auth/google/login`, { credentials: "include" });
  if (!response.ok) throw new Error("Google login is unavailable");
  const data = (await response.json()) as { authorization_url: string };
  window.location.assign(data.authorization_url);
}
