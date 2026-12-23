import { verifySession } from "../_lib/auth.js";
import { getMediaIndex } from "../_lib/blobs.js";
import { getUrl, sendJson } from "../_lib/http.js";

export default async function handler(req, res) {
  if (req.method !== "GET" && req.method !== "HEAD") {
    return sendJson(res, 405, { error: "Method not allowed." });
  }
  const url = getUrl(req);
  const id = req.query?.id || (url.pathname.match(/\/api\/media\/([a-f0-9-]{8,64})$/i)?.[1] || "");
  if (!id || !/^[a-f0-9-]{8,64}$/i.test(id)) {
    return sendJson(res, 404, { error: "Not found." });
  }

  try {
    const idx = await getMediaIndex();
    const record = idx[id];
    if (!record || !record.blobUrl) {
      return sendJson(res, 404, { error: "Media not found." });
    }

    if (record.published !== true) {
      const sess = await verifySession(req);
      if (!sess.ok) return sendJson(res, 404, { error: "Not found." });
    }

    const fwdHeaders = {};
    if (req.headers.range) fwdHeaders.Range = req.headers.range;
    const upstream = await fetch(record.blobUrl, { headers: fwdHeaders });
    if (!upstream.ok && upstream.status !== 206) {
      return sendJson(res, upstream.status === 416 ? 416 : 404, { error: "Media unavailable." });
    }

    res.statusCode = upstream.status;
    res.setHeader("Content-Type", record.contentType || upstream.headers.get("content-type") || "application/octet-stream");
    res.setHeader("Accept-Ranges", "bytes");
    res.setHeader("Cache-Control", record.published ? "public, max-age=31536000, immutable" : "private, no-store");
    res.setHeader("X-Content-Type-Options", "nosniff");
    res.setHeader("X-Robots-Tag", "noindex, nofollow");

    const len = upstream.headers.get("content-length");
    if (len) res.setHeader("Content-Length", len);
    const cr = upstream.headers.get("content-range");
    if (cr) res.setHeader("Content-Range", cr);

    if (req.method === "HEAD") {
      res.end();
      return;
    }
    const ab = await upstream.arrayBuffer();
    res.end(Buffer.from(ab));
  } catch (err) {
    console.error("[api/media GET] error:", err?.message || err);
    return sendJson(res, 500, { error: "Could not serve media." });
  }
}
