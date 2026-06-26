import { forwardToBackend } from "@/lib/tagsProxy";

type Ctx = { params: Promise<{ articleId: string; tagId: string }> };

export async function POST(_req: Request, { params }: Ctx) {
  const { articleId, tagId } = await params;
  return forwardToBackend("POST", `/tags/article/${articleId}/${tagId}`);
}

export async function DELETE(_req: Request, { params }: Ctx) {
  const { articleId, tagId } = await params;
  return forwardToBackend("DELETE", `/tags/article/${articleId}/${tagId}`);
}
