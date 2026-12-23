"""Which hidden smiley is being covered, and by what?"""
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844},
                        device_scale_factor=3, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(url(SRC), wait_until="load")
    pg.wait_for_timeout(1600)
    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    bb = pg.locator("#giftBtn").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(4600)

    for i in range(5):
        loc = pg.locator(".egg").nth(i)
        try:
            loc.click(force=True)
            pg.wait_for_timeout(420)
        except Exception as e:
            print(i + 1, "CLICK ERROR", str(e)[:120], flush=True)
            continue

    rep = pg.evaluate("""() => [...document.querySelectorAll('.egg')].map((e, i) => {
      const r = e.getBoundingClientRect();
      const x = Math.round(r.left + r.width / 2), y = Math.round(r.top + r.height / 2);
      const hit = document.elementFromPoint(x, y);
      return { i: i + 1, found: e.classList.contains('found'), x, y,
               sec: (e.parentElement && e.parentElement.id) || '?',
               hit: hit ? (hit.id || hit.className || hit.tagName) : 'null',
               same: hit === e || (hit && e.contains(hit)) };
    })""")
    for r in rep:
        flag = "" if r["found"] else "   <-- NOT FOUND"
        print(f"egg{r['i']} {r['sec']:<10} found={str(r['found']):<5} "
              f"pt=({r['x']},{r['y']}) hit={r['hit'][:40]!r} ok={r['same']}{flag}", flush=True)
    b.close()
