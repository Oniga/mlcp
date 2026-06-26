import { forwardToBackend } from "@/lib/tagsProxy";

export async function DELETE(_req: Request, { params }: { params: Promise<{ tagId: string }> }) {
  const { tagId } = await params;
  return forwardToBackend("DELETE", `/tags/${tagId}`);
}
