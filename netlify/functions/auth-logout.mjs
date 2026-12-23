import { bumpSessionVersion, clearSessionCookie, verifySession } from "./_lib/auth.mjs";
import { jsonRes } from "./_lib/blobs.mjs";

export const config = {
  path: "/api/admin/logout",
};

export default async function handler(req) {
  if (req.method !== "POST") {
    return jsonRes({ error: "Method not allowed." }, 405);
  }
  const sess = await verifySession(req);
  if (sess.ok) {
    try {
      await bumpSessionVersion();
    } catch (err) {
      console.error("[logout] bumpSessionVersion failed:", err?.message || err);
    }
  }
  return jsonRes({ ok: true }, 200, { "Set-Cookie": clearSessionCookie(req) });
}
