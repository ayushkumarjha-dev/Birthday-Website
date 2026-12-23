"""Fast JPEG captures of every section for visual review."""
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "shots-v4"
OUT.mkdir(parents=True, exist_ok=True)


def url(p):
    return "file:///" + str(p).replace("\\", "/")


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(url(ROOT / "index.html"), wait_until="load")
    pg.wait_for_timeout(1700)
    pg.screenshot(path=str(OUT / "a-gate.jpg"), type="jpeg", quality=68)
    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    bb = pg.locator("#giftBtn").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(4600)
    pg.screenshot(path=str(OUT / "b-hero.jpg"), type="jpeg", quality=68)

    plan = [("c-cake", "#cake"), ("d-gallery", "#gallery"), ("e-story", "#story"),
            ("f-reason01", "#reasons .scene:nth-of-type(1)"),
            ("g-reason13", "#reasons .scene:nth-of-type(13)"),
            ("h-sky", "#sky"), ("i-capsule", "#capsule"),
            ("j-letter", "#letter"), ("k-scratch", "#scratch"),
            ("l-finale", "#finale")]
    for name, sel in plan:
        pg.eval_on_selector(sel, "e => e.scrollIntoView()")
        pg.wait_for_timeout(1200)
        if name == "j-letter":
            lb = pg.locator("#env").bounding_box()
            pg.touchscreen.tap(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
            pg.wait_for_timeout(2400)
            pg.eval_on_selector("#letterPaper", "e => e.scrollIntoView()")
            pg.wait_for_timeout(900)
        if name == "l-finale":
            pg.wait_for_timeout(6500)
        pg.screenshot(path=str(OUT / (name + ".jpg")), type="jpeg", quality=68)
        print("  captured", name, flush=True)
    b.close()
print("done")