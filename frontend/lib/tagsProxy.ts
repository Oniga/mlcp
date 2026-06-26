import { NextResponse } from "next/server";

import { ensureGuestToken } from "@/lib/guestSession";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

/** Thin fetch-and-forward used by every /api/tags/* route — they differ only
 * in HTTP method, backend path, and whether a JSON body is forwarded. */
export async function forwardToBackend(method: string, path: string, body?: unknown): Promise<NextResponse> {
  const token = await ensureGuestToken();
  const res = await fetch(`${BACKEND_URL}${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  if (res.status === 204) {
    return new NextResponse(null, { status: 204 });
  }
  const data = await res.json().catch(() => null);
  return NextResponse.json(data, { status: res.status });
}
