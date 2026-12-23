import {
  isAuthConfigured,
  verifyPassword,
  getClientIp,
  checkRateLimit,
  recordLoginFailure,
  clearLoginFailures,
  createSessionCookie,
} from "./_lib/auth.mjs";
import { jsonRes } from "./_lib/blobs.mjs";

export const config = {
  path: "/api/admin/login",
};

export default async function handler(req, context) {
  if (req.method !== "POST") {
    return jsonRes({ error: "Method not allowed." }, 405);
  }
  if (!isAuthConfigured()) {
    return jsonRes(
      { error: "Admin login is not configured yet. Set ADMIN_PASSWORD_HASH and a 32+ byte SESSION_SECRET in Netlify environment variables." },
      503
    );
  }

  const ip = getClientIp(req, context);
  const rl = await checkRateLimit(ip);
  if (rl.blocked) {
    return jsonRes(
      { error: `Too many failed attempts. Please wait ${Math.ceil(rl.retryAfterSec / 60)} minute(s) and try again.` },
      429,
      { "Retry-After": String(rl.retryAfterSec) }
    );
  }

  let body;
  try {
    body = await req.json();
  } catch {
    return jsonRes({ error: "Invalid JSON body." }, 400);
  }

  const password = typeof body?.password === "string" ? body.password : "";
  if (!verifyPassword(password)) {
    const rec = await recordLoginFailure(ip);
    const left = Math.max(0, 5 - (rec.count || 0));
    if (rec.lockedUntil && Date.now() < rec.lockedUntil) {
      return jsonRes({ error: "Too many failed attempts. Locked for 15 minutes." }, 429, { "Retry-After": "900" });
    }
    return jsonRes(
      { error: `Incorrect password. ${left} attempt(s) remaining before temporary lockout.` },
      401
    );
  }

  await clearLoginFailures(ip);
  const cookie = await createSessionCookie(req);
  return jsonRes({ ok: true }, 200, { "Set-Cookie": cookie });
}
