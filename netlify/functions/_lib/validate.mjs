export const MAX_IMAGE_BYTES = 4 * 1024 * 1024; // 4 MB
export const MAX_AUDIO_BYTES = Math.floor(4.5 * 1024 * 1024); // 4.5 MB raw binary

export const ALLOWED_SECTION_IDS = new Set([
  "hero", "cake", "gallery", "roseMemory", "story", "reasons", "sky",
  "capsule", "unsaid", "counter", "voice", "letter", "scratch", "secret",
  "countdown", "gift", "finale",
]);

const ALLOWED_IMAGE_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const ALLOWED_AUDIO_TYPES = new Set(["audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/ogg", "audio/mp4", "audio/x-m4a", "audio/aac"]);

function startsWithBytes(buf, sig, offset = 0) {
  if (buf.length < offset + sig.length) return false;
  for (let i = 0; i < sig.length; i++) {
    if (buf[offset + i] !== sig[i]) return false;
  }
  return true;
}

export function sniffImageType(buf) {
  if (startsWithBytes(buf, [0xff, 0xd8, 0xff])) return "image/jpeg";
  if (startsWithBytes(buf, [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) return "image/png";
  if (startsWithBytes(buf, [0x52, 0x49, 0x46, 0x46]) && startsWithBytes(buf, [0x57, 0x45, 0x42, 0x50], 8)) {
    return "image/webp";
  }
  return null;
}

export function sniffAudioType(buf) {
  // MP3 with ID3 tag or MPEG frame sync
  if (startsWithBytes(buf, [0x49, 0x44, 0x33])) return "audio/mpeg";
  if (buf.length >= 2 && buf[0] === 0xff && (buf[1] & 0xe0) === 0xe0) {
    // Distinguish ADTS AAC vs MP3 frame sync softly
    return (buf[1] & 0x06) === 0x00 ? "audio/aac" : "audio/mpeg";
  }
  // WAV (RIFF....WAVE)
  if (startsWithBytes(buf, [0x52, 0x49, 0x46, 0x46]) && startsWithBytes(buf, [0x57, 0x41, 0x56, 0x45], 8)) {
    return "audio/wav";
  }
  // OGG (OggS)
  if (startsWithBytes(buf, [0x4f, 0x67, 0x67, 0x53])) return "audio/ogg";
  // MP4 / M4A (....ftyp)
  if (startsWithBytes(buf, [0x66, 0x74, 0x79, 0x70], 4)) return "audio/mp4";
  return null;
}

export function formatMB(bytes) {
  const mb = bytes / (1024 * 1024);
  return mb >= 10 ? mb.toFixed(0) : mb.toFixed(1).replace(/\.0$/, "");
}

export function validateUpload(buf, declaredType, kind) {
  if (!buf || buf.length === 0) {
    return { ok: false, status: 400, error: "The uploaded file is empty." };
  }
  const cleanType = (declaredType || "").split(";")[0].trim().toLowerCase();

  if (kind === "audio") {
    if (buf.length > MAX_AUDIO_BYTES) {
      return {
        ok: false,
        status: 413,
        error: `This file is ${formatMB(buf.length)} MB. Please compress it to under 4.5 MB (128 kbps MP3 works well).`,
      };
    }
    const sniffed = sniffAudioType(buf);
    if (!sniffed) {
      return {
        ok: false,
        status: 415,
        error: "Unsupported audio file. Please upload an MP3, M4A, OGG, WAV, or AAC file.",
      };
    }
    if (cleanType && cleanType !== "application/octet-stream" && !ALLOWED_AUDIO_TYPES.has(cleanType)) {
      return {
        ok: false,
        status: 415,
        error: "Unsupported audio MIME type. Please upload an MP3, M4A, OGG, WAV, or AAC file.",
      };
    }
    const extMap = { "audio/mpeg": "mp3", "audio/wav": "wav", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/aac": "aac" };
    return { ok: true, contentType: sniffed, ext: extMap[sniffed] || "mp3" };
  }

  // Default: image
  if (buf.length > MAX_IMAGE_BYTES) {
    return {
      ok: false,
      status: 413,
      error: `This image is ${formatMB(buf.length)} MB. Please compress it to under 4 MB.`,
    };
  }
  const sniffed = sniffImageType(buf);
  if (!sniffed) {
    return {
      ok: false,
      status: 415,
      error: "Unsupported image file. Please upload a JPEG, PNG, or WebP image.",
    };
  }
  if (cleanType && cleanType !== "application/octet-stream" && !ALLOWED_IMAGE_TYPES.has(cleanType)) {
    return {
      ok: false,
      status: 415,
      error: "Unsupported image MIME type. Please upload a JPEG, PNG, or WebP image.",
    };
  }
  const extMap = { "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp" };
  return { ok: true, contentType: sniffed, ext: extMap[sniffed] || "jpg" };
}

function isSafeMediaUrl(u) {
  if (!u) return true;
  if (typeof u !== "string" || u.length > 512) return false;
  if (/^(javascript|vbscript|data:text\/html)/i.test(u.trim())) return false;
  return /^(https?:\/\/|\/api\/media\/[a-f0-9-]{8,64}$)/i.test(u.trim());
}

function isHexColor(v) {
  return typeof v === "string" && /^#[0-9a-f]{6}$/i.test(v.trim());
}

function isValidIsoDate(v) {
  if (!v) return true;
  if (typeof v !== "string") return false;
  if (!/^\d{4}-\d{2}-\d{2}([T\s]\d{2}:\d{2}(:\d{2})?)?$/.test(v.trim())) return false;
  const d = new Date(v.trim());
  return !Number.isNaN(d.getTime());
}

export function validateConfig(cfg) {
  const errors = [];
  if (!cfg || typeof cfg !== "object" || Array.isArray(cfg)) {
    return { ok: false, errors: ["Configuration must be a JSON object."] };
  }
  if (cfg.schemaVersion !== 1) {
    errors.push("schemaVersion must be 1.");
  }

  // Serialized size cap to protect Blobs & function payloads (512 KB of text JSON is huge)
  const serialized = JSON.stringify(cfg);
  if (serialized.length > 512 * 1024) {
    errors.push("Content JSON is too large (max 512 KB). Upload images and audio as media files instead of embedding them.");
  }

  const meta = cfg.meta;
  if (!meta || typeof meta !== "object") {
    errors.push("Missing meta object.");
  } else {
    if (meta.age !== undefined) {
      const a = Number(meta.age);
      if (!Number.isFinite(a) || a < 0 || a > 150) errors.push("Age must be a number between 0 and 150.");
    }
    if (!isValidIsoDate(meta.birthDate)) errors.push("Birth date must be YYYY-MM-DD (or empty).");
    if (!isValidIsoDate(meta.friendshipStartDate)) errors.push("Friendship start date must be YYYY-MM-DD (or empty).");
    if (!isValidIsoDate(meta.birthdayDate)) errors.push("Birthday date must be YYYY-MM-DD (or empty).");
    if (meta.themeColor && !isHexColor(meta.themeColor)) errors.push("meta.themeColor must be a #RRGGBB hex color.");
  }

  if (!Array.isArray(cfg.sections) || cfg.sections.length === 0) {
    errors.push("sections must be a non-empty array.");
  } else {
    const seen = new Set();
    for (const s of cfg.sections) {
      if (!s || typeof s !== "object" || !ALLOWED_SECTION_IDS.has(s.id)) {
        errors.push(`Invalid section id: ${String(s?.id)}`);
      } else if (seen.has(s.id)) {
        errors.push(`Duplicate section id: ${s.id}`);
      } else {
        seen.add(s.id);
      }
    }
  }

  const colors = cfg?.theme?.colors;
  if (colors && typeof colors === "object") {
    for (const [k, v] of Object.entries(colors)) {
      if (!isHexColor(v)) errors.push(`Theme color "${k}" must be a #RRGGBB hex color.`);
    }
  }

  const c = cfg.content || {};
  if (c.hero?.photo && !isSafeMediaUrl(c.hero.photo)) {
    errors.push("Invalid hero photo URL.");
  }
  for (const p of c.gallery?.photos || []) {
    if (p?.src && !isSafeMediaUrl(p.src)) errors.push("Invalid gallery photo URL.");
    if (p?.fallback && !isSafeMediaUrl(p.fallback)) errors.push("Invalid gallery fallback URL.");
  }
  for (const card of c.roseMemory?.cards || []) {
    if (card?.src && !isSafeMediaUrl(card.src)) errors.push("Invalid keepsake card image URL.");
  }
  if (c.gift?.unlockDate && !/^\d{4}-\d{2}-\d{2}$/.test(c.gift.unlockDate)) {
    errors.push("Gift unlock date must be YYYY-MM-DD (or empty).");
  }
  if (cfg.audio?.voiceNote?.url && !isSafeMediaUrl(cfg.audio.voiceNote.url)) {
    errors.push("Invalid voice note audio URL.");
  }
  for (const [k, t] of Object.entries(cfg.audio?.tracks || {})) {
    if (t?.url && !isSafeMediaUrl(t.url)) errors.push(`Invalid audio URL for track "${k}".`);
  }

  return { ok: errors.length === 0, errors };
}
