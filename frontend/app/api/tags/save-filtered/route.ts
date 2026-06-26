import { NextRequest } from "next/server";

import { forwardToBackend } from "@/lib/tagsProxy";

export async function POST(req: NextRequest) {
  const body = await req.json();
  return forwardToBackend("POST", "/tags/save-filtered", body);
}
