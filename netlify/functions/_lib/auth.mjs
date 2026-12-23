import crypto from "node:crypto";
import { authStore, KEY_SESSION_VER, jsonRes } from "./blobs.mjs";

export const COOKIE_NAME = "admin_session";
const SESSION_TTL_SEC = 12 * 60 * 60; // 12 hours
const MAX_FAILED_ATTEMPTS = 5;
const LOCKOUT_MS = 15 * 60 * 1000; // 15 minutes
const ATTEMPT_WINDOW_MS = 15 * 60 * 1000;

function parseSessionSecret() {
  const raw = process.env.SESSION_SECRET || "";
  if (!raw) return null;
  // Accept 64+ hex chars (32+ random bytes) or base64 decoding to 32+ bytes or UTF-8 string >= 32 bytes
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

export function hashPassword(password) {
  const salt = crypto.randomBytes(16);
  const hash = crypto.scryptSync(password, salt, 64, { N: 16384, r: 8, p: 1 });
  return `scrypt:${salt.toString("hex")}:${hash.toString("hex")}`;
}

export function isLocalRequest(req) {
  try {
    const u = new URL(req.url);
    return u.protocol === "http:" && (u.hostname === "localhost" || u.hostname === "127.0.0.1");
  } catch {
    return false;
  }
}

export function getClientIp(req, context) {
  const ctxIp = context?.ip;
  if (ctxIp) return String(ctxIp);
  const fwd = req.headers.get("x-nf-client-connection-ip") || req.headers.get("x-forwarded-for");
  if (fwd) return fwd.split(",")[0].trim();
  return "unknown";
}

function ipRateKey(ip) {
  const digest = crypto.createHash("sha256").update(String(ip)).digest("hex").slice(0, 32);
  return `rl:${digest}`;
}

export async function checkRateLimit(ip) {
  try {
    const rec = await authStore().get(ipRateKey(ip), { type: "json" });
    if (!rec) return { blocked: false, remaining: MAX_FAILED_ATTEMPTS };
    const now = Date.now();
    if (rec.lockedUntil && now < rec.lockedUntil) {
      return { blocked: true, retryAfterSec: Math.ceil((rec.lockedUntil - now) / 1000) };
    }
    if (now - (rec.firstAt || 0) > ATTEMPT_WINDOW_MS) {
      return { blocked: false, remaining: MAX_FAILED_ATTEMPTS };
    }
    return { blocked: false, remaining: Math.max(0, MAX_FAILED_ATTEMPTS - (rec.count || 0)) };
  } catch (err) {
    console.error("[auth] checkRateLimit failed:", err?.message || err);
    return { blocked: false, remaining: MAX_FAILED_ATTEMPTS };
  }
}

export async function recordLoginFailure(ip) {
  const store = authStore();
  const key = ipRateKey(ip);
  const now = Date.now();
  let rec = null;
  try {
    rec = await store.get(key, { type: "json" });
  } catch {
    rec = null;
  }
  if (!rec || now - (rec.firstAt || 0) > ATTEMPT_WINDOW_MS || (rec.lockedUntil && now >= rec.lockedUntil)) {
    rec = { count: 1, firstAt: now, lockedUntil: 0 };
  } else {
    rec.count = (rec.count || 0) + 1;
  }
  if (rec.count >= MAX_FAILED_ATTEMPTS) {
    rec.lockedUntil = now + LOCKOUT_MS;
  }
  await store.setJSON(key, rec);
  return rec;
}

export async function clearLoginFailures(ip) {
  try {
    await authStore().delete(ipRateKey(ip));
  } catch {
    // Best-effort cleanup
  }
}

export async function getSessionVersion() {
  try {
    const rec = await authStore().get(KEY_SESSION_VER, { type: "json" });
    if (rec && typeof rec.v === "number") return rec.v;
  } catch {
    // Missing key defaults to version 1
  }
  return 1;
}

export async function bumpSessionVersion() {
  const current = await getSessionVersion();
  const next = current + 1;
  await authStore().setJSON(KEY_SESSION_VER, { v: next, updatedAt: new Date().toISOString() });
  return next;
}

function base64UrlEncode(buf) {
  return Buffer.from(buf).toString("base64url");
}

function signPayload(payloadB64, secret) {
  return crypto.createHmac("sha256", secret).update(payloadB64).digest("base64url");
}

export async function createSessionCookie(req) {
  const secret = parseSessionSecret();
  if (!secret) throw new Error("SESSION_SECRET is missing or shorter than 32 random bytes.");
  const version = await getSessionVersion();
  const nowSec = Math.floor(Date.now() / 1000);
  const payload = {
    sub: "admin",
    ver: version,
    iat: nowSec,
    exp: nowSec + SESSION_TTL_SEC,
    jti: crypto.randomBytes(8).toString("hex"),
  };
  const payloadB64 = base64UrlEncode(JSON.stringify(payload));
  const sig = signPayload(payloadB64, secret);
  const token = `${payloadB64}.${sig}`;
  const secure = isLocalRequest(req) ? "" : "; Secure";
  return `${COOKIE_NAME}=${token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=${SESSION_TTL_SEC}${secure}`;
}

export function clearSessionCookie(req) {
  const secure = isLocalRequest(req) ? "" : "; Secure";
  return `${COOKIE_NAME}=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0${secure}`;
}

function readCookie(req, name) {
  const header = req.headers.get("cookie") || "";
  const pairs = header.split(";");
  for (const pair of pairs) {
    const idx = pair.indexOf("=");
    if (idx === -1) continue;
    const k = pair.slice(0, idx).trim();
    if (k === name) return pair.slice(idx + 1).trim();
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

  const expectedSig = signPayload(payloadB64, secret);
  const a = Buffer.from(sig);
  const b = Buffer.from(expectedSig);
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

  const currentVer = await getSessionVersion();
  if (payload.ver !== currentVer) {
    return { ok: false, configured: true };
  }

  return { ok: true, configured: true, payload };
}

export async function requireAdmin(req) {
  if (!isAuthConfigured()) {
    return {
      ok: false,
      response: jsonRes(
        { error: "Admin login is not configured yet. Set ADMIN_PASSWORD_HASH and a 32+ byte SESSION_SECRET in Netlify environment variables." },
        503
      ),
    };
  }
  const sess = await verifySession(req);
  if (!sess.ok) {
    return { ok: false, response: jsonRes({ error: "Please log in to continue." }, 401) };
  }
  return { ok: true, payload: sess.payload };
}
