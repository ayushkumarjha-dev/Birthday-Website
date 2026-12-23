"""Test and capture screenshots for the upgraded 3D voice note section (#voice) in index.html
Run: python scripts/test_voice_section.py
"""
import sys, pathlib, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
SHOT_DIR = ROOT / "screenshots" / "voice_3d_review"
SHOT_DIR.mkdir(parents=True, exist_ok=True)
URL = "file:///" + str(SRC).replace("\\", "/")

def open_gate(page):
    page.evaluate("""() => {
        sessionStorage.setItem('chakor_bday_auth', 'verified_2026');
        sessionStorage.setItem('chakor_auth_token', 'a15d9df190a18ee169c46e67a91d4d3862c2e70e8a1a952e27b55cdec78a133b');
        document.documentElement.classList.add('is-unlocked');
        document.body.classList.remove('locked');
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
        const voice = document.querySelector('#voice');
        if (voice) voice.scrollIntoView({ behavior: 'instant' });
    }""")
    page.wait_for_timeout(800)

with sync_playwright() as pw:
    browser = pw.chromium.launch()

    # 1. Desktop Test (1280x800)
    print("Testing Desktop (1280x800)...")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.goto(URL, wait_until="load")
    open_gate(pg)

    # Check headings
    eyebrow = pg.locator(".voice-eyebrow").inner_text().strip()
    title = pg.locator(".voice-title").inner_text().strip()
    subtitle = pg.locator(".voice-subtitle").inner_text().strip()
    print(f"  Heading: '{eyebrow}' / '{title}' / '{subtitle}'")
    assert "A LITTLE SOMETHING JUST FOR YOU" in eyebrow, f"Eyebrow mismatch: {eyebrow}"
    assert "A little message from me" in title, f"Title mismatch: {title}"
    assert "Some things are better said than typed" in subtitle, f"Subtitle mismatch: {subtitle}"

    # Check 3D vinyl player elements
    assert pg.locator("#vnBox").is_visible(), "vnBox should be visible"
    assert pg.locator("#vnPlay").is_visible(), "vnPlay should be visible"
    assert pg.locator("#vnDisc").is_visible(), "vnDisc should be visible"
    assert pg.locator(".vn-wave-visualizer").is_visible(), "wave visualizer should be visible"
    assert pg.locator("#vnBar").is_visible(), "progress bar should be visible"

    # Check egg 5
    egg5 = pg.locator("#voice .egg[data-egg='5']")
    assert egg5.count() == 1, "Egg 5 must be present in #voice"

    # Capture Desktop Initial Idle View
    pg.screenshot(path=str(SHOT_DIR / "desktop_voice_player_idle.png"))
    print(f"  [SAVED] {SHOT_DIR / 'desktop_voice_player_idle.png'}")

    # Test "Send a little heart ♡" button
    print("  Testing 'Send a little heart ♡'...")
    pg.click("#vnSendHeartBtn", force=True)
    pg.wait_for_timeout(400)
    toast = pg.locator("#vnHeartToast")
    assert toast.is_visible(), "Heart toast should be visible"
    toast_txt = toast.inner_text().strip()
    print(f"  Toast: '{toast_txt}'")
    assert "Just a little reminder that you're appreciated" in toast_txt

    pg.screenshot(path=str(SHOT_DIR / "desktop_voice_heart_burst.png"))
    print(f"  [SAVED] {SHOT_DIR / 'desktop_voice_heart_burst.png'}")

    # Reveal the handwritten note
    pg.evaluate("""() => {
        const note = document.querySelector('#vnLetterNote');
        if (note) note.classList.add('revealed');
    }""")
    pg.wait_for_timeout(600)
    note_txt = pg.locator("#vnLetterNote .vn-note-text").inner_text().strip()
    print(f"  Note text preview: '{note_txt[:60]}...'")
    assert "Things I Hope You Never Forget" in pg.locator("#vnLetterNote").inner_text()
    assert "The world doesn't need you to become someone else" in note_txt
    assert "Chakor" in note_txt

    pg.screenshot(path=str(SHOT_DIR / "desktop_voice_note_revealed.png"))
    print(f"  [SAVED] {SHOT_DIR / 'desktop_voice_note_revealed.png'}")

    ctx.close()

    # 2. Mobile Test (390x844)
    print("\nTesting Mobile (390x844)...")
    m_ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    m_pg = m_ctx.new_page()
    m_pg.goto(URL, wait_until="load")
    open_gate(m_pg)

    assert m_pg.locator("#vnBox").is_visible(), "Mobile: vnBox should be visible"
    assert m_pg.locator("#vnPlay").is_visible(), "Mobile: vnPlay should be visible"
    assert m_pg.locator("#vnDisc").is_visible(), "Mobile: vnDisc should be visible"

    m_pg.screenshot(path=str(SHOT_DIR / "mobile_voice_player_idle.png"))
    print(f"  [SAVED] {SHOT_DIR / 'mobile_voice_player_idle.png'}")

    # Reveal note on mobile
    m_pg.evaluate("""() => {
        const note = document.querySelector('#vnLetterNote');
        if (note) note.classList.add('revealed');
    }""")
    m_pg.wait_for_timeout(500)
    m_pg.screenshot(path=str(SHOT_DIR / "mobile_voice_note_revealed.png"))
    print(f"  [SAVED] {SHOT_DIR / 'mobile_voice_note_revealed.png'}")

    m_ctx.close()

    # 3. QA Compatibility Check (2.31, 2.32, 2.33)
    print("\nVerifying QA Checks 2.31, 2.32, 2.33...")
    qa_ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    qa_pg = qa_ctx.new_page()
    qa_pg.goto(URL, wait_until="load")
    open_gate(qa_pg)

    # 2.31: voice player is shown before any file exists
    ok_231 = qa_pg.locator("#vnBox").is_visible()
    print(f"  2.31: vnBox visible = {ok_231}")
    assert ok_231, "2.31 FAIL: vnBox not visible initially"

    # Simulate missing voice file error for QA 2.32 / 2.33 fallback check
    qa_pg.evaluate("() => { if (window.vnAudio) window.vnAudio.dispatchEvent(new Event('error')); }")
    qa_pg.wait_for_timeout(500)

    vn_state = qa_pg.evaluate("""() => ({
        sealed: !document.querySelector('#vnSealed').hidden,
        boxHidden: document.querySelector('#vnBox').hidden,
        txt: document.querySelector('#vnSealed').innerText.replace(/\\n/g, ' ').trim(),
        playable: !!document.querySelector('#vnPlay')
    })""")

    ok_232 = vn_state["sealed"] and vn_state["boxHidden"]
    print(f"  2.32: sealed={vn_state['sealed']}, boxHidden={vn_state['boxHidden']}, txt='{vn_state['txt'][:60]}...'")
    assert ok_232, f"2.32 FAIL: vnSealed not shown properly: {vn_state}"

    ok_233 = vn_state["playable"]
    print(f"  2.33: playable={ok_233}")
    assert ok_233, "2.33 FAIL: vnPlay missing from DOM"

    qa_pg.screenshot(path=str(SHOT_DIR / "mobile_voice_sealed_placeholder.png"))
    print(f"  [SAVED] {SHOT_DIR / 'mobile_voice_sealed_placeholder.png'}")

    qa_ctx.close()
    browser.close()

print("\nALL VOICE SECTION TESTS & SCREENSHOTS COMPLETED SUCCESSFULLY!")
