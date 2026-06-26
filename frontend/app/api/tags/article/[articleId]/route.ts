import { forwardToBackend } from "@/lib/tagsProxy";

export async function GET(_req: Request, { params }: { params: Promise<{ articleId: string }> }) {
  const { articleId } = await params;
  return forwardToBackend("GET", `/tags/article/${articleId}`);
}
