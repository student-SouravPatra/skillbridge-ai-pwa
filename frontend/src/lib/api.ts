"use client";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const TOKEN_KEY = "sb_access_token_v1";
const REFRESH_KEY = "sb_refresh_token_v1";
const USER_KEY = "sb_user_meta_v1";

export interface StoredUserMeta {
  user_id: string;
  role: string;
  display_name: string;
  preferred_language: string;
  current_mode: string;
  onboarding_completed: boolean;
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function getStoredUser(): StoredUserMeta | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as StoredUserMeta) : null;
  } catch {
    return null;
  }
}

export function saveAuthSession(data: {
  access_token: string;
  refresh_token: string;
  user_id: string;
  role: string;
  display_name: string;
  preferred_language: string;
  current_mode: string;
  onboarding_completed: boolean;
}): void {
  try {
    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(REFRESH_KEY, data.refresh_token);
    localStorage.setItem(
      USER_KEY,
      JSON.stringify({
        user_id: data.user_id,
        role: data.role,
        display_name: data.display_name,
        preferred_language: data.preferred_language,
        current_mode: data.current_mode,
        onboarding_completed: data.onboarding_completed,
      })
    );
  } catch {
    // Ignore storage error
  }
}

export function clearAuthSession(): void {
  try {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_KEY);
  } catch {
    // ignore
  }
}

export async function apiFetch<T = Record<string, unknown>>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getAccessToken();
  const headers = new Headers(options.headers || {});
  if (!headers.has("Content-Type") && options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });

  if (res.status === 401 && typeof window !== "undefined") {
    const rt = localStorage.getItem(REFRESH_KEY);
    if (rt && !path.includes("/auth/")) {
      const refRes = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: rt }),
        credentials: "include",
      });
      if (refRes.ok) {
        const refreshed = await refRes.json();
        saveAuthSession(refreshed);
        headers.set("Authorization", `Bearer ${refreshed.access_token}`);
        res = await fetch(`${API_BASE}${path}`, {
          ...options,
          headers,
          credentials: "include",
        });
      }
    }
  }

  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      msg = errBody?.error?.message || errBody?.detail || msg;
    } catch {
      // keep default
    }
    throw new Error(msg);
  }

  if (res.headers.get("content-type")?.includes("application/json")) {
    return (await res.json()) as T;
  }
  return (await res.text()) as unknown as T;
}
