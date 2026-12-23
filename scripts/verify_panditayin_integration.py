"""Verify the panditayin audio integration, instruction, and message reveal in index.html
Run: python scripts/verify_panditayin_integration.py
"""
import sys, pathlib, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
SHOT_DIR = ROOT / "screenshots" / "panditayin_review"
SHOT_DIR.mkdir(parents=True, exist_ok=True)
URL = "file:///" + str(SRC).replace("\\", "/")

def open_gate(page):
    page.evaluate("""() => {
        sessionStorage.setItem('chakor_bday_auth', 'verified_2026');
        sessionStorage.setItem('chakor_auth_token', 'a15d9df190a18ee169c46e67a91d4d3862c2e70e8a1a952e27b55cdec78a133b');
        document.documentElement.classList.add('is-unlocked');
        document.body.classList.add('unlocked');
        document.body.classList.remove('locked');
        const pwdGate = document.querySelector('#pwdGate');
        if (pwdGate) pwdGate.style.display = 'none';
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
        const voice = document.querySelector('#voice');
        if (voice) voice.scrollIntoView({ behavior: 'instant' });
    }""")
    page.wait_for_timeout(800)

with sync_playwright() as pw:
    browser = pw.chromium.launch()

    # ================= 1. DESKTOP TESTS (1280x800) =================
    print("1. Desktop Test (1280x800)...")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=2)
    pg = ctx.new_page()
    pg.goto(URL, wait_until="load")
    open_gate(pg)

    # 1.1 Verify Heading & Subtitle unchanged
    eyebrow = pg.locator(".voice-eyebrow").inner_text().strip()
    title = pg.locator(".voice-title").inner_text().strip()
    subtitle = pg.locator(".voice-subtitle").inner_text().strip()
    print(f"  Headings: '{eyebrow}' / '{title}' / '{subtitle}'")
    assert "A LITTLE SOMETHING JUST FOR YOU ♡" in eyebrow
    assert "A little message from me" in title
    assert "Some things are better said than typed... 🌷" in subtitle

    # 1.2 Verify Instruction below player
    instruction = pg.locator("#vnInstruction")
    assert instruction.is_visible(), "Instruction #vnInstruction should be visible"
    ins_txt = instruction.inner_text().strip()
    print(f"  Instruction text: '{ins_txt}'")
    assert ins_txt == "♡ Tap to play, and stay till the end for a little message from me ♡"

    # 1.3 Verify Audio Player Elements & Duration
    assert pg.locator("#vnBox").is_visible(), "vnBox should be visible"
    assert pg.locator("#vnPlay").is_visible(), "vnPlay should be visible"
    assert pg.locator("#vnDisc").is_visible(), "vnDisc should be visible"
    pg.wait_for_timeout(500) # wait for metadata
    dur_txt = pg.locator("#vnDur").inner_text().strip()
    pos_txt = pg.locator("#vnPos").inner_text().strip()
    print(f"  Player Pos / Dur: {pos_txt} / {dur_txt}")
    assert dur_txt == "0:25", f"Duration should be 0:25, got {dur_txt}"
    assert pos_txt == "0:00", f"Initial position should be 0:00, got {pos_txt}"

    # 1.4 Verify message card is initially HIDDEN
    note = pg.locator("#vnLetterNote")
    is_note_visible = note.is_visible()
    print(f"  Initially, is note visible: {is_note_visible}")
    assert not is_note_visible, "Message card must be hidden initially"

    # Capture Desktop Idle Screenshot
    idle_path = SHOT_DIR / "desktop_idle.png"
    pg.screenshot(path=str(idle_path))
    print(f"  [SAVED] {idle_path}")

    # 1.5 Test Playback: start playing panditayin
    print("  Starting audio playback...")
    pg.click("#vnPlay")
    pg.wait_for_timeout(1000)

    is_playing = pg.evaluate("() => document.querySelector('#vnPlay').classList.contains('playing')")
    audio_cur = pg.evaluate("() => window.vnAudio ? window.vnAudio.currentTime : -1")
    print(f"  Is playing: {is_playing}, audio currentTime: {audio_cur:.2f}s")
    assert is_playing, "Audio player should be in playing state"
    assert audio_cur > 0, "Audio should be making playback progress"

    # Verify message is STILL hidden while playing
    assert not note.is_visible(), "Message card must remain hidden while audio is playing"

    # Capture playing screenshot
    pg.screenshot(path=str(SHOT_DIR / "desktop_playing.png"))
    print(f"  [SAVED] {SHOT_DIR / 'desktop_playing.png'}")

    # 1.6 Test Pause:
    print("  Testing Pause...")
    pg.click("#vnPlay")
    pg.wait_for_timeout(300)
    is_paused = pg.evaluate("() => document.querySelector('#vnPlay').classList.contains('playing') == false")
    print(f"  Is paused: {is_paused}")
    assert is_paused, "Audio should be paused"
    assert not note.is_visible(), "Message card must remain hidden when paused"

    # 1.7 Test Seeking:
    print("  Testing Seek via UI progress bar click...")
    bar = pg.locator("#vnBar")
    bbox = bar.bounding_box()
    # Click near 50%
    pg.mouse.click(bbox["x"] + bbox["width"] * 0.5, bbox["y"] + bbox["height"] * 0.5)
    pg.wait_for_timeout(300)
    pos_mid = pg.locator("#vnPos").inner_text().strip()
    print(f"  Position after seek: {pos_mid}")
    assert not note.is_visible(), "Message card must remain hidden after seek"

    # 1.8 Resume playback to completion
    print("  Seeking to 24.5s and letting audio finish naturally via ended event...")
    pg.evaluate("() => { if (window.vnAudio) window.vnAudio.currentTime = 24.6; }")
    pg.click("#vnPlay") # resume playing
    pg.wait_for_timeout(1800) # wait for ended event to fire naturally

    audio_ended = pg.evaluate("() => window.vnAudio ? window.vnAudio.ended : false")
    print(f"  Audio ended naturally: {audio_ended}")
    assert audio_ended, "Audio should have reached ended event"

    # Verify note is revealed!
    pg.wait_for_timeout(900) # wait for 700ms reveal animation
    assert note.is_visible(), "Message card must be revealed after genuine audio completion"
    note_classes = pg.evaluate("() => document.querySelector('#vnLetterNote').className")
    print(f"  Revealed note classes: {note_classes}")
    assert "revealed" in note_classes

    # Verify note content
    note_content = note.inner_text().strip()
    print("  Checking revealed message text...")
    assert "Things I Hope You Never Forget 🌷" in note_content
    assert "A few things I wish you could see through my eyes" in note_content
    assert "Chakor, ❤️" in note_content
    assert "Do you know what makes you so special to me?" in note_content
    assert "It's your life, your dreams, and your decision." in note_content
    assert "You're beautiful, you're caring, you're capable, and you're genuinely special to me. Never forget that. ❤️" in note_content
    assert "The world doesn't need you to become someone else. I just hope you never forget how special you already are. ♡" in note_content
    assert "Keep smiling, keep growing, and keep being the wonderful person you are. I'm always cheering for you. 🌹" in note_content
    assert "— Someone who believes in you" in note_content
    assert "Your gift is my time" not in note_content, "Old gift letter should not be duplicated in the voice section"

    # Check floating decorations
    decor_count = pg.locator("#vnLetterNote .vn-decor").count()
    print(f"  Decor accents count: {decor_count}")
    assert decor_count == 6, f"Expected 6 decor accents, found {decor_count}"

    # Capture Desktop Revealed Screenshot
    revealed_path = SHOT_DIR / "desktop_revealed.png"
    pg.screenshot(path=str(revealed_path))
    print(f"  [SAVED] {revealed_path}")

    # 1.9 Test Restart after completion:
    print("  Testing restart after completion...")
    pg.click("#vnPlay") # click play to restart
    pg.wait_for_timeout(400)

    # Note must hide again when restarted!
    is_replaying = pg.evaluate("() => document.querySelector('#vnPlay').classList.contains('playing')")
    cur_replay = pg.evaluate("() => window.vnAudio.currentTime")
    note_visible_replay = note.is_visible()
    print(f"  Replaying: {is_replaying}, currentTime: {cur_replay:.2f}s, note visible: {note_visible_replay}")
    assert is_replaying, "Audio should replay"
    assert not note_visible_replay, "Message card must hide again when audio restarts"

    ctx.close()

    # ================= 2. MOBILE TESTS (390x844) =================
    print("\n2. Mobile Test (390x844)...")
    m_ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    m_pg = m_ctx.new_page()
    m_pg.goto(URL, wait_until="load")
    open_gate(m_pg)

    m_ins = m_pg.locator("#vnInstruction")
    assert m_ins.is_visible(), "Mobile: instruction should be visible"
    m_note = m_pg.locator("#vnLetterNote")
    assert not m_note.is_visible(), "Mobile: note should be hidden initially"

    m_pg.screenshot(path=str(SHOT_DIR / "mobile_idle.png"))
    print(f"  [SAVED] {SHOT_DIR / 'mobile_idle.png'}")

    # Trigger end on mobile and check revealed view
    m_pg.click("#vnPlay")
    m_pg.wait_for_timeout(300)
    m_pg.evaluate("() => { if (window.vnAudio) window.vnAudio.currentTime = 24.6; }")
    m_pg.wait_for_timeout(1800) # wait for natural completion

    assert m_note.is_visible(), "Mobile: note should be revealed after completion"
    m_pg.screenshot(path=str(SHOT_DIR / "mobile_revealed.png"))
    print(f"  [SAVED] {SHOT_DIR / 'mobile_revealed.png'}")

    m_ctx.close()
    browser.close()

print("\nALL VERIFICATIONS PASSED SUCCESSFULLY!")
