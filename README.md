# Reusable Celebration Website Template + Admin Panel

A floral, interactive single-page celebration website you can fully customize from a password-protected **`/admin`** page — **no coding required**.

Everything (text, photos, voice note, background music, section order, visibility, colors, and fonts) lives in **Netlify Blobs** as a versioned JSON config. Changes save to a **draft** first, show up in a **live split preview**, and go public only when you click **Publish live**.

---

## Quick Overview

- **Public website:** `/` (anyone with the link can view it; marked `noindex, nofollow` for privacy)
- **Admin panel:** `/admin` (password-protected)
- **Draft preview:** `/?preview=draft` (only works while signed in to `/admin`)
- **Hosting:** Netlify free plan (**Netlify Functions + Netlify Blobs**)
- **Framework:** Plain HTML, CSS, and JavaScript (no build step)

---

## 1. Prerequisites

- [Node.js](https://nodejs.org/) **18 or newer** (`node --version`)
- A free [Netlify](https://www.netlify.com/) account (to deploy online)

---

## 2. Install Dependencies

In this project folder, run:

```bash
npm install
```

---

## 3. Create Your Admin Password & Secret Key

Run the helper script with a **strong password** (at least 12 characters, with uppercase, lowercase, a number, and a symbol):

```bash
node scripts/hash-password.mjs "YourStrong!Pass2026"
```

It prints two environment variables:

```text
ADMIN_PASSWORD_HASH=scrypt:...
SESSION_SECRET=... (64 hex chars = 32 random bytes)
```

> **Important:** Keep these secret! Never commit them to GitHub or paste them into frontend files.

---

## 4. Run Locally (with Admin Panel)

The admin panel needs **Netlify Functions + Blobs**, so run it with **`npx netlify dev`**:

1. Create a `.env` file in the project root (already ignored by `.gitignore`) with the two values from Step 3:

   ```env
   ADMIN_PASSWORD_HASH=scrypt:your_generated_hash_here
   SESSION_SECRET=your_64_char_hex_secret_here
   ```

2. Start the local Netlify server:

   ```bash
   npx netlify dev
   ```

3. Open:
   - Public site: `http://localhost:8888`
   - Admin panel: `http://localhost:8888/admin`

> **Note:** `npm start` (`node server.js`) is kept only as a **static fallback** to preview the public template without the backend. `/admin` login, saving, uploads, and publishing require `npx netlify dev` (locally) or Netlify (deployed).

---

## 5. Deploy to Netlify (Free Plan)

1. Push this repository to **GitHub** (double-check that `.env` and `screenshots/` are **not** committed).
2. In Netlify, click **Add new site → Import an existing project** and select your repo.
3. Build settings (auto-detected from `netlify.toml`):
   - **Build command:** *(leave blank)*
   - **Publish directory:** `.`
   - **Functions directory:** `netlify/functions`
4. Before or right after deploying, go to **Site settings → Environment variables** and add:
   - `ADMIN_PASSWORD_HASH` = *(from Step 3)*
   - `SESSION_SECRET` = *(from Step 3)*
5. Trigger a **redeploy** so the functions pick up the new environment variables.
6. Visit `https://your-site.netlify.app/admin` and sign in!

---

## 6. Using the Admin Panel

### Edit Content
- Edit every section in plain English: **General & Gate**, **Hero**, **Cake**, **Gallery**, **Keepsake Cards**, **Story Timeline**, **Reasons** (add/remove any number — layouts rotate and `{count}` updates automatically), **Wishing Sky**, **Memory Capsule**, **Unsaid Lines**, **Milestone Counter**, **Voice Note**, **Section Music**, **3D Letter**, **Scratch Card**, **Secret Hold**, **Live Age Capsule**, **Date-Locked Gift** (requires exact unlock date), and **Finale**.
- Edits **auto-save to your draft** (or click **Save draft**). Visitors only see the live published version.

### Media Uploads & Size Limits
- **Photos (Hero, Gallery, Keepsakes):** Automatically compressed in your browser (max `1600px`, WebP/JPEG) before upload. Server limit: **4 MB**.
- **Audio (Voice Note & Section Music):** Uploaded directly as raw binary. Limit: **4.5 MB** per file (MP3, M4A, OGG, WAV, or AAC). If a file is larger, `/admin` tells you the exact size and asks you to compress it (a **128 kbps MP3** works great).
- Leaving a photo or audio slot empty shows a clean placeholder or plays the soft built-in chime — no broken images or failed requests.

### Reorder & Hide Sections
- Open **Sections Order**: drag rows (`⋮⋮`) or use **↑ / ↓** buttons on phones, click **Hide / Show**, and edit the floating dock chapter labels.
- The **Opening Gift Gate** always stays first with its own on/off switch.
- Dock numbering (`01`, `02`, …) and hidden easter-egg counts update automatically.

### Theme & Fonts
- Open **Theme & Fonts** to pick a quick preset (**Pink Floral**, **Soft Lavender**, **Warm Peach**, **Sage Meadow**), tweak individual colours, or pick separate **Heading**, **Body**, and **Handwriting** fonts.
- Click **Reset to default pink floral theme** at any time.

### Live Preview & Publish
- Click **Preview** in the top bar to open your draft beside the editor with **Phone (390px) / Desktop** toggles and a **Jump to section** menu.
- In **Publish & Backup**, check the **preview confirmation box**, then click **Publish live** — your site updates immediately with **no redeploy needed**.
- Use **Discard draft** to undo all unpublished edits.

### Backup & Reusing for the Next Person
1. Go to **Publish & Backup → Export full backup (ZIP)** (saves text + all uploaded photos/audio) or **Export text only (JSON)**.
2. To start fresh for someone new, scroll to the **Danger Zone**, type `CLEAR`, and click **Clear all content & media**. This resets both draft and live site and deletes all uploaded files.
3. To restore an old version later, click **Import backup (ZIP or JSON)** — media files are re-uploaded automatically and links are updated inside your draft.

---

## 7. Security Summary

- Password verified server-side with `scrypt` + timing-safe compare.
- `SESSION_SECRET` must be at least **32 random bytes** (server refuses login otherwise).
- Signed `HttpOnly`, `SameSite=Strict`, `Secure` (on HTTPS) session cookie with **immediate invalidation on logout** (`sessionVersion` stored in Netlify Blobs).
- Login rate limiting: **5 failed attempts → 15-minute lockout** per IP.
- Every draft read, write, upload, delete, publish, discard, and clear route checks the admin session.
- Draft-only media files require an active admin session to view.
- Strict MIME allowlist + magic-byte file verification on uploads.
- Safe text rendering (`textContent` / escaped HTML) to prevent script injection.
- `noindex, nofollow` set in both HTML `<meta>` and HTTP `X-Robots-Tag` headers.

---

## 8. Useful Files

| Path | Purpose |
| --- | --- |
| `index.html` | Public celebration website |
| `public/js/renderer.js` | Loads published (or draft preview) JSON, applies theme, section order, and content |
| `public/css/theme.css` | Semantic theme variable overrides for `/admin` customization |
| `public/data/default-content.json` | Blank starter template (placeholder text, no photos or audio) |
| `admin/` | Password-protected admin panel UI + vendored `fflate.min.js` ZIP helper |
| `netlify/functions/` | Backend API for auth, drafts, publishing, clearing, and media storage |
| `scripts/hash-password.mjs` | Generates `ADMIN_PASSWORD_HASH` and `SESSION_SECRET` |
| `server.js` | Static-only local fallback server |
| `PROJECT_OVERVIEW.md` | Deep technical notes on the original template structure |
