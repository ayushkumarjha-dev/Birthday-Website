"""Bisect profiler for the v3 art direction: which new layer costs frames?"""
import pathlib, sys, json
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
BLANK = ROOT / "_blank_v3.html"
BLANK.write_text(
    '<!doctype html><html><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1">'
    '<style>body{margin:0;background:#180D1C;color:#eee;font:16px sans-serif}'
    '.t{height:40000px;background:linear-gradient(#241127,#32152F,#120A15)}</style>'
    "</head><body><div class='t'>baseline</div></body></html>", encoding="utf-8")


def url(p):
    return "file:///" + str(p).replace("\\", "/")


CASES = {
    "everything on": "",
    "no #meadow": "#meadow{display:none!important}",
    "no #bokeh": "#bokeh{display:none!important}",
    "no #frame": "#frame{display:none!important}",
    "no blur filters at all": ".mi,.mi::after,.flo-svg,.scene-flora svg,.hg,#frame .fc,.letter-garden svg{filter:none!important}",
    "no hero-glen": ".hero-glen{display:none!important}",
    "no scene-art::after": ".scene-art::after{display:none!important}",
    "no meadow+bokeh+frame": "#meadow,#bokeh,#frame{display:none!important}",
}


def frames(pg, steps=26):
    pg.evaluate("""() => { window.__f=[]; let l=performance.now(); window.__s=false;
      (function f(t){ window.__f.push(t-l); l=t; if(!window.__s) requestAnimationFrame(f); })(l); }""")
    for _ in range(steps):
        pg.evaluate("() => window.scrollBy(0, 620)")
        pg.wait_for_timeout(90)
    pg.evaluate("() => { window.__s = true; }")
    pg.wait_for_timeout(140)
    fr = [x for x in pg.evaluate("() => window.__f.slice(4)") if x > 0]
    fr.sort()
    if not fr:
        return (0, 0, 0)
    return (sum(fr) / len(fr), fr[len(fr) // 2], fr[int(len(fr) * .95)])


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])

    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(url(BLANK), wait_until="load")
    pg.wait_for_timeout(800)
    a, p50, p95 = frames(pg)
    print(f"BLANK baseline            avg {a:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}")
    ctx.close()

    for name, css in CASES.items():
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                            is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto(url(SRC), wait_until="load")
        pg.wait_for_timeout(1400)
        if css:
            pg.add_style_tag(content=css)
        pg.add_style_tag(content="html{scroll-behavior:auto!important}")
        pg.evaluate("""() => { const g=document.querySelector('#gate');
          if(g) g.classList.add('gone'); document.body.classList.remove('locked'); }""")
        pg.wait_for_timeout(400)
        a, p50, p95 = frames(pg)
        print(f"{name:<25} avg {a:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}")
        ctx.close()
    b.close()
