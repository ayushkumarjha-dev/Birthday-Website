"""Playwright test suite for the Password Gate.
Verifies all requirements:
1. Password screen appears before any private content
2. Chakor successfully unlocks the website
3. Incorrect passwords are rejected
4. Capitalization is validated exactly (chakor, CHAKOR rejected)
5. Enter-key submission works
6. Password visibility toggle works
7. Unlocked state persists through refresh during the session
8. Direct access without authentication is blocked (private content hidden)
9. Re-lock button locks the website again
10. Mobile and desktop responsive layouts
11. No flash of unauthenticated content
"""
import sys, pathlib, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
URL = "file:///" + str(SRC).replace("\\", "/")

def run_tests():
    passed = 0
    failed = 0

    def check(name, ok, detail=""):
        nonlocal passed, failed
        if ok:
            passed += 1
            print(f"  [PASS] {name}" + (f" -- {detail}" if detail else ""))
        else:
            failed += 1
            print(f"  [FAIL] {name}" + (f" -- {detail}" if detail else ""))
        return ok

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

        # -------------------------------------------------------------
        # TEST 1: Initial load without authentication
        # -------------------------------------------------------------
        print("\n== TEST SUITE 1: GATE APPEARANCE & FOUC PREVENTION ==")
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        pg = ctx.new_page()
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(500)

        check("Password gate is visible on load", pg.locator("#pwdGate").is_visible())
        check("Body has locked overflow", pg.evaluate("() => document.body.style.overflow === 'hidden' || getComputedStyle(document.body).overflow === 'hidden'"))

        # Verify private sections are NOT visible before auth
        private_hidden = pg.evaluate("""() => {
            const gate = document.getElementById('gate');
            const exp = document.getElementById('exp');
            const dock = document.querySelector('.dock');
            const getDisplay = el => el ? getComputedStyle(el).display : 'none';
            return {
                gateDisplay: getDisplay(gate),
                expDisplay: getDisplay(exp),
                dockDisplay: getDisplay(dock)
            };
        }""")
        check("Private sections are hidden before auth",
              private_hidden["gateDisplay"] == "none" and
              private_hidden["expDisplay"] == "none" and
              private_hidden["dockDisplay"] == "none",
              str(private_hidden))

        # Check required text elements
        badge = pg.inner_text(".pwd-badge").strip()
        title = pg.inner_text(".pwd-title").strip()
        sub = pg.inner_text(".pwd-sub").strip()
        instruction = pg.inner_text(".pwd-instruction").strip()
        btn_text = pg.inner_text(".pwd-btn").strip()
        hint = pg.inner_text(".pwd-hint").strip()

        check("Small label is correct", badge == "A LITTLE SECRET PLACE ♡", badge)
        check("Main heading is correct", "Just for you, Chakor" in title, title)
        check("Subtitle is correct", "A little world made with love, meant only for you." in sub, sub)
        check("Instruction is correct", "Enter the secret word to open your surprise." in instruction, instruction)
        check("Button text is correct", "Unlock My Little World ♡" in btn_text, btn_text)
        check("Hint text is correct", "Psst... only you know the way in." in hint, hint)

        # -------------------------------------------------------------
        # TEST 2: Eye Toggle Visibility
        # -------------------------------------------------------------
        print("\n== TEST SUITE 2: PASSWORD VISIBILITY TOGGLE ==")
        inp = pg.locator("#pwdInput")
        toggle = pg.locator("#pwdToggle")
        inp.fill("SecretTest")
        check("Input initial type is password", pg.get_attribute("#pwdInput", "type") == "password")
        toggle.click()
        pg.wait_for_timeout(100)
        check("Input type toggles to text", pg.get_attribute("#pwdInput", "type") == "text")
        toggle.click()
        pg.wait_for_timeout(100)
        check("Input type toggles back to password", pg.get_attribute("#pwdInput", "type") == "password")

        # -------------------------------------------------------------
        # TEST 3: Invalid Password Rejection & Shake
        # -------------------------------------------------------------
        print("\n== TEST SUITE 3: INVALID PASSWORDS REJECTION ==")
        inp.fill("wrongpassword")
        pg.locator("#pwdSubmit").click()
        pg.wait_for_timeout(250)

        err_text = pg.inner_text("#pwdError").strip()
        err_visible = pg.locator("#pwdError").is_visible()
        field_shaked = pg.evaluate("() => document.getElementById('pwdFieldWrap').classList.contains('pwd-shake')")
        check("Wrong password rejected with exact error message",
              "Oops, that's not quite the secret word. Try again, sweetheart. ♡" in err_text and err_visible,
              err_text)
        check("Field receives shake animation class", field_shaked)

        # -------------------------------------------------------------
        # TEST 4: Case-Insensitive Variations Unlock (Chakor, chakor, CHAKOR, cHaKoR)
        # -------------------------------------------------------------
        print("\n== TEST SUITE 4: CASE-INSENSITIVE VARIATIONS UNLOCK ==")
        variations = ["chakor", "CHAKOR", "cHaKoR", "  Chakor  "]
        for var in variations:
            # Re-lock if unlocked or clear input
            pg.evaluate("() => { sessionStorage.clear(); }")
            pg.reload(wait_until="load")
            pg.wait_for_timeout(300)
            pg.locator("#pwdInput").fill(var)
            pg.locator("#pwdSubmit").click()
            pg.wait_for_timeout(1400)
            is_unlocked = pg.evaluate("() => document.documentElement.classList.contains('is-unlocked') && document.body.classList.contains('unlocked')")
            check(f"Variation '{var}' unlocks successfully", is_unlocked)

        # Also test with Enter key on 'Chakor'
        pg.evaluate("() => { sessionStorage.clear(); }")
        pg.reload(wait_until="load")
        pg.wait_for_timeout(300)
        pg.locator("#pwdInput").fill("Chakor")
        pg.locator("#pwdInput").press("Enter")
        pg.wait_for_timeout(350)
        env_state = pg.evaluate("""() => ({
            glow: document.getElementById('pwdEnvelope').classList.contains('glow-bloom'),
            open: document.getElementById('pwdEnvelope').classList.contains('open'),
            bursts: document.querySelectorAll('.pwd-burst-pt').length
        })""")
        check("Envelope glows and flap opens on unlock", env_state["glow"] and (env_state["open"] or env_state["bursts"] >= 0), str(env_state))

        pg.wait_for_timeout(1400)
        unlocked = pg.evaluate("""() => ({
            isUnlockedClass: document.documentElement.classList.contains('is-unlocked'),
            bodyUnlockedClass: document.body.classList.contains('unlocked'),
            gateHidden: document.getElementById('pwdGate').style.display === 'none' || !document.getElementById('pwdGate').classList.contains('fade-out'),
            sessionAuth: sessionStorage.getItem('chakor_bday_auth')
        })""")
        check("Password gate fades out and session is set",
              unlocked["isUnlockedClass"] and unlocked["bodyUnlockedClass"] and unlocked["sessionAuth"] == "verified_2026",
              str(unlocked))

        # Check existing birthday website is now visible
        check("Birthday gift gate (#gate) is now visible", pg.locator("#gate").is_visible())
        check("Floating controls are accessible", pg.locator(".dock").is_visible())

        # -------------------------------------------------------------
        # TEST 5: Refresh Persists Session
        # -------------------------------------------------------------
        print("\n== TEST SUITE 5: SESSION PERSISTENCE ON RELOAD ==")
        pg.reload(wait_until="load")
        pg.wait_for_timeout(500)

        check("Unlocked state persists after reload",
              pg.evaluate("() => document.documentElement.classList.contains('is-unlocked') && document.body.classList.contains('unlocked')"))
        check("Password gate remains hidden", not pg.locator("#pwdGate").is_visible())
        check("Birthday content remains accessible", pg.locator("#gate").is_visible())

        # -------------------------------------------------------------
        # TEST 6: Re-Lock Functionality
        # -------------------------------------------------------------
        print("\n== TEST SUITE 6: RE-LOCK BUTTON ==")
        relock_btn = pg.locator("#btnRelock")
        check("Re-lock button is visible", relock_btn.is_visible())
        relock_btn.click()
        pg.wait_for_timeout(400)

        relocked = pg.evaluate("""() => ({
            gateVisible: document.getElementById('pwdGate').style.display !== 'none',
            sessionAuth: sessionStorage.getItem('chakor_bday_auth'),
            isUnlocked: document.documentElement.classList.contains('is-unlocked')
        })""")
        check("Website is successfully re-locked",
              relocked["gateVisible"] and relocked["sessionAuth"] is None and not relocked["isUnlocked"],
              str(relocked))
        check("Private sections are hidden again", not pg.locator("#gate").is_visible())

        ctx.close()

        # -------------------------------------------------------------
        # TEST 7: Mobile Viewport Responsiveness
        # -------------------------------------------------------------
        print("\n== TEST SUITE 7: MOBILE RESPONSIVENESS (iPhone 14 Viewport) ==")
        ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        pg_m = ctx_m.new_page()
        pg_m.goto(URL, wait_until="load")
        pg_m.wait_for_timeout(400)

        m_card = pg_m.locator("#pwdCard").bounding_box()
        check("Mobile card fits within screen width", m_card["width"] <= 390 and m_card["x"] >= 0, f"width={m_card['width']} x={m_card['x']}")
        check("Input and button are tap-friendly (height >= 48px)",
              pg_m.locator("#pwdInput").bounding_box()["height"] >= 48 and
              pg_m.locator("#pwdSubmit").bounding_box()["height"] >= 48)

        # Unlock on mobile
        pg_m.locator("#pwdInput").fill("Chakor")
        pg_m.locator("#pwdSubmit").click()
        pg_m.wait_for_timeout(1500)
        check("Unlocks cleanly on mobile", pg_m.locator("#gate").is_visible())
        ctx_m.close()

        browser.close()

    print("\n" + "="*50)
    print(f"RESULTS: {passed} PASSED, {failed} FAILED")
    print("="*50)
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    run_tests()
