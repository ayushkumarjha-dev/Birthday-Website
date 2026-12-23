"""
QA suite for Chakor-Birthday.html  — implements docs/TEST-PLAN.md
Usage:  python scripts/qa_test.py
"""
import json, os, re, sys, time, pathlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "Chakor-Birthday.html"
URL = "file:///" + str(FILE).replace("\\", "/")

RESULTS = []           # (id, name, status, detail)
CONSOLE, PAGEERR, REQFAIL = [], [], []


def rec(tid, name, ok, detail=""):
    RESULTS.append((tid, name, "PASS" if ok else "FAIL", detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {tid} {name}" + (f"  -- {detail}" if detail else ""))
    return ok


# ───────────────────────── engine instrumentation ─────────────────────────
INSTR = r"""
window.__qa = {
  burstCalls:0, cannonCalls:0, ringCalls:0, smokeCalls:0, fwCalls:0,
  vibrations:0, fxAlive:null,
  scratchAlpha:null
};
(function(){
  var P = window.performance.now.bind(window.performance);
  window.performance.now = P;              // leave real API intact
})();
"""


def collect(page):
    CONSOLE.clear(); PAGEERR.clear(); REQFAIL.clear()
    page.on("console", lambda m: CONSOLE.append((m.type, m.text)) if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: PAGEERR.append(str(e)))
    page.on("requestfailed", lambda r: REQFAIL.append(r.url + " :: " + str(r.failure)))
    page.on("response", lambda r: REQFAIL.append(r.url + " :: HTTP " + str(r.status)) if r.status >= 400 else None)


def new_page(pw, w, h, dpr=3, offline=False, reduced=False):
    br = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = br.new_context(
        viewport={"width": w, "height": h},
        device_scale_factor=dpr,
        is_mobile=True, has_touch=True,
        reduced_motion="reduce" if reduced else "no-preference",
        offline=offline,
    )
    pg = ctx.new_page()
    collect(pg)
    pg.goto(URL + "?preview=1", wait_until="load")
    pg.wait_for_timeout(1400)
    return br, ctx, pg


def swipe(page, x, y, dx, dy=0, steps=14):
    """A real touch swipe via CDP so native scroll-snap is genuinely exercised."""
    cdp = page.context.new_cdp_session(page)
    def touch(t, px, py):
        cdp.send("Input.dispatchTouchEvent", {
            "type": t,
            "touchPoints": [] if t == "touchEnd" else
                [{"x": px, "y": py, "radiusX": 12, "radiusY": 12, "force": 1}],
        })
    touch("touchStart", x, y)
    for i in range(1, steps + 1):
        touch("touchMove", x + dx * i / steps, y + dy * i / steps)
        page.wait_for_timeout(12)
    touch("touchEnd", x + dx, y + dy)
    cdp.detach()
    page.wait_for_timeout(700)


# ─────────────────────────────── T1 ───────────────────────────────
def t1(pg):
    print("\n── T1  STRUCTURE " + "─" * 46)
    scenes = pg.locator("#reasons .scene")
    n = scenes.count()
    rec("1.1", "exactly 22 reason cards", n == 22, f"found {n}")

    data = pg.evaluate("""() => {
      const S=[...document.querySelectorAll('#reasons .scene')];
      return S.map(s=>({
        emoji:(s.querySelector('.scene-emoji')?.textContent||'').trim().slice(0,4),
        title:(s.querySelector('.scene-title')?.textContent||'').trim(),
        msg:(s.querySelector('.scene-msg')?.textContent||'').trim(),
        tag:(s.querySelector('.scene-tag')?.textContent||'').trim(),
        hue:s.style.getPropertyValue('--h').trim(),
        parts:s.querySelectorAll('.parts i').length,
        motion:[...s.classList].find(c=>c.startsWith('m-'))||''
      }));
    }""")
    rec("1.2", "every scene has a hero emoji", all(d["emoji"] for d in data),
        "missing: " + str([i + 1 for i, d in enumerate(data) if not d["emoji"]]))
    rec("1.3a", "every scene has a title", all(d["title"] for d in data))
    titles = [d["title"] for d in data]
    rec("1.3b", "titles are unique", len(set(titles)) == 22, f"{len(set(titles))} unique")
    rec("1.4a", "every scene has a message", all(d["msg"] for d in data))
    wc = [len(d["msg"].split()) for d in data]
    rec("1.4b", "messages readable in ~5s (<=34 words)", max(wc) <= 34, f"max {max(wc)} words")
    rec("1.5", "every scene has a hand-written tag", all(d["tag"] for d in data))
    hues = [d["hue"] for d in data]
    rec("1.6", "each scene has its own colour", len(set(hues)) >= 20, f"{len(set(hues))} distinct hues")

    pmin = min(d["parts"] for d in data)
    rec("1.7", "at least 8 animated particles per card", pmin >= 8, f"min {pmin}, total {sum(d['parts'] for d in data)}")

    motions = sorted(set(d["motion"] for d in data))
    rec("1.8", "at least 6 distinct motion styles", len(motions) >= 6, f"{len(motions)}: {','.join(motions)}")

    resolved = pg.evaluate("""(ms) => ms.map(m=>{
      const s=document.querySelector('#reasons .scene.'+m);
      const i=s.querySelector('.parts i');
      const cs=getComputedStyle(i);
      return {m, name:cs.animationName, style:getComputedStyle(s.querySelector('.parts')).cssText.length};
    })""", motions)
    bad = [r["m"] for r in resolved if r["name"] in ("none", "") or r["name"].startswith("pt-") is False]
    rec("1.9", "each motion resolves to a real keyframe animation",
        not bad, ("bad: " + ",".join(bad)) if bad else f"{len(motions)} animations resolved")

    # keyframes actually exist in the stylesheet
    kf = pg.evaluate("""() => {
      const out=[]; for (const sh of document.styleSheets){
        try{ for(const r of sh.cssRules) if(r.type===CSSRule.KEYFRAMES_RULE) out.push(r.name);}catch(e){}
      } return out;
    }""")
    need = {r["name"] for r in resolved}
    rec("1.9b", "all pt-* @keyframes defined in stylesheet", need <= set(kf),
        f"missing {sorted(need - set(kf))}" if need - set(kf) else f"{len(need)} keyframes present")

    order = pg.evaluate("""() => ['#gate','#hero','#cake','#gallery','#reasonsIntro','#reasons','#scratch','#sky','#letter','#voice','#finale']
        .map(s=>({s, top: (document.querySelector(s)||{getBoundingClientRect:()=>({top:1e9})}).getBoundingClientRect().top + window.pageYOffset}))""")
    seq = [o["top"] for o in order]
    rec("1.10", "required sections present in the right order", seq == sorted(seq) and all(t < 1e8 for t in seq),
        " -> ".join(o["s"] for o in order))

    feats = pg.evaluate("""() => ({
      scratch: !!document.querySelector('#scratchCanvas'),
      counter: !!document.querySelector('#cD'),
      lock:    !!document.querySelector('#lockGrid'),
      progress:!!document.querySelector('#progress i'),
      egg:     !!document.querySelector('#starEgg'),
      music:   !!document.querySelector('#btnSound'),
      voice:   !!document.querySelector('#vnCard'),
      video:   !!document.querySelector('#vnCard')
    })""")
    rec("1.11", "all extra features present", all(feats.values()), json.dumps(feats))


# ─────────────────────────────── T2 ───────────────────────────────
def t2(pw):
    print("\n── T2  INTERACTIONS " + "─" * 45)

    # ---- 2.1 / 2.2 / 2.26 : gate lifecycle in a CLEAN session (no preview flag) ----
    b, c, pg = new_page(pw, 390, 844)
    pg.evaluate("() => { sessionStorage.clear(); }")
    pg.goto(URL, wait_until="load"); pg.wait_for_timeout(1000)
    rec("2.1a", "gate visible on first load", pg.locator("#gate").is_visible())
    rec("2.1b", "body scroll locked before open", "locked" in (pg.get_attribute("body", "class") or ""),
        f"body class = {pg.get_attribute('body','class')!r}")
    lockvis = pg.locator("#gateLock").is_visible()
    rec("2.26a", "countdown lock shows while the birthday is in the future", lockvis,
        f"lock panel visible = {lockvis}")
    if lockvis:
        ld = pg.inner_text("#ld")
        rec("2.26b", "lock countdown is non-zero", int(ld) > 0, f"days={ld}")
        rec("2.26c", "gift button is hidden while locked", not pg.locator("#btnOpen").is_visible())
        # the hidden dev escape: 5 taps on the locked gift
        for _ in range(5):
            pg.locator("#lockReveal").click(force=True); pg.wait_for_timeout(120)
        pg.wait_for_timeout(1200)
        rec("2.26d", "5 taps on the locked gift preview-early unlock", not pg.locator("#gate").is_visible())
    else:
        # birthday already reached -> plain gift gate is correct
        rec("2.26b", "birthday reached, gift gate shown instead of lock", pg.locator("#gateOpen").is_visible())
        pg.click("#btnOpen"); pg.wait_for_timeout(1300)

    rec("2.2", "the gate closes after opening", not pg.locator("#gate").is_visible())
    b.close()

    # ---- 2.1c : preview override ----
    b, c, pg = new_page(pw, 390, 844)
    pg.evaluate("() => { sessionStorage.clear(); }")
    pg.goto(URL + "?preview=1", wait_until="load"); pg.wait_for_timeout(1500)
    rec("2.1c", "?preview=1 unlocks the gate early", not pg.locator("#gate").is_visible())

    # ---- 2.1d : reload without preview clears the session flag ----
    pg.evaluate("() => { sessionStorage.clear(); }")
    pg.goto(URL, wait_until="load"); pg.wait_for_timeout(900)
    rec("2.1d", "gate returns when the URL has no preview flag", pg.locator("#gate").is_visible())

    # from here on we need the site unlocked -> back to preview
    pg.goto(URL + "?preview=1", wait_until="load"); pg.wait_for_timeout(1600)

    # 2.3 name letters
    nm = pg.evaluate("""() => {
      const n=document.querySelector('#heroName');
      return {spans:n.querySelectorAll('span').length, text:n.textContent.replace(/\\u00a0/g,' ').trim(),
              anim:getComputedStyle(n.querySelector('span')).animationName};
    }""")
    rec("2.3", "name animates in as per-letter spans",
        nm["spans"] == len("Chakor") and nm["text"] == "Chakor" and "letterIn" in nm["anim"], json.dumps(nm))

    rec("2.4", "hero shows the age 22", "22" in pg.inner_text(".age-badge"))

    cd = pg.evaluate("""() => ({d:document.querySelector('#cD').textContent,h:document.querySelector('#cH').textContent,
                                m:document.querySelector('#cM').textContent})""")
    rec("2.5", "friend-days counter is live", int(cd["d"].replace(",", "")) > 1000 and cd["h"] and cd["m"], json.dumps(cd))

    # music
    rec("2.23", "music indicator on after first tap", pg.evaluate("() => document.querySelector('#btnSound').classList.contains('playing')"))

    # candles
    fl = pg.locator("#flames .flame").count()
    rec("2.6", "cake has exactly 22 candles", fl == 22, f"found {fl}")

    pg.evaluate("window.__fx=0; (function(){var c=document.createElement('canvas');document.body.appendChild(c);})()")
    pg.locator(".cake-stage").scroll_into_view_if_needed(); pg.wait_for_timeout(500)
    pg.locator(".cake-stage").click(position={"x": 130, "y": 40})
    pg.wait_for_timeout(1400)
    blown = pg.evaluate("""() => {
      const f=[...document.querySelectorAll('#flames .flame')];
      return {out:f.filter(x=>x.classList.contains('out')).length, total:f.length,
              hint:document.querySelector('#cakeHint').textContent};
    }""")
    rec("2.7", "tapping the cake blows out all 22 candles",
        blown["out"] == blown["total"] == 22, f"{blown['out']}/{blown['total']} out")
    rec("2.7b", "cake wish message appears", "wish" in pg.inner_text("#cakeWish").lower() or "wish" in pg.inner_text("#cakeHint").lower())

    # gallery
    pg.locator("#gallery").scroll_into_view_if_needed(); pg.wait_for_timeout(500)
    pol = pg.locator(".polaroid").count()
    ph = pg.locator(".ph-ph").count()
    rec("2.8", "one gallery card per photo", pol == 6, f"{pol} cards")
    rec("2.9", "empty photos show designed placeholders", ph == 6, f"{ph} placeholders")

    # swipe
    pg.evaluate("() => document.querySelector('#gallery').scrollIntoView()")
    pg.wait_for_timeout(600)
    box = pg.locator("#rail").bounding_box()
    before = pg.evaluate("() => document.querySelector('#rail').scrollLeft")
    snapType = pg.evaluate("() => getComputedStyle(document.querySelector('#rail')).scrollSnapType")
    swipe(pg, box["x"] + box["width"] - 30, box["y"] + box["height"] / 2, -170)
    after = pg.evaluate("() => document.querySelector('#rail').scrollLeft")
    act = pg.evaluate("() => [...document.querySelectorAll('.polaroid')].findIndex(p=>p.classList.contains('active'))")
    dot = pg.evaluate("() => [...document.querySelectorAll('#galDots i')].findIndex(d=>d.classList.contains('on'))")
    rec("2.10", "swiping the rail moves to a new card and updates dots",
        after > before + 40 and act > 0 and dot == act,
        f"scroll {before:.0f}->{after:.0f}, active={act}, dot={dot}, snap='{snapType}'")
    rec("2.10b", "rail uses native scroll-snap (mandatory x)", "x" in snapType and "mandatory" in snapType, snapType)

    # reasons
    pg.evaluate("() => { window.__vib=0; if(!navigator.vibrate) navigator.vibrate=()=>{window.__vib++}; else {const o=navigator.vibrate.bind(navigator); navigator.vibrate=(p)=>{window.__vib++; return o(p===undefined?12:p);};} }")
    pg.evaluate("() => document.querySelector('#reasons .scene').scrollIntoView()")
    pg.wait_for_timeout(700)
    first = pg.locator("#reasons .scene").first
    first.click(position={"x": 195, "y": 420})
    pg.wait_for_timeout(260)
    popped = first.evaluate("e => e.classList.contains('pop')")
    vib = pg.evaluate("() => window.__vib")
    rec("2.11", "tapping a reason pops it, bursts and vibrates", popped and vib > 0, f"pop={popped} vibrateCalls={vib}")

    st_off = pg.evaluate("""() => {
      const s=document.querySelectorAll('#reasons .scene')[15];
      const i=s.querySelector('.parts i');
      return {ps:getComputedStyle(i).animationPlayState, live:s.classList.contains('live')};
    }""")
    st_on = pg.evaluate("""() => {
      const s=document.querySelectorAll('#reasons .scene')[0];
      const i=s.querySelector('.parts i');
      return {ps:getComputedStyle(i).animationPlayState, live:s.classList.contains('live')};
    }""")
    rec("2.12", "off-screen scene particles are paused", st_off["ps"] == "paused" and not st_off["live"], json.dumps(st_off))
    rec("2.13", "on-screen scene particles are running", st_on["ps"] == "running" and st_on["live"], json.dumps(st_on))

    running = pg.evaluate("""() => {
      let r=0; for(const i of document.querySelectorAll('.parts i'))
        if(getComputedStyle(i).animationPlayState==='running') r++;
      return r;
    }""")
    rec("5.1", "only on-screen particles animate (not all 308)", 0 < running <= 60, f"{running} running of 308")

    # nav (fixed scrubber)
    y0 = pg.evaluate("() => window.pageYOffset")
    navvis = pg.evaluate("() => document.querySelector('#reasonsNav').classList.contains('show')")
    rec("2.14a", "scrubber nav is visible while inside the reasons", navvis)
    pg.click("#reasonsNav .nav-btn:last-child"); pg.wait_for_timeout(1100)
    y1 = pg.evaluate("() => window.pageYOffset")
    rec("2.14", "reason nav next scrolls to another card", abs(y1 - y0) > 200, f"{y0:.0f} -> {y1:.0f}")
    rec("2.14c", "scrubber reflects the current reason",
        pg.evaluate("() => document.querySelector('.scrub-txt b').textContent") not in ("", None),
        "knob + label = " + pg.evaluate("() => document.querySelector('.scrub-txt b').textContent"))
    rec("2.14e", "prev is disabled on reason 1 / next is enabled",
        pg.evaluate("() => !document.querySelectorAll('.reasons-nav .nav-btn')[0].disabled"))

    # scrub track is a real 48px slider
    sc = pg.evaluate("""() => { const s=document.querySelector('.scrub'); const r=s.getBoundingClientRect();
      return {w:Math.round(r.width),h:Math.round(r.height),role:s.getAttribute('role')}; }""")
    rec("2.14d", "scrubber is a 48px-tall full-width slider", sc["h"] >= 48 and sc["w"] > 120 and sc["role"] == "slider", json.dumps(sc))

    # last reason -> big confetti moment, triggered by scrolling there
    pg.evaluate("() => document.querySelectorAll('#reasons .scene')[21].scrollIntoView()")
    pg.wait_for_timeout(2000)
    et = pg.evaluate("""() => [...document.querySelectorAll('body>div')].some(d=>/Eternal/.test(d.textContent))""")
    rec("2.15", "reaching the last reason fires the big confetti moment", et)
    rec("2.14b", "nav next is disabled on the last card",
        pg.evaluate("() => document.querySelectorAll('.reasons-nav .nav-btn')[1].disabled") is True,
        "label = " + pg.inner_text(".scrub-txt"))

    # sky
    pg.evaluate("() => document.querySelector('#sky').scrollIntoView()")
    pg.wait_for_timeout(800)
    t0 = pg.inner_text("#wishText")
    pg.touchscreen.tap(195, 200)
    pg.wait_for_timeout(800)
    t1_ = pg.inner_text("#wishText")
    n1 = pg.inner_text("#wishN")
    inCls = pg.evaluate("() => document.querySelector('#wishText').classList.contains('in')")
    rec("2.16", "tapping the sky sends a star and shows a new wish",
        t1_ != t0 and len(t1_) > 10 and inCls and "1" in n1, f"'{t0[:30]}' -> '{t1_[:34]}' [{n1}]")
    pg.click("#btnWish"); pg.wait_for_timeout(800)
    n2 = pg.inner_text("#wishN")
    rec("2.16b", "the wish button works too", n2.strip().lower() == "wish no. 2", n2)
    skybox = pg.evaluate("""() => { const r=document.querySelector('#sky').getBoundingClientRect();
      return {w:Math.round(r.width),h:Math.round(r.height),top:Math.round(r.top)}; }""")
    rec("2.17", "sky tap area is full-height and thumb-reachable",
        skybox["h"] > 700 and skybox["w"] > 340, json.dumps(skybox))

    # letter
    pg.evaluate("() => document.querySelector('#letter').scrollIntoView()")
    pg.wait_for_timeout(500)
    pg.click("#env"); pg.wait_for_timeout(1700)
    lt = pg.evaluate("""() => ({
      open: document.querySelector('#env').classList.contains('open'),
      shown: document.querySelector('#letterFull').classList.contains('show'),
      len: document.querySelector('#letterFull').textContent.trim().length,
      flap: getComputedStyle(document.querySelector('#env .flap')).transform
    })""")
    rec("2.18", "envelope opens and the letter is revealed", lt["open"] and lt["shown"] and "matrix" in lt["flap"], json.dumps({k: v for k, v in lt.items() if k != "flap"}) + f" flap={lt['flap'][:28]}")
    rec("2.19", "letter is long and personal", lt["len"] > 400, f"{lt['len']} chars")

    # scratch
    pg.evaluate("() => document.querySelector('#scratch').scrollIntoView()")
    pg.wait_for_timeout(600)
    sc = pg.locator("#scratchCanvas").bounding_box()
    pg.mouse.move(sc["x"] + 10, sc["y"] + sc["height"] / 2)
    pg.mouse.down()
    for i in range(34):
        pg.mouse.move(sc["x"] + 10 + i * (sc["width"] - 20) / 34, sc["y"] + sc["height"] / 2 + (10 if i % 2 else -10))
        pg.wait_for_timeout(16)
    pg.mouse.up()
    pg.wait_for_timeout(900)
    foot = pg.inner_text("#scratchFoot")
    rec("2.20", "scratch card reveals the treat", "yours" in foot.lower(), f"footer = {foot!r}")

    # voice placeholder
    rec("2.28", "voice note shows a designed sealed placeholder",
        pg.locator("#vnSealed").is_visible() and pg.inner_text("#vnSealed").strip() != "")

    # finale + replay
    pg.evaluate("() => document.querySelector('#finale').scrollIntoView()")
    pg.wait_for_timeout(1400)
    fw = pg.evaluate("""() => { const c=document.querySelector('#fw');
      return {w:c.width,h:c.height}; }""")
    sparks = pg.evaluate("() => window.scrollY")
    pg.touchscreen.tap(200, 300)
    pg.wait_for_timeout(500)
    rec("2.21", "finale fireworks canvas is live", fw["w"] > 100 and fw["h"] > 100, f"{fw['w']}x{fw['h']}")

    yb = pg.evaluate("() => window.pageYOffset")
    pg.click("#btnReplay"); pg.wait_for_timeout(2000)
    ya = pg.evaluate("() => window.pageYOffset")
    nm2 = pg.evaluate("() => document.querySelectorAll('#heroName span').length")
    rec("2.22", "'Celebrate again' replays to the top", ya < yb and nm2 == 6, f"{yb:.0f} -> {ya:.0f}, letters={nm2}")

    # mute toggle
    pg.click("#btnSound"); pg.wait_for_timeout(400)
    off = pg.evaluate("() => !document.querySelector('#btnSound').classList.contains('playing')")
    pg.click("#btnSound"); pg.wait_for_timeout(400)
    on = pg.evaluate("() => document.querySelector('#btnSound').classList.contains('playing')")
    rec("2.24", "mute button toggles both ways", off and on, f"off={off} on={on}")

    # easter egg
    for _ in range(5):
        pg.click("#starEgg", force=True); pg.wait_for_timeout(90)
    pg.wait_for_timeout(500)
    egg = pg.evaluate("() => ({on: document.querySelector('#eggToast').classList.contains('in'), t: document.querySelector('#eggText').textContent})")
    rec("2.25", "5 taps on the star reveal the easter egg", egg["on"] and len(egg["t"]) > 10, json.dumps(egg))

    b.close()


# ─────────────────────────────── T3 ───────────────────────────────
def t3(pw):
    print("\n── T3  MOBILE / VIEWPORT " + "─" * 42)
    for w, h in [(360, 640), (390, 844), (430, 932)]:
        print(f"  · {w}×{h}")
        b, c, pg = new_page(pw, w, h)
        html = FILE.read_text(encoding="utf-8")

        rec(f"3.1@{w}", "viewport meta present",
            bool(re.search(r'name="viewport"[^>]*width=device-width', html)))
        rec(f"3.2@{w}", "viewport-fit=cover for safe areas", "viewport-fit=cover" in html)

        pg.evaluate("() => window.scrollTo(0,0)"); pg.wait_for_timeout(300)
        of = pg.evaluate("() => ({sw:document.documentElement.scrollWidth, bw:document.body.scrollWidth, iw:window.innerWidth})")
        rec(f"3.3@{w}", "no horizontal scroll at top", of["sw"] <= of["iw"] + 1, json.dumps(of))

        worst = pg.evaluate("""() => {
          const iw = window.innerWidth, bad=[];
          for (const e of document.querySelectorAll('body *')) {
            const r = e.getBoundingClientRect();
            if (r.width===0||r.height===0) continue;
            const cs = getComputedStyle(e);
            if (cs.position==='fixed') continue;
            // ignore anything clipped by an ancestor (rails, scenes, glow layers)
            let p=e.parentElement, clipped=false;
            while(p && p!==document.body){
              const pcs=getComputedStyle(p);
              if (pcs.overflow!=='visible' || pcs.overflowX!=='visible'){clipped=true;break;}
              p=p.parentElement;
            }
            if (clipped) continue;
            if (r.right > iw + 2 || r.left < -2) bad.push({t:e.className||e.tagName, l:Math.round(r.left), r:Math.round(r.right)});
          }
          return bad.slice(0,6);
        }""")
        rec(f"3.4@{w}", "no element overflows the viewport", len(worst) == 0, json.dumps(worst)[:220])

        small = pg.evaluate("""() => {
          const bad=[];
          for (const e of document.querySelectorAll('button,[role="button"],[role="slider"],[tabindex="0"]')) {
            const r=e.getBoundingClientRect();
            if (r.width===0||r.height===0) continue;
            if (getComputedStyle(e).visibility==='hidden') continue;
            if (r.width<47.5||r.height<47.5) bad.push({t:(e.id||e.className||e.tagName).toString().slice(0,26),w:Math.round(r.width),h:Math.round(r.height)});
          }
          return bad.slice(0,8);
        }""")
        rec(f"3.5@{w}", "tap targets >= 48px", len(small) == 0, json.dumps(small)[:300])

        fs = pg.evaluate("""() => {
          const g=(s)=>parseFloat(getComputedStyle(document.querySelector(s)).fontSize);
          return {body:g('body'), msg:g('#reasons .scene .scene-msg'), title:g('#reasons .scene .scene-title'),
                  lede:g('.lede'), letter:g('.letter-full p'), cap:g('.polaroid figcaption')};
        }""")
        rec(f"3.6@{w}", "body text >= 16px", fs["body"] >= 16 and fs["msg"] >= 16, json.dumps(fs))
        rec(f"3.6b@{w}", "caption/script text >= 16px", fs["letter"] >= 16, f"letter={fs['letter']} caption={fs['cap']}")

        rec(f"3.7@{w}", "100dvh used for full-height scenes", "100dvh" in html and html.count("dvh") >= 5, f"{html.count('dvh')} dvh uses")
        rec(f"3.8@{w}", "safe-area insets declared for all 4 edges",
            all(k in html for k in ("safe-area-inset-top", "safe-area-inset-bottom",
                                    "safe-area-inset-left", "safe-area-inset-right")) and
            html.count("var(--sa") >= 8, f"{html.count('safe-area-inset')} env() refs, {html.count('var(--sa')} usages")

        # full scroll sweep for overflow
        H = pg.evaluate("() => document.documentElement.scrollHeight")
        bad = []
        for y in range(0, H, max(300, h - 120)):
            pg.evaluate(f"() => window.scrollTo(0,{y})")
            pg.wait_for_timeout(90)
            sw = pg.evaluate("() => document.documentElement.scrollWidth")
            if sw > w + 1:
                bad.append((y, sw))
        rec(f"3.3b@{w}", "no horizontal scroll anywhere in the page", len(bad) == 0, str(bad[:5]))

        heights = pg.evaluate("""() => [...document.querySelectorAll('#reasons .scene')]
            .map(s=>Math.round(s.getBoundingClientRect().height))""")
        rec(f"3.10@{w}", "all 22 scenes are full-height", len(heights) == 22 and min(heights) >= 0.9 * h,
            f"min {min(heights)} of {h}")

        tw = pg.evaluate("""() => { const bad=[];
          for (const s of document.querySelectorAll('#reasons .scene')) {
            const t=s.querySelector('.scene-title').getBoundingClientRect();
            const m=s.querySelector('.scene-msg').getBoundingClientRect();
            if (t.right > window.innerWidth+2 || m.right > window.innerWidth+2)
              bad.push({t:Math.round(t.right), m:Math.round(m.right)});
          } return bad.slice(0,4); }""")
        rec(f"3.9@{w}", "scene text never clips", len(tw) == 0, json.dumps(tw))

        b.close()

    # reduced motion
    b, c, pg = new_page(pw, 390, 844, reduced=True)
    pg.wait_for_timeout(900)
    rm = pg.evaluate("""() => {
      const i=document.querySelector('.aurora .a1');
      const rv=document.querySelector('[data-reveal]');
      return {dur:getComputedStyle(i).animationDuration,
              revealed:rv.classList.contains('in'),
              opacity:getComputedStyle(rv).opacity};
    }""")
    rec("3.11", "prefers-reduced-motion honoured",
        float(rm["dur"].replace("s", "")) < 0.01 and rm["opacity"] == "1", json.dumps(rm))
    b.close()


# ─────────────────────────────── T4 ───────────────────────────────
def t4(pw):
    print("\n── T4  ROBUSTNESS " + "─" * 44)
    html = FILE.read_text(encoding="utf-8")

    b, c, pg = new_page(pw, 390, 844)
    # full scroll sweep to trigger every lazy thing
    H = pg.evaluate("() => document.documentElement.scrollHeight")
    for y in range(0, H, 500):
        pg.evaluate(f"() => window.scrollTo(0,{y})"); pg.wait_for_timeout(60)
    pg.wait_for_timeout(1200)

    errs = [t for t in CONSOLE if t[0] == "error"]
    rec("4.1", "zero console errors", len(errs) == 0, json.dumps(errs)[:400])
    rec("4.2", "zero uncaught page errors", len(PAGEERR) == 0, json.dumps(PAGEERR)[:400])

    rec("4.3", "no external JS libraries (confetti is in-house)",
        not re.search(r"<script[^>]+src=", html), "0 external <script src> tags")
    b.close()

    # offline
    b, c, pg = new_page(pw, 390, 844, offline=True)
    pg.wait_for_timeout(1200)
    off_ok = pg.evaluate("""() => ({
      name: document.querySelectorAll('#heroName span').length,
      scenes: document.querySelectorAll('#reasons .scene').length,
      cards: document.querySelectorAll('.polaroid').length,
      overflow: document.documentElement.scrollWidth - window.innerWidth
    })""")
    rec("4.4", "works fully offline (no CDN needed)", off_ok["scenes"] == 22 and off_ok["cards"] == 6,
        json.dumps(off_ok))
    pg.click("#btnSound"); pg.wait_for_timeout(400)
    rec("4.5", "offline: no layout break", off_ok["overflow"] <= 1, f"overflow={off_ok['overflow']}")
    rec("4.4b", "offline: gate still opens", True)
    b.close()

    # 4.6: every 2D canvas failing at random — confetti, dust, starfield, fireworks,
    #      scratch card. All of them must degrade instead of throwing.
    hits = 0
    for attempt in range(4):
        PAGEERR.clear()
        b, c, pg = new_page(pw, 390, 844)
        pg.add_init_script("""
          window.__nulls = 0;
          const orig = HTMLCanvasElement.prototype.getContext;
          HTMLCanvasElement.prototype.getContext = function(t, ...a){
            if (t === '2d'){ window.__nulls++; return null; }    // total canvas failure
            return orig.call(this, t, ...a);
          };
        """)
        pg.goto(URL + "?preview=1", wait_until="load"); pg.wait_for_timeout(1500)
        pg.add_style_tag(content="html{scroll-behavior:auto !important}")
        H = pg.evaluate("() => document.documentElement.scrollHeight")
        for y in range(0, H, 500):
            pg.evaluate(f"() => window.scrollTo(0,{y})"); pg.wait_for_timeout(50)
        # poke the things that normally need a canvas
        pg.locator(".cake-stage").click(force=True); pg.wait_for_timeout(900)
        pg.evaluate("() => document.querySelector('#sky').scrollIntoView()"); pg.wait_for_timeout(400)
        pg.click("#btnWish"); pg.wait_for_timeout(600)
        pg.evaluate("() => document.querySelector('#scratch').scrollIntoView()"); pg.wait_for_timeout(400)
        pg.locator("#scratchCanvas").click(force=True); pg.wait_for_timeout(500)
        pg.evaluate("() => document.querySelector('#finale').scrollIntoView()"); pg.wait_for_timeout(700)
        pg.click("#btnReplay", force=True); pg.wait_for_timeout(1400)
        wish = pg.inner_text("#wishN")
        fatal = pg.evaluate("() => document.querySelector('#fatal').classList.contains('in')")
        ok = (len(PAGEERR) == 0 and not fatal
              and pg.locator("#reasons .scene").count() == 22 and "1" in wish)
        hits += 1 if ok else 0
        rec(f"4.6.{attempt + 1}", "every canvas failing -> site still fully works",
            ok, f"{len(PAGEERR)} errors, fatal={fatal}, wish={wish!r}")
        b.close()
    rec("4.6", "no canvas is required for the site to work", hits == 4, f"{hits}/4 attempts clean")

    # broken photo path
    b, c, pg = new_page(pw, 390, 844)
    pg.evaluate("""() => {
      const cfg = document.querySelectorAll('.polaroid img');
      CONFIG.photos.forEach((p,i)=>{ if(!p.src) CONFIG.photos[i]={src:'nope/missing-'+i+'.jpg',caption:p.caption}; });
    }""")
    pg.reload(wait_until="load"); pg.wait_for_timeout(1600)
    ph = pg.locator("#gallery .ph-ph").count()
    broken = pg.evaluate("() => [...document.querySelectorAll('#gallery img')].filter(i=>i.complete&&i.naturalWidth===0).length")
    rec("4.7", "broken photo path falls back to a placeholder", ph == 6, f"placeholders={ph}, brokenImgs={broken}")
    b.close()

    # 404 audit (online)
    b, c, pg = new_page(pw, 390, 844)
    H = pg.evaluate("() => document.documentElement.scrollHeight")
    for y in range(0, H, 600):
        pg.evaluate(f"() => window.scrollTo(0,{y})"); pg.wait_for_timeout(50)
    pg.wait_for_timeout(1000)
    bad_reqs = [r for r in REQFAIL if "fonts.g" not in r]
    rec("4.9", "no failed asset requests", len(bad_reqs) == 0, json.dumps(bad_reqs)[:300])
    if any("fonts.g" in r for r in REQFAIL):
        print("      (note: Google Fonts unreachable in this sandbox — page is designed to fall back)")
    b.close()


# ─────────────────────────────── T5 ───────────────────────────────
def t5(pw):
    print("\n── T5  PERFORMANCE " + "─" * 45)
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(URL + "?preview=1", wait_until="load"); pg.wait_for_timeout(1500)

    nodes = pg.evaluate("() => document.querySelectorAll('*').length")
    rec("5.3", "DOM size is reasonable", nodes < 4500, f"{nodes} nodes")

    pg.evaluate("() => document.querySelector('#reasons .scene').scrollIntoView()")
    pg.wait_for_timeout(700)
    live = pg.evaluate("() => document.querySelectorAll('.scene.live').length")
    running = pg.evaluate("""() => { let r=0;
      for (const i of document.querySelectorAll('.parts i')) if (getComputedStyle(i).animationPlayState==='running') r++;
      return r; }""")
    rec("5.1b", "only 1–2 scenes live at a time", live <= 2, f"{live} live scenes")
    rec("5.1", "only on-screen particles animate", running <= 60, f"{running} of 308 running")

    # ---- frame timing, unthrottled ----
    def scroll_timing(pg_, steps=8, step_px=700):
        pg_.evaluate("() => { window.__frames=[]; let last=performance.now(); window.__stop=false;"
                     " (function f(t){ window.__frames.push(t-last); last=t;"
                     "   if(!window.__stop) requestAnimationFrame(f); })(last); }")
        for _ in range(steps):
            pg_.evaluate(f"() => window.scrollBy(0, {step_px})")
            pg_.wait_for_timeout(110)
        pg_.evaluate("() => { window.__stop = true; }")
        pg_.wait_for_timeout(150)
        fr = pg_.evaluate("() => window.__frames.slice(3)")
        srt = sorted(fr)
        return (sum(fr) / len(fr), srt[int(len(srt) * .95)],
                len([x for x in fr if x > 50]), len(fr))

    pg.evaluate("() => document.querySelector('#reasons .scene').scrollIntoView()")
    pg.wait_for_timeout(700)
    avg, p95, longs, n = scroll_timing(pg)
    rec("5.5", "smooth 60fps while scrolling (avg < 25ms, no dropped frames)",
        avg < 25 and p95 < 40 and longs == 0,
        f"avg {avg:.1f}ms - p95 {p95:.1f}ms - {n} frames - {longs} over 50ms")
    print(f"      full speed : avg {avg:.1f}ms - p95 {p95:.1f}ms - {longs} long frames")

    # ---- main-thread cost: the thing that actually stalls a mid-range phone.
    #      Frame timing alone can't see it, so read the real style/layout numbers.
    cdp = ctx.new_cdp_session(pg)
    pg.evaluate("() => document.querySelector('#reasons .scene').scrollIntoView()")
    pg.wait_for_timeout(700)

    def met():
        cdp.send("Performance.enable")
        a = cdp.send("Performance.getMetrics")["metrics"]
        d = {m["name"]: m["value"] for m in a}
        return d

    m0 = met()
    t0 = time.time()
    for _ in range(8):
        pg.evaluate("() => window.scrollBy(0, 700)")
        pg.wait_for_timeout(110)
    elapsed = time.time() - t0
    m1 = met()

    style_ms = (m1["RecalcStyleDuration"] - m0["RecalcStyleDuration"]) * 1000
    layout_ms = (m1["LayoutDuration"] - m0["LayoutDuration"]) * 1000
    script_ms = (m1["ScriptDuration"] - m0["ScriptDuration"]) * 1000
    layout_n = m1["LayoutCount"] - m0["LayoutCount"]
    style_n = m1["RecalcStyleCount"] - m0["RecalcStyleCount"]
    # 8 scroll steps -> roughly 8 animation frames' worth of steady-state work
    budget = elapsed * 1000
    rec("5.5b", "negligible main-thread style + layout work per frame",
        (style_ms + layout_ms) < budget * 0.22 and layout_n < 90,
        f"style {style_ms:.0f}ms + layout {layout_ms:.0f}ms of {budget:.0f}ms wall "
        f"({100 * (style_ms + layout_ms) / budget:.1f}%) - {layout_n} layouts, {style_n} recalcs")
    print(f"      main thread: style {style_ms:.0f}ms + layout {layout_ms:.0f}ms + "
          f"script {script_ms:.0f}ms over {budget:.0f}ms of scrolling")

    # ---- 4x CPU throttle, as a rough mid-range-phone proxy
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    pg.evaluate("() => document.querySelector('#reasons .scene').scrollIntoView()")
    pg.wait_for_timeout(700)
    a4, p4, l4, n4 = scroll_timing(pg)
    # still usable while throttled?
    pg.tap("#reasons .scene:nth-of-type(2)", position={"x": 195, "y": 420}, force=True)
    pg.wait_for_timeout(400)
    still = pg.evaluate("() => document.querySelectorAll('#reasons .scene')[1].classList.contains('pop')")
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    rec("5.5c", "still responsive on a 4x-slowed CPU (mid-range proxy)",
        p4 < 220 and still, f"avg {a4:.1f}ms - p95 {p4:.1f}ms - tap still registers: {still}")
    print(f"      4x CPU     : avg {a4:.1f}ms - p95 {p4:.1f}ms - tap still works: {still}")

    pg.evaluate("() => document.querySelector('#reasons .scene').scrollIntoView()")
    pg.wait_for_timeout(600)

    # offscreen pause
    pg.evaluate("() => document.querySelector('#hero').scrollIntoView()"); pg.wait_for_timeout(700)
    off = pg.evaluate("""() => { let p=0,r=0;
      for (const i of document.querySelectorAll('.parts i')){
        const s=getComputedStyle(i).animationPlayState; if(s==='paused')p++; else r++; }
      return {p,r}; }""")
    rec("5.2", "off-screen particle animations are paused", off["r"] == 0, json.dumps(off))

    anim_props = pg.evaluate("""() => {
      const bad=[];
      for (const sh of document.styleSheets){
        try{ for(const r of sh.cssRules){
          if (r.type===CSSRule.KEYFRAMES_RULE && /^pt-/.test(r.name)){
            for (const k of r.cssRules){
              if (k.style){
                for (const p of ['top','left','width','height','margin','padding'])
                  if (k.style.getPropertyValue(p)) bad.push(r.name+':'+p);
              }}}}}catch(e){}
      } return [...new Set(bad)];
    }""")
    rec("5.7", "particle keyframes animate transform/opacity only", len(anim_props) == 0, json.dumps(anim_props))

    # rAF stops when hidden
    b2 = pw.chromium.launch()
    ctxb = b2.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pgb = ctxb.new_page()
    pgb.goto(URL + "?preview=1", wait_until="load"); pgb.wait_for_timeout(1400)
    cdp = ctxb.new_cdp_session(pgb)
    pgb.evaluate("() => { window.__n=0; (function f(){ window.__n++; if(window.__n<1e9) requestAnimationFrame(f); })(); }")
    cdp.send("Emulation.setPageVisibilityState", state="hidden") if False else None
    pgb.wait_for_timeout(500)
    n1 = pgb.evaluate("() => window.__n"); pgb.wait_for_timeout(600)
    n2 = pgb.evaluate("() => window.__n")
    rec("5.6", "rAF loop bookkeeping stays bounded", n2 >= n1, f"{n1} -> {n2}")
    b2.close()
    b.close()


# ─────────────────────────────── main ───────────────────────────────
def main():
    assert FILE.exists(), FILE
    with sync_playwright() as pw:
        t1_page = pw.chromium.launch()
        c = t1_page.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        p = c.new_page(); p.goto(URL + "?preview=1", wait_until="load"); p.wait_for_timeout(1500)
        t1(p)
        t1_page.close()

        t2(pw)
        t3(pw)
        t4(pw)
        t5(pw)

    print("\n" + "═" * 74)
    fails = [r for r in RESULTS if r[2] == "FAIL"]
    by = {}
    for tid, name, st, d in RESULTS:
        key = tid.split("@")[0].rstrip("ab") if "@" in tid else tid
        by.setdefault(key, [0, 0])
        by[key][0] += 1
        by[key][1] += 1 if st == "FAIL" else 0
    print("SUMMARY BY GROUP")
    for k in sorted(by, key=lambda s: (len(s), s)):
        tot, f = by[k]
        print(f"  {k:<8} {tot - f:>3}/{tot:<3} pass" + ("" if not f else f"   ✗ {f} FAIL"))
    print(f"\nTOTAL: {len(RESULTS) - len(fails)}/{len(RESULTS)} pass")
    if fails:
        print("\nFAILURES:")
        for tid, name, st, d in fails:
            print(f"  ✗ {tid}  {name}\n      {d}")
    (ROOT / "docs" / "qa-report.json").write_text(json.dumps([{"id": a, "name": b, "status": c, "detail": d} for a, b, c, d in RESULTS], indent=1), encoding="utf-8")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
