import { requireAdmin } from "../_lib/auth.js";
import { getDraftContent, getPublishMeta, setDraftContent, setPublishMeta } from "../_lib/blobs.js";
import { readJsonBody, sendJson } from "../_lib/http.js";
import { validateConfig } from "../_lib/validate.js";

export default async function handler(req, res) {
  if (!(await requireAdmin(req, res))) return;

  if (req.method === "GET") {
    try {
      const data = await getDraftContent();
      const meta = await getPublishMeta();
      return sendJson(res, 200, { data, meta });
    } catch (err) {
      console.error("[admin/draft GET] error:", err?.message || err);
      return sendJson(res, 500, { error: "Could not load draft." });
    }
  }

  if (req.method === "PUT") {
    let body;
    try {
      body = await readJsonBody(req);
    } catch {
      return sendJson(res, 400, { error: "Invalid JSON body." });
    }
    const candidate = body?.data ?? body;
    const check = validateConfig(candidate);
    if (!check.ok) {
      return sendJson(res, 400, { error: "Please fix these validation issues before saving.", details: check.errors });
    }
    const now = new Date().toISOString();
    candidate.updatedAt = now;
    try {
      await setDraftContent(candidate);
      const prevMeta = await getPublishMeta();
      const nextMeta = { ...prevMeta, draftUpdatedAt: now, hasUnpublishedChanges: true };
      await setPublishMeta(nextMeta);
      return sendJson(res, 200, { ok: true, updatedAt: now, meta: nextMeta });
    } catch (err) {
      console.error("[admin/draft PUT] error:", err?.message || err);
      return sendJson(res, 500, { error: err?.message || "Could not save draft." });
    }
  }

  return sendJson(res, 405, { error: "Method not allowed." });
}
