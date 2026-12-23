import { requireAdmin } from "../_lib/auth.js";
import {
  deleteMediaBlob,
  getMediaIndex,
  loadDefaultContent,
  setDraftContent,
  setMediaIndex,
  setPublishedContent,
  setPublishMeta,
} from "../_lib/blobs.js";
import { readJsonBody, sendJson } from "../_lib/http.js";

export default async function handler(req, res) {
  if (req.method !== "POST") return sendJson(res, 405, { error: "Method not allowed." });
  if (!(await requireAdmin(req, res))) return;

  let body = {};
  try {
    body = await readJsonBody(req);
  } catch {
    return sendJson(res, 400, { error: "Invalid JSON body." });
  }
  if (body?.confirm !== "CLEAR") {
    return sendJson(res, 400, { error: 'Confirmation required. Send { "confirm": "CLEAR" }.' });
  }

  try {
    const blank = await loadDefaultContent();
    const now = new Date().toISOString();
    blank.updatedAt = now;

    await setDraftContent(blank);
    await setPublishedContent(blank);

    const idx = await getMediaIndex();
    let deletedCount = 0;
    for (const [id, rec] of Object.entries(idx)) {
      await deleteMediaBlob(rec);
      delete idx[id];
      deletedCount++;
    }
    await setMediaIndex({});

    const nextMeta = { draftUpdatedAt: now, publishedUpdatedAt: now, hasUnpublishedChanges: false };
    await setPublishMeta(nextMeta);
    return sendJson(res, 200, { ok: true, deletedMedia: deletedCount, data: blank, meta: nextMeta });
  } catch (err) {
    console.error("[admin/clear] error:", err?.message || err);
    return sendJson(res, 500, { error: "Could not clear site content." });
  }
}
