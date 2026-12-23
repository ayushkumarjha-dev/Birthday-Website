import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "gate_debug"
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    pg.goto("file:///" + str(ROOT / "index.html").replace("\\", "/"), wait_until="load")
    
    # Click gift button via JS
    pg.evaluate("() => document.getElementById('giftBtn').click()")
    
    for t in [400, 800, 1200, 1600, 2000, 2400, 2800, 3200, 3800]:
        pg.wait_for_timeout(400)
        pg.screenshot(path=str(OUT / f"step_{t}ms.png"))
        
    browser.close()

print("Gate debug screenshots saved successfully!")
