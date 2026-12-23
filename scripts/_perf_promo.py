"""Can we make the garden layers cheap to composite while scrolling?"""
import pathlib, sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


VARIANTS = {
    "S0 current": "",
    "S1 meadow will-change": "#meadow{will-change:transform}",
    "S2 meadow contain paint": "#meadow{contain:layout paint}",
    "S3 all three promoted": "#meadow,#bokeh,#garden{will-change:transform}",
    "S4 meadow translateZ": "#meadow{transform:translateZ(0)}",
    "S5 fewer flowers": ".md-far .mi:nth-child(n+3),.md-mid .mi:nth-child(n+5),.md-near .mi:nth-child(n+5){display:none!important}",
    "S6 fewer + promoted": ".md-far .mi:nth-child(n+3),.md-mid .mi:nth-child(n+5),.md-near .mi:nth-child(n+5){display:none!important}#meadow{will-change:transform}",
    "S7 no meadow anim at all": ".mi,#meadow .fc{animation:none!important}",
    "S8 no meadow anim + promoted": ".mi,#meadow .fc{animation:none!important}#meadow{will-change:transform}",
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
    for name, css in VARIANTS.items():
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
        print(f"{name:<30} avg {a:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}", flush=True)
        ctx.close()
    b.close()