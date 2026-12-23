"""Cheaper breeze: sway whole tiers instead of every flower."""
import pathlib, sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


KF = "@keyframes tierSway{0%,100%{transform:rotate(-.7deg) translate3d(-3px,0,0)}50%{transform:rotate(.8deg) translate3d(3px,-5px,0)}}"
KF2 = "@keyframes tierPan{0%,100%{transform:translate3d(-2px,0,0)}50%{transform:translate3d(2px,-5px,0)}}"

VARIANTS = {
    "L  all static (floor)": ".mi{animation:none!important}",
    "J  tiers rotate-sway x3": ".mi{animation:none!important}.md{transform-origin:50% 150%;animation:tierSway 26s ease-in-out infinite!important}" + KF,
    "K  tiers translate-sway": ".mi{animation:none!important}.md{animation:tierPan 24s ease-in-out infinite!important}" + KF2,
    "M  mid+near sway only": ".mi{animation:none!important}.md-mid,.md-near{transform-origin:50% 150%;animation:tierSway 24s ease-in-out infinite!important}" + KF,
    "N  near sway only": ".mi{animation:none!important}.md-near{animation:tierPan 22s ease-in-out infinite!important}" + KF2,
    "O  static + bokeh only": ".mi{animation:none!important}#bokeh{display:none!important}",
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
        print(f"{name:<28} avg {a:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}", flush=True)
        ctx.close()
    b.close()