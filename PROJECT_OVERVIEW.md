# Project Detailed Overview

A complete technical reference for this repository so future customization, debugging, or reuse is straightforward.

---

## 1. Project Identity & Purpose

- **What it is:** A single-file, interactive, floral-themed celebration SPA ([`index.html`](index.html)) sanitized into a reusable template (`reusable-celebration-template` v`1.0.0` in [`package.json`](package.json)).
- **Original origin:** Originally built as a personalized 22nd birthday site, then converted into a placeholder template with personal media, names, dates, and auth secrets stripped out (see [`README.md`](README.md)). Some remnants remain — listed in **Section 9**.
- **How it runs:** Zero build step, zero frontend frameworks, zero bundler. Open `index.html` directly, run `npm start`, or launch via [`run.bat`](run.bat).
- **External dependencies (runtime):** Only Google Fonts (`Inter`, `Caveat`, `Dancing Script`, `Cormorant Garamond`, `Playfair Display`) and inline SVG (`http://www.w3.org/2000/svg`). There are **0 base64 embedded images**.

---

## 2. Directory & File Inventory

| Path | Size / Count | Purpose |
| --- | --- | --- |
| [`index.html`](index.html) | 725,601 bytes (17,646 lines) | Entire app: critical auth CSS, main stylesheet, SVG sprite, DOM, and JS |
| [`server.js`](server.js) | 15 lines | Minimal Express static server serving `__dirname` on `process.env.PORT \|\| 3000` |
| [`package.json`](package.json) | 21 lines | Node `>=18.0.0`, scripts (`start`, `dev`, `test:gate`, `test:qa`), Express deps |
| [`run.bat`](run.bat) | 53 lines | Windows launcher: tries Node (`npm install` + `server.js`), else Python `http.server 3000`, else opens `index.html` |
| [`netlify.toml`](netlify.toml) | 16 lines | Registers Netlify Edge Function `auth` on `/*`; sets `private, no-cache, no-store, must-revalidate` + `nosniff` on `/photos/*` and `/audio/*` |
| [`netlify/edge-functions/auth.ts`](netlify/edge-functions/auth.ts) | 6 lines | Stub handler returning `200` with header `x-template: generic` |
| [`README.md`](README.md) | 21 lines | Basic run + `PERSONALISE` customization instructions |
| [`_baseline.html`](_baseline.html) | 5 lines | Empty 40,000px-tall dark HTML page used as a scroll/paint performance baseline |
| [`.gitignore`](.gitignore) | 15 lines | Ignores `node_modules/`, `__pycache__/`, `scripts/__pycache__/`, `_qa-*.html`, `screenshots/`, `.env` |
| `assets/` (`assets/audio`, `assets/photos`) | 0 files | Empty media placeholder folders |
| `audio/` | 0 files | Empty folder (referenced by `MUSIC_MGR` fallback paths and `netlify.toml`) |
| `photos/` | 0 files | Empty folder (protected by `netlify.toml` headers) |
| `docs/` | 0 files | Empty folder (referenced by legacy [`scripts/qa_test.py`](scripts/qa_test.py) expecting `docs/TEST-PLAN.md`) |
| `archive/older-drafts/.vscode/settings.json` | 1 file (3 bytes) | Contains only `{}` |
| `scripts/` | 45 `.py` files | QA suites, Playwright screenshot scripts, perf profilers, password-gate injector (details in **Section 8**) |

### `package.json` Scripts & Dependencies

- **Scripts:**
  - `start` / `dev` → `node server.js`
  - `test:gate` → `python scripts/test_password_gate.py`
  - `test:qa` → `python scripts/qa_index.py`
- **Dependencies:** `express` (`^4.19.2`), `express-session` (`^1.18.0`), `express-rate-limit` (`^7.3.1`).
  - Note: `server.js` currently **only uses `express`**; `express-session` and `express-rate-limit` are declared for future server-side auth.

---

## 3. High-Level Architecture of `index.html`

| Line Range | Block | Details |
| --- | --- | --- |
| L1–L14 | `<head>` metadata | Viewport (`viewport-fit=cover`), `theme-color: #FFF8F6`, `color-scheme: light`, inline SVG favicon, Google Fonts |
| L15–L19 | `<script id="authPrecheck">` | Immediately adds `is-unlocked` to `<html>` (prevents FOUC while bypassing auth) |
| L20–L600 | `<style id="authCriticalStyles">` | FOUC suppression & styling for the password gate overlay |
| L609–L10822 | Main `<style>` | ~10,214 lines of layered CSS with **185 `:root` variable definitions** and 53+ numbered sections |
| L10824 | `<body class="locked">` | Starts with `locked` class; unlocked immediately by `#authPrecheck` & `initPasswordGate()` |
| L10825–L11202 | SVG Sprite | 16 hidden botanical `<symbol>` assets reused via `<use href="#i-...">` |
| L11202–L11257 | Persistent ambient layers | `.bg`, `.garden-sunbeams`, `.stars`, `.leak`, `.vig`, `.grain`, `#meadow` (far/mid/near depth tiers + `#bokeh` + corner `.frame`), `#garden`, `<canvas id="fx">`, `#progress`, `#eggHud` |
| L11263–L11445 | Overlays before `<main>` | `#pwdGate` (hidden/bypassed), `#btnRelock` (hidden), `#gate` (gift-box opening overlay) |
| L11446–L13056 | `<main id="exp">` | Main scrollable experience (16 `<section>` elements + `#reasons` container) |
| L13058–L13082 | Fixed chrome | `.dock` (`#musicBtn` + `#chaptersBtn`), `#sheet` jump-to-moment dialog, `#toast`, `#fatal` |
| L13083–L17644 | Main `<script>` | Single strict-mode IIFE containing config, helpers, canvas/DOM FX, every section module, `MUSIC_MGR`, navigation, `replay()`, `initGift()`, `initPasswordGate()`, and `boot()` |

### Inline SVG Botanical Sprite Symbols (`L10838`–`L11180`)

`#i-rose`, `#i-lily`, `#i-blossom`, `#i-daisy`, `#i-leaf`, `#i-spray`, `#i-lav`, `#i-bud`, `#i-stem`, `#i-peony`, `#i-poppy`, `#i-gyps`, `#i-branch`, `#i-petal`, `#i-tulip`, `#i-fern`

---

## 4. Styling & Design System (`<style>`)

The stylesheet evolved iteratively in layers (later sections override earlier ones), which explains its size:

1. **Sections 1–24 (`L610`–`L1416`):** Initial dark monochrome foundation (`--bg0: #080808`), layout, glassmorphism/liquid-glass/neumorphism materials, all base section layouts, 22 unique reason scene layouts (`l01`–`l22`), 10 particle motion styles, easter eggs, responsive rules.
2. **Sections 25–28+ (`L1417+`):** "Pookie Floral Night Garden" reskin — deep night/plum palette (`--night0: #08070B`, `--rose`, `--blush`, `--lilac`, `--champ`, `--sage`), `Cormorant Garamond` serif font, layered botanical background.
3. **Middle–Late Sections (`~L6630`–`L6770`):** Transition to the current **light pink/white floral theme** (soft rose/blush/champagne bokeh, corner frames, warm rose-brown SVG shadows, light-theme `prefers-reduced-motion` and a11y rules).
4. **Sections 50–53 (`L6791`–`L6971`):** Performance passes — reducing animated layers, minimizing `backdrop-filter: blur()`, removing filters on animated elements, compositor isolation for fixed backgrounds, pausing off-screen ambient animations.
5. **Dedicated Feature Upgrades (`L6972`–`L10822`):**
   - `22 Reasons` readability, 5 storybook chapter variants, sticky story bar, climax card (`L6972`–`L7673`)
   - Realistic 3D envelope & luxury stationery letter (`L7674`–`L8443`)
   - Floating music pill (`L8443`–`L8452`)
   - `#roseMemory` keepsake section (`L8453`–`L8993`)
   - `#unsaid` dreamy flower garden (`L8994`–`L9924`)
   - `#gift` locked/revealed gift box & handwritten promise (`L9925`–`L10822`)

### Responsive & Accessibility Media Queries

- Breakpoints: `max-width: 359px`, `380px`, `440px`, `480px`, `600px`, `640px`, and `min-width: 600px`
- Capabilities & preferences: `(hover: hover)`, `(hover: hover) and (pointer: fine)`, `(prefers-contrast: more)`, `(prefers-reduced-motion: reduce)`

---

## 5. Complete Section-by-Section Flow (`<main id="exp">`)

Before scrolling `<main>`, visitors see the **Gift Gate** (`#gate`, `L11398`) — a bobbing wrapped gift box with floral frame and name reveal leading into `#hero`.

| # | ID & Line Range | Dock Chapter? | What It Does |
| --- | --- | --- | --- |
| 0 | `#pwdGate` (`L11263`) | — | Password gate modal (currently bypassed & hidden) |
| 0b | `#gate` (`L11398`) | — | Interactive gift-box opening intro overlay |
| 1 | `#hero` (`L11449`–`L11641`) | `01` | Greeting, animated title, optional hero photo card (`heroPhoto`), floating age orb (`age`), parallax + tap effects |
| 2 | `#cake` (`L11642`–`L11664`) | `02` | Interactive birthday cake with candles to tap/blow out and confetti burst |
| 3 | `#gallery` (`L11665`–`L11720`) | `03` | Polaroid/glass horizontal photo rail with dots, prev/next controls, washi-tape notes, tilt effect, and full `#galleryLightbox` |
| 4 | `#roseMemory` (`L11721`–`L11744`) | **No** | Rose & glowing heart keepsake stage with dedicated bokeh, butterflies, and petals |
| 5 | `#story` (`L11745`–`L11754`) | `04` | Scrapbook timeline (`#timeline`) built from `memories` (includes hidden egg `data-egg="4"`) |
| 6 | `#reasons` (`L11758`–`L11784`) | `05` | **Note:** a `<div>`, not a `<section>`. Contains `#reasonsIntro`, 22 dynamically generated scenes (`buildScenes()` from `reasons`), and `#reasonsClimaxCard` modal |
| 7 | `#sky` (`L11786`–`L11955`) | `06` | Wishing sky with moon, parallax stars, wish orb, shooting stars, tap bursts, wish card & milestone message |
| 8 | `#capsule` (`L11956`–`L11970`) | `07` | Random memory vault drawer/card (`#capCard`, `#capBtn`) |
| 9 | `#unsaid` (`L11971`–`L12152`) | `08` | Slow, quiet centered memory pause cycling through `unsaid` / `unsaidNotes` with touch canvas & heart particles |
| 10 | `#counter` (`L12153`–`L12191`) | `09` | Elapsed milestone counter (`cY`, `cMo`, `cD`, `cH`, `cM`, `cS`) parsed from `friendshipStartDate` |
| 11 | `#voice` (`L12192`–`L12437`) | `10` | Voice note player with spinning disc, waveform bars, play/scrub controls; falls back to sealed placeholder card if `voiceMessage` is empty or fails to load within 3.5s |
| 12 | `#letter` (`L12438`–`L12580`) | `11` | 3D envelope with wax seal (`#waxSeal`), burst flora, and stationery letter populated from `letter` |
| 13 | `#scratch` (`L12581`–`L12598`) | `12` | Canvas foil scratch card (`#scratchCanvas`) revealing a prize/message (degrades gracefully if canvas unavailable) |
| 14 | `#secret` (`L12599`–`L12677`) | `13` | Press-and-hold (1.4s) progress ring button revealing `secretMessage` |
| 15 | `#countdown` (`L12678`–`L12848`) | `14` | Live age time capsule (`ageY`, `ageMo`, `ageD`, etc.) parsed from `templateBirthDate`; controlled by `PREVIEW_MODE` & `birthdayDate` |
| 16 | `#gift` (`L12849`–`L13024`) | **No** | Date-locked gift box (`#dobDay`, `#dobMonth`, `#dobYear`) opening into a revealed handwritten promise letter |
| 17 | `#finale` (`L13025`–`L13056`) | `15` | Closing message sequence, fireworks loop, butterfly, and `#btnReplay` (`replay()`) |

**Easter eggs:** 5 hidden smiley buttons (`.egg`) tracked in `#eggHud` via `initEggs()` and reset by `replay()`.

---

## 6. Customization Config (`PERSONALISE`, `L13088`–`L13205`)

All user-editable data sits at the top of the `<script>` inside `index.html`:

- **Identity & dates:**
  - `birthdayGirl` (`"Your Name"`)
  - `age` (`25`)
  - `heroPhoto` (`""`)
  - `templateBirthDate` (`""`)
  - `friendshipStartDate` (`""`)
  - `birthdayDate` (`""`)
  - `PREVIEW_MODE` (`true`)
- **Media:**
  - `voiceMessage` (`""`)
  - `birthdayMusic` (`""`)
  - `defaultSong` (`"Add Your Music Title"`)
  - `musicTracks`: `{ welcome, reasons, letter, finale_placeholder_1, finale_placeholder_2 }` (all `""`)
- **Content arrays/objects:**
  - `photos`: array of `{ src, fallback, title, caption, note, focal, alt }` (3 placeholders)
  - `photoNotes`: array of sticky-note strings (3 placeholders)
  - `memories`: array of `{ title, text, note, date }` (3 placeholders)
  - `wishes`: array of 5 wish strings
  - `unsaid` & `unsaidNotes`: parallel arrays of 5 strings each
  - `letter`: `{ dear, body: string[], sig, note }`
  - `giftReveal`: `{ title, sub }`
  - `secretMessage`: string
  - `reasons`: **22 objects** `{ g, t, x, tag, a, l, mo, s, c }` (glyph/number, title, body, tag, accent hex, layout `l01`–`l22`, motion style, particle shape, particle count)

---

## 7. JavaScript Subsystems (`L13083`–`L17644`)

`boot()` (`L17584`–`L17621`) wraps initialization in `try/catch` (shows `#fatal` on error) and initializes every subsystem in order:

- **Helpers (`L13207`–`L13291`):** `$`, `$$`, `el`, `rand`, `clamp`, `pad2`, `buzz` (haptic vibrate), `esc`, `toast`, `letters`, `onTap`, `watch`/`unwatch` (`IntersectionObserver` wrappers).
- **Canvas FX (`FX`, `L13292`–`L13384`):** Single bounded canvas (`#fx`, capped at 600 particles) handling `burst`, `firework`, and `confettiAt`.
- **Ambient Garden (`GARDEN`, `BOKEH`, `initFlora`, `L13385`–`L13580`):** Fireflies, drifting petals, SVG butterflies, ~18 bokeh circles, and swaying corner botanicals.
- **Reveal Engine (`L13581`–`L13591`):** One-shot fade + rise via `IntersectionObserver`.
- **22 Reason Scenes (`buildScenes`, `L13592`–`L13859`):** Dynamically generates the 22 scene DOM nodes and sticky chapter bar inside `#reasons`.
- **Music Manager (`MUSIC_MGR`, `L16248`–`L16773`):**
  - Dual-slot audio crossfading (`slotA`/`slotB`), section-aware switching (`SECTION_MAP`), ducking (`duck()`/`unduck()` for `#voice`), tab visibility pause/resume.
  - Falls back to a **Web Audio API synthesizer** (`NOTES` + `MOTIFS`) when audio files aren't configured or fail to load.
  - Resolution order: `musicTracks[key]` → `birthdayMusic` → hardcoded `TRACKS[key].paths`.
- **Scroll Progress & Dock (`L16781`–`L16931`):** Thin glowing top bar (`#progressBar`), `CHAPTERS` sheet, and full `replay()` state reset.
- **Gift Unlock (`initGift`, `L16951`–`L17203`):** Pastes/validates DOB inputs, spawns particle burst, opens lid, fades to revealed letter sequence.
- **Password Gate (`initPasswordGate`, `L17204`–`L17583`):** Contains pure-JS `calcSha256()`, particle spawners, and envelope unlock animation — **currently bypassed by an early `return;` at `L17283`**.

### `sessionStorage` Keys Used

| Key | Module | Purpose |
| --- | --- | --- |
| `template-music` | `MUSIC_MGR` / legacy helpers | Persists mute/play preference (`"1"` / `"0"`) |
| `template-finale-song` | `MUSIC_MGR` | Stored finale song choice (read into unused `storedF`) |
| `template_bday_auth` | `initPasswordGate` | Would hold `"verified_2026"` when auth is enabled |
| `template_auth_token` | `initPasswordGate` | Would hold `AUTH_TOKEN_VAL` (`"template_passcode_placeholder"`) |

*(No `localStorage` usage; everything uses `sessionStorage`.)*

---

## 8. Python Automation & QA Scripts (`scripts/`, 45 files)

41 of 45 scripts use **Playwright**. The 4 without Playwright are `_bake_shadows.py`, `apply_password_gate.py`, `check_music_tests.py`, and `check_music_tests_full.py`.

- **Core QA suites:**
  - [`scripts/qa_index.py`](scripts/qa_index.py) (45 KB, `npm run test:qa`) — structure, interactions, mobile, robustness, performance.
  - [`scripts/qa_test.py`](scripts/qa_test.py) (40 KB) — legacy suite targeting `Chakor-Birthday.html` and `docs/TEST-PLAN.md`.
  - [`scripts/qa_acceptance.py`](scripts/qa_acceptance.py) — end-to-end touch gestures at `360px`, `390px`, `430px`.
  - [`scripts/test_password_gate.py`](scripts/test_password_gate.py) (`npm run test:gate`) — Playwright tests for the password gate.
- **Section verification & tests:**
  - `verify_all_sections.py`, `verify_hero.py`, `verify_countdown.py`, `verify_unsaid.py`, `verify_music_system.py`, `verify_panditayin_integration.py`
  - `test_gallery_upgrade.py`, `test_gift_section.py`, `test_voice_section.py`, `test_unsaid_qa.py`, `test_music_draft.py`, `test_body_bg.py`, `test_layers.py`, `test_orb.py`
  - `gate_debug.py`, `check_inner.py`, `check_music_tests.py`, `check_music_tests_full.py`, `_run_smoke.py`, `_verify_v3.py`, `_egg_debug.py`
- **Visual / screenshot captures:**
  - `capture_floral_qa.py`, `capture_music_qa.py`, `mobile_shots.py`, `shots_garden.py`, `shots_small.py`, `shots_v3.py`, `_shots_jpg.py`, `_colour_audit.py`
- **Performance profilers (bisection scripts):**
  - `_profile.py`, `_perf_bg.py`, `_perf_blur.py`, `_perf_iso.py`, `_perf_meadow.py`, `_perf_paint.py`, `_perf_promo.py`, `_perf_throttle.py` (4× CPU throttle), `_perf_tier.py`, `_perf_v3.py`
- **Patching / utility scripts:**
  - `apply_password_gate.py` (39 KB) — script that originally injected the password gate into `index.html`.
  - `_bake_shadows.py` — bakes warm rose-brown shadows directly into SVG sprite symbols.

---

## 9. Known Bugs, Remnants & Gotchas for Future Projects

These are the exact items to fix or decide on before reusing or deploying this codebase:

1. **Auth is completely bypassed / stubbed across all layers:**
   - `#authPrecheck` (`L15`–`L19`) unconditionally adds `is-unlocked`.
   - `initPasswordGate()` (`L17274`–`L17283`) returns early, leaving `L17284`–`L17526` dead code.
   - `netlify/edge-functions/auth.ts` returns a stub `200`.
   - `server.js` serves static files directly without using `express-session` or `express-rate-limit`.
   - `npm run test:gate` will fail against the current unlocked template.
2. **Gift unlock accepts any valid date:** In `tryUnlock()` (`L17089`), validation is `d > 0 && d <= 31 && m > 0 && m <= 12 && y >= 1900`. Replace this with your target date check.
3. **Two bugs in `MUSIC_MGR`:**
   - `MOTIFS.emotionalPiano` references `"Bb3"` (`L16362`), which does not exist in `NOTES` (`L16328`–`L16332`) — that note won't sound in synth fallback.
   - `TRACKS.finale_placeholder_1.motif` is `"placeholderOne"` (`L16290`), but `MOTIFS` defines `"teraYaar"` instead (no `"placeholderOne"` key).
4. **Incomplete template sanitization (legacy copy/paths still present):**
   - Dock HTML (`L13062`) and `MUSIC_MGR.TRACKS.welcome` still show `"Ve Haaniyaan"` and hardcoded `audio/*.mp3` / `assets/audio/*.mp3` paths (which trigger failed requests when files aren't added and fall through to synth).
   - Hardcoded `"22 Reasons"` copy in `#reasonsIntro` and `CHAPTERS`, and `"The Gift Is My Time"` in `#gift` / `TRACKS.letter`.
   - `scripts/qa_test.py` still targets `Chakor-Birthday.html` & `docs/TEST-PLAN.md`, and `verify_panditayin_integration.py` targets an older voice-note integration.
5. **Missing chapters in the floating dock:** `CHAPTERS` (`L16816`–`L16832`) has 15 entries and omits `#roseMemory` and `#gift`.
6. **CSS layering debt:** With ~10.2K lines of stacked overrides across multiple redesigns, editing early CSS sections often has no effect because later sections override them. For a new project, extract the final active rules into a clean theme stylesheet rather than adding another override block at the bottom.
7. **Media folder mismatch:** `README.md` examples use `assets/voice-note.mp3` and `assets/birthday-music.mp3`, `PERSONALISE.musicTracks` comments use `audio/...`, and `netlify.toml` adds private headers to `/photos/*` and `/audio/*` (not `/assets/*`). Standardize on one folder convention when adding real media.

---

## 10. Quick Checklist for Reusing This Template

1. Update `<title>`, `<meta name="description">`, and the `PERSONALISE` block in `index.html`.
2. Decide on one media directory (e.g., `audio/` + `photos/` or `assets/`) and align `netlify.toml`, `MUSIC_MGR.TRACKS`, and `PERSONALISE`.
3. Fix the `Bb3` and `placeholderOne` bugs in `MUSIC_MGR` and update the default dock track title (`#musTitle` / `#musSub`).
4. Replace the open date check in `tryUnlock()` (`#gift`) if you want a real unlock date.
5. Add `#roseMemory` and `#gift` to `CHAPTERS` if you want them reachable from the floating dock.
6. Either implement real auth (server-side in `server.js` or Netlify Edge Function `auth.ts`) or remove unused auth deps (`express-session`, `express-rate-limit`) and dead password-gate code.
7. Update or archive legacy scripts (`qa_test.py`, `verify_panditayin_integration.py`, `test_password_gate.py`) to match your final template configuration.
