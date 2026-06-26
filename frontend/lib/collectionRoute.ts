import { NextRequest, NextResponse } from "next/server";

import { ensureGuestToken } from "@/lib/guestSession";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

type RouteContext = { params: Promise<{ articleId: string }> };

/** Favorites and Saved proxy routes are identical except for the backend
 * prefix, so both [articleId]/route.ts files just re-export this factory's
 * output instead of duplicating the same three fetch-and-forward handlers. */
export function createCollectionHandlers(backendPrefix: string) {
  async function call(method: string, articleId: string): Promise<NextResponse> {
    const token = await ensureGuestToken();
    const res = await fetch(`${BACKEND_URL}${backendPrefix}/${articleId}`, {
      method,
      headers: { Authorization: `Bearer ${token}` },
      cache: "no-store",
    });
    const body = await res.json().catch(() => null);
    return NextResponse.json(body, { status: res.status });
  }

  return {
    async GET(_req: NextRequest, { params }: RouteContext) {
      const { articleId } = await params;
      return call("GET", articleId);
    },
    async POST(_req: NextRequest, { params }: RouteContext) {
      const { articleId } = await params;
      return call("POST", articleId);
    },
    async DELETE(_req: NextRequest, { params }: RouteContext) {
      const { articleId } = await params;
      return call("DELETE", articleId);
    },
  };
}
