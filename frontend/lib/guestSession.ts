import { cookies } from "next/headers";

// Holds either an opaque guest token (permanent, no expiry) or a JWT access
// token (registered users, 15 min expiry — silently renewed by proxy.ts using
// REFRESH_COOKIE before any Server Component or Route Handler sees it stale).
// Kept under its original "guest" name to avoid invalidating already-issued
// cookies in users' browsers when registered auth was added on top.
export const SESSION_COOKIE = "mlcp_guest_token";
export const REFRESH_COOKIE = "mlcp_refresh_token";
const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";
const ONE_YEAR_SECONDS = 60 * 60 * 24 * 365;

/** Route Handler / Server Action only (needs cookie write access). Transparently
 * creates a guest session on first use, so favoriting/saving never requires signup. */
export async function ensureGuestToken(): Promise<string> {
  const store = await cookies();
  const existing = store.get(SESSION_COOKIE)?.value;
  if (existing) {
    return existing;
  }

  const res = await fetch(`${BACKEND_URL}/auth/guest`, { method: "POST", cache: "no-store" });
  if (!res.ok) {
    throw new Error("Failed to create guest session");
  }
  const { guest_token: token } = (await res.json()) as { guest_token: string };
  store.set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: ONE_YEAR_SECONDS,
  });
  return token;
}

/** Server Component safe (read-only cookie access). Returns null instead of
 * creating a guest session — a page just rendering a list shouldn't spawn a
 * user row for every anonymous visitor who never favorites/saves anything. */
export async function getGuestTokenIfExists(): Promise<string | null> {
  const store = await cookies();
  return store.get(SESSION_COOKIE)?.value ?? null;
}

/** Route Handler only. Used by the signup/signin/refresh BFF routes after the
 * backend issues a fresh token pair. */
export async function setSessionCookies(accessToken: string, refreshToken: string): Promise<void> {
  const store = await cookies();
  store.set(SESSION_COOKIE, accessToken, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: ONE_YEAR_SECONDS,
  });
  store.set(REFRESH_COOKIE, refreshToken, {
    httpOnly: true,
    secure: process.env.NODE_ENV === "production",
    sameSite: "lax",
    path: "/",
    maxAge: ONE_YEAR_SECONDS,
  });
}

/** Route Handler only. Used by the logout BFF route. */
export async function clearSessionCookies(): Promise<void> {
  const store = await cookies();
  store.delete(SESSION_COOKIE);
  store.delete(REFRESH_COOKIE);
}
