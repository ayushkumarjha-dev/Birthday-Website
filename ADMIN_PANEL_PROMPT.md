# Task: Build an admin panel for this birthday website

## Your role and goal
You are a senior full-stack developer working in this existing repository. Turn the birthday website into a reusable, photo-free template that I can fully customise from a password-protected `/admin` page, without editing code.

## Phase 1: Understand the codebase (no code changes)
1. Read `PROJECT_OVERVIEW.md`, then read the real files: `index.html` (about 17,600 lines, read it all in chunks), `server.js`, `netlify.toml`, `netlify/edge-functions/auth.ts`, `package.json` and `README.md`.
2. The overview may be wrong or out of date. Where it differs from the code, trust the code and tell me.
3. List every piece of text, image, audio, date, colour, font and count in the site, including hardcoded ones outside `PERSONALISE`.
4. Give me an implementation plan: data schema, file structure, risks and build order. **Stop and wait for my approval.**

## My decisions
- One admin (me), one website. For the next person I overwrite it.
- Hosting: Netlify free plan, using Netlify Functions and Netlify Blobs. Check their current limits before designing.
- Anyone with the link can view the website. Only `/admin` and the write APIs need a password.
- Full control: add, edit, delete, show, hide and reorder.
- Live preview beside the editor, then a Publish button.
- I can change colours and fonts myself.

## Admin panel features
**Sections**
- Drag to reorder, plus up/down buttons for phones. Show/hide each section.
- Covers: hero, cake, gallery, roseMemory, story, reasons, sky, capsule, unsaid, counter, voice, letter, scratch, secret, countdown, gift, finale. The opening gift gate stays first, with its own on/off switch.
- The dock chapter list and its numbering must be generated from this list.

**Content: everything visible must be editable**
- Names, age, birth date, friendship start date, birthday date, preview mode.
- Every heading, subtitle, button label, message, page title and meta description.
- Photos (hero and gallery): upload, replace, delete, reorder, with title, caption, note, alt text and focal point.
- Timeline: add, edit, delete and reorder entries (title, text, note, date).
- Reasons: any number, not fixed at 22. Reuse the 22 layouts in rotation. Counts in the text ("22 Reasons") must update automatically.
- Wishes, unsaid lines with their notes, sticky notes, letter paragraphs, scratch-card message, secret message, gift reveal and unlock date, finale messages.
- Audio: voice note and music per section. Upload, preview, replace, delete, and edit the track title.

**Appearance**
- Colour pickers for the main theme colours and a font selector (separate heading, body and handwriting fonts).
- A "Reset to default pink floral theme" button.
- The CSS has many stacked overrides. First find which rules actually apply, then move colours and fonts into theme variables. The default look must stay the same.

**Workflow**
- Edits save to a draft. The preview shows the draft, with mobile and desktop widths and a "jump to section" control.
- Publish copies the draft to the live site without a new deploy. Also offer "Discard draft".
- "Clear all content" returns to the blank template, with a confirmation step. It also deletes uploaded files that nothing uses any more.
- Export and import a backup of the content and media.
- The panel must be simple, use plain English and work well on a phone.

## Technical rules
- Keep the site framework-free unless you can justify otherwise in the plan.
- Move all content into one versioned JSON schema. The public page loads only the published version; the preview loads the draft.
- Ship a default JSON with placeholder text and **no photos or audio**. Empty items must hide cleanly or show a neat placeholder, with no broken images or failed requests.
- Compress images in the browser before upload. Netlify Functions limit request size, so check the limit, then either cap audio file size with a clear message or upload in chunks.
- Show a loading state, and a friendly error if content fails to load.

## Security
- Check the password on the server. Keep its hash and the session secret in environment variables, never in frontend code or the repository.
- Use an HttpOnly, Secure, SameSite session cookie, with login rate limiting and logout.
- Every write, upload, delete and draft read must verify the session.
- Validate file type and size on the server. Render my text safely so it cannot inject HTML.
- Add `noindex` to the public site, since it holds personal photos.

## Known problems to check and fix
- The password gate is bypassed. Remove that dead code from the public site and do not reuse it for `/admin`.
- Check the stub edge function registered on `/*` in `netlify.toml`, so it does not block pages or APIs.
- The gift box accepts any valid date. Use the date set in admin.
- `MUSIC_MGR`: note `Bb3` is missing, and motif `placeholderOne` does not exist.
- The dock omits `#roseMemory` and `#gift`.
- Remove leftover hardcoded song names and audio paths, and use one media storage convention.

## Do not break
Animations, easter eggs (including the one inside the timeline), replay, music crossfade and synth fallback, voice-note ducking, reduced-motion support and mobile performance. Check that all of these still work after sections are reordered or hidden.

## Phase 2: Build in small steps
After I approve the plan, work in this order and report after each step:
1. Move content into JSON; the site looks and behaves as before.
2. Login and storage.
3. Content editors and media uploads.
4. Section controls.
5. Live preview and Publish.
6. Theme controls.
7. Testing and documentation.

## Done when
- I can customise the whole site for a new person without touching code.
- You have tested in the browser at 390px and desktop widths: login, editing, uploading, reordering, hiding, publishing and clearing, with no console errors.
- `README.md` explains local setup, environment variables and Netlify deployment for a beginner.

If anything is unclear or not possible on the free plan, ask me before choosing a workaround.
