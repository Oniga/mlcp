import { NextRequest, NextResponse } from "next/server";

import { getGuestTokenIfExists } from "@/lib/guestSession";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

// Deliberately uses getGuestTokenIfExists (not ensureGuestToken) — feedback must
// stay submittable with zero session at all, not just as a guest.
export async function POST(req: NextRequest) {
  const body = await req.json();
  const token = await getGuestTokenIfExists();
  const res = await fetch(`${BACKEND_URL}/feedback`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
    cache: "no-store",
  });
  const data = await res.json().catch(() => null);
  return NextResponse.json(data, { status: res.status });
}
