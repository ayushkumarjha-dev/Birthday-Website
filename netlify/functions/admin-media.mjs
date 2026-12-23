import crypto from "node:crypto";
import { requireAdmin } from "./_lib/auth.mjs";
import { collectReferencedMediaIds, getPublishedContent, mediaStore, jsonRes } from "./_lib/blobs.mjs";
import { formatMB, MAX_AUDIO_BYTES, MAX_IMAGE_BYTES, validateUpload } from "./_lib/validate.mjs";

export const config = {
  path: ["/api/admin/media", "/api/admin/media/:id"],
};

function sanitizeFilename(name) {
  return String(name || "upload")
    .replace(/[^a-zA-Z0-9._-]/g, "_")
    .slice(0, 80);
}

export default async function handler(req, context) {
  const auth = await requireAdmin(req);
  if (!auth.ok) return auth.response;

  const url = new URL(req.url);
  const idFromParam = context?.params?.id;
  const pathMatch = url.pathname.match(/\/api\/admin\/media\/([a-f0-9-]{8,64})$/i);
  const mediaId = idFromParam || (pathMatch ? pathMatch[1] : "");

  // LIST uploaded media metadata
  if (req.method === "GET" && !mediaId) {
    try {
      const ms = mediaStore();
      const listed = await ms.list();
      const items = [];
      for (const b of listed?.blobs || []) {
        const meta = await ms.getMetadata(b.key).catch(() => null);
        items.push({ id: b.key, url: `/api/media/${b.key}`, ...(meta?.metadata || {}) });
      }
      return jsonRes({ items });
    } catch (err) {
      console.error("[admin-media GET] error:", err?.message || err);
      return jsonRes({ error: "Could not list media." }, 500);
    }
  }

  // UPLOAD raw binary file (no base64 overhead; caps audio at 4.5 MB, images at 4 MB)
  if (req.method === "POST") {
    const kind = url.searchParams.get("kind") === "audio" ? "audio" : "image";
    const rawName = url.searchParams.get("filename") || req.headers.get("x-filename") || `${kind}-upload`;
    const contentLength = parseInt(req.headers.get("content-length") || "0", 10);

    if (kind === "audio" && contentLength > MAX_AUDIO_BYTES) {
      return jsonRes(
        { error: `This file is ${formatMB(contentLength)} MB. Please compress it to under 4.5 MB (128 kbps MP3 works well).` },
        413
      );
    }
    if (kind === "image" && contentLength > MAX_IMAGE_BYTES) {
      return jsonRes(
        { error: `This image is ${formatMB(contentLength)} MB. Please compress it to under 4 MB.` },
        413
      );
    }

    let arrBuf;
    try {
      arrBuf = await req.arrayBuffer();
    } catch {
      return jsonRes({ error: "Could not read uploaded file." }, 400);
    }
    const buf = new Uint8Array(arrBuf);
    const check = validateUpload(buf, req.headers.get("content-type"), kind);
    if (!check.ok) {
      return jsonRes({ error: check.error }, check.status);
    }

    const id = crypto.randomUUID();
    const metadata = {
      kind,
      contentType: check.contentType,
      ext: check.ext,
      filename: sanitizeFilename(rawName),
      size: buf.byteLength,
      published: false,
      uploadedAt: new Date().toISOString(),
    };

    try {
      await mediaStore().set(id, arrBuf, { metadata });
      return jsonRes({
        ok: true,
        id,
        url: `/api/media/${id}`,
        ...metadata,
      }, 201);
    } catch (err) {
      console.error("[admin-media POST] error:", err?.message || err);
      return jsonRes({ error: "Could not save uploaded file." }, 500);
    }
  }

  // DELETE media blob
  if (req.method === "DELETE") {
    if (!mediaId || !/^[a-f0-9-]{8,64}$/i.test(mediaId)) {
      return jsonRes({ error: "Invalid media ID." }, 400);
    }
    const force = url.searchParams.get("force") === "1";
    try {
      if (!force) {
        const { data: published } = await getPublishedContent();
        if (collectReferencedMediaIds(published).has(mediaId)) {
          return jsonRes(
            { error: "This file is still used on the live site. Remove it from your draft and publish first." },
            409
          );
        }
      }
      await mediaStore().delete(mediaId);
      return jsonRes({ ok: true, id: mediaId });
    } catch (err) {
      console.error("[admin-media DELETE] error:", err?.message || err);
      return jsonRes({ error: "Could not delete file." }, 500);
    }
  }

  return jsonRes({ error: "Method not allowed." }, 405);
}
