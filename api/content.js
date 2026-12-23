import { getPublishedContent, getPublishMeta } from "./_lib/blobs.js";
import { sendJson } from "./_lib/http.js";

export default async function handler(req, res) {
  if (req.method !== "GET" && req.method !== "HEAD") {
    return sendJson(res, 405, { error: "Method not allowed." });
  }
  try {
    const { data } = await getPublishedContent();
    const meta = await getPublishMeta();
    return sendJson(res, 200, data, { "X-Published-At": meta.publishedUpdatedAt || "" });
  } catch (err) {
    console.error("[api/content] error:", err?.message || err);
    return sendJson(res, 500, { error: "Could not load content." });
  }
}
