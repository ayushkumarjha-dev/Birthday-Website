"""Visual review captures for the v3 art direction (fast, DPR 1 JPEG)."""
import pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "shots-v3"
OUT.mkdir(parents=True, exist_ok=True)


def url(p):
    return "file:///" + str(p).replace("\\", "/")


def cap(pg, name):
    pg.screenshot(path=str(OUT / (name + ".jpg")), type="jpeg", quality=74)
    print("  captured", name, flush=True)


def go(pg, sel, wait=1300):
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
    pg.wait_for_timeout(1800)
    cap(pg, "00-gate")

    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    bb = pg.locator("#giftBtn").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(4600)
    cap(pg, "01-hero")

    go(pg, "#cake"); cap(pg, "02-cake")
    go(pg, "#gallery"); cap(pg, "03-gallery")
    go(pg, "#story"); cap(pg, "04-story")

    for idx, label in [(1, "05-reason-01"), (8, "06-reason-08"), (13, "07-reason-13"),
                       (22, "08-reason-22")]:
        go(pg, "#reasons .scene:nth-of-type(%d)" % idx, 1300)
        cap(pg, label)

    go(pg, "#sky"); cap(pg, "09-sky")
    go(pg, "#capsule"); cap(pg, "10-capsule")
    go(pg, "#letter")
    lb = pg.locator("#env").bounding_box()
    pg.touchscreen.tap(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
    pg.wait_for_timeout(2400)
    go(pg, "#letterPaper", 1000)
    cap(pg, "11-letter")
    go(pg, "#finale")
    pg.wait_for_timeout(8000)
    cap(pg, "12-finale")
    b.close()

# small phone
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=1,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(url(ROOT / "index.html"), wait_until="load")
    pg.wait_for_timeout(1600)
    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    bb = pg.locator("#giftBtn").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(4600)
    cap(pg, "13-hero-360")
    b.close()
print("done", flush=True)
