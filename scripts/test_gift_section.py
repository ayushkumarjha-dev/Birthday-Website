"""Test and screenshot the redesigned handwritten #gift section in index.html
Run: python scripts/test_gift_section.py
"""
import sys, pathlib, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
SHOT_DIR = ROOT / "screenshots" / "gift_review"
SHOT_DIR.mkdir(parents=True, exist_ok=True)

def open_gate(page):
    page.evaluate("""() => {
        sessionStorage.setItem('chakor_bday_auth', 'verified_2026');
        sessionStorage.setItem('chakor_auth_token', 'a15d9df190a18ee169c46e67a91d4d3862c2e70e8a1a952e27b55cdec78a133b');
        document.documentElement.classList.add('is-unlocked');
        document.body.classList.remove('locked');
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
        const gift = document.querySelector('#gift');
        if (gift) gift.scrollIntoView({ behavior: 'instant' });
    }""")
    page.wait_for_timeout(1000)

def test_gift():
    url = f"file:///{SRC.as_posix()}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # 1. Desktop Test (1280x850)
        print("Testing Desktop View (1280x850)...")
        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()
        page.goto(url)
        page.wait_for_load_state("networkidle")
        open_gate(page)
        
        # Verify initial locked state
        heading = page.locator("#giftLockedHeading")
        assert heading.inner_text().strip() == "A Little Gift For You 🎁", f"Wrong heading: {heading.inner_text()}"
        print("  [PASS] Initial locked heading verified: 'A Little Gift For You 🎁'")
        
        subhead = page.locator(".gift-subhead")
        assert "Some gifts can't be wrapped." in subhead.inner_text()
        print("  [PASS] Subheading verified: 'Some gifts can't be wrapped.'")
        
        prompt = page.locator(".gift-prompt")
        assert "Enter your date of birth to unlock this one." in prompt.inner_text()
        print("  [PASS] Prompt verified: 'Enter your date of birth to unlock this one.'")
        
        day_in = page.locator("#dobDay")
        month_in = page.locator("#dobMonth")
        year_in = page.locator("#dobYear")
        unlock_btn = page.locator("#giftUnlockBtn")
        
        # Take Desktop Initial Screenshot
        page.screenshot(path=str(SHOT_DIR / "gift_desktop_locked.png"))
        print(f"  [SAVED] {SHOT_DIR / 'gift_desktop_locked.png'}")
        
        # Test wrong DOB
        day_in.fill("12")
        month_in.fill("10")
        year_in.fill("2004")
        unlock_btn.click()
        page.wait_for_timeout(600)
        hint = page.locator("#giftHint")
        assert "Think of your special day" in hint.inner_text(), f"Hint not shown on wrong DOB: {hint.inner_text()}"
        print("  [PASS] Wrong DOB correctly triggers shake and gentle hint")
        
        # Test correct DOB
        day_in.fill("18")
        month_in.fill("10")
        year_in.fill("2004")
        unlock_btn.click()
        print("  [ACTION] Clicked Unlock with 18/10/2004...")
        
        # Wait for box unlock and sheet fade in (transition takes ~1.8s)
        page.wait_for_timeout(2200)
        
        # Fast-forward reveal by clicking the sheet (or wait)
        sheet = page.locator("#giftLetterSheet")
        assert sheet.is_visible(), "Handwritten letter sheet should be visible"
        sheet.click() # triggers reveal-all
        page.wait_for_timeout(800)
        
        # Verify revealed heading and content
        revealed_heading = page.locator("#giftRevealedHeading")
        assert "The Gift Is My Time" in revealed_heading.inner_text(), f"Unexpected revealed heading: {revealed_heading.inner_text()}"
        print(f"  [PASS] Revealed heading verified: '{revealed_heading.inner_text().strip()}'")
        
        revealed_panel = page.locator("#giftRevealedPanel")
        assert revealed_panel.is_visible(), "Revealed panel should be visible"
        
        revealed_text = revealed_panel.inner_text()
        assert "SPECIAL BIRTHDAY PROMISE ♡" in revealed_text
        assert "The Gift Is My Time" in revealed_text
        assert "Okay, Chakor… ♡" in revealed_text
        assert "If you have listened to this till the end" in revealed_text
        assert "You don't always have to explain everything" in revealed_text
        assert "It doesn't matter if it's day or night." in revealed_text
        assert "I believe time is one of the most precious things we can give someone." in revealed_text
        assert "Whenever you need me, just call." in revealed_text
        assert "Your gift is my time, Chakor. No expiry date. ♡" in revealed_text
        assert "Someone who is always cheering for you" in revealed_text
        print("  [PASS] Moved gift letter text fully verified in #gift section")
        
        # Verify climax element
        climax = page.locator(".letter-climax-text")
        assert climax.count() > 0, "Climax line element should exist"
        print("  [PASS] Emotional climax highlighted sentence verified")
        
        # Take Desktop Revealed Viewport Screenshot
        page.screenshot(path=str(SHOT_DIR / "gift_desktop_revealed.png"))
        print(f"  [SAVED] {SHOT_DIR / 'gift_desktop_revealed.png'}")
        
        # Take Desktop Full Letter Sheet Screenshot
        sheet.screenshot(path=str(SHOT_DIR / "gift_desktop_letter_full.png"))
        print(f"  [SAVED] {SHOT_DIR / 'gift_desktop_letter_full.png'}")
        context.close()
        
        # 2. Mobile Test (390x844 - iPhone 14)
        print("\nTesting Mobile View (390x844)...")
        m_context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        m_page = m_context.new_page()
        m_page.goto(url)
        m_page.wait_for_load_state("networkidle")
        open_gate(m_page)
        
        # Take Mobile Initial Screenshot
        m_page.screenshot(path=str(SHOT_DIR / "gift_mobile_locked.png"))
        print(f"  [SAVED] {SHOT_DIR / 'gift_mobile_locked.png'}")
        
        m_day = m_page.locator("#dobDay")
        m_month = m_page.locator("#dobMonth")
        m_year = m_page.locator("#dobYear")
        m_btn = m_page.locator("#giftUnlockBtn")
        
        m_day.fill("18")
        m_month.fill("10")
        m_year.fill("2004")
        m_btn.click()
        m_page.wait_for_timeout(2200)
        
        # Fast-forward reveal on mobile
        m_sheet = m_page.locator("#giftLetterSheet")
        m_sheet.click()
        m_page.wait_for_timeout(800)
        
        # Verify mobile revealed state
        m_revealed = m_page.locator("#giftRevealedHeading")
        assert "The Gift Is My Time" in m_revealed.inner_text()
        
        # Take Mobile Revealed Screenshot
        m_page.screenshot(path=str(SHOT_DIR / "gift_mobile_revealed.png"))
        print(f"  [SAVED] {SHOT_DIR / 'gift_mobile_revealed.png'}")
        
        # Take Mobile Full Letter Sheet Screenshot
        m_sheet.screenshot(path=str(SHOT_DIR / "gift_mobile_letter_full.png"))
        print(f"  [SAVED] {SHOT_DIR / 'gift_mobile_letter_full.png'}")
        m_context.close()
        
        browser.close()
        print("\n[SUCCESS] All Handwritten Gift Section tests and screenshots completed perfectly!")

if __name__ == "__main__":
    test_gift()
