import { requireAdmin } from "../../_lib/auth.js";
import {
  collectReferencedMediaIds,
  deleteMediaBlob,
  getMediaIndex,
  getPublishedContent,
  setMediaIndex,
} from "../../_lib/blobs.js";
import { getUrl, sendJson } from "../../_lib/http.js";

export default async function handler(req, res) {
  if (req.method !== "DELETE") return sendJson(res, 405, { error: "Method not allowed." });
  if (!(await requireAdmin(req, res))) return;

  const url = getUrl(req);
  const id = req.query?.id || (url.pathname.match(/\/api\/admin\/media\/([a-f0-9-]{8,64})$/i)?.[1] || "");
  if (!id || !/^[a-f0-9-]{8,64}$/i.test(id)) {
    return sendJson(res, 400, { error: "Invalid media ID." });
  }

  const force = url.searchParams.get("force") === "1";
  try {
    if (!force) {
      const { data: published } = await getPublishedContent();
      if (collectReferencedMediaIds(published).has(id)) {
        return sendJson(res, 409, {
          error: "This file is still used on the live site. Remove it from your draft and publish first.",
        });
      }
    }
    const idx = await getMediaIndex();
    if (idx[id]) {
      await deleteMediaBlob(idx[id]);
      delete idx[id];
      await setMediaIndex(idx);
    }
    return sendJson(res, 200, { ok: true, id });
  } catch (err) {
    console.error("[admin/media DELETE] error:", err?.message || err);
    return sendJson(res, 500, { error: "Could not delete file." });
  }
}
