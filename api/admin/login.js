import {
  isAuthConfigured,
  verifyPassword,
  getClientIp,
  checkRateLimit,
  recordLoginFailure,
  clearLoginFailures,
  createSessionCookie,
} from "../_lib/auth.js";
import { readJsonBody, sendJson } from "../_lib/http.js";

export default async function handler(req, res) {
  if (req.method !== "POST") return sendJson(res, 405, { error: "Method not allowed." });
  if (!isAuthConfigured()) {
    return sendJson(res, 503, {
      error: "Admin login is not configured yet. Add ADMIN_PASSWORD_HASH and a 32+ byte SESSION_SECRET in Vercel environment variables.",
    });
  }

  const ip = getClientIp(req);
  const rl = await checkRateLimit(ip);
  if (rl.blocked) {
    return sendJson(
      res,
      429,
      { error: `Too many failed attempts. Please wait ${Math.ceil(rl.retryAfterSec / 60)} minute(s) and try again.` },
      { "Retry-After": String(rl.retryAfterSec) }
    );
  }

  let body;
  try {
    body = await readJsonBody(req);
  } catch {
    return sendJson(res, 400, { error: "Invalid JSON body." });
  }

  const password = typeof body?.password === "string" ? body.password : "";
  if (!verifyPassword(password)) {
    const rec = await recordLoginFailure(ip);
    const left = Math.max(0, 5 - (rec.count || 0));
    if (rec.lockedUntil && Date.now() < rec.lockedUntil) {
      return sendJson(res, 429, { error: "Too many failed attempts. Locked for 15 minutes." }, { "Retry-After": "900" });
    }
    return sendJson(res, 401, { error: `Incorrect password. ${left} attempt(s) remaining before temporary lockout.` });
  }

  await clearLoginFailures(ip);
  const cookie = await createSessionCookie(req);
  return sendJson(res, 200, { ok: true }, { "Set-Cookie": cookie });
}
