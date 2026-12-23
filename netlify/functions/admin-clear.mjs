import { requireAdmin } from "./_lib/auth.mjs";
import {
  contentStore,
  KEY_DRAFT,
  KEY_PUBLISHED,
  loadDefaultContent,
  mediaStore,
  jsonRes,
  setPublishMeta,
} from "./_lib/blobs.mjs";

export const config = {
  path: "/api/admin/clear",
};

export default async function handler(req) {
  if (req.method !== "POST") return jsonRes({ error: "Method not allowed." }, 405);
  const auth = await requireAdmin(req);
  if (!auth.ok) return auth.response;

  let body = {};
  try {
    body = await req.json();
  } catch {
    return jsonRes({ error: "Invalid JSON body." }, 400);
  }
  if (body?.confirm !== "CLEAR") {
    return jsonRes({ error: 'Confirmation required. Send { "confirm": "CLEAR" }.' }, 400);
  }

  try {
    const blank = await loadDefaultContent();
    const now = new Date().toISOString();
    blank.updatedAt = now;

    const cs = contentStore();
    await cs.setJSON(KEY_DRAFT, blank);
    await cs.setJSON(KEY_PUBLISHED, blank);

    // Delete all uploaded media blobs so nothing unused remains
    const ms = mediaStore();
    let deletedCount = 0;
    const listed = await ms.list();
    for (const blob of listed?.blobs || []) {
      try {
        await ms.delete(blob.key);
        deletedCount++;
      } catch (err) {
        console.warn("[clear] could not delete blob:", blob.key, err?.message || err);
      }
    }

    const nextMeta = {
      draftUpdatedAt: now,
      publishedUpdatedAt: now,
      hasUnpublishedChanges: false,
    };
    await setPublishMeta(nextMeta);
    return jsonRes({ ok: true, deletedMedia: deletedCount, data: blank, meta: nextMeta });
  } catch (err) {
    console.error("[admin-clear] error:", err?.message || err);
    return jsonRes({ error: "Could not clear site content." }, 500);
  }
}
