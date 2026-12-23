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
  setPublishedContent,
  setPublishMeta,
} from "../_lib/blobs.js";
import { readJsonBody, sendJson } from "../_lib/http.js";
import { validateConfig } from "../_lib/validate.js";

export default async function handler(req, res) {
  if (req.method !== "POST") return sendJson(res, 405, { error: "Method not allowed." });
  if (!(await requireAdmin(req, res))) return;

  let body = {};
  try {
    body = await readJsonBody(req);
  } catch {
    body = {};
  }
  if (body?.previewConfirmed !== true) {
    return sendJson(res, 400, { error: "Please review the live preview and confirm before publishing." });
  }

  try {
    const draft = await getDraftContent();
    const check = validateConfig(draft);
    if (!check.ok) {
      return sendJson(res, 400, { error: "Draft failed validation and was not published.", details: check.errors });
    }

    const { data: prevPublished } = await getPublishedContent();
    const now = new Date().toISOString();
    draft.updatedAt = now;

    await setPublishedContent(draft);
    await setDraftContent(draft);

    // Update media index published flags & delete previously published media no longer referenced
    const nextIds = collectReferencedMediaIds(draft);
    const prevIds = collectReferencedMediaIds(prevPublished);
    const idx = await getMediaIndex();

    for (const id of nextIds) {
      if (idx[id]) idx[id].published = true;
    }
    for (const oldId of prevIds) {
      if (!nextIds.has(oldId) && idx[oldId]) {
        await deleteMediaBlob(idx[oldId]);
        delete idx[oldId];
      }
    }
    await setMediaIndex(idx);

    const prevMeta = await getPublishMeta();
    const nextMeta = { ...prevMeta, draftUpdatedAt: now, publishedUpdatedAt: now, hasUnpublishedChanges: false };
    await setPublishMeta(nextMeta);
    return sendJson(res, 200, { ok: true, publishedAt: now, meta: nextMeta });
  } catch (err) {
    console.error("[admin/publish] error:", err?.message || err);
    return sendJson(res, 500, { error: err?.message || "Could not publish draft." });
  }
}
