import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "shots-v4"
OUT.mkdir(parents=True, exist_ok=True)

def url(p):
    return "file:///" + str(p).replace("\\", "/")

def unlock_hero(pg):
    pg.evaluate("""() => {
        const gate = document.getElementById('gate');
        if (gate) gate.remove();
        document.body.classList.remove('locked');
        document.body.classList.add('started');
        const hero = document.getElementById('hero');
        if (hero) hero.classList.add('in');
        window.__gateOpened = true;
    }""")

with sync_playwright() as pw:
    browser = pw.chromium.launch()

    # 1. Desktop Test (1280 x 800)
    ctx_desk = browser.new_context(viewport={"width": 1280, "height": 800})
    pg_desk = ctx_desk.new_page()
    pg_desk.goto(url(ROOT / "index.html"), wait_until="load")
    pg_desk.wait_for_timeout(300)
    unlock_hero(pg_desk)
    pg_desk.wait_for_timeout(2800)

    # Test tap micro-interaction
    pg_desk.mouse.click(640, 400)
    pg_desk.wait_for_timeout(150)
    particles_count = pg_desk.evaluate("() => document.querySelectorAll('.hero-tap-particle').length")
    print("Desktop tap particles spawned:", particles_count)

    overflow_desk = pg_desk.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
    print("Desktop horizontal overflow:", overflow_desk)
    
    # Wait for tap particles to clean up before screenshot
    pg_desk.wait_for_timeout(900)
    pg_desk.locator("#hero").screenshot(path=str(OUT / "hero_desktop_full.jpg"), type="jpeg", quality=90)
    ctx_desk.close()

    # 2. Mobile 390px Test (iPhone 14/15/16)
    ctx_390 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg_390 = ctx_390.new_page()
    pg_390.goto(url(ROOT / "index.html"), wait_until="load")
    pg_390.wait_for_timeout(300)
    unlock_hero(pg_390)
    pg_390.wait_for_timeout(2800)

    overflow_390 = pg_390.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
    print("Mobile 390px horizontal overflow:", overflow_390)
    pg_390.locator("#hero").screenshot(path=str(OUT / "hero_mobile_390_full.jpg"), type="jpeg", quality=90)
    ctx_390.close()

    # 3. Mobile 360px Test (Samsung Galaxy A / small device)
    ctx_360 = browser.new_context(viewport={"width": 360, "height": 780}, is_mobile=True, has_touch=True)
    pg_360 = ctx_360.new_page()
    pg_360.goto(url(ROOT / "index.html"), wait_until="load")
    pg_360.wait_for_timeout(300)
    unlock_hero(pg_360)
    pg_360.wait_for_timeout(2800)

    overflow_360 = pg_360.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
    print("Mobile 360px horizontal overflow:", overflow_360)
    pg_360.locator("#hero").screenshot(path=str(OUT / "hero_mobile_360_full.jpg"), type="jpeg", quality=90)
    ctx_360.close()

    browser.close()

print("Hero verification screenshots completed successfully!")
