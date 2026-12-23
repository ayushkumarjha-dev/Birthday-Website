import { getStore } from "@netlify/blobs";
import { readFile } from "node:fs/promises";
import path from "node:path";

export const CONTENT_STORE = "site-content";
export const MEDIA_STORE = "site-media";
export const AUTH_STORE = "site-auth";

export const KEY_DRAFT = "draft";
export const KEY_PUBLISHED = "published";
export const KEY_META = "publish-meta";
export const KEY_SESSION_VER = "session-version";

const DEFAULT_PATH = path.resolve(process.cwd(), "public/data/default-content.json");

let cachedDefault = null;

export async function loadDefaultContent() {
  if (!cachedDefault) {
    const raw = await readFile(DEFAULT_PATH, "utf-8");
    cachedDefault = JSON.parse(raw);
  }
  return structuredClone(cachedDefault);
}

export function contentStore() {
  return getStore({ name: CONTENT_STORE, consistency: "strong" });
}

export function mediaStore() {
  return getStore({ name: MEDIA_STORE, consistency: "strong" });
}

export function authStore() {
  return getStore({ name: AUTH_STORE, consistency: "strong" });
}

export async function getPublishedContent() {
  try {
    const data = await contentStore().get(KEY_PUBLISHED, { type: "json" });
    if (data && typeof data === "object" && data.schemaVersion === 1) {
      return { data, seeded: false };
    }
  } catch (err) {
    // Fall back only if Blobs key does not exist; rethrow unexpected storage errors only on writes
    if (err && err.status !== 404) {
      console.error("[blobs] getPublishedContent failed:", err?.message || err);
    }
  }
  return { data: await loadDefaultContent(), seeded: true };
}

export async function getDraftContent() {
  const store = contentStore();
  try {
    const draft = await store.get(KEY_DRAFT, { type: "json" });
    if (draft && typeof draft === "object" && draft.schemaVersion === 1) {
      return draft;
    }
  } catch (err) {
    if (err && err.status !== 404) {
      console.error("[blobs] getDraftContent failed:", err?.message || err);
    }
  }
  const { data } = await getPublishedContent();
  return data;
}

export async function getPublishMeta() {
  try {
    const meta = await contentStore().get(KEY_META, { type: "json" });
    if (meta && typeof meta === "object") return meta;
  } catch {
    // Ignore missing meta
  }
  return { draftUpdatedAt: null, publishedUpdatedAt: null, hasUnpublishedChanges: false };
}

export async function setPublishMeta(meta) {
  await contentStore().setJSON(KEY_META, meta);
}

export function collectReferencedMediaIds(cfg) {
  const ids = new Set();
  if (!cfg || typeof cfg !== "object") return ids;

  const add = (id) => {
    if (typeof id === "string" && /^[a-f0-9-]{8,64}$/i.test(id)) ids.add(id);
  };

  // Scan explicit mediaId fields across known content & audio slots
  const heroPhoto = cfg?.content?.hero?.photo;
  if (typeof heroPhoto === "string") {
    const m = heroPhoto.match(/\/api\/media\/([a-f0-9-]{8,64})/i);
    if (m) add(m[1]);
  }
  add(cfg?.content?.hero?.photoMediaId);

  for (const p of cfg?.content?.gallery?.photos || []) {
    add(p?.mediaId);
    if (typeof p?.src === "string") {
      const m = p.src.match(/\/api\/media\/([a-f0-9-]{8,64})/i);
      if (m) add(m[1]);
    }
  }

  for (const c of cfg?.content?.roseMemory?.cards || []) {
    add(c?.mediaId);
    if (typeof c?.src === "string") {
      const m = c.src.match(/\/api\/media\/([a-f0-9-]{8,64})/i);
      if (m) add(m[1]);
    }
  }

  add(cfg?.audio?.voiceNote?.mediaId);
  if (typeof cfg?.audio?.voiceNote?.url === "string") {
    const m = cfg.audio.voiceNote.url.match(/\/api\/media\/([a-f0-9-]{8,64})/i);
    if (m) add(m[1]);
  }

  const tracks = cfg?.audio?.tracks || {};
  for (const k of Object.keys(tracks)) {
    add(tracks[k]?.mediaId);
    if (typeof tracks[k]?.url === "string") {
      const m = tracks[k].url.match(/\/api\/media\/([a-f0-9-]{8,64})/i);
      if (m) add(m[1]);
    }
  }

  for (const k of Object.keys(cfg?.media?.manifest || {})) {
    add(k);
  }

  return ids;
}

export function jsonRes(body, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
      ...extraHeaders,
    },
  });
}
