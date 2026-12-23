import pathlib, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
U = "file:///" + str(SRC).replace("\\", "/")

def touch(pg, x, y):
    cdp = pg.context.new_cdp_session(pg)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    pg.wait_for_timeout(50)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(U, wait_until="load")
    pg.wait_for_timeout(1000)

    # Open gate
    pg.evaluate("""() => {
        document.body.classList.remove('locked');
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
        const unsaid = document.querySelector('#unsaid');
        if (unsaid) unsaid.scrollIntoView();
    }""")
    pg.wait_for_timeout(1200)

    u0 = pg.inner_text("#unsaidLine")
    dots = pg.evaluate("() => document.querySelectorAll('#unsaidDots i').length")
    print(f"Initial: '{u0}', dots: {dots}")

    print("Waiting 7.2s for slow automatic advance...")
    pg.wait_for_timeout(7200)
    u1 = pg.inner_text("#unsaidLine")
    print(f"After auto advance: '{u1}'")
    assert u0 != u1, f"Expected quote to advance automatically, but got '{u0}' == '{u1}'"
    assert dots == 7, f"Expected 7 dots, but got {dots}"
    print("[PASS] 2.26: the quiet section advances slowly on its own")

    # Tap moves it along too
    b = pg.locator("#unsaid").bounding_box()
    touch(pg, b["x"] + 100, b["y"] + 200)
    pg.wait_for_timeout(1200)
    u2 = pg.inner_text("#unsaidLine")
    print(f"After tap: '{u2}'")
    assert u2 != u1, f"Expected quote to advance on tap, but got '{u1}' == '{u2}'"
    print("[PASS] 2.27: tapping moves it along too")

    # Also test clicking next button specifically
    nb = pg.locator("#unsaidNextBtn").bounding_box()
    touch(pg, nb["x"] + nb["width"]/2, nb["y"] + nb["height"]/2)
    pg.wait_for_timeout(1200)
    u3 = pg.inner_text("#unsaidLine")
    print(f"After next button tap: '{u3}'")
    assert u3 != u2, f"Expected quote to advance on next button tap, but got '{u2}' == '{u3}'"
    print("[PASS] next button tap moves quote along")

    browser.close()
    print("ALL TESTS PASSED SUCCESSFULLY!")
