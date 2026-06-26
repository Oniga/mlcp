import { NextRequest, NextResponse } from "next/server";

import { getGuestTokenIfExists, setSessionCookies } from "@/lib/guestSession";

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

export async function POST(req: NextRequest) {
  const body = await req.json();
  const guestToken = await getGuestTokenIfExists();
  const res = await fetch(`${BACKEND_URL}/auth/signup`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...body, guest_token: guestToken }),
    cache: "no-store",
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    return NextResponse.json(data, { status: res.status });
  }
  await setSessionCookies(data.access_token, data.refresh_token);
  return NextResponse.json(data, { status: res.status });
}
