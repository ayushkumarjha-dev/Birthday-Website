"""Find the main-thread cost under 4x CPU throttle (QA check 6.06).

6.04/6.05 already pass; this isolates only the 4x-throttled residual.
"""
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


VARIANTS = {
    "A current": "",
    "B no progress bar": "#progress,#progressBar{display:none!important}",
    "C no rv transitions": "[data-rv]{transition:none!important}.scene .scene-body{transition:none!important}",
    "D no scene flora": ".scene-flora{display:none!important}",
    "E no flo-wrap": ".flo-wrap{display:none!important}",
    "F no meadow": "#meadow{display:none!important}",
    "G no canvas fx": "#fx{display:none!important}",
    "H no particles": ".pt{animation:none!important;opacity:0!important}",
    "I no hero glen": ".hero-glen,.hero-bfly{display:none!important}",
}


def frame_stats(pg, steps=160):
    pg.evaluate("""() => { window.__f=[]; let l=performance.now(); window.__s=false;
      (function f(t){ window.__f.push(t-l); l=t; if(!window.__s) requestAnimationFrame(f); })(l); }""")
    for _ in range(steps):
        pg.evaluate("() => window.scrollBy(0, 640)")
        pg.wait_for_timeout(24)
    pg.evaluate("() => { window.__s = true; }")
    pg.wait_for_timeout(200)
    fr = [x for x in pg.evaluate("() => window.__f.slice(3)") if x > 0]
    fr.sort()
    if not fr:
        return (0, 0, 0, 0)
    return (sum(fr) / len(fr), fr[len(fr) // 2], fr[int(len(fr) * .95)], len(fr))


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for name, css in VARIANTS.items():
        ctx = b.new_context(viewport={"width": 390, "height": 844},
                            device_scale_factor=3, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto(url(SRC), wait_until="load")
        pg.wait_for_timeout(1500)
        if css:
            pg.add_style_tag(content=css)
        pg.add_style_tag(content="html{scroll-behavior:auto!important}")
        pg.evaluate("""() => { const g=document.querySelector('#gate');
          if(g) g.classList.add('gone'); document.body.classList.remove('locked'); }""")
        pg.wait_for_timeout(500)
        cdp = ctx.new_cdp_session(pg)
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        pg.wait_for_timeout(400)
        avg, p50, p95, n = frame_stats(pg)
        print(f"{name:<22} avg {avg:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}  frames {n}",
              flush=True)
        ctx.close()
    b.close()
