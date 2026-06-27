import { NextRequest, NextResponse } from "next/server";

const SESSION_COOKIE = "mlcp_guest_token";
const REFRESH_COOKIE = "mlcp_refresh_token";
const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";
const REFRESH_BUFFER_SECONDS = 30;
const ONE_YEAR_SECONDS = 60 * 60 * 24 * 365;

/** Returns the JWT's `exp` claim (epoch seconds), or null if `token` isn't
 * shaped like a JWT at all (e.g. an opaque, never-expiring guest token). */
function decodeJwtExpiry(token: string): number | null {
  const parts = token.split(".");
  if (parts.length !== 3) return null;
  try {
    const payload = JSON.parse(Buffer.from(parts[1], "base64url").toString("utf-8"));
    return typeof payload.exp === "number" ? payload.exp : null;
  } catch {
    return null;
  }
}

/** Silently renews an about-to-expire registered-user access token before any
 * Server Component or Route Handler reads it, so the rest of the app never has
 * to think about token expiry. No-op for guest sessions (opaque tokens never
 * expire) and for pages with no session cookie at all. */
export async function proxy(request: NextRequest): Promise<NextResponse> {
  const accessToken = request.cookies.get(SESSION_COOKIE)?.value;
  const refreshToken = request.cookies.get(REFRESH_COOKIE)?.value;
  if (!accessToken || !refreshToken) {
    return NextResponse.next();
  }

  const exp = decodeJwtExpiry(accessToken);
  const isExpiringSoon = exp !== null && exp * 1000 < Date.now() + REFRESH_BUFFER_SECONDS * 1000;
  if (!isExpiringSoon) {
    return NextResponse.next();
  }

  try {
    const res = await fetch(`${BACKEND_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
      cache: "no-store",
    });
    if (!res.ok) {
      return NextResponse.next();
    }
    const { access_token: newAccessToken } = (await res.json()) as { access_token: string };

    request.cookies.set(SESSION_COOKIE, newAccessToken);
    const response = NextResponse.next({ request });
    response.cookies.set(SESSION_COOKIE, newAccessToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "lax",
      path: "/",
      maxAge: ONE_YEAR_SECONDS,
    });
    return response;
  } catch {
    return NextResponse.next();
  }
}

export const config = {
  matcher: "/((?!_next/static|_next/image|favicon.ico).*)",
};
