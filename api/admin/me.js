import { isAuthConfigured, verifySession } from "../_lib/auth.js";
import { sendJson } from "../_lib/http.js";

export default async function handler(req, res) {
  if (req.method !== "GET") return sendJson(res, 405, { error: "Method not allowed." });
  const configured = isAuthConfigured();
  if (!configured) {
    return sendJson(res, 200, { authenticated: false, configured: false });
  }
  const sess = await verifySession(req);
  return sendJson(res, 200, {
    authenticated: sess.ok,
    configured: true,
    expiresAt: sess.ok ? sess.payload.exp * 1000 : null,
  });
}
