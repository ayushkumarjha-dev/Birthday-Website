import { verifySession } from "./_lib/auth.mjs";
import { mediaStore, jsonRes } from "./_lib/blobs.mjs";

export const config = {
  path: "/api/media/:id",
};

function parseRange(rangeHeader, totalLength) {
  if (!rangeHeader || !rangeHeader.startsWith("bytes=")) return null;
  const spec = rangeHeader.slice(6).split(",")[0].trim();
  const m = spec.match(/^(\d*)-(\d*)$/);
  if (!m) return null;
  let start = m[1] === "" ? null : parseInt(m[1], 10);
  let end = m[2] === "" ? null : parseInt(m[2], 10);
  if (start === null && end === null) return null;
  if (start === null) {
    // Suffix range: last `end` bytes
    start = Math.max(0, totalLength - end);
    end = totalLength - 1;
  } else if (end === null || end >= totalLength) {
    end = totalLength - 1;
  }
  if (isNaN(start) || isNaN(end) || start > end || start >= totalLength) {
    return { invalid: true };
  }
  return { start, end };
}

export default async function handler(req, context) {
  if (req.method !== "GET" && req.method !== "HEAD") {
    return jsonRes({ error: "Method not allowed." }, 405);
  }
  const url = new URL(req.url);
  const pathMatch = url.pathname.match(/\/api\/media\/([a-f0-9-]{8,64})$/i);
  const id = context?.params?.id || (pathMatch ? pathMatch[1] : "");
  if (!id || !/^[a-f0-9-]{8,64}$/i.test(id)) {
    return jsonRes({ error: "Not found." }, 404);
  }

  try {
    const entry = await mediaStore().getWithMetadata(id, { type: "arrayBuffer" });
    if (!entry || !entry.data) {
      return jsonRes({ error: "Media not found." }, 404);
    }

    const meta = entry.metadata || {};
    const isPublished = meta.published === true;

    // Draft-only media requires an active admin session so private uploads can't be guessed
    if (!isPublished) {
      const sess = await verifySession(req);
      if (!sess.ok) {
        return jsonRes({ error: "Not found." }, 404);
      }
    }

    const buf = new Uint8Array(entry.data);
    const total = buf.byteLength;
    const contentType = meta.contentType || "application/octet-stream";
    const cacheHeader = isPublished
      ? "public, max-age=31536000, immutable"
      : "private, no-store";

    const baseHeaders = {
      "Content-Type": contentType,
      "Accept-Ranges": "bytes",
      "Cache-Control": cacheHeader,
      "X-Content-Type-Options": "nosniff",
      "X-Robots-Tag": "noindex, nofollow",
    };

    const range = parseRange(req.headers.get("range"), total);
    if (range?.invalid) {
      return new Response(null, {
        status: 416,
        headers: { ...baseHeaders, "Content-Range": `bytes */${total}` },
      });
    }

    if (range) {
      const slice = buf.subarray(range.start, range.end + 1);
      return new Response(req.method === "HEAD" ? null : slice, {
        status: 206,
        headers: {
          ...baseHeaders,
          "Content-Range": `bytes ${range.start}-${range.end}/${total}`,
          "Content-Length": String(slice.byteLength),
        },
      });
    }

    return new Response(req.method === "HEAD" ? null : buf, {
      status: 200,
      headers: {
        ...baseHeaders,
        "Content-Length": String(total),
      },
    });
  } catch (err) {
    console.error("[media GET] error:", err?.message || err);
    return jsonRes({ error: "Could not serve media." }, 500);
  }
}
