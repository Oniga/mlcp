import { forwardToBackend } from "@/lib/tagsProxy";

export async function DELETE(_req: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return forwardToBackend("DELETE", `/sources/${id}`);
}
