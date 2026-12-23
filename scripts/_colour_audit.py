"""Capture the pink theme and audit the dominant colour of every section."""
import pathlib, sys, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "shots-v4"
OUT.mkdir(parents=True, exist_ok=True)


def url(p):
    return "file:///" + str(p).replace("\\", "/")


def analyse(pg, name):
    pg.screenshot(path=str(OUT / (name + ".jpg")), type="jpeg", quality=76)
    # average colour of a downscaled copy of the whole viewport
    data = pg.evaluate("""() => {
      const c = document.createElement('canvas');
      const w = 40, h = 86;
      c.width = w; c.height = h;
      const g = c.getContext('2d');
      // draw the page screenshot is not possible in-page, so sample the CSS
      // colours of the visible painted stack instead:
      return null;
    }""")
    return data


def px_stats(path):
    """Average RGB + 'purpleness' from a real PNG screenshot."""
    from playwright.sync_api import sync_playwright as _sp  # noqa
    import struct, zlib

    def read_png(p):
        raw = open(p, "rb").read()
        pos, w, h, idat = 8, 0, 0, b""
        while pos < len(raw):
            ln = struct.unpack(">I", raw[pos:pos + 4])[0]
            typ = raw[pos + 4:pos + 8]
            data = raw[pos + 8:pos + 8 + ln]
            if typ == b"IHDR":
                w, h, bd, ct = struct.unpack(">IIBB", data[:10])
            elif typ == b"IDAT":
                idat += data
            pos += 12 + ln
        out = zlib.decompress(idat)
        ch = 4 if ct == 6 else 3
        stride = w * ch + 1
        rows = []
        for y in range(h):
            off = y * stride
            f = out[off]
            line = bytearray(out[off + 1:off + stride])
            prev = rows[y - 1] if y else bytearray(w * ch)
            for i in range(len(line)):
                a = line[i - ch] if i >= ch else 0
                b = prev[i]
                c = prev[i - ch] if i >= ch else 0
                if f == 1:
                    line[i] = (line[i] + a) & 255
                elif f == 2:
                    line[i] = (line[i] + b) & 255
                elif f == 3:
                    line[i] = (line[i] + ((a + b) >> 1)) & 255
                elif f == 4:
                    pp = a + b - c
                    pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                    pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                    line[i] = (line[i] + pr) & 255
            rows.append(line)
        return w, h, ch, rows

    w, h, ch, rows = read_png(path)
    sr = sg = sb = n = 0
    purple = 0
    for y in range(0, h, 6):
        line = rows[y]
        for x in range(0, w, 6):
            i = x * ch
            r, g, b = line[i], line[i + 1], line[i + 2]
            sr += r; sg += g; sb += b; n += 1
            # violet test: blue clearly above green AND red not dominant-warm
            if b - g > 18 and b - r > 6:
                purple += 1
    return (round(sr / n), round(sg / n), round(sb / n), round(100 * purple / n, 1))


with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                        is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(url(ROOT / "index.html"), wait_until="load")
    pg.wait_for_timeout(1800)
    pg.screenshot(path=str(OUT / "00-gate.png"))
    pg.add_style_tag(content="#gate .gift{animation:none !important}")
    bb = pg.locator("#giftBtn").bounding_box()
    pg.touchscreen.tap(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
    pg.wait_for_timeout(4600)
    pg.screenshot(path=str(OUT / "01-hero.png"))

    shots = [("01-hero", "#hero"), ("02-cake", "#cake"), ("03-gallery", "#gallery"),
             ("04-story", "#story"), ("05-reason01", "#reasons .scene:nth-of-type(1)"),
             ("06-reason13", "#reasons .scene:nth-of-type(13)"),
             ("07-reason22", "#reasons .scene:nth-of-type(22)"),
             ("08-sky", "#sky"), ("09-capsule", "#capsule"), ("10-unsaid", "#unsaid"),
             ("11-counter", "#counter"), ("12-letter", "#letter"),
             ("13-scratch", "#scratch"), ("14-finale", "#finale")]
    for name, sel in shots[1:]:
        if sel.startswith("#letter"):
            continue
        pg.eval_on_selector(sel, "e => e.scrollIntoView()")
        pg.wait_for_timeout(1300)
        pg.screenshot(path=str(OUT / (name + ".png")))

    pg.eval_on_selector("#letter", "e => e.scrollIntoView()")
    pg.wait_for_timeout(900)
    lb = pg.locator("#env").bounding_box()
    pg.touchscreen.tap(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
    pg.wait_for_timeout(2500)
    pg.eval_on_selector("#letterPaper", "e => e.scrollIntoView()")
    pg.wait_for_timeout(1000)
    pg.screenshot(path=str(OUT / "12-letter.png"))
    b.close()

print(f"{'section':<14} {'avg RGB':<16} {'purple%':>8}")
print("-" * 42)
for f in sorted(OUT.glob("*.png")):
    r, g, bch, p = px_stats(str(f))
    flag = "  <-- PURPLE?" if p > 8 else ""
    print(f"{f.stem:<14} {str((r,g,bch)):<16} {p:>7}%{flag}")
