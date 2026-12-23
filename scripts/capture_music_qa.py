import pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
OUT = ROOT / "screenshots" / "music-qa"
OUT.mkdir(parents=True, exist_ok=True)
url = f"file:///{ROOT.as_posix()}/index.html"

def capture_suite(is_mobile=False):
    vp = {"width": 390, "height": 844} if is_mobile else {"width": 1280, "height": 800}
    prefix = "mobile" if is_mobile else "desktop"

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport=vp, is_mobile=is_mobile, has_touch=is_mobile)
        page = context.new_page()

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(600)

        # Open gate and unlock dock
        page.evaluate('''() => {
            const gate = document.querySelector('#gate');
            if (gate) gate.style.display = 'none';
            document.body.classList.remove('locked');
            document.body.classList.add('started');
            if (window.startExperience) window.startExperience();
            if (window.MUSIC_MGR) window.MUSIC_MGR.start();
        }''')
        page.wait_for_timeout(1000)

        # 1. Dock music pill visible
        page.screenshot(path=str(OUT / f"{prefix}_01_dock_welcome.png"))

        # 2. Reasons section with music pill
        page.evaluate("() => { if (window.MUSIC_MGR) window.MUSIC_MGR.onSectionVisible('reasons'); }")
        page.eval_on_selector("#reasons", "e => e.scrollIntoView({block: 'center'})")
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / f"{prefix}_02_dock_reasons.png"))

        # 3. Finale section (clean, no button clutter) with music pill playing Tera Yaar Hoon Main
        page.evaluate("() => { if (window.MUSIC_MGR) window.MUSIC_MGR.onSectionVisible('finale'); }")
        page.eval_on_selector("#finale", "e => e.scrollIntoView({block: 'center'})")
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / f"{prefix}_03_finale_tera_yaar.png"))

        browser.close()
        print(f"[{prefix}] Music QA screenshots captured successfully!")

if __name__ == "__main__":
    capture_suite(is_mobile=False)
    capture_suite(is_mobile=True)
    print("Done! All screenshots in:", OUT)
