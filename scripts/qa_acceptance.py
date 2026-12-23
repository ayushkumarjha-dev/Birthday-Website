"""Final acceptance: real touch gestures, end-to-end, at 360 / 390 / 430 px."""
import sys, pathlib
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
F = (ROOT / "Chakor-Birthday.html").resolve()
U = "file:///" + str(F).replace("\\", "/")
OUT = ROOT / "screenshots" / "shots"; OUT.mkdir(parents=True, exist_ok=True)
fails = []


def check(name, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  -- {detail}" if detail else ""))
    if not ok:
        fails.append(name)


def touch_swipe(pg, x, y, dx, dy=0, steps=12):
    cdp = pg.context.new_cdp_session(pg)
    for t, px, py in (("touchStart", x, y),):
        cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": px, "y": py}]})
    for i in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove",
                     "touchPoints": [{"x": x + dx * i / steps, "y": y + dy * i / steps}]})
        pg.wait_for_timeout(12)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    cdp.detach()
    pg.wait_for_timeout(650)


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for W, H in [(360, 640), (390, 844), (430, 932)]:
        print(f"\n═══ {W}×{H} " + "═" * 40)
        errs, reqfail = [], []
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=3,
                            is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("requestfailed", lambda r: reqfail.append(r.url))
        pg.goto(U, wait_until="load"); pg.wait_for_timeout(1100)
        # smooth scrolling would still be in flight when we synthesise touch
        # gestures, and the browser drops them. Disable it for test determinism only.
        pg.add_style_tag(content="html{scroll-behavior:auto !important}")

        # --- 1. open the gift with a real tap
        # the gift is constantly bobbing, so bypass Playwright's "stable" heuristic
        # (a real finger doesn't need the element to hold still)
        if pg.locator("#btnOpen").is_visible():
            pg.tap("#btnOpen")
        else:
            for _ in range(5):
                pg.tap("#lockReveal", force=True); pg.wait_for_timeout(120)
        pg.wait_for_timeout(2200)
        check(f"{W} gate opens on tap", not pg.locator("#gate").is_visible())

        # --- 2. walk the whole page and confirm every section is reachable & readable
        bad = {}
        for sel in ("#hero", "#cake", "#gallery", "#reasonsIntro", "#scratch",
                    "#sky", "#letter", "#voice", "#finale"):
            r = pg.evaluate(f"""() => {{
              const e = document.querySelector('{sel}');
              window.scrollTo(0, e.getBoundingClientRect().top + window.pageYOffset);
              const b = e.getBoundingClientRect();
              return {{ top: Math.round(b.top), h: Math.round(b.height),
                        vis: getComputedStyle(e).visibility, disp: getComputedStyle(e).display }};
            }}""")
            pg.wait_for_timeout(260)
            cover = pg.evaluate(f"""() => {{
              const b = document.querySelector('{sel}').getBoundingClientRect();
              const vh = window.innerHeight;
              const lo = Math.max(0, b.top), hi = Math.min(vh, b.bottom);
              return Math.max(0, (hi - lo) / vh);
            }}""")
            if cover < 0.4 or r["vis"] != "visible" or r["disp"] == "none":
                bad[sel] = f"cover={cover:.2f} vis={r['vis']} disp={r['disp']}"
        check(f"{W} every section reachable and readable", not bad, str(bad) if bad else "all 9 sections")

        # and the page really is a long scroll journey
        scr = pg.evaluate("() => document.documentElement.scrollHeight / window.innerHeight")
        check(f"{W} full journey is scrollable end to end", scr > 20, f"{scr:.0f} screens tall")
        pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        pg.wait_for_timeout(400)

        # --- 3. horizontal swipe on the gallery
        pg.evaluate("() => document.querySelector('#gallery').scrollIntoView()")
        pg.wait_for_timeout(900)
        b0 = pg.locator("#rail").bounding_box()
        sl0 = pg.evaluate("() => document.querySelector('#rail').scrollLeft")
        touch_swipe(pg, b0["x"] + b0["width"] - 26, b0["y"] + b0["height"] / 2, -150)
        sl1 = pg.evaluate("() => document.querySelector('#rail').scrollLeft")
        check(f"{W} photo carousel swipes", sl1 > sl0 + 30, f"{sl0:.0f} -> {sl1:.0f}")

        # --- 4. tap a reason card
        pg.evaluate("() => document.querySelectorAll('#reasons .scene')[3].scrollIntoView()")
        pg.wait_for_timeout(900)
        pg.tap("#reasons .scene:nth-of-type(4)", position={"x": W // 2, "y": H // 2}, force=True)
        pg.wait_for_timeout(300)
        check(f"{W} tapping a reason pops it",
              pg.evaluate("() => document.querySelectorAll('#reasons .scene')[3].classList.contains('pop')"))

        # --- 5. scrubber drag
        sb = pg.locator(".scrub").bounding_box()
        touch_swipe(pg, sb["x"] + 30, sb["y"] + sb["height"] / 2, 90, 0, 10)
        pg.wait_for_timeout(600)
        check(f"{W} dragging the scrubber jumps cards",
              pg.evaluate("() => document.querySelector('.scrub-txt b').textContent") != "04",
              "now at " + pg.inner_text(".scrub-txt"))

        # --- 6. no horizontal overflow at the very bottom
        pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        pg.wait_for_timeout(700)
        ovf = pg.evaluate("""() => {
          const iw = window.innerWidth; const bad = [];
          for (const e of document.querySelectorAll('body *')) {
            const r = e.getBoundingClientRect();
            if (!r.width || !r.height) continue;
            if (getComputedStyle(e).position === 'fixed') continue;
            let p = e.parentElement, clip = false;
            while (p && p !== document.body) {
              const c = getComputedStyle(p);
              if (c.overflow !== 'visible' || c.overflowX !== 'visible') { clip = true; break; }
              p = p.parentElement;
            }
            if (clip) continue;
            if (r.right > iw + 2 || r.left < -2) bad.push(e.className || e.tagName);
          }
          return { bad: bad.slice(0, 5), sw: document.documentElement.scrollWidth - iw };
        }""")
        check(f"{W} no horizontal overflow anywhere", len(ovf["bad"]) == 0 and ovf["sw"] <= 1, str(ovf))

        # --- 7. the finale button really replays
        pg.evaluate("() => document.querySelector('#finale').scrollIntoView()")
        pg.wait_for_timeout(900)
        yb = pg.evaluate("() => scrollY")
        pg.tap("#btnReplay")
        pg.wait_for_timeout(2400)
        ya = pg.evaluate("() => scrollY")
        check(f"{W} Celebrate again replays to the top", ya < yb, f"{yb:.0f} -> {ya:.0f}")

        check(f"{W} zero runtime errors across the whole walkthrough", len(errs) == 0, str(errs[:3]))
        check(f"{W} no failed network requests", len([r for r in reqfail if "fonts.g" not in r]) == 0,
              str([r for r in reqfail if "fonts.g" not in r][:3]))

        if W == 360:
            for n, sel in [("gate", "#gate"), ("hero", "#hero"), ("gallery", "#gallery"),
                           ("reason", "#reasons .scene:nth-of-type(8)"), ("finale", "#finale")]:
                pg.evaluate(f"() => document.querySelector('{sel}').scrollIntoView()")
                pg.wait_for_timeout(800)
                pg.screenshot(path=str(OUT / f"ACC-360-{n}.png"))
        ctx.close()
    b.close()

print("\n" + "═" * 60)
print("ACCEPTANCE: " + ("ALL PASS" if not fails else f"{len(fails)} FAIL -> {fails}"))
sys.exit(1 if fails else 0)
