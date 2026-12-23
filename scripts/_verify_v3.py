"""Quick structural + visual smoke check for the v3 art direction."""
import pathlib, sys, json
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"


def url(p):
    return "file:///" + str(p).replace("\\", "/")


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.on("console", lambda m: errs.append("console." + m.type + ": " + m.text)
          if m.type in ("error",) else None)
    pg.goto(url(SRC), wait_until="load")
    pg.wait_for_timeout(2500)

    info = pg.evaluate("""() => ({
      meadow: document.querySelectorAll('#meadow .mi').length,
      bokeh: document.querySelectorAll('#bokeh .bk').length,
      fireflies: document.querySelectorAll('#garden .ff').length,
      petals: document.querySelectorAll('#garden .ptl').length,
      butterflies: document.querySelectorAll('#garden .bfly').length,
      frame: document.querySelectorAll('#frame .fc').length,
      heroGlen: document.querySelectorAll('.hero-glen .hg').length,
      nodes: document.querySelectorAll('*').length,
      scrollW: document.documentElement.scrollWidth,
      innerW: window.innerWidth,
      heroName: document.querySelector('#heroName').textContent.trim(),
      ageCap: document.querySelector('.age-cap').textContent.trim(),
      symbols: document.querySelectorAll('svg.sprite symbol').length
    })""")
    print(json.dumps(info, indent=1))

    # gate -> hero
    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    bb = pg.locator("#giftBtn").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(4600)
    pg.evaluate("() => document.querySelector('#hero').scrollIntoView()")
    pg.wait_for_timeout(1200)

    # does anything overflow the viewport?
    bad = pg.evaluate("""() => {
      const iw = window.innerWidth, bad = [];
      for (const e of document.querySelectorAll('body *')) {
        const r = e.getBoundingClientRect(), c = getComputedStyle(e);
        if (!r.width || !r.height) continue;
        if (c.position === 'fixed') continue;
        let p = e.parentElement, clip = false;
        while (p && p !== document.body) {
          const pc = getComputedStyle(p);
          if (pc.overflow !== 'visible' || pc.overflowX !== 'visible') { clip = true; break; }
          p = p.parentElement;
        }
        if (clip) continue;
        if (r.right > iw + 1 || r.left < -1)
          bad.push((e.className || e.tagName) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
      }
      return bad.slice(0, 8);
    }""")
    print("overflow:", bad)

    # tiny text check (non aria-hidden)
    tiny = pg.evaluate("""() => {
      const tiny = [];
      for (const e of document.querySelectorAll('p,h1,h2,h3,h4,span,b,em,button,li')) {
        const hasText = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1);
        if (!hasText) continue;
        if (e.closest('[aria-hidden="true"]')) continue;
        const r = e.getBoundingClientRect();
        if (!r.width || getComputedStyle(e).visibility === 'hidden') continue;
        const fs = parseFloat(getComputedStyle(e).fontSize);
        if (fs < 16) tiny.push((e.className || e.tagName) + '=' + fs);
      }
      return [...new Set(tiny)].slice(0, 10);
    }""")
    print("tiny text:", tiny)

    # scene flora + particle counts
    sc = pg.evaluate("""() => {
      const s = document.querySelectorAll('.scene');
      return { scenes: s.length,
        flora: document.querySelectorAll('.scene-flora svg').length,
        pts: document.querySelectorAll('.pt').length,
        floWrap: document.querySelectorAll('.flo-wrap svg').length };
    }""")
    print("scenes:", sc)
    print("errors:", errs[:6])
    b.close()
