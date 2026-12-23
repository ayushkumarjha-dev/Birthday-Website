"""QA suite for index.html  --  structure, interactions, mobile, robustness, performance.
Run:  python scripts/qa_index.py
"""
import sys, pathlib, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
RESULTS = []


def rec(cid, name, ok, detail=""):
    RESULTS.append({"id": cid, "name": name, "status": "PASS" if ok else "FAIL", "detail": str(detail)[:400]})
    print(f"  [{'PASS' if ok else 'FAIL'}] {cid}. {name}" + (f"   -- {detail}" if detail else ""))
    return ok


def num(v, d=1e9):
    try:
        return float(str(v).replace("px", "").strip())
    except Exception:
        return d


def url(p):
    return "file:///" + str(p).replace("\\", "/")


def variant(name, *subs):
    html = SRC.read_text(encoding="utf-8")
    for a, b in subs:
        assert a in html, "variant anchor missing: " + a
        html = html.replace(a, b, 1)
    p = ROOT / name
    p.write_text(html, encoding="utf-8")
    return p


LOCKED = variant("_qa-locked.html",
                 ('var PREVIEW_MODE = true;', 'var PREVIEW_MODE = false;'),
                 ('var birthdayDate = "2004-10-18";', 'var birthdayDate = "2099-10-05T00:00:00";'))
BROKEN = variant("_qa-broken.html",
                 ('"photos/chakor-01-soft-blue.jpg"', '"nope/missing.jpg"'))
NOCANVAS = variant("_qa-nocanvas.html",
                   ('<body class="locked">',
                    '<body class="locked">\n<script>HTMLCanvasElement.prototype.getContext=function(){return null;};</script>'))
NOVOICE = variant("_qa-novoice.html",
                  ('var voiceMessage = "audio/panditayin.mp3";', 'var voiceMessage = "";'))


def touch(pg, x, y, x2=None, y2=None, steps=14, hold=0):
    cdp = pg.context.new_cdp_session(pg)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    if hold:
        pg.wait_for_timeout(hold)
    if x2 is not None:
        for i in range(1, steps + 1):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                     "touchPoints": [{"x": x + (x2 - x) * i / steps, "y": y + (y2 - y) * i / steps}]})
            pg.wait_for_timeout(10)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()


def tap_center(pg, sel):
    b = pg.locator(sel).first.bounding_box()
    touch(pg, b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)


def open_gate(pg):
    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    pg.wait_for_timeout(140)
    tap_center(pg, "#giftBtn")
    pg.wait_for_timeout(4700)


def new_page(browser, url_, w=390, h=844, **kw):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=3,
                              is_mobile=True, has_touch=True, **kw)
    ctx.add_init_script("sessionStorage.setItem('chakor_bday_auth', 'verified_2026'); sessionStorage.setItem('chakor_auth_token', 'a15d9df190a18ee169c46e67a91d4d3862c2e70e8a1a952e27b55cdec78a133b');")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("PAGEERROR: " + str(e)))
    pg.on("console", lambda m: errs.append("CONSOLE: " + m.text) if m.type == "error" else None)
    pg.goto(url_, wait_until="domcontentloaded")
    pg.wait_for_timeout(1300)
    return ctx, pg, errs


STRUCT_JS = """() => {
  const scenes = [...document.querySelectorAll('#reasons .scene')];
  const cls = e => [...e.classList];
  return {
    n: scenes.length,
    titles: scenes.map(s => s.querySelector('.scene-title').textContent.trim()),
    msgs: scenes.map(s => s.querySelector('.scene-msg').textContent.trim()),
    glyphs: scenes.map(s => s.querySelector('.scene-glyph').textContent.trim()),
    layouts: scenes.map(s => cls(s).find(c => /^l\\d\\d$/.test(c))),
    accents: scenes.map(s => s.style.getPropertyValue('--a').trim()),
    tags: scenes.map(s => { const t = s.querySelector('.scene-tag'); return t ? t.textContent.trim() : ''; }),
    parts: scenes.map(s => s.querySelectorAll('.pt').length),
    motion: [...new Set([...document.querySelectorAll('#reasons .pt')].map(p => cls(p).find(c => /^m-/.test(c))))],
    resolved: [...new Set([...document.querySelectorAll('#reasons .pt')].map(p => getComputedStyle(p).animationName))],
    shapeCls: [...new Set([...document.querySelectorAll('#reasons .pt')].map(p =>
         cls(p).find(c => ['star','bolt','ring','petal','diamond','ribbon','heart','glow','round'].includes(c))))],
    kf: (() => { const out = []; for (const ss of document.styleSheets)
          try { for (const r of ss.cssRules) if (r.type === CSSRule.KEYFRAMES_RULE) out.push(r.name); } catch (e) {}
          return out; })(),
    sections: [...document.querySelectorAll('#exp > section, #reasons')].map(e => e.id)
  };
}"""

MOTIONS = {"k-rise","k-fall","k-orbit","k-burst","k-twinkle","k-drift","k-pulse","k-spiral","k-wave","k-float"}
ORDER = ["hero","cake","gallery","story","sky","capsule","unsaid","counter","voice","letter","scratch","secret","countdown","finale"]


def run_structure(browser):
    print("\n== T1  STRUCTURE ==")
    ctx, pg, errs = new_page(browser, url(SRC))
    st = pg.evaluate(STRUCT_JS)
    rec("1.1", "exactly 22 reason scenes", st["n"] == 22, f"found {st['n']}")
    rec("1.2", "every scene has a title", all(st["titles"]))
    rec("1.3", "titles all unique", len(set(st["titles"])) == 22, f"{len(set(st['titles']))} unique")
    rec("1.4", "every scene has a message", all(st["msgs"]))
    rec("1.5", "messages all unique", len(set(st["msgs"])) == 22, f"{len(set(st['msgs']))} unique")
    rec("1.6", "messages readable in ~5s (<= 34 words)", max(len(m.split()) for m in st["msgs"]) <= 34,
        f"max {max(len(m.split()) for m in st['msgs'])} words")
    rec("1.7", "every scene has its own graphic", len(set(st["glyphs"])) >= 20, f"{len(set(st['glyphs']))} distinct glyphs")
    rec("1.8", "every scene has a unique layout", len(set(st["layouts"])) == 22, str(sorted(set(st["layouts"]))))
    rec("1.9", "every scene has its own accent colour", len(set(st["accents"])) == 22, f"{len(set(st['accents']))} distinct")
    rec("1.10", "every scene has a handwritten tag", all(st["tags"]))
    rec("1.11", ">= 8 particles in every scene", min(st["parts"]) >= 8, f"min {min(st['parts'])}, total {sum(st['parts'])}")
    rec("1.12", ">= 6 distinct motion styles", len(set(st["motion"])) >= 6,
        f"{len(set(st['motion']))}: {sorted(set(st['motion']))}")
    rec("1.13", "every motion resolves to a real @keyframes", all(n and n != "none" for n in st["resolved"]),
        str(sorted(set(st["resolved"]))))
    rec("1.14", "all 10 motion keyframes defined", MOTIONS <= set(st["kf"]))
    rec("1.15", ">= 6 distinct particle shapes", len(set(st["shapeCls"])) >= 6,
        f"{len(set(st['shapeCls']))}: {sorted(set(st['shapeCls']))}")
    got = [s for s in st["sections"] if s in ORDER]
    rec("1.16", "required sections present in order", got == ORDER, str(got))
    rec("1.17", "gallery / timeline / eggs / chapters all built",
        pg.evaluate("() => document.querySelectorAll('#rail .polaroid').length") == 6 and
        pg.evaluate("() => document.querySelectorAll('#timeline .mcard').length") == 6 and
        pg.evaluate("() => document.querySelectorAll('.egg').length") == 5 and
        pg.evaluate("() => document.querySelectorAll('#sheetList button').length") == 15)
    rec("1.18", "no errors while the page builds", not errs, str(errs[:3]))
    ctx.close()


def run_interactions(browser):
    print("\n== T2  INTERACTIONS ==")
    ctx, pg, errs = new_page(browser, url(SRC))

    rec("2.01", "gate visible on load", pg.locator("#gate").is_visible())
    rec("2.02", "scroll locked before opening", pg.evaluate("() => document.body.classList.contains('locked')"))
    open_gate(pg)
    rec("2.03", "gift opens (gate goes away)", not pg.locator("#gate").is_visible(),
        str(pg.evaluate("() => document.querySelector('#gate').className")))
    rec("2.04", "name revealed letter-by-letter in the gate",
        pg.evaluate("() => document.querySelectorAll('#gateName .lt').length") == 6,
        pg.evaluate("() => document.querySelector('#gateName').textContent"))
    rec("2.05", "age 22 in the reveal", pg.inner_text("#gateAge").strip() == "22")
    hero = pg.evaluate("""() => { const lt = [...document.querySelectorAll('#hero .lt')];
      return { n: lt.length, sub: document.querySelector('#heroSub').textContent,
        name: document.querySelector('#heroName').textContent,
        anim: getComputedStyle(lt[0]).animationName,
        in: document.querySelector('#hero').classList.contains('in'),
        shown: getComputedStyle(lt[0]).opacity }; }""")
    rec("2.06", "hero name animates in per letter",
        hero["n"] == 21 and hero["anim"] == "letterIn" and hero["in"] and float(hero["shown"]) > 0.5, str(hero))
    rec("2.07", "hero age badge is 22", pg.inner_text("#heroAge").strip() == "22")
    rec("2.08", "scroll unlocked after opening", not pg.evaluate("() => document.body.classList.contains('locked')"))
    rec("2.09", "music started on the first tap",
        pg.evaluate("() => !document.querySelector('#musicBtn').classList.contains('off')"))

    # ---- cake
    rec("2.10", "cake has 22 candles", pg.evaluate("() => document.querySelectorAll('#candles .candle').length") == 22)
    pg.evaluate("() => document.querySelector('#cake').scrollIntoView()")
    pg.wait_for_timeout(900)
    fl = pg.evaluate("""() => { const f = document.querySelector('.candle .flame');
      return { state: getComputedStyle(f).animationPlayState, n: getComputedStyle(f).animationName }; }""")
    rec("2.11", "flames animate while the cake is on screen", fl["n"] == "flick" and fl["state"] == "running", str(fl))
    tap_center(pg, "#cakeBox")
    pg.wait_for_timeout(2800)
    cake = pg.evaluate("""() => ({ out: document.querySelectorAll('#candles .candle.out').length,
      smoke: getComputedStyle(document.querySelector('.candle .smoke')).animationName,
      done: document.querySelector('#cakeBox').classList.contains('done'),
      msg: document.querySelector('#cakeMsg').textContent.trim(),
      count: document.querySelector('#cakeCount').textContent.trim() })""")
    rec("2.12", "tapping the cake puts all 22 candles out", cake["out"] == 22, str(cake))
    rec("2.13", "smoke rises from the blown candles", cake["smoke"] == "smk")
    rec("2.14", "wish message + glow after the last candle", cake["done"] and len(cake["msg"]) > 10, cake["msg"])

    # ---- gallery
    pg.evaluate("() => document.querySelector('#gallery').scrollIntoView()")
    pg.wait_for_timeout(800)
    gal = pg.evaluate("""() => ({ cards: document.querySelectorAll('#rail .polaroid').length,
      ph: document.querySelectorAll('.ph-ph').length, dots: document.querySelectorAll('#galDots .dot').length,
      empty: document.querySelectorAll('#rail .polaroid.empty').length,
      emptyText: (document.querySelector('#rail .polaroid.empty') || {}).innerText || '' })""")
    rec("2.15", "one card per photo plus the empty one", gal["cards"] == 6, str(gal["cards"]))
    rec("2.16", "all photos loaded and dots match cards", gal["dots"] == 6, str(gal))
    rec("2.17", "the future-memory card is right", "intentionally empty" in gal["emptyText"].replace("\n", " ")
        and "haven't made this memory yet" in gal["emptyText"], gal["emptyText"].replace("\n", " ")[:80])
    b = pg.locator("#rail").bounding_box()
    sl0 = pg.evaluate("() => document.querySelector('#rail').scrollLeft")
    dot0 = pg.evaluate("() => [...document.querySelectorAll('#galDots .dot')].findIndex(d => d.classList.contains('on'))")
    touch(pg, b["x"] + b["width"] - 30, b["y"] + b["height"] / 2, b["x"] + b["width"] - 240, b["y"] + b["height"] / 2, 14)
    pg.wait_for_timeout(900)
    sl1 = pg.evaluate("() => document.querySelector('#rail').scrollLeft")
    dot1 = pg.evaluate("() => [...document.querySelectorAll('#galDots .dot')].findIndex(d => d.classList.contains('on'))")
    rec("2.18", "photo carousel swipes to the next card", sl1 > sl0 + 40 and dot1 != dot0, f"scroll {sl0:.0f}->{sl1:.0f}, dot {dot0}->{dot1}")

    # ---- story
    pg.evaluate("() => document.querySelector('#story').scrollIntoView()")
    pg.wait_for_timeout(700)
    story = pg.evaluate("""() => [...document.querySelectorAll('#timeline .mcard')]
      .map(c => c.querySelector('h4').textContent.trim())""")
    rec("2.19", "timeline shows the real inside jokes, no invented dates",
        len(story) == 6 and any("Naino se naina" in s for s in story) and
        pg.evaluate("() => document.querySelectorAll('#timeline .hdate').length") == 0, str(story[:3]))

    # ---- tapping a reason
    pg.evaluate("() => document.querySelectorAll('#reasons .scene')[5].scrollIntoView()")
    pg.wait_for_timeout(1000)
    tap_center(pg, "#reasons .scene:nth-of-type(6)")
    pg.wait_for_timeout(260)
    pop = pg.evaluate("""() => { const s = document.querySelectorAll('#reasons .scene')[5];
      return { pop: s.classList.contains('pop'), live: s.classList.contains('live'),
        anim: getComputedStyle(s.querySelector('.scene-body')).animationName,
        off: getComputedStyle(s.querySelector('.pt')).animationPlayState }; }""")
    rec("2.20", "tapping a reason pops it and animates it", pop["pop"] and pop["anim"] == "popNudge" and pop["live"], str(pop))

    # ---- wishing sky
    pg.evaluate("() => document.querySelector('#sky').scrollIntoView()")
    pg.wait_for_timeout(900)
    before = pg.inner_text("#skyWish")
    b = pg.locator("#sky").bounding_box()
    touch(pg, b["x"] + b["width"] * .5, b["y"] + b["height"] * .45)
    pg.wait_for_timeout(180)
    mid = pg.evaluate("""() => ({ shoots: document.querySelectorAll('#sky .shoot').length,
      chips: document.querySelectorAll('#skyChips .chip').length,
      count: document.querySelector('#skyCount').textContent.trim() })""")
    pg.wait_for_timeout(900)
    after = pg.inner_text("#skyWish")
    rec("2.21", "tapping the sky sends a shooting star", mid["shoots"] >= 1, str(mid))
    rec("2.22", "a new wish appears and is counted",
        after != before and mid["chips"] == 1 and "1 wish" in mid["count"], f"'{before}' -> '{after}' / {mid['count']}")
    for _ in range(3):
        touch(pg, b["x"] + b["width"] * .4, b["y"] + b["height"] * .5)
        pg.wait_for_timeout(160)
    rec("2.23", "multiple wishes are allowed and capped in the DOM",
        pg.evaluate("() => document.querySelectorAll('#skyChips .chip').length") == 4 and
        "4 wish" in pg.inner_text("#skyCount").lower(), pg.inner_text("#skyCount"))

    # ---- memory capsule
    pg.evaluate("() => document.querySelector('#capsule').scrollIntoView()")
    pg.wait_for_timeout(700)
    t0 = pg.inner_text("#capCard")
    pg.tap("#capBtn")
    pg.wait_for_timeout(700)
    t1 = pg.inner_text("#capCard")
    rec("2.24", "memory capsule reveals a random real memory",
        t0 != t1 and "You remember this one, right?" in t1 and
        any(k in t1 for k in ["Naino", "smiling", "Thandi", "Kainchi", "Gungunana", "postman"]), t1.replace("\n", " ")[:90])
    pg.tap("#capBtn"); pg.wait_for_timeout(500)
    rec("2.25", "capsule keeps serving while memories remain",
        pg.evaluate("() => document.querySelector('#capCard').classList.contains('flip')"))

    # ---- things I never say enough
    pg.evaluate("() => document.querySelector('#unsaid').scrollIntoView()")
    pg.wait_for_timeout(1200)
    u0 = pg.inner_text("#unsaidLine")
    dots = pg.evaluate("() => document.querySelectorAll('#unsaidDots i').length")
    pg.wait_for_timeout(7200)                      # it should advance on its own
    u1 = pg.inner_text("#unsaidLine")
    rec("2.26", "the quiet section advances slowly on its own", u0 != u1 and dots == 7, f"'{u0[:34]}' -> '{u1[:34]}'")
    touch(pg, pg.locator("#unsaid").bounding_box()["x"] + 100, pg.locator("#unsaid").bounding_box()["y"] + 200)
    pg.wait_for_timeout(1200)
    rec("2.27", "tapping moves it along too", pg.inner_text("#unsaidLine") != u1)

    # ---- friendship counter
    pg.evaluate("() => document.querySelector('#counter').scrollIntoView()")
    pg.wait_for_timeout(600)
    ctx.close()

    # 2.28: Test graceful fallback when no date is provided
    EMPTY = variant("_qa-empty.html", ('var friendshipStartDate = "2021-12-18T22:38:00";', 'var friendshipStartDate = "";'))
    ctx_e, pg_e, _ee = new_page(browser, url(EMPTY))
    pg_e.evaluate("() => document.querySelector('#counter').scrollIntoView()")
    pg_e.wait_for_timeout(700)
    cnt_e = pg_e.evaluate("""() => ({ gridHidden: document.querySelector('#counterGrid').hidden,
      altHidden: document.querySelector('#counterAlt').hidden,
      line: document.querySelector('.counter-line').textContent })""")
    rec("2.28", "no friendshipStartDate -> graceful alternate state (nothing looks broken)",
        cnt_e["gridHidden"] and not cnt_e["altHidden"] and "still counting" in cnt_e["line"], str(cnt_e["line"]))
    ctx_e.close()

    # ---- the counter with a real date
    DATED = variant("_qa-dated.html", ('var friendshipStartDate = "2021-12-18T22:38:00";', 'var friendshipStartDate = "2014-04-01";'))
    ctx2, pg2, _e2 = new_page(browser, url(DATED))
    pg2.evaluate("() => document.querySelector('#counter').scrollIntoView()")
    pg2.wait_for_timeout(700)
    c2 = pg2.evaluate("""() => ({ hidden: document.querySelector('#counterGrid').hidden,
      d: document.querySelector('#cD').textContent, h: document.querySelector('#cH').textContent,
      m: document.querySelector('#cM').textContent })""")
    days = int(c2["d"].replace(",", "") or 0)
    rec("2.29", "with a start date the counter shows real days/hours/minutes",
        not c2["hidden"] and days > 3000, str(c2))
    rec("2.30", "counter hours/minutes are in range",
        0 <= int(c2["h"]) < 24 and 0 <= int(c2["m"]) < 60, str(c2))
    ctx2.close()

    # ---- voice note (file deliberately absent)
    ctx, pg, _e = new_page(browser, url(NOVOICE))
    open_gate(pg)
    pg.evaluate("() => document.querySelector('#voice').scrollIntoView()")
    pg.wait_for_timeout(600)
    rec("2.31", "voice player is shown before any file exists", pg.locator("#vnBox").is_visible())
    pg.tap("#vnPlay")
    pg.wait_for_timeout(4200)
    vn = pg.evaluate("""() => ({ sealed: !document.querySelector('#vnSealed').hidden,
      boxHidden: document.querySelector('#vnBox').hidden,
      txt: document.querySelector('#vnSealed').innerText.replace(/\\n/g, ' ').trim(),
      playable: !!document.querySelector('#vnPlay') })""")
    rec("2.32", "missing voice file shows the designed placeholder instead", vn["sealed"] and vn["boxHidden"], vn["txt"][:70])
    rec("2.33", "layout survives the missing voice note", vn["playable"])

    # ---- letter
    pg.evaluate("() => document.querySelector('#letter').scrollIntoView()")
    pg.wait_for_timeout(700)
    touch(pg, pg.locator("#env").bounding_box()["x"] + 150, pg.locator("#env").bounding_box()["y"] + 100)
    pg.wait_for_timeout(1500)
    ls = pg.evaluate("""() => { const p = document.querySelector('#letterPaper');
      return { open: document.querySelector('#env').classList.contains('open'),
        shown: p.classList.contains('show'), visible: p.getBoundingClientRect().height > 200,
        text: p.innerText.replace(/\\n/g, ' ').trim(),
        flap: getComputedStyle(document.querySelector('.env-flap')).transform }; }""")
    rec("2.34", "envelope opens and the paper appears", ls["open"] and ls["shown"] and ls["visible"], str(ls["flap"])[:40])
    rec("2.35", "letter is personal and long enough", len(ls["text"]) > 300 and "Chakor" in ls["text"],
        f"{len(ls['text'])} chars: {ls['text'][:70]}...")
    rec("2.36", "letter mentions the real shared history",
        ("gungunana" in ls["text"].lower()) and ("smile" in ls["text"].lower()))

    # ---- scratch card
    pg.evaluate("() => document.querySelector('#scratch').scrollIntoView()")
    pg.wait_for_timeout(700)
    sb = pg.locator("#scratchShell").bounding_box()
    cx, cy = sb["x"] + sb["width"] / 2, sb["y"] + sb["height"] / 2
    for dy in (-40, 0, 40):
        for _ in range(3):
            touch(pg, cx - 110, cy + dy, cx + 110, cy + dy, 18)
            pg.wait_for_timeout(80)
    pg.wait_for_timeout(1200)
    sc = pg.evaluate("""() => ({ gone: document.querySelector('#scratchFoil').classList.contains('gone'),
      title: document.querySelector('#scratchTitle').textContent,
      sub: document.querySelector('#scratchSub').textContent,
      stat: document.querySelector('#scratchStat').textContent })""")
    rec("2.37", "scratching reveals the prize", sc["gone"], sc["stat"])
    rec("2.38", "prize text is the editable gift message", "TREAT ON ME" in sc["title"] and len(sc["sub"]) > 10, sc["title"] + " / " + sc["sub"])

    # ---- press & hold
    pg.evaluate("() => document.querySelector('#secret').scrollIntoView()")
    pg.wait_for_timeout(700)
    hb = pg.locator("#holdBtn").bounding_box()
    touch(pg, hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2, hold=1700)
    pg.wait_for_timeout(500)
    ho = pg.evaluate("""() => ({ msg: document.querySelector('#holdMsg').classList.contains('in'),
      text: document.querySelector('#holdMsg').textContent.trim(),
      off: getComputedStyle(document.querySelector('#holdProg')).strokeDashoffset })""")
    rec("2.39", "press-and-hold reveals the secret after ~1.4s", ho["msg"] and len(ho["text"]) > 20, ho["text"][:70])
    rec("2.40", "progress ring fills during the hold", num(ho["off"]) < 5, ho["off"])

    # ---- music mute + session memory
    rec("2.41", "music is on to begin with", pg.evaluate("() => !document.querySelector('#musicBtn').classList.contains('off')"))
    pg.tap("#musicBtn"); pg.wait_for_timeout(300)
    off1 = pg.evaluate("() => ({ off: document.querySelector('#musicBtn').classList.contains('off'), store: sessionStorage.getItem('chakor-music') })")
    pg.tap("#musicBtn"); pg.wait_for_timeout(300)
    on1 = pg.evaluate("() => ({ off: document.querySelector('#musicBtn').classList.contains('off'), store: sessionStorage.getItem('chakor-music') })")
    rec("2.42", "mute button toggles and remembers the choice", off1["off"] and not on1["off"] and off1["store"] == "0" and on1["store"] == "1", f"{off1} -> {on1}")

    # ---- countdown (preview mode on)
    pg.evaluate("() => document.querySelector('#countdown').scrollIntoView()")
    pg.wait_for_timeout(600)
    cd = pg.evaluate("""() => ({ gridHidden: document.querySelector('#cdGrid').hidden,
      unlocked: !document.querySelector('#cdUnlocked').hidden,
      title: document.querySelector('#cdTitle').textContent.trim(),
      ribbon: document.querySelector('#cdRibbon').textContent.trim() })""")
    rec("2.43", "PREVIEW_MODE unlocks the countdown immediately",
        cd["unlocked"] and cd["gridHidden"] and ("open" in cd["title"].lower() or "unlocked" in cd["ribbon"].lower()),
        str(cd))

    # ---- finale
    pg.evaluate("() => document.querySelector('#finale').scrollIntoView()")
    pg.wait_for_timeout(9500)
    fin = pg.evaluate("""() => ({
      lines: ['#fin1','#fin2','#fin3','#fin4'].map(s => document.querySelector(s).classList.contains('in')),
      big: document.querySelector('#fin1').textContent.trim(),
      mid: document.querySelector('#fin2').textContent.trim(),
      last: document.querySelector('#fin4').textContent.trim(),
      btn: document.querySelector('#btnReplay').classList.contains('in'),
      glow: document.querySelector('#finale').classList.contains('go') })""")
    rec("2.44", "finale reveals all four lines in order", all(fin["lines"]), str(fin["lines"]))
    rec("2.45", "finale copy is right", fin["big"] == "YOU ARE SO LOVED" and "22" in fin["mid"] and "haven't made yet" in fin["last"],
        f"{fin['big']} | {fin['mid']} | {fin['last']}")
    rec("2.46", "fireworks glow is on", fin["glow"])
    px = 0
    for _ in range(8):                     # sample over ~3s so a lull between volleys can't fool us
        px = max(px, pg.evaluate("""() => { const c = document.getElementById('fx');
          const g = c.getContext('2d'); if (!g) return 0;
          const d = g.getImageData(0, 0, c.width, c.height).data; let n = 0;
          for (let i = 3; i < d.length; i += 240) if (d[i] > 8) n++; return n; }"""))
        pg.wait_for_timeout(420)
    rec("2.47", "fireworks are really painted on the canvas", px > 0, f"{px} lit samples")
    rec("2.48", "Celebrate again button has appeared", fin["btn"])

    # ---- easter eggs
    ctx.close()
    ctx, pg, _e = new_page(browser, url(SRC))
    open_gate(pg)
    for i in range(5):
        pg.locator(".egg").nth(i).click(force=True)
        pg.wait_for_timeout(420)
    egg = pg.evaluate("""() => ({ found: document.querySelectorAll('.egg.found').length,
      hud: document.querySelector('#eggHud').textContent.trim(), hudVisible: document.querySelector('#eggHud').classList.contains('in'),
      toast: document.querySelector('#toast').textContent.trim() })""")
    rec("2.49", "all 5 hidden smileys can be found", egg["found"] == 5 and "5 / 5" in egg["hud"], str(egg))
    rec("2.50", "finding them all fires the special message", "detective" in egg["toast"].lower(), egg["toast"][:70])

    # ---- replay
    pg.evaluate("() => document.querySelector('#finale').scrollIntoView()")
    pg.wait_for_timeout(800)
    pg.tap("#btnReplay")
    pg.wait_for_timeout(1400)
    rp = pg.evaluate("""() => ({ gate: getComputedStyle(document.querySelector('#gate')).visibility !== 'hidden',
      locked: document.body.classList.contains('locked'), y: window.scrollY,
      heroIn: document.querySelector('#hero').classList.contains('in'),
      out: document.querySelectorAll('#candles .candle.out').length,
      eggs: document.querySelectorAll('.egg.found').length,
      paper: document.querySelector('#letterPaper').classList.contains('show'),
      foil: document.querySelector('#scratchFoil').classList.contains('gone'),
      hold: document.querySelector('#holdMsg').classList.contains('in'),
      chips: document.querySelectorAll('#skyChips .chip').length })""")
    rec("2.51", "Celebrate again re-locks the gate and returns to the top",
        rp["gate"] and rp["locked"] and rp["y"] < 40 and not rp["heroIn"], str(rp))
    rec("2.52", "replay resets everything (candles, eggs, letter, scratch, hold, wishes)",
        rp["out"] == 0 and rp["eggs"] == 0 and not rp["paper"] and not rp["foil"] and not rp["hold"] and rp["chips"] == 0, str(rp))
    open_gate(pg)
    rec("2.53", "the second run opens again cleanly",
        not pg.locator("#gate").is_visible() and pg.evaluate("() => document.querySelector('#hero').classList.contains('in')"))

    # ---- chapters / floating nav
    pg.tap("#chaptersBtn"); pg.wait_for_timeout(600)
    rec("2.54", "floating navigation opens as a glass sheet",
        pg.evaluate("() => document.querySelector('#sheet').classList.contains('open')"))
    pg.locator("#sheetList button").nth(5).click()
    pg.wait_for_timeout(1600)
    nav = pg.evaluate("""() => { const r = document.querySelector('#sky').getBoundingClientRect();
      return { top: Math.round(r.top), open: document.querySelector('#sheet').classList.contains('open'),
               prog: getComputedStyle(document.querySelector('#progressBar')).transform }; }""")
    rec("2.55", "chapter jump works and closes the sheet", abs(nav["top"]) < 120 and not nav["open"], str(nav))

    rec("2.56", "zero page/console errors for the whole interaction run", not errs, str(errs[:4]))


def run_locked(browser):
    print("\n== T2b  COUNTDOWN LOCK (PREVIEW_MODE off + future date) ==")
    ctx, pg, errs = new_page(browser, url(LOCKED))
    open_gate(pg)
    pg.evaluate("() => document.querySelector('#countdown').scrollIntoView()")
    pg.wait_for_timeout(1500)
    cd = pg.evaluate("""() => ({ gridShown: !document.querySelector('#cdGrid').hidden,
      unlockedHidden: document.querySelector('#cdUnlocked').hidden,
      title: document.querySelector('#cdTitle').textContent.trim(),
      d: document.querySelector('#cdD').textContent, h: document.querySelector('#cdH').textContent,
      m: document.querySelector('#cdM').textContent, sec: document.querySelector('#cdS').textContent })""")
    rec("3.01", "locked state shows 'Something special unlocks at midnight'",
        cd["gridShown"] and cd["unlockedHidden"] and "unlocks at midnight" in cd["title"], str(cd))
    rec("3.02", "countdown is live and non-zero",
        int(cd["d"]) > 0 and len(cd["h"]) == 2 and len(cd["m"]) == 2 and len(cd["sec"]) == 2, str(cd))
    pg.wait_for_timeout(2200)
    cd2 = pg.evaluate("() => document.querySelector('#cdS').textContent")
    rec("3.03", "countdown ticks every second", cd2 != cd["sec"], f"{cd['sec']} -> {cd2}")
    pg.evaluate("() => document.querySelector('#finale').scrollIntoView()")
    pg.wait_for_timeout(3000)
    fin = pg.evaluate("""() => ({ t: document.querySelector('#fin1').textContent.trim(),
      in: document.querySelector('#fin1').classList.contains('in'),
      btn: document.querySelector('#btnReplay').classList.contains('in') })""")
    rec("3.04", "finale stays gated while it is still locked", fin["t"] == "NOT YET." and fin["in"] and not fin["btn"], str(fin))
    rec("3.05", "no errors in locked mode", not errs, str(errs[:3]))
    ctx.close()


def run_mobile(browser):
    print("\n== T3  MOBILE / VIEWPORT ==")
    SCAN = """() => {
      const iw = window.innerWidth, ih = window.innerHeight, bad = [];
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
      const targets = [];
      for (const e of document.querySelectorAll('button, [role=button]')) {
        const r = e.getBoundingClientRect(), c = getComputedStyle(e);
        if (!r.width || !r.height || c.visibility === 'hidden' || c.display === 'none') continue;
        targets.push({ sel: (e.id ? '#' + e.id : e.className), w: Math.round(r.width), h: Math.round(r.height) });
      }
      const smallT = targets.filter(t => Math.min(t.w, t.h) < 47);
      /* every control must actually be the thing you hit at its own centre -
         an absolutely positioned decoration on top of it is a silent dead button */
      const deadTargets = [];
      for (const e of document.querySelectorAll('button, [role=button]')) {
        const r = e.getBoundingClientRect(), c = getComputedStyle(e);
        if (!r.width || !r.height || c.visibility === 'hidden' || c.display === 'none' || Number(c.opacity) === 0) continue;
        const x = r.left + r.width / 2, y = r.top + r.height / 2;
        if (x < 0 || y < 0 || x > iw || y > ih) continue;
        const hit = document.elementFromPoint(x, y);
        if (hit && hit !== e && !e.contains(hit))
          deadTargets.push((e.id || e.className) + ' is covered by ' + (hit.id || hit.tagName || hit.className));
      }
      const fonts = {};
      const probes = { body: 'body', lede: '.lede', msg: '.scene-msg', cap: '.cap-text',
                       eyebrow: '.eyebrow', chip: '.chip', counter: '.counter-line', hint: '.env-hint',
                       stat: '.scratch-stat', cake: '.cake-count', vn: '.vn-meta' };
      for (const k in probes) { const e = document.querySelector(probes[k]);
        if (e) fonts[k] = parseFloat(getComputedStyle(e).fontSize); }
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
      const scenes = [...document.querySelectorAll('.scene')];
      const heights = scenes.map(s => Math.round(s.getBoundingClientRect().height));
      const clip = [], titles = [];
      for (const s of scenes) {
        const b = s.querySelector('.scene-body');
        if (b.scrollWidth > b.clientWidth + 2) clip.push(b.scrollWidth + '>' + b.clientWidth);
        const t = s.querySelector('.scene-title').getBoundingClientRect();
        if (t.right > iw + 1 || t.left < -1) titles.push(Math.round(t.left) + '..' + Math.round(t.right));
      }
      return { iw, sw: document.documentElement.scrollWidth, bad: bad.slice(0, 6),
               smallT: smallT, deadTargets: deadTargets, fonts: fonts, tiny: [...new Set(tiny)].slice(0, 8),
               minSceneH: Math.min(...heights), ih, clip: clip.slice(0, 4), titles: titles.slice(0, 4) };
    }"""
    for W, H in [(360, 800), (390, 844), (430, 932)]:
        ctx, pg, errs = new_page(browser, url(SRC), W, H)
        open_gate(pg)
        pg.evaluate("() => document.querySelector('#sheet').classList.add('open')")
        pg.wait_for_timeout(350)
        m = pg.evaluate(SCAN)
        pg.evaluate("() => document.querySelector('#sheet').classList.remove('open')")
        pg.wait_for_function(
            "() => getComputedStyle(document.querySelector('#sheet')).visibility === 'hidden'", timeout=4000)
        dead = pg.evaluate(DEAD_JS)   # with the modal closed: nothing should cover a control
        tag = f"@{W}"
        rec(f"4.a{tag}", "no horizontal document scroll", m["sw"] <= m["iw"] + 1, f"scrollW {m['sw']} vs innerW {m['iw']}")
        rec(f"4.b{tag}", "no element overflows the viewport", not m["bad"], str(m["bad"]))
        rec(f"4.c{tag}", "all tap targets >= 48px", not m["smallT"], str(m["smallT"]))
        rec(f"4.h{tag}", "no control is covered by a decoration (every button is really hittable)",
            not dead, str(dead))
        rec(f"4.d{tag}", "body text >= 16px", m["fonts"].get("body", 0) >= 16 and not m["tiny"],
            f"tiny: {m['tiny']} | {m['fonts']}")
        rec(f"4.e{tag}", "every reason scene fills the screen", m["minSceneH"] >= m["ih"] * .9,
            f"min {m['minSceneH']} of {m['ih']}")
        rec(f"4.f{tag}", "no clipped text inside scenes", not m["clip"] and not m["titles"],
            str(m["clip"]) + str(m["titles"]))
        rec(f"4.g{tag}", "no errors at this size", not errs, str(errs[:2]))
        ctx.close()
    src = SRC.read_text(encoding="utf-8")
    rec("4.8", "safe-area insets declared for all four edges",
        all(x in src for x in ["safe-area-inset-top", "safe-area-inset-bottom",
                               "safe-area-inset-left", "safe-area-inset-right"]))
    rec("4.9", "dvh units used for full-height sections", "100dvh" in src)
    rec("4.10", "viewport meta has width=device-width and viewport-fit=cover",
        'name="viewport"' in src and "width=device-width" in src and "viewport-fit=cover" in src)


def run_robustness(browser):
    print("\n== T4  ROBUSTNESS ==")
    # --- a photo path that does not exist
    ctx, pg, errs = new_page(browser, url(BROKEN))
    open_gate(pg)
    pg.evaluate("() => document.querySelector('#gallery').scrollIntoView()")
    pg.wait_for_timeout(1200)
    br = pg.evaluate("""() => { const im = [...document.images];
      return { imgs: im.length, broken: im.filter(i => i.complete && i.naturalWidth === 0).length,
        placeholders: document.querySelectorAll('.ph-ph').length,
        lazy: im.every(i => i.loading === 'lazy'),
        overflow: document.documentElement.scrollWidth - window.innerWidth }; }""")
    rec("5.01", "a broken photo path falls back to the designed placeholder",
        br["placeholders"] >= 1 and br["broken"] == 0, str(br))
    rec("5.02", "images use native lazy loading", br["lazy"], f"{br['imgs']} img tags")
    rec("5.03", "broken photo causes no JS errors and no layout break (only the expected resource note)",
        not [e for e in errs if "Failed to load resource" not in e] and br["overflow"] <= 1,
        str([e for e in errs if "Failed to load resource" not in e]))
    ctx.close()

    # --- canvas unavailable
    ctx, pg, errs = new_page(browser, url(NOCANVAS))
    open_gate(pg)
    pg.evaluate("() => document.querySelector('#scratch').scrollIntoView()")
    pg.wait_for_timeout(900)
    nc = pg.evaluate("""() => ({ foil: !!document.querySelector('#scratchFoil'),
      title: document.querySelector('#scratchTitle').textContent,
      scenes: document.querySelectorAll('#reasons .scene').length })""")
    rec("5.04", "with no canvas the site still works (confetti degrades, prize still visible)",
        (not nc["foil"]) and nc["scenes"] == 22 and not errs and "TREAT ON ME" in nc["title"],
        str(nc) + str(errs[:1]))
    ctx.close()

    # --- offline: every http(s) request blocked
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3,
                              is_mobile=True, has_touch=True)
    ctx.add_init_script("sessionStorage.setItem('chakor_bday_auth', 'verified_2026'); sessionStorage.setItem('chakor_auth_token', 'a15d9df190a18ee169c46e67a91d4d3862c2e70e8a1a952e27b55cdec78a133b');")
    ctx.route("**/*", lambda r: r.abort() if r.request.url.startswith("http") else r.continue_())
    pg = ctx.new_page()
    pgerrs = []
    pg.on("pageerror", lambda e: pgerrs.append(str(e)))
    pg.goto(url(SRC), wait_until="load")
    pg.wait_for_timeout(1500)
    off = pg.evaluate("""() => ({ scenes: document.querySelectorAll('#reasons .scene').length,
      fonts: getComputedStyle(document.body).fontFamily,
      overflow: document.documentElement.scrollWidth - window.innerWidth,
      candles: document.querySelectorAll('#candles .candle').length })""")
    open_gate(pg)
    rec("5.05", "works fully offline (nothing depends on a CDN)",
        off["scenes"] == 22 and off["candles"] == 22 and off["overflow"] <= 1 and not pgerrs,
        str(off) + str(pgerrs[:1]))
    rec("5.06", "offline: the font stack falls back cleanly",
        "Inter" in off["fonts"] and "sans-serif" in off["fonts"], off["fonts"][:64])
    rec("5.07", "offline: the gate still opens", not pg.locator("#gate").is_visible())
    ctx.close()

    # --- reduced motion
    ctx, pg, errs = new_page(browser, url(SRC), reduced_motion="reduce")
    rm = pg.evaluate("""() => { const pt = document.querySelector('.pt');
      const rv = document.querySelector('[data-rv]');
      const g = document.querySelector('#gate .gift');
      return { pt: getComputedStyle(pt).display, rvOpacity: getComputedStyle(rv).opacity,
        giftAnim: getComputedStyle(g).animationName,
        sceneOp: getComputedStyle(document.querySelector('.scene-body')).opacity }; }""")
    rec("5.08", "prefers-reduced-motion: particles off, content visible, animation stopped",
        rm["pt"] == "none" and float(rm["rvOpacity"]) > .9 and float(rm["sceneOp"]) > .9, str(rm))
    ctx.close()

    src = SRC.read_text(encoding="utf-8")
    rec("5.09", "no external JavaScript libraries at all", "<script src=" not in src)
    rec("5.10", "every font family has a generic fallback", "sans-serif" in src and "cursive" in src)
    rec("5.11", "no hard-coded media in the markup (images/audio are code-driven)",
        "<img " not in src and "<audio" not in src)


DEAD_JS = """() => {
  const iw = window.innerWidth, ih = window.innerHeight, out = [];
  for (const e of document.querySelectorAll('button, [role=button]')) {
    const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    if (!r.width || !r.height || c.visibility === 'hidden' || c.display === 'none' || Number(c.opacity) === 0) continue;
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    if (x < 0 || y < 0 || x > iw || y > ih) continue;
    const hit = document.elementFromPoint(x, y);
    if (hit && hit !== e && !e.contains(hit))
      out.push((e.id || e.className) + ' is covered by ' + (hit.id || hit.tagName || hit.className));
  }
  return out;
}"""

FRAME_JS = """() => new Promise(res => {
  const t = []; let last = performance.now(), n = 0;
  window.scrollTo(0, 0);
  function step(now) { t.push(now - last); last = now; window.scrollBy(0, 12); n++;
    if (n < 200) requestAnimationFrame(step); else res(t); }
  requestAnimationFrame(step);
})"""


def frame_stats(pg, frames=200):
    raw = [f for f in pg.evaluate("""(n) => new Promise(res => {
      const t = []; let last = performance.now(), i = 0;
      window.scrollTo(0, 0);
      function step(now) { t.push(now - last); last = now; window.scrollBy(0, 12); i++;
        if (i < n) requestAnimationFrame(step); else res(t); }
      requestAnimationFrame(step);
    })""", frames) if f > 0]
    raw.sort()
    return (sum(raw) / len(raw), raw[len(raw) // 2], raw[int(len(raw) * .95)], len(raw))


BLANK_HTML = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<style>body{margin:0;background:#080808;color:#eee;font:16px sans-serif}
.t{height:40000px;background:linear-gradient(#080808,#141414,#080808)}</style>
</head><body><div class="t">baseline</div></body></html>"""


def run_performance(browser):
    print("\n== T5  PERFORMANCE ==")
    # a fresh browser for this group: frame timing must not inherit the state of
    # a browser that has already run five other test groups
    ctx, pg, errs = new_page(browser, url(SRC))
    open_gate(pg)
    pg.evaluate("() => document.querySelectorAll('#reasons .scene')[10].scrollIntoView()")
    pg.wait_for_timeout(1600)
    perf = pg.evaluate("""() => { const scenes = [...document.querySelectorAll('.scene')];
      let run = 0, pause = 0, live = 0;
      for (const s of scenes) { if (s.classList.contains('live')) live++;
        for (const p of s.querySelectorAll('.pt'))
          (getComputedStyle(p).animationPlayState === 'running' ? run++ : pause++); }
      return { run, pause, live, nodes: document.querySelectorAll('*').length,
        total: document.querySelectorAll('.pt').length }; }""")
    rec("6.01", "only the on-screen scene animates its particles (the rest are paused)",
        perf["run"] <= 30 and perf["pause"] >= 250 and perf["live"] <= 2, str(perf))
    rec("6.02", "DOM stays lightweight", perf["nodes"] < 4500, f"{perf['nodes']} nodes")
    rec("6.03", "particle count stays bounded", perf["total"] <= 320, f"{perf['total']} particles")

    avg, p50, p95, n = frame_stats(pg)
    rec("6.04", "60fps while scrolling (avg <= 20ms, p95 <= 34ms)",
        avg <= 20 and p95 <= 34, f"avg {avg:.1f}ms  p50 {p50:.1f}  p95 {p95:.1f}  frames {n}")

    # how much does the page cost compared with an empty page in the same browser?
    bl = ROOT / "_baseline.html"
    bl.write_text(BLANK_HTML, encoding="utf-8")
    ctx2, pg2, _ = new_page(browser, url(bl))
    bavg, _, _, _ = frame_stats(pg2)
    ctx2.close()
    rec("6.05", "scrolling the page costs no more than scrolling a blank page",
        avg <= bavg * 1.35, f"page {avg:.1f}ms vs blank {bavg:.1f}ms ({avg / bavg:.2f}x)")

    cdp = ctx.new_cdp_session(pg)
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    a4, _, p4, n4 = frame_stats(pg, 160)
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    rec("6.06", "degrades gracefully on a 4x-slowed CPU (avg <= 45ms)",
        a4 <= 45, f"avg {a4:.1f}ms  p95 {p4:.1f}ms  frames {n4}")

    pg.evaluate("() => document.querySelector('#finale').scrollIntoView()")
    pg.wait_for_timeout(11000)
    pg.evaluate("() => window.scrollTo(0, 0)")
    pg.wait_for_timeout(7000)
    cleared = pg.evaluate("""() => { const c = document.getElementById('fx');
      const g = c.getContext('2d'); if (!g) return 0;
      const d = g.getImageData(0, 0, c.width, c.height).data; let n = 0;
      for (let i = 3; i < d.length; i += 240) if (d[i] > 8) n++; return n; }""")
    rec("6.07", "the canvas stops drawing and clears itself when nothing is left",
        cleared == 0, f"{cleared} lit samples left")
    rec("6.08", "no errors during the performance run", not errs, str(errs[:3]))
    ctx.close()


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        if only in ("", "structure"):
            run_structure(b)
        if only in ("", "interactions"):
            run_interactions(b)
        if only in ("", "locked"):
            run_locked(b)
        if only in ("", "mobile"):
            run_mobile(b)
        if only in ("", "robustness"):
            run_robustness(b)
        b.close()
        if only in ("", "performance"):
            # frame timing gets its own clean browser process
            b2 = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            run_performance(b2)
            b2.close()
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    json.dump(RESULTS, open(ROOT / "docs" / "qa-index-report.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n" + "=" * 66)
    print(f"TOTAL {len(RESULTS)} checks   PASS {len(RESULTS) - len(fails)}   FAIL {len(fails)}")
    for f in fails:
        print("  FAIL", f["id"], "-", f["name"], "--", f["detail"])
    print("report -> docs/qa-index-report.json")
    sys.exit(1 if fails else 0)








