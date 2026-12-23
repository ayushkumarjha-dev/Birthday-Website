import pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
OUT = ROOT / "screenshots" / "floral-qa"
OUT.mkdir(parents=True, exist_ok=True)

def url(p):
    return "file:///" + str(p).replace("\\", "/")

def capture_suite(is_mobile=False):
    vp = {"width": 390, "height": 844} if is_mobile else {"width": 1280, "height": 800}
    prefix = "mobile" if is_mobile else "desktop"

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport=vp, is_mobile=is_mobile, has_touch=is_mobile)
        page = context.new_page()

        errors = []
        page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

        page.goto(url(SRC), wait_until="networkidle")
        page.wait_for_timeout(1000)

        # Unlock gate and trigger startExperience properly
        page.evaluate('''() => {
            const gate = document.querySelector('#gate');
            if (gate) gate.style.display = 'none';
            if (window.startExperience) {
                window.startExperience();
            } else {
                document.body.classList.remove('locked');
                document.body.classList.add('started');
                const hero = document.getElementById('hero');
                if (hero) hero.classList.add('in');
            }
            const orb = document.getElementById('heroAgeOrb');
            if (orb) orb.classList.add('floating');
        }''')
        page.wait_for_timeout(1000)

        # 1. Hero - centered on photo card
        page.eval_on_selector("#heroAgeOrb", "e => e.scrollIntoView({block: 'center'})")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{prefix}_01_hero.png"))

        # 2. Rose Memory - ensure cards have in-view
        page.eval_on_selector("#roseMemory", "e => { e.scrollIntoView({block: 'center'}); const st = e.querySelector('#memoryStage'); if (st) st.classList.add('in-view'); }")
        page.wait_for_timeout(1800)
        page.screenshot(path=str(OUT / f"{prefix}_02_roseMemory.png"))

        # 3. Gallery
        page.eval_on_selector("#gallery", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{prefix}_03_gallery.png"))

        # 4. Reason 01
        page.eval_on_selector("#reasons", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{prefix}_04_reasons.png"))

        # 5. Unsaid message
        page.eval_on_selector("#unsaid", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{prefix}_05_unsaid.png"))

        # 6. Capsule (Gift)
        page.eval_on_selector("#capsule", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{prefix}_06_capsule.png"))

        # 7. Voice
        page.eval_on_selector("#voice", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{prefix}_07_voice.png"))

        # 8. Letter
        page.eval_on_selector("#letter", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_timeout(1200)
        page.screenshot(path=str(OUT / f"{prefix}_08_letter.png"))

        # 9. Finale
        page.eval_on_selector("#finale", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / f"{prefix}_09_finale.png"))

        # 10. Little Moments (sheet open)
        page.evaluate("() => { if (window.openSheet) window.openSheet(); else document.getElementById('sheet').classList.add('open'); }")
        page.wait_for_timeout(800)
        page.screenshot(path=str(OUT / f"{prefix}_10_sheet.png"))

        browser.close()
        print(f"[{prefix}] Completed screenshots. Console errors: {len(errors)}")
        if errors:
            print(f"[{prefix}] Errors:", errors)

if __name__ == "__main__":
    capture_suite(is_mobile=False)
    capture_suite(is_mobile=True)
    print("Done! All QA screenshots saved to:", OUT)
