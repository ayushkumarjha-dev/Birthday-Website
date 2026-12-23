import { isAuthConfigured, verifySession } from "./_lib/auth.mjs";
import { jsonRes } from "./_lib/blobs.mjs";

export const config = {
  path: "/api/admin/me",
};

export default async function handler(req) {
  if (req.method !== "GET") {
    return jsonRes({ error: "Method not allowed." }, 405);
  }
  const configured = isAuthConfigured();
  if (!configured) {
    return jsonRes({ authenticated: false, configured: false }, 200);
  }
  const sess = await verifySession(req);
  return jsonRes({
    authenticated: sess.ok,
    configured: true,
    expiresAt: sess.ok ? sess.payload.exp * 1000 : null,
  });
}
