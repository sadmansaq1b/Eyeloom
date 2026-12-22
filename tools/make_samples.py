"""Draws the sample images in samples/ from scratch (SVG, rendered with headless Chrome or Edge).

  python tools/make_samples.py

Every technique in ui/taxonomy.json is shown at least once. The drawings are part of Eyeloom (MIT).
"""
import json, math, os, random, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent.parent
OUT = HERE / "samples"
R = random.Random(4)
P, L, S = (720, 900), (960, 640), (800, 800)
ITEMS = []

def item(id, title, size, bg, tech, read, body, defs=""): ITEMS.append((id, title, size, bg, tech.split(), read, body, defs))
def rect(x, y, w, h, c, r=0, x_=""): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" {x_}/>'
def circ(x, y, r, c, x_=""): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" {x_}/>'
def path(d, c="none", s="", w=0, x_=""): return f'<path d="{d}" fill="{c}" stroke="{s or "none"}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" {x_}/>'
def text(x, y, t, size, c, x_=""): return f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" {x_}>{t}</text>'
def grad(id, *stops, kind="radial", x_=""):
    return f'<{kind}Gradient id="{id}" {x_}>' + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops) + f"</{kind}Gradient>"
def blur(id, n): return f'<filter id="{id}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{n}"/></filter>'
def star(x, y, r, c="none", s="", w=0, k=.765):
    return path("M" + "L".join(f"{x + math.cos(i * math.pi / 8) * (r if i % 2 == 0 else r * k):.1f} {y + math.sin(i * math.pi / 8) * (r if i % 2 == 0 else r * k):.1f}" for i in range(16)) + "Z", c, s, w)
def hill(y, a, f, ph, w, h): return "M0 %d " % h + " ".join(f"L{x} {y + a * math.sin(x * f + ph) + a * .4 * math.sin(x * f * 2.7 + ph):.0f}" for x in range(0, w + 13, 12)) + f" L{w} {h}Z"
VERT = 'x1="0" y1="0" x2="0" y2="1"'
PAPER = '<filter id="paper" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".035 .05" numOctaves="5" seed="3"/><feDiffuseLighting surfaceScale="2.2" lighting-color="#fff"><feDistantLight azimuth="50" elevation="58"/></feDiffuseLighting></filter>'
SHADOW = '<filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="8" dy="14" stdDeviation="10" flood-opacity=".45"/></filter>'

b = ""
for r_ in range(4):
    for c in range(4):
        one = (r_, c) == (2, 2); x, y = 70 + c * 152, 60 + r_ * 205
        b += rect(x, y, 124, 180, "#D8432F" if one else "#B9BDC6", 4) + circ(x + 104, y + 94, 6, "#fff" if one else "#8d929d")
item("one-red-door", "One red door", P, "#DADDE3", "lone pop repeat", "Fifteen doors build the rule, so the red one needs no arrow.", b)

item("small-boat-big-moon", "Small boat, big moon", P, "#0B1533", "scale quiet glow", "The moon is absurdly large, so the boat feels brave.",
     circ(360, 330, 250, "url(#m)") + rect(0, 700, 720, 200, "#070E24") + "".join(rect(360 - w / 2, 712 + i * 22, w, 3, "#F6E9C6", 1, f'opacity="{.5 - i * .055}"') for i, w in enumerate((300, 240, 260, 170, 200, 110, 90)))
     + path("M335 694h50l-9 14h-32Z", "#0a0a12") + path("M360 690V655l18 32Z", "#F6E9C6"), grad("m", (0, "#FFF7DF", 1), (.85, "#F3DFA9", 1), (1, "#E9CE8A", 1)))

b = "".join((rect(70 + c * 112 - 26, 70 + r_ * 112 - 26, 52, 52, "#F05A28", 4, f'transform="rotate(18 {70 + c * 112} {70 + r_ * 112})"') if (r_, c) == (4, 5) else circ(70 + c * 112, 70 + r_ * 112, 28, "#1E2A3A")) for r_ in range(7) for c in range(7))
item("the-skipped-beat", "The skipped beat", S, "#F1ECE2", "break repeat pop", "The pattern makes a promise and one shape breaks it.", b)

b = circ(560, 640, 620, "#F28C1B") + circ(560, 640, 570, "#FFE9C4") + circ(560, 640, 540, "#F7A23B")
for i in range(12):
    a, e = math.radians(i * 30 + 3), math.radians(i * 30 + 27); p = lambda q, r_: f"{560 + math.cos(q) * r_:.0f} {640 + math.sin(q) * r_:.0f}"
    b += path(f"M{p((a + e) / 2, 60)}L{p(a, 480)}A500 500 0 0 1 {p(e, 480)}Z", "#F9B95C", "#FFD694", 14)
item("orange-cropped", "Orange, cropped", P, "#E56F0C", "crop own mono", "You never see the whole fruit, so it feels bigger than the page.", b)

item("road-to-the-sun", "Road to the sun", L, "#1D2F5E", "lines centre warmcool", "Every edge runs to the one warm spot.",
     rect(0, 0, 960, 330, "url(#s)") + circ(480, 318, 70, "#FFC46B") + rect(0, 330, 960, 310, "#13203F") + path("M468 330h24L760 640H200Z", "#0B1329")
     + "".join(path(f"M{480 - w} {y}h{2 * w}l{w * .5} {hh}h{-3 * w}Z", "#FFC46B") for y, hh, w in ((350, 14, 1.5), (385, 24, 3), (435, 44, 5), (515, 80, 9)))
     + "".join(path(f"M{480 + s * (40 + 26 * i ** 1.9)} 330v{-20 - 17 * i ** 1.6}", s="#0B1329", w=2 + i * 1.6) for i in range(1, 6) for s in (-1, 1)),
     grad("s", (0, "#1B2C5A", 1), (.7, "#5D5C8F", 1), (1, "#F2A65E", 1), kind="linear", x_=VERT))

arch = lambda x, w, top, c: path(f"M{x - w} 900V{top + w}A{w} {w} 0 0 1 {x + w} {top + w}V900Z", c)
item("arch-inside-arch", "Arch inside arch", P, "#E8C9A8", "frame centre layers", "Three arches do the pointing. The tree only has to stand there.",
     arch(360, 300, 60, "#CF9A72") + arch(360, 225, 150, "#A9694C") + arch(360, 150, 250, "#BFE0E2") + rect(210, 760, 300, 140, "#7FA46A") + rect(353, 610, 14, 160, "#5C3B29") + circ(360, 570, 66, "#3F7A4B") + circ(325, 605, 42, "#3F7A4B") + circ(398, 604, 44, "#356B40"))

item("read-in-order", "Read in order", P, "#F6F3EC", "hierarchy path", "Each step is about half the size of the last, so the order is never in doubt.",
     text(56, 330, "First", 270, "#16181D", 'font-weight="700" letter-spacing="-10"') + text(64, 500, "then this", 116, "#16181D", 'font-weight="500"') + text(66, 600, "and, if you are still here, this", 42, "#16181D") + rect(66, 700, 64, 8, "#E4572E") + text(66, 760, "The small print can wait.", 25, "#777"))

b = "".join(path(f"M{400 + math.sin(math.radians(a)) * 285:.0f} {400 - math.cos(math.radians(a)) * 285:.0f}L{400 + math.sin(math.radians(a)) * (240 if a % 90 == 0 else 265):.0f} {400 - math.cos(math.radians(a)) * (240 if a % 90 == 0 else 265):.0f}", s="#EFE6D0", w=7 if a % 90 == 0 else 3) for a in range(0, 360, 15))
item("the-needle-knows", "The needle knows", S, "#17323A", "pointer metaphor centre", "A compass says direction without the word.",
     circ(400, 400, 330, "#0F252C", 'stroke="#C9A24B" stroke-width="16"') + b + '<g transform="rotate(38 400 400)">' + path("M400 160 434 400H366Z", "#E4572E") + path("M400 640 434 400H366Z", "#EFE6D0") + "</g>" + circ(400, 400, 20, "#C9A24B"))

pts = [(130, 150), (520, 230), (220, 430), (580, 560), (330, 770)]
item("follow-the-dots", "Follow the dots", P, "#FBE8E1", "path pointer lines", "Size and a dashed line lead the eye down the page like a walk.",
     path("M130 150C300 60 470 90 520 230S260 300 220 430 520 420 580 560 420 700 330 770", s="#E08C78", w=7, x_='stroke-dasharray="2 22"') + "".join(circ(x, y, 42 + i * 10, "#B8402B" if i == 4 else "#E08C78") + text(x, y + 15 + i * 3, i + 1, 42 + i * 9, "#fff", 'text-anchor="middle" font-weight="700"') for i, (x, y) in enumerate(pts)))

b = "".join(path(f"M0 {q}H800M{q} 0V800", s="#2E63B8", w=1.5) for q in range(0, 801, 50)) + "".join(circ(400, 400, r_, "none", 'stroke="#7FB2FF" stroke-width="2" stroke-dasharray="8 8"') for r_ in (140, 229, 300))
item("lines-left-in", "Lines left in", S, "#123A7D", "grid geometry xray", "The construction lines stay, so the mark looks earned.", b + path("M400 60V740M60 400H740M160 160 640 640M640 160 160 640", s="#7FB2FF", w=2) + star(400, 400, 300, "none", "#fff", 10) + star(400, 400, 140, "#fff"))

b = "".join(rect(210 + dx, 720 - i * 66, w, 58, c, 6) + rect(210 + dx + 26, 720 - i * 66 + 14, 12, 30, "#fff", 0, 'opacity=".55"') for i, (dx, w, c) in enumerate(((-40, 380, "#2F4858"), (0, 330, "#33658A"), (-20, 350, "#2F4858"), (20, 300, "#55778f"), (-6, 320, "#33658A"), (30, 270, "#2F4858"))))
item("standing-on-books", "Standing on books", P, "#EFEAE0", "stack metaphor pop", "The plant is only this high because of what is under it.", b + rect(0, 778, 720, 122, "#D9D0BF") + path("M330 340h100l-14 50h-72Z", "#F26419") + path("M380 340V230M380 290C340 285 318 255 316 222 356 224 378 250 380 290ZM380 262C420 256 440 228 442 192 404 196 382 222 380 262Z", "#3C8D53", "#3C8D53", 8))

b = "".join([circ(300, 330, 46, "#E9B44C"), rect(400, 285, 90, 90, "#50A2A7", 10), path("M345 520l55-96 55 96Z", "#9B2915"), rect(470, 440, 100, 58, "#E9B44C", 29), circ(270, 460, 34, "#50A2A7"), circ(520, 560, 26, "#9B2915")])
item("one-ring-one-set", "One ring, one set", S, "#FFF8EC", "enclose centre", "Six unrelated shapes become a family once a ring holds them.", circ(400, 420, 270, "#fff", 'stroke="#2B2118" stroke-width="12"') + b)

wing = "M360 470C300 250 130 160 90 260S150 470 360 490M360 500C220 500 130 580 170 690S330 700 360 520"
item("folded-in-half", "Folded in half", P, "#2B1B3D", "mirror mono centre", "Both halves agree, so the page feels calm.",
     "".join(f'<g transform="{t}">' + path(wing, "#A675D8") + path("M340 455C290 330 190 260 150 300S210 440 340 470Z", "#D3B2F0") + circ(235, 620, 36, "#D3B2F0") + path("M360 430C345 370 320 340 290 330", s="#D3B2F0", w=6) + "</g>" for t in ("", "matrix(-1 0 0 1 720 0)")) + rect(350, 430, 20, 210, "#F1E4FB", 10))

item("all-yellow", "All yellow", L, "#F7C600", "own mono quiet", "Cover the logo and you would still know whose van it is.",
     rect(0, 480, 960, 160, "#E9B800") + rect(300, 260, 300, 200, "#FFD52E", 14) + path("M600 320h90l60 74v66H600Z", "#FFD52E") + path("M622 340h60l40 52H622Z", "#B98F00") + "".join(circ(x, 466, 40, "#8a6a00") + circ(x, 466, 18, "#FFD52E") for x in (390, 670)))

item("hills-going-soft", "Hills going soft", L, "#F4D9C6", "layers haze mono", "Each ridge is paler than the one before, and that is all distance needs.",
     circ(690, 170, 50, "#FFF3E6") + "".join(path(hill(y, a, f, p_, 960, 640), c) for y, a, f, p_, c in ((270, 40, .008, 0, "#E8BFA9"), (340, 46, .010, 2, "#D49E8B"), (420, 40, .012, 4, "#AF7470"), (500, 36, .009, 1, "#7C4C58"), (575, 26, .013, 3, "#452A3E"))))

b = path("M190 900 300 150H420L530 900Z", "#22374F") + path("M360 150h60L530 900H360Z", "#182940")
for i in range(11):
    y = 200 + i ** 1.55 * 19; k = (y - 150) / 750
    for q in (-.72, -.3, .14, .56): b += path(f"M{360 + q * (60 + 110 * k):.0f} {y:.0f}h{(.26 * (60 + 110 * k)):.0f}v{10 + 26 * k:.0f}h{-(.27 * (60 + 110 * k)):.0f}Z", "#FFD98A" if (i * 3 + int(q * 9)) % 4 else "#0f1c2e")
item("looking-up", "Looking up", P, "#7FB4D6", "low lines scale", "From the pavement every building is a giant.", circ(150, 180, 60, "#fff", 'opacity=".6"') + circ(215, 200, 44, "#fff", 'opacity=".6"') + b)

item("table-from-above", "Table from above", S, "#D9E4DC", "above enclose", "Straight down, a breakfast becomes a layout.",
     rect(90, 90, 620, 620, "#fff", 18, 'filter="url(#sh)"') + "".join(rect(90, 120 + i * 80, 620, 26, "#D86C5B", 0, 'opacity=".16"') for i in range(8)) + circ(330, 420, 170, "#F2F5F7", 'filter="url(#sh)"') + circ(330, 420, 128, "#E3EAEE") + circ(330, 420, 74, "#fff") + circ(338, 414, 32, "#F6B52E")
     + circ(590, 250, 76, "#2F5D62", 'filter="url(#sh)"') + circ(590, 250, 60, "#5a3621") + rect(570, 400, 14, 230, "#9aa4aa", 7) + rect(610, 400, 14, 230, "#9aa4aa", 7) + circ(617, 415, 18, "#9aa4aa"), SHADOW)

leaf = "M0 0V-70M0-34C-34-38-46-60-46-84-14-84 0-64 0-34ZM0-48C32-52 44-74 44-98 14-96 0-78 0-48Z"
item("what-it-will-be", "What it will be", L, "#F2C14E", "shadow metaphor contrast", "The seedling is small. Its shadow already knows better.",
     rect(0, 470, 960, 170, "#D9A32F") + f'<g transform="translate(330 470)" fill="#2F6B3A" stroke="#2F6B3A" stroke-width="7"><path d="{leaf}"/></g>'
     + '<g fill="#7A5610" opacity=".62"><path d="M345 474 690 250 712 280 352 482Z"/><circle cx="740" cy="200" r="105"/><circle cx="650" cy="205" r="66"/><circle cx="800" cy="270" r="70"/><circle cx="715" cy="275" r="58"/></g>')

b = "".join(circ(R.randint(0, 800), R.randint(0, 800), R.randint(40, 100), R.choice(("#E8A15A", "#C96F4A", "#7A5C8E", "#4E5D94")), 'opacity=".55" filter="url(#b)"') for _ in range(26))
item("one-thing-sharp", "One thing sharp", S, "#191A2E", "blur lone glow", "Everything is there, but only one lantern is in focus.", b + circ(420, 400, 190, "url(#g)") + path("M380 330h80l24 40v90l-24 40h-80l-24-40v-90Z", "#FFD27A", "#2a1a10", 12) + path("M420 330V500M356 412H484M390 326c0-46 60-46 60 0", s="#2a1a10", w=9), blur("b", 26) + grad("g", (0, "#FFD27A", .8), (1, "#FFD27A", 0)))

house = path("M350 330h260v-90L480 150 350 240Z", "#F3E9DC") + path("M330 250 480 142 630 250", s="#B5473A", w=22) + rect(455, 262, 50, 68, "#B5473A") + rect(385, 262, 38, 38, "#F2B544") + rect(537, 262, 38, 38, "#F2B544") + path("M140 330 190 150 240 330ZM720 330 780 110 840 330Z", "#1F5148")
item("still-water", "Still water", L, "#8FC1C4", "reflect mirror", "The lake repeats the house and doubles the quiet.",
     rect(0, 330, 960, 310, "#5E9CA3") + house + f'<g transform="matrix(1 0 0 -1 0 662)" opacity=".5">{house}</g>' + "".join(rect(R.randint(100, 700), 360 + i * 30, R.randint(80, 260), 4, "#8FC1C4", 2, 'opacity=".8"') for i in range(9)))

item("a-leaf-for-a-flame", "A leaf for a flame", P, "#122620", "swap glow metaphor", "Only the flame has changed, and the candle now means growth.",
     circ(360, 330, 300, "url(#g)") + rect(285, 470, 150, 330, "#F2EBDD", 10) + path("M285 480c0 60 30 40 30 90s24 40 24-10 20-60 96-80v-10H285Z", "#fff") + rect(210, 795, 300, 30, "#C79A4B", 15) + path("M360 470v-40", s="#3a2a1a", w=7)
     + path("M360 436C270 370 285 260 360 170 435 260 450 370 360 436Z", "#6CCB5F") + path("M360 430V215M360 370l-38-34M360 370l38-34M360 310l-30-28M360 310l30-28", s="#2F7D3A", w=6), grad("g", (0, "#9BE58B", .55), (1, "#9BE58B", 0)))

item("cup-and-place", "Cup and place", S, "#F4EFE6", "fuse centre", "A map pin and a cup share one outline, so you read a coffee shop.",
     path("M400 700C330 580 210 500 210 350A190 190 0 0 1 590 350C590 500 470 580 400 700Z", "#C8432B") + path("M290 280h190v70a95 80 0 0 1-190 0Z", "#fff") + path("M480 298h26a34 34 0 0 1 0 68h-34", s="#fff", w=20) + path("M345 250c-14-20 14-30 0-54M400 250c-14-20 14-30 0-54", s="#fff", w=11))

b = ""
for r_ in range(9):
    for c in range(-1, 6):
        x, y = c * 160 + (80 if r_ % 2 else 0), r_ * 72
        if (r_, c) != (4, 3): b += rect(x + 5, y + 5, 150, 62, R.choice(("#B5533C", "#A84B36", "#C06048")), 4)
item("the-gap-in-the-wall", "The gap in the wall", L, "#E3D3C2", "missing repeat glow", "Take one brick out and nobody looks at the others.", rect(480, 288, 160, 72, "#FFF3C9") + b)

pot = lambda x: path(f"M{x - 70} 610h140l-22 130h-96Z", "#C9683F")
item("two-weeks-apart", "Two weeks apart", L.__class__((960, 800)), "#EDE7DA", "contrast persona", "Same pot, same light. Only the posture changed.",
     rect(480, 0, 480, 800, "#D5E8D4") + pot(240) + pot(720) + path("M240 610C240 470 250 420 320 420 370 420 390 470 385 520", s="#8a7a4a", w=13) + path("M385 515c-40 10-52 50-34 86 30-14 46-50 34-86ZM290 424c-46 0-64 40-56 76 34-8 58-36 56-76Z", "#A8935A")
     + path("M720 610V280", s="#2F7D3A", w=13) + path("M720 480C640 480 610 420 610 360 680 360 720 410 720 480ZM720 420C800 420 830 360 830 300 760 300 720 350 720 420ZM720 300C680 260 685 200 720 160 755 200 760 260 720 300Z", "#3F9A4C"))

b = "".join(text(0, 0, ch, 250, "#fff", f'font-weight="700" text-anchor="middle" transform="translate({x} {y}) rotate({a})"') for ch, x, y, a in (("f", 110, 270, 0), ("a", 260, 330, 9), ("l", 400, 500, 28), ("l", 560, 760, 74)))
item("the-word-falls", "The word falls", P, "#3D5AF1", "word motion", "The letters do what they say.", b + "".join(path(f"M{x} {y}v{h_}", s="#A9B8FF", w=5, x_='opacity=".7"') for x, y, h_ in ((395, 170, 90), (430, 210, 90), (520, 380, 160), (570, 350, 190), (620, 420, 130), (250, 90, 50))))

item("house-with-its-side-off", "House with its side off", S, "#F0D9B5", "xray grid enclose", "Remove one wall and the whole business explains itself.",
     path("M110 330 400 110 690 330Z", "#8C3B2E") + rect(150, 330, 500, 380, "#5B4636") + "".join(rect(x, y, w, h_, c) for x, y, w, h_, c in ((168, 348, 225, 165, "#F6C667"), (409, 348, 223, 165, "#7FB7BE"), (168, 529, 140, 165, "#E88873"), (324, 529, 308, 165, "#F3EAD3")))
     + rect(200, 455, 120, 58, "#A45C40", 6) + circ(350, 400, 18, "#fff") + rect(450, 440, 140, 12, "#35524A") + rect(462, 452, 10, 61, "#35524A") + rect(568, 452, 10, 61, "#35524A") + rect(490, 400, 56, 40, "#35524A", 4) + rect(205, 570, 66, 124, "#93432F") + path("M350 694v-28h40v-28h40v-28h40v-28h40v-28h40", s="#8a6f4d", w=9))

item("the-tired-lamp", "The tired lamp", P, "#20283F", "persona glow quiet", "It has no face, and you still want to tell it to go home.",
     path("M250 640 300 560 440 640Z", "#FFDf9b", x_='opacity=".0"') + rect(0, 760, 720, 140, "#161c2e") + rect(330, 740, 190, 24, "#E9ECF5", 12) + path("M425 740V560C425 430 400 380 330 380S240 430 238 480", s="#E9ECF5", w=16) + '<g transform="rotate(12 238 500)">' + path("M190 470h96l36 86H154Z", "#F06449") + "</g>"
     + path("M146 560 316 590 300 762H60Z", "url(#g)"), grad("g", (0, "#FFE3A3", .75), (1, "#FFE3A3", .05), kind="linear", x_=VERT))

item("slice-and-crescent", "Slice and crescent", L, "#F7E7CE", "rhyme contrast pop", "Same curve, twice. The eye joins them before the mind does.",
     rect(480, 0, 480, 640, "#152149") + path("M90 250A190 190 0 0 0 430 380C340 400 190 360 90 250Z", "#2E8B57", "#2E8B57", 30) + path("M100 250A185 185 0 0 0 425 375C335 392 195 352 100 250Z", "#EF4F4F") + "".join(path(f"M{x} {y}l5 12", s="#2b1010", w=8) for x, y in ((180, 345), (235, 385), (295, 407), (355, 405)))
     + path("M570 250A190 190 0 0 0 910 380C820 400 670 360 570 250Z", "#F8E9B0") + "".join(star(x, y, 8, "#F8E9B0") for x, y in ((640, 140), (820, 110), (860, 230), (720, 210))))

foot = '<g fill="#B98D58"><ellipse rx="21" ry="34"/><ellipse cx="3" cy="52" rx="16" ry="18"/><circle cx="-17" cy="-40" r="8"/><circle cx="-4" cy="-47" r="7"/><circle cx="8" cy="-46" r="6"/><circle cx="18" cy="-39" r="5"/></g>'
item("someone-was-here", "Someone was here", P, "#E5C594", "trace path texture", "Nobody is in the frame, but you know which way they went.",
     rect(0, 0, 720, 900, "#fff", 0, 'filter="url(#paper)" opacity=".5" style="mix-blend-mode:multiply"') + "".join(f'<g transform="translate({250 + i * 34 + (52 if i % 2 else -10)} {800 - i * 112}) rotate(16) scale({(1.25 - i * .1) * (-1 if i % 2 else 1)} {1.25 - i * .1})">{foot}</g>' for i in range(7)), PAPER)

item("cut-paper", "Cut paper", S, "#F2EFE8", "texture shadow layers", "Real edges and one light direction make flat colour feel like an object.",
     "".join(f'<g filter="url(#sh)">{path(hill(y, a, f, p_, 800, 860), c)}</g>' for y, a, f, p_, c in ((230, 50, .009, .5, "#F2B5A7"), (350, 50, .011, 2, "#E07A5F"), (480, 46, .009, 4, "#81B29A"), (610, 40, .012, 1, "#3D405B"))) + f'<g filter="url(#sh)">{circ(590, 160, 70, "#F2CC8F")}</g>' + rect(0, 0, 800, 800, "#fff", 0, 'filter="url(#paper)" opacity=".32" style="mix-blend-mode:multiply"'), PAPER + SHADOW)

b = "".join(star(x * 120 + (60 if y % 2 else 0), y * 60, 56, "none", "#E9C46A", 5) for x in range(-1, 8) for y in range(-1, 17))
item("lattice-window", "Lattice window", P, "#0E3B36", "geometry frame repeat", "One star, repeated, becomes a wall you can see through.",
     f'<clipPath id="w"><path d="M130 830V390C130 230 270 160 360 80 450 160 590 230 590 390V830Z"/></clipPath><g clip-path="url(#w)">{rect(0, 0, 720, 900, "url(#g)")}{b}</g>' + path("M130 830V390C130 230 270 160 360 80 450 160 590 230 590 390V830Z", s="#E9C46A", w=14), grad("g", (0, "#F4A261", 1), (1, "#1F6F66", 1), kind="linear", x_=VERT))

item("gone-already", "Gone already", L, "#F3F1EC", "motion pop quiet", "The trail is longer than the bike, and that is the speed.",
     "".join(rect(60 + d, y, w, 9, "#E63946", 4, f'opacity="{o}"') for d, y, w, o in ((0, 330, 470, .35), (120, 360, 380, .6), (40, 392, 470, .25), (200, 424, 300, .5), (90, 300, 330, .18))) + "".join(circ(x, 420, 62, "none", 'stroke="#22223B" stroke-width="11"') for x in (610, 800)) + path("M610 420 660 330H765L800 420M660 330 700 420 765 330M700 420H610M765 330 752 298H790M660 330 650 308M632 306H670", s="#E63946", w=12))

b = ""
for x0, w, h_ in ((0, 150, 380), (150, 130, 300), (280, 170, 440), (450, 140, 340), (590, 180, 480), (770, 190, 360)):
    b += rect(x0, 640 - h_, w, h_, "#142347")
    b += "".join(rect(x, y, 26, 34, "#1E3365") for x in range(x0 + 16, x0 + w - 30, 46) for y in range(640 - h_ + 26, 640, 62) if not (630 < x < 712 and 320 < y < 445))
item("one-window-awake", "One window awake", L, "#0C1631", "warmcool lone glow", "A cold city and one warm square. You already have the story.", b + circ(676, 398, 150, "url(#g)") + rect(650, 360, 52, 76, "#FFB454") + path("M676 360v76M650 398h52", s="#142347", w=5), grad("g", (0, "#FFB454", .55), (1, "#FFB454", 0)))


def main():
    known = {t["id"] for t in json.loads((HERE / "ui/taxonomy.json").read_text("utf-8"))["techniques"]}
    used = {t for i in ITEMS for t in i[4]}
    if used != known: sys.exit(f"missing: {known - used}  unknown: {used - known}")
    exe = next((p for p in (os.path.expandvars(q) for q in (r"%ProgramFiles%\Google\Chrome\Application\chrome.exe", r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe")) if os.path.exists(p)), None) or sys.exit("Chrome or Edge is needed")
    cols, cell = 6, 960
    html = "<style>body{margin:0}svg{position:absolute;font-family:'Segoe UI',sans-serif}</style>"
    for n, (id_, _, (w, h), bg, _, _, body, defs) in enumerate(ITEMS):
        k = id_.replace("-", "")  # svg ids are shared by the whole page, so make them unique
        inner = f"<defs>{defs}</defs>{body}"
        for g in "msgbwe": inner = inner.replace(f'id="{g}"', f'id="{k}{g}"').replace(f"url(#{g})", f"url(#{k}{g})")
        for g in ("paper", "sh"): inner = inner.replace(f'id="{g}"', f'id="{k}{g}"').replace(f"url(#{g})", f"url(#{k}{g})")
        html += f'<svg style="left:{n % cols * cell}px;top:{n // cols * cell}px;background:{bg}" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{inner}</svg>'
    rows = math.ceil(len(ITEMS) / cols)
    (OUT / "images").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=HERE) as t:
        (Path(t) / "p.html").write_text(html, "utf-8")
        subprocess.run([exe, "--headless", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={t}/profile", f"--window-size={cols * cell},{rows * cell}", f"--screenshot={t}/p.png", (Path(t) / "p.html").as_uri()], capture_output=True, check=True)
        page = Image.open(f"{t}/p.png").convert("RGB")
    lib = []
    for n, (id_, title, (w, h), _, tech, read, _, _) in enumerate(ITEMS):
        im = page.crop((n % cols * cell, n // cols * cell, n % cols * cell + w, n // cols * cell + h))
        im.save(OUT / f"images/{id_}.webp", quality=88)
        im.thumbnail((260, 260), Image.LANCZOS); im.save(OUT / f"images/{id_}.s.webp", quality=82)
        lib.append({"id": id_, "title": title, "set": "sample", "project": "Eyeloom sample", "read": read, "tech": tech, "w": w, "h": h})
    (OUT / "library.json").write_text("[\n" + ",\n".join(json.dumps(e) for e in lib) + "\n]\n", "utf-8")
    print(len(lib), "samples, all", len(known), "techniques covered")

if __name__ == "__main__": main()
