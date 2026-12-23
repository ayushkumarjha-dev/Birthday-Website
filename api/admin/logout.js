import { bumpSessionVersion, clearSessionCookie, verifySession } from "../_lib/auth.js";
import { sendJson } from "../_lib/http.js";

export default async function handler(req, res) {
  if (req.method !== "POST") return sendJson(res, 405, { error: "Method not allowed." });
  const sess = await verifySession(req);
  if (sess.ok) {
    try {
      await bumpSessionVersion();
    } catch (err) {
      console.error("[logout] bumpSessionVersion failed:", err?.message || err);
    }
  }
  return sendJson(res, 200, { ok: true }, { "Set-Cookie": clearSessionCookie(req) });
}
