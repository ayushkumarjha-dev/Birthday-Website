import crypto from "node:crypto";
import { requireAdmin } from "../../_lib/auth.js";
import { getMediaIndex, setMediaIndex, uploadMediaBlob } from "../../_lib/blobs.js";
import { getUrl, readRawBody, sendJson } from "../../_lib/http.js";
import { formatMB, MAX_AUDIO_BYTES, MAX_IMAGE_BYTES, validateUpload } from "../../_lib/validate.js";

export const config = {
  api: { bodyParser: false },
};

function sanitizeFilename(name) {
  return String(name || "upload").replace(/[^a-zA-Z0-9._-]/g, "_").slice(0, 80);
}

export default async function handler(req, res) {
  if (!(await requireAdmin(req, res))) return;

  if (req.method === "GET") {
    try {
      const idx = await getMediaIndex();
      return sendJson(res, 200, { items: Object.values(idx) });
    } catch (err) {
      console.error("[admin/media GET] error:", err?.message || err);
      return sendJson(res, 500, { error: "Could not list media." });
    }
  }

  if (req.method === "POST") {
    const url = getUrl(req);
    const kind = url.searchParams.get("kind") === "audio" ? "audio" : "image";
    const rawName = url.searchParams.get("filename") || req.headers["x-filename"] || `${kind}-upload`;
    const maxBytes = kind === "audio" ? MAX_AUDIO_BYTES : MAX_IMAGE_BYTES;
    const contentLength = parseInt(req.headers["content-length"] || "0", 10);

    if (kind === "audio" && contentLength > MAX_AUDIO_BYTES) {
      return sendJson(res, 413, {
        error: `This file is ${formatMB(contentLength)} MB. Please compress it to under 4.2 MB (128 kbps MP3 works well on Vercel).`,
      });
    }
    if (kind === "image" && contentLength > MAX_IMAGE_BYTES) {
      return sendJson(res, 413, { error: `This image is ${formatMB(contentLength)} MB. Please compress it to under 4 MB.` });
    }

    let buf;
    try {
      buf = await readRawBody(req, maxBytes + 64 * 1024);
    } catch (err) {
      if (err?.code === "TOO_LARGE") {
        return sendJson(res, 413, {
          error: kind === "audio"
            ? `This file is ${formatMB(err.size)} MB. Please compress it to under 4.2 MB (128 kbps MP3 works well on Vercel).`
            : `This image is ${formatMB(err.size)} MB. Please compress it to under 4 MB.`,
        });
      }
      return sendJson(res, 400, { error: "Could not read uploaded file." });
    }

    const check = validateUpload(buf, req.headers["content-type"], kind);
    if (!check.ok) {
      return sendJson(res, check.status, { error: check.error });
    }

    const id = crypto.randomUUID();
    try {
      const { pathname, blobUrl } = await uploadMediaBlob(id, check.ext, buf, check.contentType);
      const record = {
        id,
        url: `/api/media/${id}`,
        pathname,
        blobUrl,
        kind,
        contentType: check.contentType,
        ext: check.ext,
        filename: sanitizeFilename(rawName),
        size: buf.byteLength,
        published: false,
        uploadedAt: new Date().toISOString(),
      };
      const idx = await getMediaIndex();
      idx[id] = record;
      await setMediaIndex(idx);

      return sendJson(res, 201, {
        ok: true,
        id,
        url: record.url,
        kind: record.kind,
        contentType: record.contentType,
        ext: record.ext,
        filename: record.filename,
        size: record.size,
      });
    } catch (err) {
      console.error("[admin/media POST] error:", err?.message || err);
      return sendJson(res, 500, { error: err?.message || "Could not save uploaded file." });
    }
  }

  return sendJson(res, 405, { error: "Method not allowed." });
}
