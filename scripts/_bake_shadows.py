"""Bake the warm rose-brown flower shadows into the SVG sprite directly."""
import io, pathlib

P = str(pathlib.Path(__file__).resolve().parent.parent / "index.html")
s = io.open(P, encoding="utf-8").read()
before = len(s)

REPL = [
    ('fill="#160810"', 'fill="#7A4A56"'),
    ('fill="#150710"', 'fill="#6E4350"'),
    ('stroke="#2a0f20"', 'stroke="#7A4A56"'),
    ('fill="#2b2b35"', 'fill="#8C6070"'),
    ('fill="#2a1826"', 'fill="#7A4A56"'),
    ('fill="#2a2430"', 'fill="#7A4A56"'),
    # the cake bowl gradient + cooking pot in the old grey
    ('background:radial-gradient(circle,#2b2b35,#131318)',
     'background:radial-gradient(circle,#F7D3DE,#F2C2D1)'),
]
for a, b in REPL:
    s = s.replace(a, b)

io.open(P, "w", encoding="utf-8").write(s)
print("rewrote", P, before, "->", len(s))