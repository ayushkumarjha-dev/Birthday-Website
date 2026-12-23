import { requireAdmin } from "./_lib/auth.mjs";
import {
  collectReferencedMediaIds,
  contentStore,
  getDraftContent,
  getPublishedContent,
  getPublishMeta,
  KEY_DRAFT,
  mediaStore,
  jsonRes,
  setPublishMeta,
} from "./_lib/blobs.mjs";

export const config = {
  path: "/api/admin/discard",
};

export default async function handler(req) {
  if (req.method !== "POST") return jsonRes({ error: "Method not allowed." }, 405);
  const auth = await requireAdmin(req);
  if (!auth.ok) return auth.response;

  try {
    const oldDraft = await getDraftContent();
    const { data: published } = await getPublishedContent();
    await contentStore().setJSON(KEY_DRAFT, published);

    // Clean up draft-only uploads that aren't referenced by the published site
    const pubIds = collectReferencedMediaIds(published);
    const oldDraftIds = collectReferencedMediaIds(oldDraft);
    const ms = mediaStore();
    for (const id of oldDraftIds) {
      if (!pubIds.has(id)) {
        try {
          await ms.delete(id);
        } catch (err) {
          console.warn("[discard] could not delete orphaned draft media:", id, err?.message || err);
        }
      }
    }

    const prevMeta = await getPublishMeta();
    const nextMeta = {
      ...prevMeta,
      draftUpdatedAt: prevMeta.publishedUpdatedAt,
      hasUnpublishedChanges: false,
    };
    await setPublishMeta(nextMeta);
    return jsonRes({ ok: true, data: published, meta: nextMeta });
  } catch (err) {
    console.error("[admin-discard] error:", err?.message || err);
    return jsonRes({ error: "Could not discard draft." }, 500);
  }
}
