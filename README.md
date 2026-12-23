# Reusable Celebration Website Template + Admin Panel

A floral, interactive single-page celebration website you can fully customize from a password-protected **`/admin`** page — **no coding required**.

Everything (text, photos, voice note, background music, section order, visibility, colors, and fonts) lives in **Vercel Blob** as a versioned JSON config. Changes save to a **draft** first, show up in a **live split preview**, and go public only when you click **Publish live**.

---

## Quick Overview

- **Public website:** `/` (anyone with the link can view it; marked `noindex, nofollow` for privacy)
- **Admin panel:** `/admin` (password-protected)
- **Draft preview:** `/?preview=draft` (only works while signed in to `/admin`)
- **Hosting:** **Vercel Hobby (free plan)** — Serverless Functions + **Vercel Blob**
- **Framework:** Plain HTML, CSS, and JavaScript (no build step)

---

## 1. Prerequisites

- [Node.js](https://nodejs.org/) **18 or newer** (`node --version`)
- A free [Vercel](https://vercel.com/) account (to deploy online)

---

## 2. Install Dependencies

```bash
npm install
```

---

## 3. Create Your Admin Password & Secret Key

Run the helper script with a **strong password** (at least 12 characters, with uppercase, lowercase, a number, and a symbol):

```bash
node scripts/hash-password.mjs "YourRealStrong!Pass2026"
```

It prints two environment variables:

```text
ADMIN_PASSWORD_HASH=scrypt:...
SESSION_SECRET=... (64 hex chars = 32 random bytes)
```

> **Important:** Never commit these to GitHub or paste them into frontend files.

---

## 4. Deploy to Vercel (Free Hobby Plan)

1. Push your code to **GitHub** (double-check `.env` is **not** committed).
2. Go to [vercel.com/new](https://vercel.com/new) and import your repository (`Birthday-Website`).
3. Leave **Framework Preset** as **Other**, **Build Command** blank, and **Output Directory** blank (reads [vercel.json](vercel.json) automatically).
4. Click **Deploy** once to create the project.
5. Attach **Vercel Blob** (free 1 GB storage, 10 GB transfer/mo):
   - Open your project in Vercel → **Storage → Create Database → Blob** → name it (e.g. `birthday-blob`) → **Connect to Project**.
   - Vercel automatically adds `BLOB_READ_WRITE_TOKEN` to your environment variables.
6. Go to **Settings → Environment Variables** and add **both** values from Step 3:
   - `ADMIN_PASSWORD_HASH` = `scrypt:...`
   - `SESSION_SECRET` = *(the 64-character hex string)*
7. Go to **Deployments** → click **⋯ → Redeploy** so the functions pick up the new environment variables.
8. Visit **`https://YOUR-PROJECT.vercel.app/admin`** and sign in!

---

## 5. Run Locally (Optional)

The admin panel needs Vercel Functions + Blob, so use **`npx vercel dev`**:

1. Link your project once: `npx vercel link`
2. Pull your Blob token & env vars: `npx vercel env pull .env.local` *(or add `ADMIN_PASSWORD_HASH` and `SESSION_SECRET` to `.env`)*
3. Run: `npx vercel dev`

> **Note:** `npm start` (`node server.js`) is kept only as a **static fallback** to preview the public template without `/admin`.

---

## 6. Using the Admin Panel

- **Edit content:** All 19 sections are editable in plain English, auto-saved to your draft.
- **Photos:** Automatically compressed in the browser (max `1600px`, WebP/JPEG; server cap **4 MB**).
- **Audio (Voice Note & Section Music):** Raw-binary upload capped at **4.2 MB** (safely under Vercel's **4.5 MB** function request limit; 128 kbps MP3 works great).
- **Sections Order:** Drag rows (`⋮⋮`) or use **↑ / ↓** on phones, **Hide / Show** toggles, pinned Opening Gift Gate switch, editable dock chapter labels.
- **Theme & Fonts:** Presets (**Pink Floral**, **Soft Lavender**, **Warm Peach**, **Sage Meadow**), 14 colour pickers, heading/body/handwriting fonts, and **Reset to default pink floral theme**.
- **Preview & Publish:** Split **Phone / Desktop** draft preview with **Jump to section**, preview confirmation checkbox required before **Publish live**, **Discard draft**, **ZIP/JSON Backup & Restore**, and **Danger Zone → Clear all content & media** (type `CLEAR`).

---

## 7. Security Summary

- Password verified server-side with `scrypt` + timing-safe compare.
- `SESSION_SECRET` must be at least **32 random bytes**.
- Signed `HttpOnly`, `SameSite=Strict`, `Secure` (HTTPS) session cookie with **immediate logout invalidation** (`sessionVersion` in Vercel Blob).
- Per-IP login rate limiting (**5 failed attempts → 15-minute lockout**).
- State JSON blobs (`published`, `draft`, `meta`, `auth`, `media-index`) use opaque HMAC-derived paths so URLs can never be guessed.
- Draft-only media files require an active admin session to view via `/api/media/:id`.
- MIME allowlist + magic-byte file verification on uploads.
- `noindex, nofollow` in both HTML `<meta>` and HTTP `X-Robots-Tag` headers.
