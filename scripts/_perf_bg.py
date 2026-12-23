"""Isolate the cost of the newly-animated orb / grain / bloom layers."""
import pathlib, sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


VARIANTS = {
    "R1 current": "",
    "R2 orbs static": ".orb{animation:none!important;will-change:auto!important}",
    "R3 grain static": ".grain{animation:none!important}",
    "R4 blooms static": ".bloom{animation:none!important}",
    "R5 leaks static": ".leak{animation:none!important}",
    "R6 orbs+grain static": ".orb{animation:none!important;will-change:auto!important}.grain{animation:none!important}",
    "R7 all bg static": ".orb,.grain,.bloom,.leak,.stars{animation:none!important}",
    "R8 all bg static + mead/bokeh off": ".orb,.grain,.bloom,.leak,.stars{animation:none!important}#meadow,#bokeh{display:none!important}",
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
        print(f"{name:<34} avg {a:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}", flush=True)
        ctx.close()
    b.close()