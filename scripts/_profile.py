"""Bisect profiler: which layer is actually costing frame time?"""
import sys, pathlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

F = (pathlib.Path(__file__).resolve().parent.parent / "Chakor-Birthday.html").resolve()
U = "file:///" + str(F).replace("\\", "/") + "?preview=1"

CASES = {
    "baseline (everything on)": "",
    "no emoji glow blur": ".scene-emoji::after{display:none!important}",
    "no emoji shadow": ".scene-emoji{box-shadow:none!important}",
    "no conic spin": ".scene-emoji::before{display:none!important}",
    "no backdrop layers": ".scene-bg>*{display:none!important}",
    "no particles": ".parts{display:none!important}",
    "no dust canvas": "#dust{display:none!important}",
    "no aurora": ".aurora{display:none!important}",
    "no grain/vignette": ".grain,.vignette{display:none!important}",
    "no bubbles": ".scene-bg .bubbles{display:none!important}",
    "no emoji-crackle": ".emoji-crackle{display:none!important}",
    "no content (empty scenes)": ".scene-inner{display:none!important}",
}


def measure(pg, steps=8):
    pg.evaluate("""() => { window.__f=[]; let l=performance.now(); window.__s=false;
      (function f(t){ window.__f.push(t-l); l=t; if(!window.__s) requestAnimationFrame(f); })(l); }""")
    for _ in range(steps):
        pg.evaluate("() => window.scrollBy(0, 700)")
        pg.wait_for_timeout(110)
    pg.evaluate("() => { window.__s = true; }")
    pg.wait_for_timeout(120)
    fr = pg.evaluate("() => window.__f.slice(3)")
    fr.sort()
    return sum(fr) / len(fr), fr[int(len(fr) * .95)]


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for throttle in (1, 4):
        print(f"\n===== CPU throttle { throttle }x =====")
        for name, css in CASES.items():
            ctx = b.new_context(viewport={"width": 390, "height": 844},
                                device_scale_factor=3, is_mobile=True, has_touch=True)
            pg = ctx.new_page()
            pg.goto(U, wait_until="load"); pg.wait_for_timeout(1300)
            pg.add_style_tag(content="html{scroll-behavior:auto!important}")
            if css:
                pg.add_style_tag(content=css)
            pg.evaluate("() => document.querySelector('#reasons .scene').scrollIntoView()")
            pg.wait_for_timeout(700)
            if throttle > 1:
                c = ctx.new_cdp_session(pg)
                c.send("Emulation.setCPUThrottlingRate", {"rate": throttle})
                pg.wait_for_timeout(400)
            a, p = measure(pg)
            print(f"  {name:<28} avg {a:7.1f}ms   p95 {p:7.1f}ms")
            ctx.close()
    b.close()
