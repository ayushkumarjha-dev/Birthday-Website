"""Capture the redesigned garden at phone size, for visual review.
Run:  python scripts/shots_garden.py
"""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
OUT = ROOT / "screenshots" / "shots-garden"
OUT.mkdir(parents=True, exist_ok=True)


def url(p):
    return "file:///" + str(p).replace("\\", "/")


def shot(pg, name):
    pg.screenshot(path=str(OUT / (name + ".png")))
    print("  captured", name)


def go(pg, sel, wait=1500):
    try:
        pg.eval_on_selector(sel, "e => e.scrollIntoView()")
    except Exception:
        pass
    pg.wait_for_timeout(wait)


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(url(SRC), wait_until="load")
    pg.wait_for_timeout(1800)

    shot(pg, "00-gate")

    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    bb = pg.locator("#giftBtn").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(4600)

    go(pg, "#hero"); shot(pg, "01-hero")
    go(pg, "#cake"); shot(pg, "02-cake")
    go(pg, "#gallery"); shot(pg, "03-gallery")
    go(pg, "#story"); shot(pg, "04-story")

    for idx, label in [(1, "05-reason-01"), (3, "06-reason-03"), (8, "07-reason-08"),
                       (12, "08-reason-13"), (22, "09-reason-22")]:
        go(pg, "#reasons .scene:nth-of-type(%d)" % idx, 1400)
        shot(pg, label)

    go(pg, "#sky")
    sb = pg.locator("#sky").bounding_box()
    pg.touchscreen.tap(sb["x"] + sb["width"] * .5, sb["y"] + sb["height"] * .45)
    pg.wait_for_timeout(500)
    shot(pg, "10-sky")

    go(pg, "#capsule"); shot(pg, "11-capsule")
    go(pg, "#letter")
    lb = pg.locator("#env").bounding_box()
    pg.touchscreen.tap(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
    pg.wait_for_timeout(2600)
    go(pg, "#letterPaper", 1200)
    shot(pg, "12-letter")

    go(pg, "#finale")
    pg.wait_for_timeout(9000)
    shot(pg, "13-finale")

    b.close()

print("done ->", OUT)
