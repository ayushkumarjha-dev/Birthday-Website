import { requireAdmin } from "../_lib/auth.js";
import {
  collectReferencedMediaIds,
  deleteMediaBlob,
  getDraftContent,
  getMediaIndex,
  getPublishedContent,
  getPublishMeta,
  setDraftContent,
  setMediaIndex,
  setPublishMeta,
} from "../_lib/blobs.js";
import { sendJson } from "../_lib/http.js";

export default async function handler(req, res) {
  if (req.method !== "POST") return sendJson(res, 405, { error: "Method not allowed." });
  if (!(await requireAdmin(req, res))) return;

  try {
    const oldDraft = await getDraftContent();
    const { data: published } = await getPublishedContent();
    await setDraftContent(published);

    const pubIds = collectReferencedMediaIds(published);
    const oldDraftIds = collectReferencedMediaIds(oldDraft);
    const idx = await getMediaIndex();
    let changed = false;
    for (const id of oldDraftIds) {
      if (!pubIds.has(id) && idx[id]) {
        await deleteMediaBlob(idx[id]);
        delete idx[id];
        changed = true;
      }
    }
    if (changed) await setMediaIndex(idx);

    const prevMeta = await getPublishMeta();
    const nextMeta = { ...prevMeta, draftUpdatedAt: prevMeta.publishedUpdatedAt, hasUnpublishedChanges: false };
    await setPublishMeta(nextMeta);
    return sendJson(res, 200, { ok: true, data: published, meta: nextMeta });
  } catch (err) {
    console.error("[admin/discard] error:", err?.message || err);
    return sendJson(res, 500, { error: "Could not discard draft." });
  }
}
