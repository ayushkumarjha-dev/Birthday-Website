"""Small (DPR 1) captures for quick visual review."""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "shots-garden"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


def cap(pg, name):
    pg.screenshot(path=str(OUT / (name + ".jpg")), type="jpeg", quality=72)
    print("  captured", name)


def go(pg, sel, wait=1400):
    try:
        pg.eval_on_selector(sel, "e => e.scrollIntoView()")
    except Exception:
        pass
    pg.wait_for_timeout(wait)


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(url(ROOT / "index.html"), wait_until="load")
    pg.wait_for_timeout(1600)
    cap(pg, "j-gate")
    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    bb = pg.locator("#giftBtn").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(4600)
    cap(pg, "j-hero")

    go(pg, "#reasons .scene:nth-of-type(1)"); cap(pg, "j-reason-01")
    go(pg, "#reasons .scene:nth-of-type(13)"); cap(pg, "j-reason-13")

    go(pg, "#letter")
    lb = pg.locator("#env").bounding_box()
    pg.touchscreen.tap(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
    pg.wait_for_timeout(2600)
    go(pg, "#letterPaper", 1200)
    cap(pg, "j-letter")

    go(pg, "#finale")
    pg.wait_for_timeout(9000)
    cap(pg, "j-finale")

    go(pg, "#gallery")
    cap(pg, "j-gallery")
    b.close()
print("done")
