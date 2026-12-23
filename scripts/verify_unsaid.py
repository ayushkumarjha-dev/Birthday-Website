import pathlib, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
OUT = ROOT / "screenshots" / "unsaid_review"
OUT.mkdir(parents=True, exist_ok=True)

U = "file:///" + str(SRC).replace("\\", "/")

errors = []

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    
    for W, H in [(390, 844), (360, 640), (430, 932)]:
        ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(f"PageError: {e}"))
        pg.on("console", lambda m: errors.append(f"ConsoleError: {m.text}") if m.type == "error" else None)

        pg.goto(U, wait_until="load")
        pg.wait_for_timeout(1000)

        # Unlock body and hide gate
        pg.evaluate("""() => {
            document.body.classList.remove('locked');
            const gate = document.querySelector('#gate');
            if (gate) gate.style.display = 'none';
            const unsaid = document.querySelector('#unsaid');
            if (unsaid) unsaid.scrollIntoView();
        }""")
        pg.wait_for_timeout(1500)

        # Screenshot initial state
        pg.screenshot(path=str(OUT / f"unsaid_{W}_initial.png"))
        print(f"Captured unsaid_{W}_initial.png")

        # Check line text and note text
        u0 = pg.inner_text("#unsaidLine")
        note0 = pg.inner_text("#unsaidNote")
        dots = pg.evaluate("() => document.querySelectorAll('#unsaidDots i').length")
        print(f"[{W}] Quote 0: '{u0}', Note 0: '{note0}', Dots: {dots}")

        # Tap next button
        nb = pg.locator("#unsaidNextBtn").bounding_box()
        if nb:
            pg.touchscreen.tap(nb["x"] + nb["width"] / 2, nb["y"] + nb["height"] / 2)
            pg.wait_for_timeout(1200)

        u1 = pg.inner_text("#unsaidLine")
        note1 = pg.inner_text("#unsaidNote")
        print(f"[{W}] After tap -> Quote 1: '{u1}', Note 1: '{note1}'")

        pg.screenshot(path=str(OUT / f"unsaid_{W}_after_tap.png"))
        print(f"Captured unsaid_{W}_after_tap.png")

        ctx.close()

    browser.close()

if errors:
    print("ERRORS FOUND:")
    for e in errors:
        print(" ", e)
    sys.exit(1)
else:
    print("ALL CHECKS PASSED with 0 errors!")
