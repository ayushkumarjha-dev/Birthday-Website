import sys
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8000/"
errors = []

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append(str(e)))

    pg.goto(URL, wait_until="load", timeout=30000)
    print("title:", pg.title())

    gate = pg.locator("#pwdGate")
    print("gate visible:", gate.is_visible())

    pg.fill("#pwdInput", "Chakor")
    pg.click("#pwdSubmit", timeout=5000)
    pg.wait_for_timeout(3000)

    print("gate visible after unlock:", gate.is_visible())
    print("body has content:", pg.locator("main, #hero, section").count())

    pg.screenshot(path=r"d:\Happy Birthday Darling\logs\run-smoke.png")
    b.close()

print("console/page errors:", len(errors))
for e in errors[:10]:
    print("  -", e)
