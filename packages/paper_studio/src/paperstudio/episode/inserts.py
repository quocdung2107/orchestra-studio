"""Illustration inserts: paper cards that show what a line of narration says when the scene alone cannot.

An insert is declared per line in script.json ("inserts": [{"line": "L022", "kind": "icons", "items": [...]}]):
  * icons   : a row of paper icons with short labels, popping in one by one across the line;
  * minimap : a small paper map (any centre/zoom of the episode map) with pins, a route and labels.
Cards slide in, items pop on the beat, the card leaves when the line ends. All screen-space, drawn after
the camera, so they stay sharp.
"""

from __future__ import annotations

import math
from zlib import crc32

from PIL import Image, ImageDraw

from ..style import StylePack
from .kit import Sprite, W, back_out, clamp, cut, font, paste_clipped, rgba, smooth
from .mapview import draw_route, pin

ICON = 150  # icon box (px)


def _c(st, n, a=255):
    return rgba(st, n, a)


ANIMAL_ICONS = {"mammoth": "wood", "mastodon": "bark", "bison": "bark", "horse": "ochre", "caribou": "wood",
                "sloth": "wood", "camel": "ochre", "wolf": "teal_grey", "salmon": "rust", "lion": "mustard", "bear": "bark", "fish": "teal"}


def icon_image(name: str, st: StylePack, s: int = ICON) -> Image.Image:
    """An s x s icon. Animals use the detailed paper art (v1's blob icons were hard to recognise)."""
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    if name in ANIMAL_ICONS or name == "herd":
        from . import animals

        def one(kind, size):
            col = rgba(st, ANIMAL_ICONS[kind])
            kind = "salmon" if kind == "fish" else kind
            a = animals.art(kind, col, rgba(st, "cream"), 3)
            if kind in animals.SPECS:
                full = Image.new("RGBA", a.size, (0, 0, 0, 0))
                for far in (True, False):
                    for hx, hy, ln, wd, f in animals.SPECS[kind]["legs"]:
                        if f == far:
                            leg, c = animals.leg_image(kind, ln, wd, col, f)
                            paste_clipped(full, leg, round(hx - c), round(hy - c))
                full.alpha_composite(a)
                a = full
            a = a.crop(a.getbbox())
            r = size / max(a.size)
            return a.resize((max(1, int(a.width * r)), max(1, int(a.height * r))), Image.LANCZOS)
        if name == "herd":
            for ox, oy, sz in ((0.0, 0.18, 0.62), (0.36, 0.05, 0.62), (0.2, 0.36, 0.62)):
                a = one("bison", int(s * sz))
                im.alpha_composite(a, (int(s * ox), int(s * oy)))
        else:
            a = one(name, int(s * 0.96))
            im.alpha_composite(a, ((s - a.width) // 2, (s - a.height) // 2))
        return im
    draw_icon(ImageDraw.Draw(im), name, st, s)
    return im


def draw_icon(d: ImageDraw.ImageDraw, name: str, st: StylePack, s: int = ICON) -> None:
    """Simple bold silhouettes, drawn in an s x s box."""
    k = s / 150
    ink, rust, cream, wood, bark, teal = (_c(st, "ink"), _c(st, "rust"), _c(st, "cream"), _c(st, "wood"), _c(st, "bark"),
                                         _c(st, "teal"))

    def P(pts, fill):
        d.polygon([(x * k, y * k) for x, y in pts], fill=fill)

    def E(box, fill):
        d.ellipse([v * k for v in box], fill=fill)

    def L(pts, fill, w):
        d.line([(x * k, y * k) for x, y in pts], fill=fill, width=max(2, int(w * k)))

    if name == "question":
        d.text((75 * k, 78 * k), "?", font=font("title", int(130 * k)), fill=rust, anchor="mm")
    elif name == "globe":
        E([15, 15, 135, 135], teal)
        P([(40, 40), (75, 30), (90, 60), (70, 85), (50, 75)], _c(st, "parchment"))
        P([(80, 90), (110, 85), (105, 125), (85, 120)], _c(st, "parchment"))
    elif name == "footprint":
        E([45, 55, 105, 140], wood)
        for i in range(5):
            E([40 + i * 14, 25 + (i in (1, 2)) * -4, 54 + i * 14, 45], wood)
    elif name in ("mammoth", "bison", "horse", "caribou", "lion", "bear", "herd"):
        col = {"lion": _c(st, "mustard"), "bear": bark, "caribou": wood, "horse": _c(st, "ochre")}.get(name, wood)
        if name == "herd":
            for j, (ox, oy, sc) in enumerate(((0, 30, 0.6), (45, 15, 0.7), (25, 55, 0.55))):
                _quad(d, "bison", ox * k, oy * k, sc * k, bark if j % 2 else wood)
        else:
            _quad(d, name, 0, 0, k, col)
    elif name == "sun":
        E([45, 45, 105, 105], _c(st, "mustard"))
        for a in range(0, 360, 45):
            r = math.radians(a)
            L([(75 + 42 * math.cos(r), 75 + 42 * math.sin(r)), (75 + 62 * math.cos(r), 75 + 62 * math.sin(r))],
              _c(st, "mustard"), 8)
    elif name == "snow":
        for a in range(0, 180, 30):
            r = math.radians(a)
            L([(75 - 55 * math.cos(r), 75 - 55 * math.sin(r)), (75 + 55 * math.cos(r), 75 + 55 * math.sin(r))],
              _c(st, "sky_light"), 9)
    elif name == "grass":
        for i in range(7):
            P([(20 + i * 17, 140), (30 + i * 17, 140), (18 + i * 18 + (i % 3) * 6, 30 + (i % 2) * 25)], _c(st, "ochre"))
    elif name == "meat":
        E([25, 45, 120, 120], rust)
        E([95, 30, 135, 70], cream)
        L([(100, 60), (80, 80)], cream, 14)
    elif name == "hide":
        P([(30, 30), (60, 45), (90, 25), (125, 40), (115, 80), (130, 120), (90, 110), (60, 130), (25, 115), (40, 75)], wood)
    elif name == "bone":
        L([(40, 110), (110, 40)], cream, 20)
        for x, y in ((32, 112), (42, 122), (108, 30), (118, 40)):
            E([x - 12, y - 12, x + 12, y + 12], cream)
    elif name == "tent":
        P([(75, 20), (135, 135), (15, 135)], _c(st, "ochre"))
        P([(75, 75), (92, 135), (58, 135)], _c(st, "night"))
    elif name == "tree_x":
        P([(75, 15), (115, 95), (35, 95)], _c(st, "teal_grey"))
        d.rectangle([68 * k, 95 * k, 82 * k, 130 * k], fill=bark)
        L([(20, 20), (130, 130)], rust, 12)
        L([(20, 130), (130, 20)], rust, 12)
    elif name == "fire":
        P([(75, 15), (115, 90), (100, 130), (50, 130), (35, 90)], rust)
        P([(75, 55), (95, 100), (85, 128), (65, 128), (55, 100)], _c(st, "mustard"))
    elif name == "needle":
        L([(25, 125), (125, 25)], cream, 10)
        E([112, 28, 124, 40], _c(st, "night"))
        L([(118, 34), (140, 70), (110, 110)], rust, 4)
    elif name == "plant":
        L([(75, 140), (75, 40)], _c(st, "teal_grey"), 8)
        for y, s_ in ((60, -1), (85, 1), (110, -1)):
            E([75 + s_ * 5 - (45 if s_ < 0 else 0), y - 14, 75 + s_ * 5 + (0 if s_ < 0 else 45), y + 14], _c(st, "teal_grey"))
    elif name == "ice":
        P([(15, 120), (45, 40), (75, 70), (105, 25), (135, 120)], _c(st, "sky_light"))
        L([(50, 120), (60, 85), (80, 100)], _c(st, "teal_grey"), 5)
    elif name == "arrow":
        P([(15, 60), (95, 60), (95, 30), (140, 75), (95, 120), (95, 90), (15, 90)], rust)
    elif name == "eagle":  # bald eagle, wings spread: dark body, white head and tail, yellow hooked beak and feet
        brown = _c(st, "bark")
        P([(75, 70), (10, 40), (4, 62), (18, 60), (10, 78), (26, 76), (22, 92), (40, 86), (72, 96)], brown)
        P([(75, 70), (140, 40), (146, 62), (132, 60), (140, 78), (124, 76), (128, 92), (110, 86), (78, 96)], brown)
        E([58, 58, 92, 112], brown)
        P([(62, 108), (88, 108), (96, 138), (54, 138)], cream)  # tail
        E([60, 30, 92, 64], cream)  # head
        P([(86, 42), (104, 48), (98, 58), (88, 54)], _c(st, "mustard"))  # beak
        E([76, 40, 82, 46], ink)
        L([(66, 112), (62, 122)], _c(st, "mustard"), 5)
        L([(84, 112), (88, 122)], _c(st, "mustard"), 5)
    elif name == "compass":  # a pine on a mound with four white roots running out N, S, E, W
        E([10, 70, 140, 140], _c(st, "ochre"))
        for pts in (((75, 100), (30, 92), (4, 104)), ((75, 100), (120, 92), (146, 104)), ((75, 100), (60, 122), (52, 146)),
                    ((75, 100), (92, 124), (100, 146))):
            L(list(pts), cream, 10)
        d.rectangle([70 * k, 30 * k, 80 * k, 100 * k], fill=bark)
        for i, (y, w) in enumerate(((30, 26), (48, 40), (66, 52))):
            P([(75 - w, y + 16), (75, y - 14), (75 + w, y + 16)], _c(st, "sea_deep") if i % 2 else teal)
    elif name == "pine":  # eastern white pine, the Tree of Peace
        d.rectangle([69 * k, 40 * k, 81 * k, 145 * k], fill=bark)
        for i, (y, w) in enumerate(((20, 22), (42, 40), (64, 54), (88, 66), (112, 72))):
            sd = 1 if i % 2 else -1
            P([(75 - w, y + 18 + sd * 4), (75, y - 10), (75 + w, y + 18 - sd * 4), (75, y + 8)],
              _c(st, "sea_deep") if i % 2 else teal)
    elif name == "wampum":  # a belt of purple and white shell beads
        for r in range(4):
            for q in range(9):
                col = _c(st, "cream") if (r in (1, 2) and q % 4 != 0) else (91, 62, 120, 255)
                E([8 + q * 15, 40 + r * 18, 21 + q * 15, 55 + r * 18], col)
    elif name == "boat":
        P([(10, 90), (140, 90), (115, 120), (35, 120)], _c(st, "ochre"))
        for x in (50, 80, 110):
            E([x - 10, 55, x + 10, 75], wood)
            d.rectangle([(x - 8) * k, 72 * k, (x + 8) * k, 92 * k], fill=wood)
    elif name == "fish":
        E([20, 50, 110, 100], teal)
        P([(105, 75), (140, 50), (140, 100)], teal)
        E([35, 65, 45, 75], ink)
    elif name == "seal":
        E([20, 70, 130, 120], _c(st, "teal_grey"))
        E([95, 45, 140, 90], _c(st, "teal_grey"))
        E([120, 58, 128, 66], ink)
    elif name == "hat":
        E([40, 40, 110, 90], _c(st, "parchment"))
        E([10, 80, 140, 105], wood)
    elif name == "calendar":
        d.rectangle([25 * k, 30 * k, 125 * k, 135 * k], fill=cream, outline=ink, width=max(2, int(4 * k)))
        d.rectangle([25 * k, 30 * k, 125 * k, 55 * k], fill=rust)
    elif name == "shovel":
        L([(40, 30), (95, 100)], bark, 10)
        P([(85, 90), (125, 95), (130, 135), (90, 130)], _c(st, "teal_grey"))
    elif name == "book":
        d.rectangle([25 * k, 25 * k, 125 * k, 130 * k], fill=_c(st, "sea_deep"))
        d.rectangle([35 * k, 50 * k, 115 * k, 56 * k], fill=_c(st, "mustard"))
    elif name == "letter":  # folded letter with a red wax seal and a quill
        P([(12, 40), (138, 40), (138, 125), (12, 125)], cream)
        L([(12, 40), (75, 90), (138, 40)], _c(st, "wood"), 4)
        E([62, 80, 90, 106], rust)
        L([(100, 20), (140, 0)], _c(st, "ink"), 4)
        P([(96, 26), (146, 2), (124, 30)], _c(st, "parchment"))
    elif name == "baby":  # swaddled infant
        E([45, 18, 95, 66], _c(st, "parchment"))
        P([(38, 60), (102, 60), (112, 132), (28, 132)], cream)
        L([(36, 84), (104, 96)], _c(st, "sea_deep"), 5)
        L([(32, 108), (108, 118)], _c(st, "sea_deep"), 5)
    elif name == "salmon":
        E([15, 55, 115, 95], rust)
        P([(110, 75), (145, 50), (145, 100)], rust)
        L([(10, 120), (40, 110), (70, 120), (100, 110), (140, 120)], teal, 7)
    elif name == "mountain":
        P([(5, 135), (60, 30), (90, 80), (110, 55), (145, 135)], _c(st, "teal_grey"))
        P([(60, 30), (75, 58), (45, 58)], cream)
    elif name == "forest":
        for x, h in ((35, 60), (75, 85), (115, 65)):
            P([(x, 135 - h - 30), (x + 30, 135), (x - 30, 135)], _c(st, "sea_deep"))
    elif name == "speech":
        d.rounded_rectangle([15 * k, 20 * k, 135 * k, 100 * k], int(20 * k), fill=cream, outline=ink, width=max(2, int(4 * k)))
        P([(40, 98), (60, 98), (35, 130)], ink)
        for i in range(3):
            E([45 + i * 25, 52, 61 + i * 25, 68], ink)
    elif name == "hand":
        E([40, 60, 110, 135], rust)
        for i in range(4):
            d.rounded_rectangle([(42 + i * 17) * k, 15 * k, (56 + i * 17) * k, 80 * k], int(7 * k), fill=rust)
        d.rounded_rectangle([105 * k, 70 * k, 140 * k, 85 * k], int(7 * k), fill=rust)
    elif name == "dna":
        for i in range(8):
            y = 15 + i * 16
            x = 40 * math.sin(i * 0.8)
            L([(75 - x, y), (75 + x, y)], _c(st, "teal_grey"), 4)
            E([75 - x - 8, y - 8, 75 - x + 8, y + 8], rust)
            E([75 + x - 8, y - 8, 75 + x + 8, y + 8], teal)
    elif name == "gold":  # a gold nugget and a hammered guanín disc
        E([60, 40, 140, 120], _c(st, "mustard"))
        E([80, 60, 120, 100], _c(st, "ochre"))
        P([(12, 110), (30, 84), (58, 92), (66, 124), (40, 138), (16, 132)], _c(st, "mustard"))
        L([(30, 100), (48, 108)], _c(st, "cream"), 5)
    elif name == "chain":  # three heavy iron links
        for i, (x, y) in enumerate(((20, 30), (55, 62), (90, 94))):
            if i % 2 == 0:
                E([x, y, x + 50, y + 34], ink)
                E([x + 12, y + 10, x + 38, y + 24], (0, 0, 0, 0))
            else:
                E([x + 8, y - 6, x + 42, y + 44], ink)
                E([x + 18, y + 6, x + 32, y + 32], (0, 0, 0, 0))
    elif name == "cross":  # a church: walls, door and a cross on top
        P([(30, 140), (30, 70), (75, 40), (120, 70), (120, 140)], _c(st, "parchment"))
        d.rectangle([62 * k, 100 * k, 88 * k, 140 * k], fill=ink)
        L([(75, 4), (75, 40)], ink, 8)
        L([(60, 18), (90, 18)], ink, 8)
    elif name == "hammock":
        L([(15, 30), (15, 140)], wood, 8)
        L([(135, 30), (135, 140)], wood, 8)
        P([(15, 50), (75, 105), (135, 50), (75, 85)], _c(st, "cream"))
        for x in (40, 75, 110):
            L([(x, 70 if x != 75 else 88), (x, 95 if x != 75 else 104)], rust, 4)
    elif name == "hurricane":  # spiral storm arms around an eye
        for a0 in (0, 120, 240):
            pts = [(75 + (8 + t * 3.2) * math.cos(math.radians(a0 + t * 14)), 75 + (8 + t * 3.2) * math.sin(math.radians(a0 + t * 14)))
                   for t in range(20)]
            L(pts, teal, 12)
        E([65, 65, 85, 85], ink)
    elif name == "sick":  # a figure lying on a mat, with fever marks
        E([18, 80, 48, 110], bark)
        P([(45, 88), (138, 88), (138, 112), (45, 112)], bark)
        L([(10, 118), (145, 118)], _c(st, "ochre"), 8)
        for x in (24, 36, 48):
            L([(x, 70), (x - 4, 56)], rust, 5)
    elif name == "potato":
        for (x, y, r) in ((50, 85, 38), (95, 95, 32), (75, 55, 28)):
            E([x - r, y - r * 0.75, x + r, y + r * 0.75], (176, 140, 96, 255))
            E([x - 6, y - 6, x - 1, y - 1], bark)
            E([x + 8, y + 4, x + 13, y + 9], bark)
    elif name == "tomato":
        E([25, 45, 125, 135], (200, 70, 50, 255))
        E([45, 60, 70, 80], (230, 130, 110, 255))
        for a in range(0, 360, 72):
            r = math.radians(a)
            L([(75, 45), (75 + 26 * math.cos(r), 42 + 14 * math.sin(r))], (96, 124, 66, 255), 9)
    elif name == "corn":
        P([(75, 10), (105, 50), (100, 130), (75, 145), (50, 130), (45, 50)], _c(st, "mustard"))
        for y in range(30, 135, 16):
            L([(52, y), (100, y)], _c(st, "ochre"), 3)
        P([(40, 145), (20, 60), (60, 120)], (96, 124, 66, 255))
        P([(110, 145), (130, 60), (90, 120)], (96, 124, 66, 255))
    elif name == "chili":
        P([(40, 30), (60, 26), (110, 90), (125, 140), (95, 120), (45, 60)], (200, 60, 40, 255))
        L([(48, 30), (40, 10)], (96, 124, 66, 255), 8)
    elif name == "cacao":
        E([35, 20, 115, 135], (150, 90, 40, 255))
        for x in (55, 75, 95):
            L([(x, 30), (x, 125)], (120, 66, 30, 255), 4)
    elif name == "sugarcane":
        for x in (45, 75, 105):
            L([(x, 140), (x + 6, 25)], (150, 160, 80, 255), 14)
            for y in (110, 80, 50):
                L([(x - 6, y), (x + 12, y)], (110, 120, 60, 255), 4)
            P([(x + 6, 30), (x + 40, 10), (x + 14, 40)], (96, 124, 66, 255))
    elif name == "pig":
        E([25, 55, 120, 115], (226, 170, 160, 255))
        E([105, 65, 140, 100], (226, 170, 160, 255))
        E([128, 74, 146, 92], (200, 140, 130, 255))
        P([(110, 62), (118, 40), (126, 64)], (200, 140, 130, 255))
        E([115, 72, 121, 78], ink)
        for x in (40, 60, 90, 108):
            d.rectangle([x * k, 105 * k, (x + 10) * k, 135 * k], fill=(200, 140, 130, 255))
        L([(25, 75), (12, 65)], (200, 140, 130, 255), 5)
    elif name == "cow":
        E([20, 50, 115, 110], bark)
        E([40, 60, 70, 85], cream)
        P([(105, 50), (140, 55), (145, 85), (110, 90)], bark)
        L([(110, 52), (100, 36)], cream, 6)
        L([(128, 52), (138, 36)], cream, 6)
        E([126, 62, 132, 68], ink)
        for x in (30, 50, 85, 102):
            d.rectangle([x * k, 100 * k, (x + 10) * k, 138 * k], fill=bark)
    elif name == "elder_child":
        E([30, 20, 70, 60], bark)
        P([(25, 60), (75, 60), (85, 140), (15, 140)], bark)
        E([95, 65, 125, 95], rust)
        P([(90, 95), (130, 95), (135, 140), (85, 140)], rust)
    else:
        raise ValueError(f"icon {name!r}")


def _quad(d, kind, ox, oy, k, col):
    """Tiny side-view animal icon in a 150 box."""
    def E(b):
        d.ellipse([ox + b[0] * k, oy + b[1] * k, ox + b[2] * k, oy + b[3] * k], fill=col)

    def R(b):
        d.rectangle([ox + b[0] * k, oy + b[1] * k, ox + b[2] * k, oy + b[3] * k], fill=col)
    if kind == "mammoth":
        E((15, 35, 115, 105)); E((50, 20, 115, 85)); E((95, 30, 140, 80))
        d.line([(ox + 132 * k, oy + 65 * k), (ox + 140 * k, oy + 120 * k)], fill=col, width=max(2, int(14 * k)))
        d.arc([ox + 105 * k, oy + 60 * k, ox + 150 * k, oy + 115 * k], 20, 160, fill=(241, 235, 220, 255), width=max(2, int(6 * k)))
        for x in (25, 50, 80, 100):
            R((x, 90, x + 16, 135))
    elif kind in ("bison", "caribou", "horse", "lion", "bear"):
        E((15, 50, 120, 105))
        if kind == "bison":
            E((60, 25, 120, 90)); E((100, 55, 140, 100))
        elif kind == "caribou":
            E((105, 30, 135, 60))
            d.line([(ox + 115 * k, oy + 35 * k), (ox + 100 * k, oy + 5 * k), (ox + 130 * k, oy + 10 * k)], fill=col,
                   width=max(2, int(5 * k)))
        elif kind == "horse":
            d.polygon([(ox + 100 * k, oy + 60 * k), (ox + 120 * k, oy + 20 * k), (ox + 145 * k, oy + 30 * k),
                       (ox + 120 * k, oy + 75 * k)], fill=col)
        elif kind == "lion":
            E((95, 30, 145, 80))
            d.line([(ox + 15 * k, oy + 70 * k), (ox + 0, oy + 40 * k)], fill=col, width=max(2, int(6 * k)))
        else:
            E((40, 30, 115, 95)); E((100, 45, 140, 85))
        for x in (25, 45, 90, 105):
            R((x, 95, x + 12, 135))


class Inserts:
    """All inserts of one scene; drawn in screen space after the camera."""

    def __init__(self, scene, specs: list[dict]):
        self.scene, self.style = scene, scene.style
        self.items = []
        for k, sp in enumerate(specs):
            if sp["line"] not in scene.by_id:
                continue
            t0, t1 = scene.by_id[sp["line"]]
            side = sp.get("side", "right" if k % 2 == 0 else "left")
            if sp["kind"] == "icons":
                self.items.append(("icons", t0, t1, side, self._icons_card(sp)))
            elif sp["kind"] == "minimap":
                self.items.append(("minimap", t0, t1, side, self._minimap(sp)))

    # ------------------------------------------------------------ builders
    def _icons_card(self, sp):
        st = self.style
        items = sp["items"]
        n = len(items)
        cw = 60 + n * 250
        title = sp.get("title")
        ch = 300 + (60 if title else 0)
        card = cut((cw, ch), lambda d: d.rectangle([0, 0, cw, ch], fill=rgba(st, "cream")), st, seed=crc32(sp["line"].encode()) % 97,
                   rough=0.8)
        icons = []
        for i, it in enumerate(items):
            im = icon_image(it["icon"], st)
            icons.append((Sprite(im), it.get("label", ""), 30 + i * 250 + 50, (60 if title else 0) + 40))
        return {"card": card, "icons": icons, "w": cw, "h": ch, "title": title}

    def _minimap(self, sp):
        st = self.style
        m = self.scene.ctx.map
        center = m.center_of(*sp["center"])
        frame, ts = m.render(center, sp.get("zoom", 2.0), ice=sp.get("ice", 0.0), beringia=sp.get("beringia", 0.0))
        w, h = 760, 428
        s = w / W
        img = frame.resize((w, h), Image.LANCZOS)
        bw = 18
        board = Image.new("RGBA", (w + 2 * bw, h + 2 * bw), rgba(st, "cream"))
        board.alpha_composite(img, (bw, bw))
        card = cut((w + 2 * bw, h + 2 * bw), lambda d: None, st, seed=5, rough=0.6)
        card.img.alpha_composite(board, (card.pad, card.pad))
        pts = {n: (ts(lo, la)[0] * s + bw, ts(lo, la)[1] * s + bw) for n, lo, la in sp.get("pins", [])}
        route = [(ts(lo, la)[0] * s + bw, ts(lo, la)[1] * s + bw) for lo, la in sp.get("route", [])]
        dots = [(ts(lo, la)[0] * s + bw, ts(lo, la)[1] * s + bw) for lo, la in sp.get("dots", [])]
        return {"card": card, "pins": pts, "route": route, "dots": dots, "w": w + 2 * bw, "h": h + 2 * bw,
                "title": sp.get("title")}

    # ------------------------------------------------------------ draw
    def draw(self, fr: Image.Image, t: float) -> None:
        for kind, t0, t1, side, c in self.items:
            if t < t0 - 0.1 or t > t1 + 1.0:
                continue
            u_in = back_out(clamp((t - t0 + 0.1) / 0.45), 1.3)
            u_out = smooth((t - t1 - 0.4) / 0.5)
            x = (W - c["w"] - 70) if side == "right" else 70
            y = 70 if kind == "icons" else 90
            dx = (1 - u_in) * (W * 0.6 if side == "right" else -W * 0.6) + u_out * (W if side == "right" else -W)
            c["card"].paste(fr, (x + dx, y))
            d = ImageDraw.Draw(fr)
            span = max(0.8, (t1 - t0) * 0.75)
            if kind == "icons":
                if c["title"]:
                    d.text((x + dx + c["w"] / 2, y + 45), c["title"], font=font("type", 38), fill=rgba(self.style, "rust"),
                           anchor="mm")
                n = len(c["icons"])
                for i, (sp, label, ix, iy) in enumerate(c["icons"]):
                    ti = t0 + 0.25 + i * span / max(1, n)
                    p = back_out(clamp((t - ti) / 0.35), 2.2)
                    if p <= 0:
                        continue
                    s = max(0.05, p)
                    im = sp.img if abs(s - 1) < 0.02 else sp.img.resize((max(1, int(ICON * s)), max(1, int(ICON * s))),
                                                                          Image.BILINEAR)
                    cx, cy = x + dx + ix + ICON / 2, y + iy + ICON / 2
                    paste_clipped(fr, im, int(cx - im.width / 2), int(cy - im.height / 2))
                    if label and p > 0.6:
                        d.text((cx, y + iy + ICON + 38), label, font=font("hand", 36), fill=rgba(self.style, "ink"),
                               anchor="mm")
            else:
                ox, oy = x + dx, y
                if c["title"]:
                    tw = d.textlength(c["title"], font=font("type", 34))
                    d.rounded_rectangle([ox + 30, oy + c["h"] - 10, ox + 70 + tw, oy + c["h"] + 50], 10,
                                        fill=rgba(self.style, "cream"))
                    d.text((ox + 50, oy + c["h"] + 20), c["title"], font=font("type", 34), fill=rgba(self.style, "ink"),
                           anchor="lm")
                if c["route"]:
                    draw_route(fr, [(ox + px, oy + py) for px, py in c["route"]], smooth((t - t0 - 0.4) / max(1, span)),
                               rgba(self.style, "rust"), width=6, dash=16)
                for j, (px, py) in enumerate(c["dots"]):
                    if t > t0 + 0.3 + j * span / max(1, len(c["dots"])):
                        d.ellipse([ox + px - 8, oy + py - 8, ox + px + 8, oy + py + 8], fill=rgba(self.style, "rust"))
                for j, (name, (px, py)) in enumerate(c["pins"].items()):
                    pin(fr, (ox + px, oy + py), t - t0 - 0.3 - j * 0.5, self.style, name, font("type", 26))
