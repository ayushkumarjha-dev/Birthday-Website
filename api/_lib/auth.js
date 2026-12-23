import crypto from "node:crypto";
import { getAuthState, setAuthState } from "./blobs.js";
import { getUrl, sendJson } from "./http.js";

export const COOKIE_NAME = "admin_session";
const SESSION_TTL_SEC = 12 * 60 * 60; // 12 hours
const MAX_FAILED_ATTEMPTS = 5;
const LOCKOUT_MS = 15 * 60 * 1000;
const ATTEMPT_WINDOW_MS = 15 * 60 * 1000;

function parseSessionSecret() {
  const raw = process.env.SESSION_SECRET || "";
  if (!raw) return null;
  if (/^[a-f0-9]+$/i.test(raw) && raw.length >= 64 && raw.length % 2 === 0) {
    return Buffer.from(raw, "hex");
  }
  const b = Buffer.from(raw, "utf-8");
  return b.length >= 32 ? b : null;
}

function parsePasswordHash() {
  const raw = (process.env.ADMIN_PASSWORD_HASH || "").trim();
  const parts = raw.split(":");
  if (parts.length !== 3 || parts[0] !== "scrypt") return null;
  const [, saltHex, hashHex] = parts;
  if (!/^[a-f0-9]{32,}$/i.test(saltHex) || !/^[a-f0-9]{64,}$/i.test(hashHex)) return null;
  return { salt: Buffer.from(saltHex, "hex"), hash: Buffer.from(hashHex, "hex") };
}

export function isAuthConfigured() {
  return Boolean(parseSessionSecret() && parsePasswordHash());
}

export function verifyPassword(candidate) {
  const parsed = parsePasswordHash();
  if (!parsed || typeof candidate !== "string" || !candidate.length || candidate.length > 256) {
    return false;
  }
  const derived = crypto.scryptSync(candidate, parsed.salt, parsed.hash.length, { N: 16384, r: 8, p: 1 });
  return crypto.timingSafeEqual(derived, parsed.hash);
}

export function isLocalRequest(req) {
  try {
    const u = getUrl(req);
    return u.protocol === "http:" && (u.hostname === "localhost" || u.hostname === "127.0.0.1");
  } catch {
    return false;
  }
}

export function getClientIp(req) {
  const fwd = req.headers["x-vercel-forwarded-for"] || req.headers["x-forwarded-for"] || req.headers["x-real-ip"];
  if (fwd) return String(fwd).split(",")[0].trim();
  return req.socket?.remoteAddress || "unknown";
}

function ipRateKey(ip) {
  return crypto.createHash("sha256").update(String(ip)).digest("hex").slice(0, 24);
}

export async function checkRateLimit(ip) {
  try {
    const state = await getAuthState();
    const rec = state.rateLimits[ipRateKey(ip)];
    if (!rec) return { blocked: false, remaining: MAX_FAILED_ATTEMPTS };
    const now = Date.now();
    if (rec.lockedUntil && now < rec.lockedUntil) {
      return { blocked: true, retryAfterSec: Math.ceil((rec.lockedUntil - now) / 1000) };
    }
    if (now - (rec.firstAt || 0) > ATTEMPT_WINDOW_MS) {
      return { blocked: false, remaining: MAX_FAILED_ATTEMPTS };
    }
    return { blocked: false, remaining: Math.max(0, MAX_FAILED_ATTEMPTS - (rec.count || 0)) };
  } catch {
    return { blocked: false, remaining: MAX_FAILED_ATTEMPTS };
  }
}

export async function recordLoginFailure(ip) {
  const state = await getAuthState();
  const key = ipRateKey(ip);
  const now = Date.now();
  let rec = state.rateLimits[key];
  if (!rec || now - (rec.firstAt || 0) > ATTEMPT_WINDOW_MS || (rec.lockedUntil && now >= rec.lockedUntil)) {
    rec = { count: 1, firstAt: now, lockedUntil: 0 };
  } else {
    rec.count = (rec.count || 0) + 1;
  }
  if (rec.count >= MAX_FAILED_ATTEMPTS) {
    rec.lockedUntil = now + LOCKOUT_MS;
  }
  state.rateLimits[key] = rec;
  await setAuthState(state);
  return rec;
}

export async function clearLoginFailures(ip) {
  try {
    const state = await getAuthState();
    const key = ipRateKey(ip);
    if (state.rateLimits[key]) {
      delete state.rateLimits[key];
      await setAuthState(state);
    }
  } catch {
    // Best-effort cleanup
  }
}

export async function bumpSessionVersion() {
  const state = await getAuthState();
  state.sessionVersion = (state.sessionVersion || 1) + 1;
  await setAuthState(state);
  return state.sessionVersion;
}

function signPayload(payloadB64, secret) {
  return crypto.createHmac("sha256", secret).update(payloadB64).digest("base64url");
}

export async function createSessionCookie(req) {
  const secret = parseSessionSecret();
  if (!secret) throw new Error("SESSION_SECRET is missing or shorter than 32 random bytes.");
  const state = await getAuthState();
  const nowSec = Math.floor(Date.now() / 1000);
  const payload = {
    sub: "admin",
    ver: state.sessionVersion || 1,
    iat: nowSec,
    exp: nowSec + SESSION_TTL_SEC,
    jti: crypto.randomBytes(8).toString("hex"),
  };
  const payloadB64 = Buffer.from(JSON.stringify(payload)).toString("base64url");
  const sig = signPayload(payloadB64, secret);
  const secure = isLocalRequest(req) ? "" : "; Secure";
  return `${COOKIE_NAME}=${payloadB64}.${sig}; HttpOnly; SameSite=Strict; Path=/; Max-Age=${SESSION_TTL_SEC}${secure}`;
}

export function clearSessionCookie(req) {
  const secure = isLocalRequest(req) ? "" : "; Secure";
  return `${COOKIE_NAME}=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0${secure}`;
}

function readCookie(req, name) {
  const header = req.headers.cookie || "";
  for (const pair of header.split(";")) {
    const idx = pair.indexOf("=");
    if (idx === -1) continue;
    if (pair.slice(0, idx).trim() === name) return pair.slice(idx + 1).trim();
  }
  return "";
}

export async function verifySession(req) {
  const secret = parseSessionSecret();
  if (!secret) return { ok: false, configured: false };
  const token = readCookie(req, COOKIE_NAME);
  if (!token) return { ok: false, configured: true };
  const dot = token.indexOf(".");
  if (dot === -1) return { ok: false, configured: true };

  const payloadB64 = token.slice(0, dot);
  const sig = token.slice(dot + 1);
  if (!payloadB64 || !sig) return { ok: false, configured: true };

  const expected = signPayload(payloadB64, secret);
  const a = Buffer.from(sig);
  const b = Buffer.from(expected);
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
    return { ok: false, configured: true };
  }

  let payload;
  try {
    payload = JSON.parse(Buffer.from(payloadB64, "base64url").toString("utf-8"));
  } catch {
    return { ok: false, configured: true };
  }

  const nowSec = Math.floor(Date.now() / 1000);
  if (payload.sub !== "admin" || typeof payload.exp !== "number" || nowSec >= payload.exp) {
    return { ok: false, configured: true };
  }

  const state = await getAuthState();
  if (payload.ver !== (state.sessionVersion || 1)) {
    return { ok: false, configured: true };
  }

  return { ok: true, configured: true, payload };
}

export async function requireAdmin(req, res) {
  if (!isAuthConfigured()) {
    sendJson(res, 503, {
      error: "Admin login is not configured yet. Add ADMIN_PASSWORD_HASH and a 32+ byte SESSION_SECRET in Vercel environment variables.",
    });
    return false;
  }
  const sess = await verifySession(req);
  if (!sess.ok) {
    sendJson(res, 401, { error: "Please log in to continue." });
    return false;
  }
  return true;
}
