"""Isolate the cost of each remaining animation on #meadow / #bokeh."""
import pathlib, sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
BLANK = ROOT / "_blank_v3.html"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


STOP_BK = "#bokeh{animation:none!important}"
KF_T = "@keyframes tPan{0%,100%{transform:translate3d(-2px,1px,0)}50%{transform:translate3d(2px,-4px,0)}}"

VARIANTS = {
    "P1 all still (floor)": STOP_BK + ".md{animation:none!important}.md-near .mi{animation:none!important}",
    "P2 + near-flower sway": STOP_BK + ".md{animation:none!important}",
    "P3 + tier translate": STOP_BK + ".md{animation:tPan 30s ease-in-out infinite!important}" + KF_T,
    "P4 + bokeh field on": ".md{animation:none!important}.md-near .mi{animation:none!important}",
    "P5 full (current file)": "html{scroll-behavior:auto!important}",
}


def frames(pg, steps=30):
    pg.evaluate("""() => { window.__f=[]; let l=performance.now(); window.__s=false;
      (function f(t){ window.__f.push(t-l); l=t; if(!window.__s) requestAnimationFrame(f); })(l); }""")
    for _ in range(steps):
        pg.evaluate("() => window.scrollBy(0, 600)")
        pg.wait_for_timeout(85)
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
    pg.wait_for_timeout(700)
    a, p50, p95 = frames(pg)
    print(f"{'BLANK baseline':<24} avg {a:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}", flush=True)
    ctx.close()

    for name, css in VARIANTS.items():
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                            is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto(url(SRC), wait_until="load")
        pg.wait_for_timeout(1400)
        pg.add_style_tag(content=css + ";html{scroll-behavior:auto!important}")
        pg.evaluate("""() => { const g=document.querySelector('#gate');
          if(g) g.classList.add('gone'); document.body.classList.remove('locked'); }""")
        pg.wait_for_timeout(400)
        a, p50, p95 = frames(pg)
        print(f"{name:<24} avg {a:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}", flush=True)
        ctx.close()
    b.close()