"""Detailed paper animals (v2): recognisable side-view silhouettes built from layered paper tones.

Each animal is drawn at 2x and scaled down, in a fixed design box facing right. Layers:
silhouette in the body colour -> darker paper pieces (mane, cape, beard, fringe) -> lighter pieces (muzzle,
belly, highlight) -> fur strokes clipped to the body -> eye with a highlight. The look stays cut paper, but
each species carries the marks people use to tell it apart (a mammoth's domed head, tiny ear and curling
tusks; a bison's hump, cape and short horns; a horse's upright mane and pale muzzle).

Leg sprites are drawn separately by `leg_image` so props.Quadruped can swing them.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw

SS = 2  # supersampling factor

EYE = (29, 40, 48, 255)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def spline(pts, n=12, closed=False):
    """Catmull-Rom through control points."""
    p = list(pts)
    if closed:
        p = [p[-1]] + p + [p[0], p[1]]
    else:
        p = [p[0]] + p + [p[-1]]
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    if not closed:
        out.append(pts[-1])
    return out


class Pen:
    """ImageDraw wrapper that works in design units and draws at SS x."""

    def __init__(self, im: Image.Image, oy: float = 0.0):
        self.d = ImageDraw.Draw(im)
        self.oy = oy

    def _p(self, pts):
        return [(x * SS, (y + self.oy) * SS) for x, y in pts]

    def blob(self, pts, fill, n=10):
        self.d.polygon(self._p(spline(pts, n, closed=True)), fill=fill)

    def poly(self, pts, fill):
        self.d.polygon(self._p(pts), fill=fill)

    def ell(self, b, fill):
        o = self.oy
        self.d.ellipse([b[0] * SS, (b[1] + o) * SS, b[2] * SS, (b[3] + o) * SS], fill=fill)

    def line(self, pts, fill, w):
        self.d.line(self._p(pts), fill=fill, width=max(1, int(w * SS)), joint="curve")

    def taper(self, pts, w0, w1, fill, n=10):
        """Tapered stroke along a smooth curve (trunk, tail, tusk, horn), as one polygon."""
        c = spline(pts, n)
        left, right = [], []
        for i, (x, y) in enumerate(c):
            j0, j1 = max(0, i - 1), min(len(c) - 1, i + 1)
            dx, dy = c[j1][0] - c[j0][0], c[j1][1] - c[j0][1]
            ln = math.hypot(dx, dy) or 1
            w = (w0 + (w1 - w0) * i / max(1, len(c) - 1)) / 2
            left.append((x - dy / ln * w, y + dx / ln * w))
            right.append((x + dy / ln * w, y - dx / ln * w))
        self.d.polygon(self._p(left + right[::-1]), fill=fill)
        r = w1 / 2
        x, y = c[-1]
        self.ell([x - r, y - r, x + r, y + r], fill)

    def eye(self, x, y, r=5.5, lid=None):
        self.ell([x - r, y - r, x + r, y + r], EYE)
        h = r * 0.38
        self.ell([x - r * 0.15 - h, y - r * 0.45 - h, x - r * 0.15 + h, y - r * 0.45 + h], (246, 240, 228, 255))
        if lid is not None:
            o = self.oy
            self.d.arc([(x - r * 1.5) * SS, (y + o - r * 1.7) * SS, (x + r * 1.5) * SS, (y + o + r * 0.8) * SS], 200, 330,
                       fill=lid, width=max(1, int(2.2 * SS)))


def _fur(im: Image.Image, mask: Image.Image, color, rng, n: int, length: float, box, angle=100.0, spread=25.0, w=2.0):
    """Short paper-cut fur strokes inside `box`, kept only where the body is."""
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        a = math.radians(angle + rng.uniform(-spread, spread))
        L = length * rng.uniform(0.6, 1.2)
        d.line([(x * SS, y * SS), ((x + L * math.cos(a)) * SS, (y + L * math.sin(a)) * SS)], fill=color,
               width=max(1, int(w * SS)))
    a = ImageChops.multiply(layer.getchannel("A"), mask)
    layer.putalpha(a)
    im.alpha_composite(layer)


def _fringe(p: Pen, x0, x1, y, depth, fill, rng, step=9.0, lean=0.0):
    """Long hanging hair strands along a line (mammoth skirt, bison pantaloons, beard)."""
    x = x0
    while x < x1:
        dep = depth * rng.uniform(0.7, 1.15)
        p.poly([(x - 1, y - 6), (x + step + 2, y - 6), (x + step * 0.5 + lean + rng.uniform(-3, 3), y + dep)], fill)
        x += step * rng.uniform(0.7, 1.0)


# ------------------------------------------------------------------ design boxes and legs
SPECS = {
    # box, ground line, legs (hip x, hip y, length, width, far), leg style
    "mammoth": {"box": (480, 360), "ground": 330, "leg": "pillar",
                "legs": [(130, 185, 140, 54, True), (300, 185, 140, 56, True), (160, 195, 133, 58, False), (330, 195, 133, 60, False)]},
    "mastodon": {"box": (480, 360), "ground": 330, "leg": "pillar",
                 "legs": [(125, 190, 135, 54, True), (300, 190, 135, 56, True), (155, 198, 128, 58, False), (330, 198, 128, 60, False)]},
    "bison": {"box": (420, 320), "ground": 292, "leg": "hoof",
              "legs": [(95, 175, 112, 30, True), (285, 185, 104, 36, True), (120, 180, 110, 32, False), (305, 190, 100, 38, False)]},
    "horse": {"box": (420, 320), "ground": 290, "leg": "hoof",
              "legs": [(95, 160, 128, 24, True), (262, 165, 124, 22, True), (115, 163, 126, 26, False), (282, 168, 122, 24, False)]},
    "caribou": {"box": (420, 400), "ground": 382, "leg": "hoof", "oy": 70,
                "legs": [(95, 240, 138, 20, True), (262, 242, 136, 19, True), (115, 243, 136, 21, False), (282, 245, 134, 20, False)]},
    "cow": {"box": (420, 320), "ground": 292, "leg": "hoof",
            "legs": [(90, 170, 118, 30, True), (270, 172, 116, 28, True), (112, 174, 116, 32, False), (292, 176, 114, 30, False)]},
    "sheep": {"box": (340, 260), "ground": 240, "leg": "hoof",
              "legs": [(90, 150, 88, 16, True), (225, 150, 88, 16, True), (108, 152, 88, 17, False), (243, 152, 88, 17, False)]},
}


def leg_image(kind: str, ln: float, wd: float, col, far: bool) -> tuple[Image.Image, float]:
    """A leg hanging from its hip at the image centre; returns (image, centre)."""
    spec = SPECS[kind]
    size = int(2 * ln + 2 * wd + 8)
    c = size / 2
    im = Image.new("RGBA", (size * SS, size * SS), (0, 0, 0, 0))
    p = Pen(im)
    base = shade(col, 0.66 if far else 0.86)
    if kind == "sheep":  # thin dark legs under the fleece
        base = (70, 60, 54, 255) if far else (92, 80, 70, 255)
    if spec["leg"] == "pillar":  # elephant column: slight taper, round foot, toenails
        p.blob([(c - wd * 0.52, c - wd * 0.3), (c + wd * 0.5, c - wd * 0.3), (c + wd * 0.46, c + ln * 0.55),
                (c + wd * 0.5, c + ln), (c - wd * 0.54, c + ln), (c - wd * 0.46, c + ln * 0.55)], base, 6)
        p.ell([c - wd * 0.58, c + ln - wd * 0.28, c + wd * 0.58, c + ln + wd * 0.1], shade(base, 0.82))
        for k in range(3):
            x = c - wd * 0.3 + k * wd * 0.3
            p.ell([x - wd * 0.1, c + ln - wd * 0.12, x + wd * 0.1, c + ln + wd * 0.06], (232, 222, 200, 255))
        # hair hanging over the upper leg
        rng = np.random.default_rng(int(ln * 7 + wd))
        _fringe(p, c - wd * 0.55, c + wd * 0.5, c + ln * 0.18, ln * 0.28, shade(base, 0.7), rng, step=wd * 0.16)
    else:  # hoofed: thick upper leg, knee/hock, slim cannon, dark lower leg, hoof
        dark = shade(base, 0.62) if kind in ("horse", "bison") else shade(base, 0.8)
        p.blob([(c - wd * 0.6, c - wd * 0.2), (c + wd * 0.6, c - wd * 0.2), (c + wd * 0.42, c + ln * 0.42),
                (c + wd * 0.3, c + ln * 0.5), (c - wd * 0.34, c + ln * 0.5), (c - wd * 0.5, c + ln * 0.4)], base, 6)
        p.poly([(c - wd * 0.3, c + ln * 0.46), (c + wd * 0.3, c + ln * 0.46), (c + wd * 0.22, c + ln * 0.9),
                (c - wd * 0.24, c + ln * 0.9)], dark)
        p.ell([c - wd * 0.34, c + ln * 0.44, c + wd * 0.34, c + ln * 0.56], dark)  # knee
        p.poly([(c - wd * 0.3, c + ln * 0.88), (c + wd * 0.3, c + ln * 0.88), (c + wd * 0.42, c + ln),
                (c - wd * 0.36, c + ln)], shade(dark, 0.6))  # hoof
        if kind == "caribou":
            p.poly([(c - wd * 0.2, c + ln * 0.84), (c + wd * 0.28, c + ln * 0.84), (c + wd * 0.2, c + ln * 0.9),
                    (c - wd * 0.15, c + ln * 0.9)], (236, 228, 210, 255))  # pale band above the hoof
    im = im.resize((size, size), Image.LANCZOS)
    return im, c


# ------------------------------------------------------------------ bodies
def art(kind: str, col, cream, seed: int = 0) -> Image.Image:
    """Body art (without walking legs) in the design box of `kind`, facing right."""
    bw, bh = SPECS.get(kind, {"box": BOX_STATIC.get(kind, (420, 360))})["box"]
    im = Image.new("RGBA", (bw * SS, bh * SS), (0, 0, 0, 0))
    p = Pen(im, SPECS.get(kind, {}).get("oy", 0))
    rng = np.random.default_rng(seed + 11)
    dark = shade(col, 0.68)
    deep = shade(col, 0.5)
    light = mix(col, cream, 0.35)
    DRAW[kind](p, im, col, dark, deep, light, cream, rng)
    return im.resize((bw, bh), Image.LANCZOS)


def _mask(im):
    return im.getchannel("A").point(lambda v: 255 if v > 30 else 0)


def _mammoth(p, im, col, dark, deep, light, cream, rng, mastodon=False):
    if mastodon:  # lower, longer, flatter head, straighter tusks
        body = [(60, 150), (75, 110), (130, 82), (210, 70), (280, 66), (320, 55), (360, 58), (395, 78), (412, 112),
                (408, 150), (385, 180), (350, 205), (320, 232), (240, 238), (140, 236), (85, 215)]
    else:
        body = [(62, 158), (80, 118), (125, 88), (190, 66), (245, 50), (282, 30), (318, 14), (358, 20), (392, 46),
                (410, 92), (408, 140), (388, 175), (352, 202), (322, 234), (240, 240), (140, 236), (82, 214)]
    p.blob(body, col)
    m = _mask(im)
    # long dark coat: fur strokes all over, heavier on the lower half
    _fur(im, m, dark, rng, 520, 16, (60, 20, 410, 240), angle=95, spread=30, w=2.2)
    _fur(im, m, deep, rng, 180, 12, (60, 150, 400, 240), angle=90, spread=15, w=2.0)
    _fur(im, m, light, rng, 140, 10, (120, 15, 380, 110), angle=200, spread=40, w=1.6)
    # skirt of long hair under the belly and chest
    _fringe(p, 80, 330, 228, 44, dark, rng, step=10)
    _fringe(p, 300, 380, 200, 60, dark, rng, step=9, lean=-6)
    _fringe(p, 64, 110, 170, 40, dark, rng, step=9)
    if not mastodon:
        p.blob([(300, 22), (325, 12), (356, 18), (372, 34), (340, 30)], light, 6)  # light on the domed head
    # small, furry ear (mammoths had small ears)
    p.blob([(330, 78), (350, 70), (362, 92), (352, 116), (334, 110)], deep, 6)
    # tail with a tuft
    p.taper([(70, 135), (52, 160), (46, 190)], 9, 5, dark)
    p.blob([(38, 186), (56, 184), (54, 212), (40, 210)], deep, 4)
    # trunk with rings and a two-fingered tip
    trunk = [(398, 118), (418, 170), (416, 228), (402, 276), (388, 300), (398, 314)]
    p.taper(trunk, 42, 16, col)
    for (x, y) in spline(trunk, 6)[4:-3:3]:
        p.line([(x - 13, y - 2), (x + 13, y + 2)], shade(col, 0.82), 2.2)
    p.ell([392, 306, 408, 320], dark)
    # tusks: long and curling upward (mammoth) or straighter (mastodon)
    if mastodon:
        tusk = [(380, 165), (420, 195), (462, 198), (478, 186)]
    else:
        tusk = [(382, 165), (418, 222), (462, 236), (478, 210), (470, 180)]
    p.taper(tusk, 16, 6, cream)
    p.taper([(x, y + 3) for x, y in tusk[:3]], 5, 3, shade(cream, 0.82))
    p.taper([(x - 14, y - 6) for x, y in tusk], 11, 4, shade(cream, 0.78))  # far tusk
    p.eye(372, 80, 5.5, lid=deep)
    p.line([(386, 98), (396, 106)], deep, 2)  # wrinkle under the eye


def _mastodon(*a):
    _mammoth(*a, mastodon=True)


def _bison(p, im, col, dark, deep, light, cream, rng):
    body = [(42, 150), (56, 110), (110, 96), (170, 86), (205, 50), (240, 28), (285, 30), (318, 58), (350, 92),
            (382, 120), (396, 168), (390, 205), (366, 220), (340, 250), (318, 228), (300, 222), (220, 214), (120, 210),
            (66, 196)]
    p.blob(body, col)
    m = _mask(im)
    # dark shaggy cape over hump, head and chest, with a ragged edge toward the lighter hindquarters
    cape = Image.new("RGBA", im.size, (0, 0, 0, 0))
    cp = Pen(cape)
    edge = [(205, 40), (196, 70), (206, 95), (192, 120), (204, 150), (194, 180), (206, 215)]
    cp.poly(edge + [(420, 260), (420, 0)], deep)
    cape.putalpha(ImageChops.multiply(cape.getchannel("A"), m))
    im.alpha_composite(cape)
    _fur(im, m, shade(deep, 0.8), rng, 380, 14, (195, 25, 395, 250), angle=100, spread=40, w=2.4)
    _fur(im, m, dark, rng, 220, 10, (45, 95, 210, 210), angle=95, spread=25, w=1.8)
    _fur(im, m, light, rng, 90, 8, (70, 100, 200, 140), angle=190, spread=30, w=1.5)
    # pantaloons on the front legs and a long beard
    _fringe(p, 270, 335, 214, 34, deep, rng, step=8)
    _fringe(p, 335, 372, 214, 46, deep, rng, step=7, lean=-4)
    # face: lighter brow tuft, short black horns curving up
    p.blob([(330, 92), (356, 84), (378, 104), (360, 118), (336, 110)], shade(deep, 1.25), 5)
    p.taper([(360, 100), (378, 92), (384, 70), (376, 58)], 13, 5, (40, 38, 36, 255))
    p.taper([(346, 98), (356, 84), (354, 68)], 9, 4, (30, 28, 28, 255))  # far horn
    p.eye(374, 136, 5.0, lid=shade(deep, 0.7))
    p.blob([(380, 180), (396, 178), (398, 200), (384, 202)], shade(deep, 0.75), 4)  # muzzle
    p.ell([388, 182, 394, 188], EYE)  # nostril
    # thin tail with a tuft
    p.taper([(48, 132), (34, 160), (30, 190)], 6, 4, dark)
    p.blob([(22, 186), (38, 184), (38, 214), (26, 212)], deep, 4)


def _horse(p, im, col, dark, deep, light, cream, rng):
    body = [(56, 128), (70, 100), (130, 92), (200, 96), (250, 84), (282, 56), (312, 30), (326, 6), (336, 28),
            (362, 44), (390, 78), (398, 98), (388, 108), (360, 104), (330, 96), (306, 128), (292, 164), (220, 176),
            (130, 176), (80, 166)]
    p.blob(body, col)
    m = _mask(im)
    _fur(im, m, shade(col, 0.88), rng, 160, 9, (60, 90, 300, 175), angle=110, spread=20, w=1.5)
    # pale belly and muzzle (wild-horse colouring), dark dorsal stripe
    belly = Image.new("RGBA", im.size, (0, 0, 0, 0))
    Pen(belly).blob([(110, 160), (200, 156), (285, 150), (270, 182), (120, 182)], light, 6)
    belly.putalpha(ImageChops.multiply(belly.getchannel("A"), m))
    im.alpha_composite(belly)
    p.blob([(362, 72), (392, 80), (398, 100), (384, 108), (360, 100)], light, 5)
    p.line(spline([(70, 100), (140, 92), (210, 96), (252, 86)], 6), deep, 3.5)
    # upright, dark, brush-like mane
    crest = spline([(248, 88), (282, 58), (312, 32), (326, 18)], 8)
    for i, (x, y) in enumerate(crest):
        h = 18 if i % 2 else 22
        p.poly([(x - 5, y + 6), (x + 5, y + 6), (x + 1, y - h)], deep)
    p.taper([(250, 92), (286, 62), (318, 34)], 14, 10, deep)
    # ear, eye, nostril, mouth line
    p.poly([(322, 26), (330, 0), (340, 28)], shade(col, 0.8))
    p.eye(346, 52, 4.6, lid=deep)
    p.ell([388, 86, 394, 92], EYE)
    p.line([(372, 102), (392, 101)], deep, 1.8)
    # dark flowing tail
    p.taper([(60, 104), (40, 130), (34, 170), (40, 210), (34, 232)], 22, 8, deep)


def _caribou(p, im, col, dark, deep, light, cream, rng):
    body = [(60, 136), (78, 108), (140, 100), (210, 104), (258, 94), (290, 70), (318, 50), (356, 52), (392, 76),
            (398, 94), (380, 100), (346, 92), (322, 110), (308, 150), (296, 176), (220, 184), (130, 184), (82, 172)]
    p.blob(body, col)
    m = _mask(im)
    _fur(im, m, shade(col, 0.85), rng, 160, 9, (60, 160, 300, 254), angle=105, spread=20, w=1.5)
    neck = Image.new("RGBA", im.size, (0, 0, 0, 0))
    Pen(neck, p.oy).blob([(262, 100), (300, 74), (322, 108), (312, 168), (288, 150)], (236, 230, 216, 255), 6)  # pale neck mane
    neck.putalpha(ImageChops.multiply(neck.getchannel("A"), m))
    im.alpha_composite(neck)
    _fringe(p, 288, 318, 150, 34, (236, 230, 216, 255), rng, step=7)
    p.blob([(84, 140), (120, 132), (118, 160), (86, 160)], (236, 230, 216, 255), 5)  # pale rump
    p.blob([(358, 64), (392, 78), (396, 96), (372, 98)], deep, 5)  # dark muzzle
    p.eye(352, 66, 4.2, lid=deep)
    ant = (96, 82, 66, 255)
    for side, dx in ((0.8, -10), (1.0, 0)):  # far and near antler: long beam, tines, brow shovel
        c = shade(ant, side)
        beam = [(330 + dx, 52), (312 + dx, 26), (300 + dx, -6), (308 + dx, -40), (334 + dx, -64)]
        p.taper(beam, 7, 4, c)
        for k in (1, 2, 3):
            x, y = beam[k]
            p.taper([(x, y), (x + 16, y - 12), (x + 22, y - 26)], 5, 3, c)
        p.taper([(beam[0][0] + 4, beam[0][1] - 14), (beam[0][0] + 26, beam[0][1] - 20), (beam[0][0] + 34, beam[0][1] - 10)],
                6, 8, c)
    p.blob([(64, 112), (74, 104), (78, 120), (66, 126)], (236, 230, 216, 255), 4)  # short tail


BOX_STATIC = {"sloth": (420, 380), "camel": (420, 360), "wolf": (420, 260), "salmon": (420, 200),
              "lion": (420, 250), "bear": (420, 270)}


def _sloth(p, im, col, dark, deep, light, cream, rng):
    body = [(120, 320), (110, 250), (130, 170), (170, 110), (210, 84), (238, 60), (262, 40), (296, 42), (316, 66),
            (318, 92), (300, 108), (290, 150), (300, 220), (300, 300), (270, 352), (160, 356)]
    p.blob(body, col)
    m = _mask(im)
    _fur(im, m, dark, rng, 520, 16, (100, 40, 320, 360), angle=100, spread=25, w=2.2)
    _fur(im, m, light, rng, 120, 10, (150, 60, 280, 160), angle=160, spread=40, w=1.6)
    p.blob([(296, 50), (330, 62), (346, 82), (322, 92), (304, 84)], dark, 5)  # long snout
    p.ell([338, 70, 346, 78], EYE)
    p.eye(300, 58, 4.4, lid=deep)
    p.taper([(150, 320), (90, 350), (40, 362), (14, 366)], 56, 18, dark)  # thick tail on the ground
    # big arm reaching up, with three long curved claws
    p.taper([(250, 130), (296, 170), (322, 214), (334, 236)], 40, 26, dark)
    for k in range(3):
        p.taper([(326 + k * 7, 232), (338 + k * 8, 262), (330 + k * 10, 288)], 7, 3, cream)
    # hind feet
    p.blob([(150, 340), (210, 334), (230, 362), (140, 366)], deep, 4)
    p.blob([(228, 340), (286, 336), (300, 364), (222, 366)], deep, 4)


def _camel(p, im, col, dark, deep, light, cream, rng):
    for x, far in ((110, True), (250, True), (130, False), (270, False)):  # long legs
        c = shade(col, 0.7 if far else 0.86)
        p.poly([(x - 14, 180), (x + 14, 180), (x + 8, 320), (x - 8, 320)], c)
        p.ell([x - 13, 250, x + 9, 268], c)
        p.blob([(x - 14, 316), (x + 16, 316), (x + 18, 336), (x - 16, 336)], shade(c, 0.7), 3)
    body = [(66, 170), (80, 130), (130, 112), (160, 70), (205, 58), (240, 84), (280, 118), (300, 110), (318, 60),
            (330, 30), (356, 22), (392, 38), (396, 56), (368, 58), (348, 70), (330, 130), (300, 180), (220, 200), (110, 200)]
    p.blob(body, col)
    m = _mask(im)
    _fur(im, m, shade(col, 0.84), rng, 220, 10, (60, 20, 400, 200), angle=110, spread=25, w=1.6)
    p.poly([(340, 26), (346, 10), (352, 26)], dark)  # ear
    p.eye(360, 36, 4.2, lid=deep)
    p.ell([388, 42, 394, 48], EYE)
    p.taper([(72, 150), (60, 180), (62, 210)], 8, 5, dark)


def _wolf(p, im, col, dark, deep, light, cream, rng):
    for x, far in ((110, True), (285, True), (130, False), (305, False)):
        c = shade(col, 0.7 if far else 0.88)
        p.poly([(x - 11, 150), (x + 11, 150), (x + 6, 238), (x - 6, 238)], c)
        p.blob([(x - 9, 232), (x + 14, 232), (x + 14, 246), (x - 9, 246)], shade(c, 0.75), 3)
    body = [(70, 120), (100, 96), (200, 96), (270, 88), (300, 64), (320, 46), (334, 30), (344, 50), (382, 66),
            (398, 78), (388, 92), (350, 98), (330, 130), (310, 160), (220, 162), (120, 160)]
    p.blob(body, col)
    m = _mask(im)
    _fur(im, m, dark, rng, 260, 10, (70, 30, 400, 165), angle=200, spread=25, w=1.6)
    p.blob([(330, 76), (390, 80), (384, 94), (340, 96)], light, 5)
    p.poly([(320, 44), (330, 18), (340, 46)], dark)
    p.eye(346, 58, 4.0, lid=deep)
    p.ell([392, 76, 400, 84], EYE)
    p.taper([(76, 112), (44, 132), (30, 160), (36, 178)], 22, 10, dark)


def _salmon(p, im, col, dark, deep, light, cream, rng):
    body = [(30, 100), (80, 64), (180, 48), (290, 58), (350, 80), (380, 100), (350, 122), (290, 140), (180, 150),
            (80, 136)]
    p.blob(body, col)
    p.blob([(80, 108), (180, 116), (300, 112), (340, 106), (300, 134), (180, 146), (90, 130)], light, 6)  # pale belly
    p.poly([(30, 100), (2, 66), (14, 100), (2, 134)], dark)  # tail
    p.poly([(170, 50), (200, 22), (226, 52)], dark)  # dorsal fin
    for _ in range(30):
        x, y = rng.uniform(80, 320), rng.uniform(62, 100)
        p.ell([x - 2.5, y - 2.5, x + 2.5, y + 2.5], deep)
    p.line([(318, 74), (330, 110), (322, 128)], deep, 2.2)  # gill
    p.eye(350, 88, 4.6)
    p.line([(362, 106), (382, 102)], deep, 2)


def _lion(p, im, col, dark, deep, light, cream, rng):
    """American lion: big maneless cat, long tail with a dark tip."""
    for x, far in ((110, True), (290, True), (132, False), (312, False)):
        c = shade(col, 0.7 if far else 0.9)
        p.blob([(x - 16, 150), (x + 16, 150), (x + 10, 228), (x + 18, 240), (x - 12, 240), (x - 10, 200)], c, 4)
    body = [(70, 128), (100, 100), (200, 98), (280, 92), (312, 70), (340, 56), (372, 62), (396, 84), (398, 104),
            (380, 118), (350, 122), (330, 150), (300, 168), (220, 166), (120, 166)]
    p.blob(body, col)
    m = _mask(im)
    _fur(im, m, shade(col, 0.86), rng, 140, 8, (70, 60, 400, 170), angle=100, spread=20, w=1.4)
    p.blob([(330, 92), (392, 92), (398, 106), (372, 118), (336, 112)], light, 5)  # pale muzzle and chin
    p.ell([330, 50, 350, 70], shade(col, 0.8))  # round ear
    p.eye(362, 76, 4.2, lid=deep)
    p.ell([388, 88, 396, 96], EYE)
    p.taper([(74, 118), (44, 128), (24, 156), (22, 190)], 12, 8, col)
    p.ell([12, 182, 32, 206], deep)


def _bear(p, im, col, dark, deep, light, cream, rng):
    """Short-faced bear: very long legs, short muzzle, high shoulders."""
    for x, far in ((120, True), (290, True), (145, False), (315, False)):
        c = shade(col, 0.7 if far else 0.88)
        p.blob([(x - 22, 150), (x + 22, 150), (x + 16, 236), (x + 26, 250), (x - 20, 250)], c, 4)
        for k in range(3):
            p.line([(x + 14 + k * 5, 246), (x + 20 + k * 5, 256)], cream, 2.2)
    body = [(70, 140), (90, 92), (170, 70), (250, 56), (300, 60), (334, 74), (362, 84), (390, 106), (388, 128),
            (360, 138), (334, 160), (300, 176), (200, 176), (110, 172)]
    p.blob(body, col)
    m = _mask(im)
    _fur(im, m, dark, rng, 360, 12, (70, 50, 395, 180), angle=95, spread=30, w=2.0)
    p.blob([(356, 98), (392, 108), (388, 128), (362, 126)], light, 4)  # short muzzle
    p.ell([326, 66, 344, 84], dark)  # ear
    p.eye(356, 94, 4.2, lid=deep)
    p.ell([386, 104, 394, 112], EYE)


def _cow(p, im, col, dark, deep, light, cream, rng):
    """18th-c. New England milk cow: long straight back, bony hips, deep belly, udder, short curved horns."""
    body = [(48, 112), (70, 86), (120, 84), (200, 88), (262, 84), (300, 76), (320, 70), (352, 74), (384, 96),
            (398, 132), (392, 150), (372, 154), (350, 132), (330, 150), (310, 186), (250, 196), (150, 194),
            (88, 186), (58, 160)]
    p.blob(body, col)
    m = _mask(im)
    patches = Image.new("RGBA", im.size, (0, 0, 0, 0))
    pp = Pen(patches)
    for cx, cy, rx, ry in ((120, 120, 46, 34), (215, 110, 40, 26), (190, 170, 34, 20), (300, 120, 22, 30)):
        pp.blob([(cx - rx, cy), (cx - rx * 0.4, cy - ry), (cx + rx * 0.6, cy - ry * 0.8), (cx + rx, cy + ry * 0.1),
                 (cx + rx * 0.3, cy + ry), (cx - rx * 0.6, cy + ry * 0.8)], cream, 5)
    patches.putalpha(ImageChops.multiply(patches.getchannel("A"), m))
    im.alpha_composite(patches)
    _fur(im, m, shade(col, 0.9), rng, 90, 7, (60, 90, 320, 190), angle=100, spread=20, w=1.4)
    p.line(spline([(70, 88), (150, 86), (230, 90), (300, 78)], 6), deep, 3)  # backbone line
    p.ell([66, 92, 98, 116], shade(col, 0.85))  # hip bone
    # udder with teats
    p.blob([(150, 186), (196, 186), (204, 210), (176, 220), (148, 208)], (232, 176, 168, 255), 5)
    for x in (160, 176, 192):
        p.line([(x, 214), (x, 228)], (214, 150, 144, 255), 4)
    # head: broad pale muzzle, ears out sideways, short curved horns
    p.blob([(352, 120), (390, 124), (404, 150), (396, 160), (370, 158), (354, 140)], (236, 196, 180, 255), 5)
    p.ell([392, 142, 400, 150], EYE)  # nostril
    p.blob([(322, 84), (300, 74), (296, 88), (318, 96)], shade(col, 0.8), 4)  # ear
    p.taper([(338, 76), (330, 58), (342, 44)], 9, 4, cream)
    p.taper([(352, 76), (360, 58), (374, 52)], 9, 4, shade(cream, 0.92))
    p.eye(356, 100, 5.2, lid=deep)
    # thin tail with a dark switch
    p.taper([(52, 108), (40, 140), (38, 176)], 6, 4, dark)
    p.blob([(30, 172), (46, 172), (46, 200), (34, 202)], deep, 4)


def _sheep(p, im, col, dark, deep, light, cream, rng):
    """Woolly sheep: a round cloud of fleece built from overlapping curls, a dark face and ears."""
    wool = cream
    for k in range(46):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, 1)
        cx, cy = 165 + 110 * r * math.cos(a), 105 + 55 * r * math.sin(a)
        s = rng.uniform(22, 34)
        p.ell([cx - s, cy - s * 0.9, cx + s, cy + s * 0.9], shade(wool, rng.uniform(0.9, 1.0)))
    for k in range(60):  # curl marks
        x, y = rng.uniform(70, 270), rng.uniform(65, 150)
        p.d.arc([(x - 7) * SS, (y - 6) * SS, (x + 7) * SS, (y + 6) * SS], 200, 340, fill=shade(wool, 0.78),
                width=int(1.6 * SS))
    face = (64, 56, 52, 255)
    p.blob([(268, 70), (300, 62), (326, 84), (330, 118), (314, 130), (290, 120), (272, 98)], face, 6)
    p.blob([(276, 74), (256, 70), (250, 84), (270, 88)], shade(face, 1.2), 4)  # ear
    p.ell([280, 52, 318, 82], shade(wool, 0.95))  # topknot of wool
    p.eye(304, 90, 4.2)
    p.ell([322, 112, 327, 117], (30, 26, 24, 255))
    p.taper([(64, 100), (52, 118), (50, 134)], 14, 8, shade(wool, 0.9))  # short tail


DRAW = {"mammoth": _mammoth, "mastodon": _mastodon, "bison": _bison, "horse": _horse, "caribou": _caribou,
        "sloth": _sloth, "camel": _camel, "wolf": _wolf, "salmon": _salmon,
        "lion": _lion, "bear": _bear, "cow": _cow, "sheep": _sheep}


def box(kind: str) -> tuple[int, int]:
    return SPECS[kind]["box"] if kind in SPECS else BOX_STATIC[kind]
