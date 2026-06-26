import { createCollectionHandlers } from "@/lib/collectionRoute";

export const { GET, POST, DELETE } = createCollectionHandlers("/favorites");
