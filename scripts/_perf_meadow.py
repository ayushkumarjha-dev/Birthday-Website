"""Find the cheapest way to keep #meadow rich but compositable."""
import pathlib, sys
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


VARIANTS = {
    "A all static (no sway)": ".mi{animation:none!important}",
    "B far tier static only": ".md-far .mi{animation:none!important}",
    "C will-change on .mi": ".mi{will-change:transform!important}",
    "D far tier: no blur": ".md-far{filter:none!important}",
    "E far static + will-change": ".md-far .mi{animation:none!important}.mi{will-change:transform!important}",
    "F far static, no blur on far": ".md-far .mi{animation:none!important}.md-far{filter:none!important}",
    "G all static + far no blur": ".mi{animation:none!important}.md-far{filter:none!important}",
    "H blur->opacity only (no blur)": ".md-far,.md-mid,.md-near{filter:none!important}",
    "I far static + blur 6px": ".md-far .mi{animation:none!important}.md-far{filter:blur(6px)!important}",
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
        print(f"{name:<31} avg {a:6.1f}  p50 {p50:6.1f}  p95 {p95:6.1f}", flush=True)
        ctx.close()
    b.close()