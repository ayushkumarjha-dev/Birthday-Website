import { requireAdmin } from "./_lib/auth.mjs";
import {
  collectReferencedMediaIds,
  contentStore,
  getDraftContent,
  getPublishMeta,
  KEY_DRAFT,
  KEY_PUBLISHED,
  mediaStore,
  jsonRes,
  setPublishMeta,
} from "./_lib/blobs.mjs";
import { validateConfig } from "./_lib/validate.mjs";

export const config = {
  path: "/api/admin/publish",
};

export default async function handler(req) {
  if (req.method !== "POST") return jsonRes({ error: "Method not allowed." }, 405);
  const auth = await requireAdmin(req);
  if (!auth.ok) return auth.response;

  let body = {};
  try {
    body = await req.json();
  } catch {
    // Allow checking previewConfirmed below
  }
  if (body?.previewConfirmed !== true) {
    return jsonRes(
      { error: "Please review the live preview and confirm before publishing." },
      400
    );
  }

  try {
    const draft = await getDraftContent();
    const check = validateConfig(draft);
    if (!check.ok) {
      return jsonRes({ error: "Draft failed validation and was not published.", details: check.errors }, 400);
    }

    const now = new Date().toISOString();
    draft.updatedAt = now;
    const cs = contentStore();
    const prevPublished = await cs.get(KEY_PUBLISHED, { type: "json" }).catch(() => null);

    await cs.setJSON(KEY_PUBLISHED, draft);
    await cs.setJSON(KEY_DRAFT, draft);

    // Update media published flags so draft-only files stay private & published files get cached
    const nextIds = collectReferencedMediaIds(draft);
    const prevIds = collectReferencedMediaIds(prevPublished);
    const ms = mediaStore();

    for (const id of nextIds) {
      try {
        const entry = await ms.getWithMetadata(id, { type: "arrayBuffer" });
        if (entry?.data) {
          await ms.set(id, entry.data, { metadata: { ...(entry.metadata || {}), published: true } });
        }
      } catch (err) {
        console.warn("[publish] could not mark media published:", id, err?.message || err);
      }
    }

    // Delete media blobs that were previously published and are no longer referenced in the new live site
    for (const oldId of prevIds) {
      if (!nextIds.has(oldId)) {
        try {
          await ms.delete(oldId);
        } catch (err) {
          console.warn("[publish] could not delete unused media:", oldId, err?.message || err);
        }
      }
    }

    const prevMeta = await getPublishMeta();
    const nextMeta = {
      ...prevMeta,
      draftUpdatedAt: now,
      publishedUpdatedAt: now,
      hasUnpublishedChanges: false,
    };
    await setPublishMeta(nextMeta);
    return jsonRes({ ok: true, publishedAt: now, meta: nextMeta });
  } catch (err) {
    console.error("[admin-publish] error:", err?.message || err);
    return jsonRes({ error: "Could not publish draft." }, 500);
  }
}
