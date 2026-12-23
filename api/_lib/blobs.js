import crypto from "node:crypto";
import { put, list, del } from "@vercel/blob";
import { readFile } from "node:fs/promises";
import path from "node:path";

const DEFAULT_PATH = path.resolve(process.cwd(), "public/data/default-content.json");

let cachedDefault = null;

export async function loadDefaultContent() {
  if (!cachedDefault) {
    const raw = await readFile(DEFAULT_PATH, "utf-8");
    cachedDefault = JSON.parse(raw);
  }
  return structuredClone(cachedDefault);
}

export function isBlobConfigured() {
  return Boolean(process.env.BLOB_READ_WRITE_TOKEN);
}

// Opaque HMAC-derived pathnames for state JSON blobs so URLs can never be guessed
function stateKey(name) {
  const secret = process.env.SESSION_SECRET || process.env.BLOB_READ_WRITE_TOKEN || "local";
  const tag = crypto.createHmac("sha256", secret).update(`celebration-state:${name}`).digest("hex").slice(0, 32);
  return `state/${name}-${tag}.json`;
}

async function readJsonBlob(name) {
  if (!isBlobConfigured()) return null;
  const pathname = stateKey(name);
  try {
    const listed = await list({ prefix: pathname, limit: 1 });
    const blob = listed?.blobs?.[0];
    if (!blob?.url) return null;
    const res = await fetch(blob.url, { cache: "no-store" });
    if (!res.ok) return null;
    return await res.json();
  } catch (err) {
    console.error(`[vercel-blob] readJsonBlob(${name}) failed:`, err?.message || err);
    return null;
  }
}

async function writeJsonBlob(name, value) {
  if (!isBlobConfigured()) {
    throw new Error("BLOB_READ_WRITE_TOKEN is missing. Connect a Vercel Blob store in your project settings.");
  }
  const pathname = stateKey(name);
  return put(pathname, JSON.stringify(value), {
    access: "public",
    addRandomSuffix: false,
    allowOverwrite: true,
    contentType: "application/json; charset=utf-8",
    cacheControlMaxAge: 0,
  });
}

export async function getPublishedContent() {
  const data = await readJsonBlob("published");
  if (data && typeof data === "object" && data.schemaVersion === 1) {
    return { data, seeded: false };
  }
  return { data: await loadDefaultContent(), seeded: true };
}

export async function setPublishedContent(data) {
  await writeJsonBlob("published", data);
}

export async function getDraftContent() {
  const draft = await readJsonBlob("draft");
  if (draft && typeof draft === "object" && draft.schemaVersion === 1) {
    return draft;
  }
  const { data } = await getPublishedContent();
  return data;
}

export async function setDraftContent(data) {
  await writeJsonBlob("draft", data);
}

export async function getPublishMeta() {
  const meta = await readJsonBlob("meta");
  if (meta && typeof meta === "object") return meta;
  return { draftUpdatedAt: null, publishedUpdatedAt: null, hasUnpublishedChanges: false };
}

export async function setPublishMeta(meta) {
  await writeJsonBlob("meta", meta);
}

export async function getAuthState() {
  const s = await readJsonBlob("auth");
  if (s && typeof s === "object") {
    return {
      sessionVersion: typeof s.sessionVersion === "number" ? s.sessionVersion : 1,
      rateLimits: s.rateLimits && typeof s.rateLimits === "object" ? s.rateLimits : {},
    };
  }
  return { sessionVersion: 1, rateLimits: {} };
}

export async function setAuthState(state) {
  await writeJsonBlob("auth", state);
}

export async function getMediaIndex() {
  const idx = await readJsonBlob("media-index");
  return idx && typeof idx === "object" ? idx : {};
}

export async function setMediaIndex(idx) {
  await writeJsonBlob("media-index", idx);
}

export async function uploadMediaBlob(id, ext, buf, contentType) {
  if (!isBlobConfigured()) {
    throw new Error("BLOB_READ_WRITE_TOKEN is missing. Connect a Vercel Blob store in your project settings.");
  }
  const pathname = `media/${id}.${ext}`;
  const res = await put(pathname, buf, {
    access: "public",
    addRandomSuffix: false,
    allowOverwrite: true,
    contentType,
    cacheControlMaxAge: 31536000,
  });
  return { pathname, blobUrl: res.url };
}

export async function deleteMediaBlob(recordOrUrl) {
  if (!recordOrUrl || !isBlobConfigured()) return;
  const target = typeof recordOrUrl === "string" ? recordOrUrl : recordOrUrl.blobUrl;
  if (!target) return;
  try {
    await del(target);
  } catch (err) {
    console.warn("[vercel-blob] del failed:", err?.message || err);
  }
}

export function collectReferencedMediaIds(cfg) {
  const ids = new Set();
  if (!cfg || typeof cfg !== "object") return ids;
  const add = (id) => {
    if (typeof id === "string" && /^[a-f0-9-]{8,64}$/i.test(id)) ids.add(id);
  };
  const scanUrl = (u) => {
    if (typeof u === "string") {
      const m = u.match(/\/api\/media\/([a-f0-9-]{8,64})/i);
      if (m) add(m[1]);
    }
  };
  add(cfg?.content?.hero?.photoMediaId);
  scanUrl(cfg?.content?.hero?.photo);
  for (const p of cfg?.content?.gallery?.photos || []) {
    add(p?.mediaId);
    scanUrl(p?.src);
  }
  for (const c of cfg?.content?.roseMemory?.cards || []) {
    add(c?.mediaId);
    scanUrl(c?.src);
  }
  add(cfg?.audio?.voiceNote?.mediaId);
  scanUrl(cfg?.audio?.voiceNote?.url);
  for (const t of Object.values(cfg?.audio?.tracks || {})) {
    add(t?.mediaId);
    scanUrl(t?.url);
  }
  for (const k of Object.keys(cfg?.media?.manifest || {})) {
    add(k);
  }
  return ids;
}
