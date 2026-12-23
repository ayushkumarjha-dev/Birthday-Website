import { requireAdmin } from "./_lib/auth.mjs";
import { contentStore, getDraftContent, getPublishMeta, KEY_DRAFT, jsonRes, setPublishMeta } from "./_lib/blobs.mjs";
import { validateConfig } from "./_lib/validate.mjs";

export const config = {
  path: "/api/admin/draft",
};

export default async function handler(req) {
  const auth = await requireAdmin(req);
  if (!auth.ok) return auth.response;

  if (req.method === "GET") {
    try {
      const data = await getDraftContent();
      const meta = await getPublishMeta();
      return jsonRes({ data, meta });
    } catch (err) {
      console.error("[admin-draft GET] error:", err?.message || err);
      return jsonRes({ error: "Could not load draft." }, 500);
    }
  }

  if (req.method === "PUT") {
    let body;
    try {
      body = await req.json();
    } catch {
      return jsonRes({ error: "Invalid JSON body." }, 400);
    }
    const candidate = body?.data ?? body;
    const check = validateConfig(candidate);
    if (!check.ok) {
      return jsonRes({ error: "Please fix these validation issues before saving.", details: check.errors }, 400);
    }
    const now = new Date().toISOString();
    candidate.updatedAt = now;
    try {
      await contentStore().setJSON(KEY_DRAFT, candidate);
      const prevMeta = await getPublishMeta();
      const nextMeta = {
        ...prevMeta,
        draftUpdatedAt: now,
        hasUnpublishedChanges: true,
      };
      await setPublishMeta(nextMeta);
      return jsonRes({ ok: true, updatedAt: now, meta: nextMeta });
    } catch (err) {
      console.error("[admin-draft PUT] error:", err?.message || err);
      return jsonRes({ error: "Could not save draft." }, 500);
    }
  }

  return jsonRes({ error: "Method not allowed." }, 405);
}
