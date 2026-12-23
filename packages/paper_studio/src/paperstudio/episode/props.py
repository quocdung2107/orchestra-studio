"""Paper props for the Ice Age topic pack: walking animals, boat, fire, tent, footprints, artefacts.

All art is drawn in code from simple shapes and cut as paper once; animation is limited to moving and
rotating the pre-cut pieces (the cut-out look), so per-frame cost stays low.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from ..style import StylePack
from .kit import Sprite, cut, cut_image, paste_clipped, rgba


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


def _thick(d: ImageDraw.ImageDraw, pts, w0: float, w1: float, fill) -> None:
    """Tapered stroke along a polyline (trunks, tails, tusks)."""
    n = len(pts) - 1
    for i in range(n):
        w = w0 + (w1 - w0) * i / max(1, n - 1)
        d.line([pts[i], pts[i + 1]], fill=fill, width=int(w))
        r = w / 2
        x, y = pts[i + 1]
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def _spline(pts, n=24):
    """Catmull-Rom through control points (smooth paper curves)."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    out.append(pts[-1])
    return out


# ------------------------------------------------------------------ animals
ANIMALS = {
    # body art (facing right) in a 480x360 box; legs: (hip x, hip y, length, width, far)
    "mammoth": {"box": (480, 360), "legs": [(125, 190, 135, 56, True), (300, 190, 135, 56, True),
                                             (155, 200, 128, 58, False), (330, 200, 128, 58, False)], "ground": 330},
    "bison": {"box": (420, 320), "legs": [(110, 185, 105, 32, True), (290, 185, 105, 32, True),
                                           (135, 190, 102, 34, False), (310, 190, 102, 34, False)], "ground": 292},
    "horse": {"box": (420, 320), "legs": [(100, 175, 115, 22, True), (265, 175, 115, 22, True),
                                           (120, 178, 112, 24, False), (285, 178, 112, 24, False)], "ground": 290},
}


def _draw_body(kind: str, d: ImageDraw.ImageDraw, col, dark, cream) -> None:
    if kind in ("mammoth", "mastodon"):
        hump = (150, 10, 330, 160) if kind == "mammoth" else (130, 40, 330, 170)
        d.ellipse([60, 50, 360, 240], fill=col)
        d.ellipse(hump, fill=col)
        for k in range(14):  # shaggy fringe under the belly
            x = 70 + k * 21
            d.polygon([(x, 200), (x + 22, 200), (x + 10, 250 + (k % 3) * 8)], fill=dark)
        d.ellipse([300, 30, 425, 160], fill=col)  # head
        d.ellipse([300, 65, 345, 140], fill=dark)  # ear
        _thick(d, _spline([(405, 110), (430, 170), (425, 240), (398, 290), (380, 300)], 10), 40, 18, col)
        tusk = [(385, 150), (430, 215), (470, 225), (488, 200)] if kind == "mammoth" else [(385, 150), (430, 185), (455, 180)]
        _thick(d, _spline(tusk, 8), 18, 8, cream)
        d.ellipse([370, 82, 384, 96], fill=(29, 40, 48, 255))  # eye
        _thick(d, [(70, 110), (45, 160), (40, 190)], 10, 6, dark)
    elif kind == "bison":
        d.ellipse([40, 80, 330, 215], fill=col)
        d.ellipse([170, 20, 335, 180], fill=dark)  # shaggy hump
        d.ellipse([290, 110, 395, 210], fill=dark)  # head, carried low
        d.polygon([(300, 200), (350, 200), (325, 250)], fill=dark)  # beard
        _thick(d, _spline([(330, 120), (350, 95), (372, 100)], 6), 12, 6, cream)  # horn
        d.ellipse([355, 140, 367, 152], fill=(29, 40, 48, 255))
        _thick(d, [(45, 120), (25, 170), (28, 200)], 8, 5, dark)
    elif kind == "horse":
        d.ellipse([60, 90, 310, 195], fill=col)
        d.polygon([(250, 120), (300, 40), (335, 40), (315, 150)], fill=col)  # neck
        d.polygon([(300, 30), (345, 22), (395, 62), (385, 85), (330, 75)], fill=col)  # head
        d.polygon([(255, 120), (298, 35), (312, 40), (275, 130)], fill=dark)  # mane
        d.ellipse([340, 38, 350, 48], fill=(29, 40, 48, 255))
        _thick(d, _spline([(65, 115), (30, 160), (35, 230)], 6), 18, 8, dark)
    elif kind == "sloth":  # giant ground sloth, standing up
        d.ellipse([110, 60, 330, 330], fill=col)
        d.ellipse([200, 10, 300, 100], fill=col)
        d.ellipse([268, 40, 278, 50], fill=(29, 40, 48, 255))
        _thick(d, [(150, 280), (60, 340), (30, 350)], 50, 20, dark)  # tail
        _thick(d, [(260, 150), (330, 200), (345, 250)], 34, 26, dark)  # arm with claws
        for k in range(3):
            d.line([(340 + k * 6, 250), (352 + k * 6, 285)], fill=cream, width=5)
    elif kind == "camel":
        d.ellipse([60, 100, 300, 200], fill=col)
        d.ellipse([140, 50, 240, 150], fill=col)  # hump
        d.polygon([(270, 130), (330, 30), (355, 35), (300, 160)], fill=col)
        d.polygon([(325, 25), (365, 20), (395, 45), (360, 60)], fill=col)
        d.ellipse([355, 30, 363, 38], fill=(29, 40, 48, 255))


class Quadruped:
    """Walking paper animal: far legs, body, near legs. Leg sprites are pre-rotated, so a frame is 5 pastes."""

    ANGLES = tuple(range(-27, 28, 3))

    def __init__(self, kind: str, style: StylePack, scale: float, seed: int, color: str = "wood", flip: bool = False):
        spec = ANIMALS[kind]
        self.kind, self.scale, self.flip = kind, scale, flip
        bw, bh = spec["box"]
        col = rgba(style, color)
        dark = _shade(col, 0.72)
        cream = rgba(style, "cream")
        body = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        _draw_body(kind, ImageDraw.Draw(body), col, dark, cream)
        body = body.resize((int(bw * scale), int(bh * scale)), Image.LANCZOS)
        if flip:
            body = body.transpose(Image.FLIP_LEFT_RIGHT)
        self.body = cut_image(body, style, seed=seed, rough=0.5)
        self.ground = spec["ground"] * scale
        self.w = bw * scale
        self.legs = []
        for i, (hx, hy, ln, wd, far) in enumerate(spec["legs"]):
            c = _shade(col, 0.68 if far else 0.86)
            L, R = ln * scale, wd * scale
            size = int(2 * L + 2 * R + 8)
            frames = {}
            base = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            dd = ImageDraw.Draw(base)
            cx = cy = size / 2
            dd.rounded_rectangle([cx - R / 2, cy - R / 2, cx + R / 2, cy + L], radius=R / 2, fill=c)
            dd.ellipse([cx - R * 0.62, cy + L - R * 0.5, cx + R * 0.62, cy + L + R * 0.15], fill=_shade(c, 0.7))  # hoof/foot
            sp = cut_image(base, style, seed=seed * 10 + i, rough=0.35)
            for a in self.ANGLES:
                rot = sp.img.rotate(a if not flip else -a, resample=Image.BICUBIC, center=(sp.pad + cx, sp.pad + cy))
                frames[a] = rot
            x = (bw - hx) * scale if flip else hx * scale
            self.legs.append({"frames": frames, "hip": (x, hy * scale), "far": far, "pad": sp.pad, "c": cx,
                              "phase": [0.0, math.pi, math.pi * 0.5, math.pi * 1.5][i]})

    def draw(self, frame: Image.Image, x: float, ground_y: float, t: float, walk: float = 1.0, stride_hz: float = 0.9,
             graze: float = 0.0) -> None:
        """(x, ground_y) = left of the body box at the ground line. walk 0 = standing still."""
        top = ground_y - self.ground
        p = 2 * math.pi * stride_hz * t
        bob = abs(math.sin(p)) * 3 * self.scale * walk
        for far_pass in (True, False):
            if not far_pass:
                self.body.paste(frame, (x, top - bob))
            for leg in self.legs:
                if leg["far"] != far_pass:
                    continue
                ang = 22 * walk * math.sin(p + leg["phase"]) + graze
                q = min(self.ANGLES, key=lambda a: abs(a - ang))
                im = leg["frames"][q]
                hx, hy = leg["hip"]
                paste_clipped(frame, im, round(x + hx - leg["pad"] - leg["c"]), round(top - bob + hy - leg["pad"] - leg["c"]))


def silhouette(kind: str, style: StylePack, scale: float, seed: int, color: str = "bark") -> Sprite:
    """Static whole-animal cut-out (for line-ups)."""
    if kind in ANIMALS or kind == "mastodon":
        spec = ANIMALS.get(kind, ANIMALS["mammoth"])
        bw, bh = spec["box"]
        im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        col = rgba(style, color)
        for hx, hy, ln, wd, _far in spec["legs"]:
            d.rounded_rectangle([hx - wd / 2, hy - wd / 2, hx + wd / 2, hy + ln], radius=wd / 2, fill=_shade(col, 0.8))
        _draw_body(kind, d, col, _shade(col, 0.72), rgba(style, "cream"))
    else:
        bw, bh = 420, 360
        im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        col = rgba(style, color)
        if kind == "camel":
            for hx in (110, 140, 250, 275):
                d.rounded_rectangle([hx - 12, 170, hx + 12, 330], radius=12, fill=_shade(col, 0.8))
        if kind == "sloth":
            for hx in (170, 250):
                d.rounded_rectangle([hx - 26, 280, hx + 26, 352], radius=20, fill=_shade(col, 0.8))
        _draw_body(kind, d, col, _shade(col, 0.72), rgba(style, "cream"))
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    return cut_image(im, style, seed=seed, rough=0.5)


# ------------------------------------------------------------------ people at a distance / in boats
def tiny_person(style: StylePack, h: int, coat: str, seed: int, hood: str | None = None) -> Sprite:
    w = int(h * 0.42)
    hd = h * 0.22

    def draw(d):
        c = rgba(style, coat)
        d.polygon([(w * 0.18, hd * 1.1), (w * 0.82, hd * 1.1), (w * 0.95, h * 0.78), (w * 0.05, h * 0.78)], fill=c)
        d.rectangle([w * 0.25, h * 0.76, w * 0.43, h], fill=_shade(c, 0.7))
        d.rectangle([w * 0.57, h * 0.76, w * 0.75, h], fill=_shade(c, 0.7))
        d.ellipse([w * 0.5 - hd * 0.6, 0, w * 0.5 + hd * 0.6, hd * 1.25], fill=rgba(style, hood or coat))
        d.ellipse([w * 0.5 - hd * 0.32, hd * 0.25, w * 0.5 + hd * 0.4, hd * 1.05], fill=rgba(style, "#B07850"))

    return cut((w, h), draw, style, seed=seed, rough=0.3, anchor=(w / 2, h))


class Boat:
    """Skin boat with paddlers; paddles are drawn per frame (thin strokes, cheap)."""

    def __init__(self, style: StylePack, length: int, seed: int):
        L = length
        self.L, self.style = L, style
        hull_h = int(L * 0.16)

        def hull(d):
            d.polygon(_spline([(0, hull_h * 0.15), (L * 0.15, hull_h * 0.75), (L * 0.5, hull_h), (L * 0.85, hull_h * 0.75),
                               (L, 0)], 8) + [(L * 0.85, hull_h * 0.35), (L * 0.15, hull_h * 0.4)], fill=rgba(style, "ochre"))
            for k in range(1, 6):
                x = L * k / 6
                d.line([(x, hull_h * 0.35), (x, hull_h * 0.9)], fill=rgba(style, "wood"), width=4)

        self.hull = cut((L, hull_h + 4), hull, style, seed=seed, rough=0.4)
        self.hull_h = hull_h
        ph = int(L * 0.22)
        self.people = [tiny_person(style, ph, c, seed + 1 + i, hood=h) for i, (c, h) in
                       enumerate([("wood", "cream"), ("rust", "rust"), ("bark", "parchment")])]

    def draw(self, frame: Image.Image, x: float, y: float, t: float) -> None:
        """(x, y) = left end of the hull at the waterline."""
        d = ImageDraw.Draw(frame)
        ink = rgba(self.style, "bark")
        for i, p in enumerate(self.people):
            px = x + self.L * (0.27 + 0.23 * i)
            p.paste(frame, (px, y + self.hull_h * 0.45))
            a = math.sin(2 * math.pi * 0.6 * t + i * 0.9)
            top = (px + 10 * a, y - self.hull_h * 0.9)
            bot = (px - 46 - 30 * a, y + self.hull_h * 1.15)
            d.line([top, bot], fill=ink, width=5)
            d.ellipse([bot[0] - 9, bot[1] - 5, bot[0] + 9, bot[1] + 12], fill=ink)
        self.hull.paste(frame, (x, y))


# ------------------------------------------------------------------ fire, tent, small things
class Fire:
    def __init__(self, style: StylePack, size: int, seed: int, variants: int = 8):
        rng = np.random.default_rng(seed)
        self.frames = []
        w = size
        for v in range(variants):
            def draw(d, v=v):
                for layer, (col, k) in enumerate([("rust", 1.0), ("mustard", 0.72), ("cream", 0.42)]):
                    pts = []
                    n = 7
                    for i in range(n + 1):
                        u = i / n
                        r = math.sin(math.pi * u)
                        hgt = w * k * (0.65 + 0.35 * rng.random()) * (0.55 + 0.45 * r)
                        pts.append((w * 0.5 + (u - 0.5) * w * 0.9 * k, w * 1.05 - hgt * (1.0 if i % 2 else 0.6)))
                    base = [(w * 0.5 + w * 0.45 * k, w * 1.05), (w * 0.5 - w * 0.45 * k, w * 1.05)]
                    d.polygon(pts + base, fill=rgba(style, col))
            self.frames.append(cut((w, int(w * 1.1)), draw, style, seed=seed + v, shadow=False, rough=0.8,
                                   anchor=(w / 2, w * 1.05)))

        def logs(d):
            d.rounded_rectangle([0, w * 0.1, w * 1.2, w * 0.26], 12, fill=rgba(style, "bark"))
            d.rounded_rectangle([w * 0.15, 0, w * 1.05, w * 0.16], 12, fill=rgba(style, "wood"))
        self.logs = cut((int(w * 1.2), int(w * 0.3)), logs, style, seed=seed + 50, anchor=(w * 0.6, w * 0.15))

    def draw(self, frame: Image.Image, x: float, y: float, t: float) -> None:
        self.frames[int(t * 12) % len(self.frames)].paste(frame, (x, y))
        self.logs.paste(frame, (x, y + 8))


def tent(style: StylePack, w: int, h: int, seed: int, color: str = "ochre") -> Sprite:
    oy = int(h * 0.1)  # room above the cone for the poles

    def draw(d):
        c = rgba(style, color)
        d.polygon([(w * 0.5, oy), (w, h + oy), (0, h + oy)], fill=c)
        for k in range(4):  # sewn hide panels
            d.line([(w * 0.5, oy + h * 0.05), (w * (0.2 + 0.2 * k), h + oy)], fill=_shade(c, 0.78), width=5)
        d.polygon([(w * 0.5, oy + h * 0.45), (w * 0.62, h + oy), (w * 0.38, h + oy)], fill=rgba(style, "night"))  # door
        for dx in (-30, -10, 14, 32):  # poles sticking out of the top
            d.line([(w * 0.5, oy + h * 0.06), (w * 0.5 + dx, 0)], fill=rgba(style, "bark"), width=7)
    return cut((w, h + oy), draw, style, seed=seed, anchor=(w / 2, h + oy))


def footprint(style: StylePack, size: int, seed: int, left: bool) -> Sprite:
    def draw(d):
        c = rgba(style, "#9C7A55")
        d.ellipse([size * 0.25, size * 0.25, size * 0.75, size * 1.0], fill=c)
        for i in range(5):
            r = size * (0.09 - i * 0.008)
            x = size * (0.3 + i * 0.1)
            y = size * (0.18 - (0.02 if i in (1, 2) else 0))
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    sp = cut((size, int(size * 1.1)), draw, style, seed=seed, shadow=False, rough=0.25, anchor=(size / 2, size / 2))
    if left:
        sp.img = sp.img.transpose(Image.FLIP_LEFT_RIGHT)
    return sp


def clovis_point(style: StylePack, h: int, seed: int) -> Sprite:
    w = int(h * 0.36)

    def draw(d):
        body = _spline([(w * 0.5, 0), (w * 0.86, h * 0.35), (w * 0.95, h * 0.8), (w * 0.8, h)], 10)
        left = [(w - x, y) for x, y in reversed(body)]
        stone = rgba(style, "#B9AE98")
        d.polygon(body + [(w * 0.62, h * 0.94), (w * 0.38, h * 0.94)] + left, fill=stone)
        rng = np.random.default_rng(seed)
        for k in range(12):  # flake scars
            y = h * (0.08 + 0.075 * k)
            side = 1 if k % 2 else -1
            d.line([(w * 0.5 + side * w * 0.38, y), (w * 0.5 + side * 0.05 * w, y + h * 0.05 + rng.random() * 8)],
                   fill=_shade(stone, 0.8), width=3)
        d.polygon([(w * 0.42, h * 0.95), (w * 0.58, h * 0.95), (w * 0.55, h * 0.62), (w * 0.45, h * 0.62)],
                  fill=_shade(stone, 0.75))  # the flute
    return cut((w, h), draw, style, seed=seed, rough=0.3, anchor=(w / 2, h / 2))


def bone_needle(style: StylePack, length: int, seed: int) -> Sprite:
    def draw(d):
        c = rgba(style, "cream")
        d.polygon([(0, 14), (length * 0.9, 6), (length, 14), (length * 0.9, 22)], fill=c)
        d.ellipse([length * 0.84, 10, length * 0.9, 18], fill=(0, 0, 0, 0))
    return cut((length, 28), draw, style, seed=seed, rough=0.2, anchor=(length / 2, 14))


def bones_rib(style: StylePack, w: int, h: int, seed: int) -> Sprite:
    def draw(d):
        c = rgba(style, "cream")
        d.rounded_rectangle([0, 0, w, 22], 10, fill=c)  # spine
        for k in range(7):
            x = 30 + k * (w - 60) / 6
            _thick(d, _spline([(x, 15), (x + 26, h * 0.5), (x + 10, h)], 6), 16, 10, c)
    return cut((w + 40, h + 10), draw, style, seed=seed, rough=0.3)


def book(style: StylePack, w: int, h: int, seed: int, title: str, fnt) -> Sprite:
    def draw(d):
        d.rounded_rectangle([0, 0, w, h], 10, fill=rgba(style, "sea_deep"))
        d.rectangle([0, 0, 26, h], fill=rgba(style, "night"))
        d.rectangle([50, 40, w - 30, 46], fill=rgba(style, "mustard"))
        d.rectangle([50, h - 46, w - 30, h - 40], fill=rgba(style, "mustard"))
        d.multiline_text((w * 0.55, h * 0.5), title, font=fnt, fill=rgba(style, "cream"), anchor="mm", align="center")
    return cut((w, h), draw, style, seed=seed, rough=0.2, anchor=(w / 2, h / 2))
