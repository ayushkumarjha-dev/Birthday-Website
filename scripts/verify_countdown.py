import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "shots-v4"
OUT.mkdir(parents=True, exist_ok=True)

def url(p):
    return "file:///" + str(p).replace("\\", "/")

def unlock(pg):
    pg.evaluate("""() => {
        const gate = document.getElementById('gate');
        if (gate) gate.remove();
        document.body.classList.remove('locked');
        window.__gateOpened = true;
    }""")

with sync_playwright() as pw:
    browser = pw.chromium.launch()

    # Test 360px (Samsung Galaxy A / small Android)
    ctx_360 = browser.new_context(viewport={"width": 360, "height": 780}, is_mobile=True, has_touch=True)
    pg_360 = ctx_360.new_page()
    pg_360.goto(url(ROOT / "index.html"), wait_until="load")
    pg_360.wait_for_timeout(500)
    unlock(pg_360)
    pg_360.eval_on_selector("#countdown", "e => e.scrollIntoView()")
    pg_360.wait_for_timeout(2000)
    
    # Check for horizontal overflow
    overflow = pg_360.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
    print("360px horizontal overflow:", overflow)
    pg_360.locator("#countdown").screenshot(path=str(OUT / "countdown_mobile_360_full.jpg"), type="jpeg", quality=90)
    ctx_360.close()

    # Test 430px (iPhone 14/15/16 Pro Max)
    ctx_430 = browser.new_context(viewport={"width": 430, "height": 932}, is_mobile=True, has_touch=True)
    pg_430 = ctx_430.new_page()
    pg_430.goto(url(ROOT / "index.html"), wait_until="load")
    pg_430.wait_for_timeout(500)
    unlock(pg_430)
    pg_430.eval_on_selector("#countdown", "e => e.scrollIntoView()")
    pg_430.wait_for_timeout(2000)
    
    overflow430 = pg_430.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
    print("430px horizontal overflow:", overflow430)
    pg_430.locator("#countdown").screenshot(path=str(OUT / "countdown_mobile_430_full.jpg"), type="jpeg", quality=90)
    ctx_430.close()

    browser.close()

print("Mobile 360 and 430 tests finished.")
