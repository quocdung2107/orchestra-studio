"""Set dressing v2: denser, more detailed paper sets plus ambient motion.

Dung's note (2027-01-01): sets felt empty. Each set here is built from more layers (far skyline, buildings
with brick, shutters, signs and chimneys, a textured street, props along the edges) and has something
alive in it (chimney smoke, birds, tiny passers-by, gulls, candle flicker). Everything is cut once at setup;
per frame only a few pastes and particles are drawn, so render speed stays close to v1.

Foreground dressing stays at the frame edges and below knee height, so it never covers the cast.
"""

from __future__ import annotations

import itertools
import math

import numpy as np
from PIL import Image, ImageDraw

from . import props
from .kit import H, Particles, Sprite, W, cut_image, vertical_gradient

GROUND = 935
WIDE = 2600


def _sp(scene, im, seed, rough=0.45):
    sp = cut_image(im, scene.style, seed=seed, rough=rough)
    return sp if isinstance(sp, Sprite) else Sprite(sp)


def _canvas(w=WIDE, h=H):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


# ------------------------------------------------------------------ building blocks
def _window(d, x, y, w, h, frame, glass, shutter=None, lit=False):
    if shutter:
        d.rectangle([x - w * 0.45, y, x - 3, y + h], fill=shutter)
        d.rectangle([x + w + 3, y, x + w * 1.45, y + h], fill=shutter)
        for k in range(1, 4):
            yy = y + h * k / 4
            d.line([(x - w * 0.42, yy), (x - 6, yy)], fill=_shade(shutter, 0.8), width=2)
            d.line([(x + w + 6, yy), (x + w * 1.42, yy)], fill=_shade(shutter, 0.8), width=2)
    d.rectangle([x - 4, y - 4, x + w + 4, y + h + 4], fill=frame)
    d.rectangle([x, y, x + w, y + h], fill=glass)
    for k in (1, 2):  # sash bars: 6 or 9 panes
        d.line([(x + w * k / 3, y), (x + w * k / 3, y + h)], fill=frame, width=3)
    d.line([(x, y + h / 2), (x + w, y + h / 2)], fill=frame, width=4)
    d.rectangle([x - 8, y + h + 2, x + w + 8, y + h + 10], fill=_shade(frame, 0.85))  # sill


def _bricks(d, x0, y0, x1, y1, col, mortar):
    d.rectangle([x0, y0, x1, y1], fill=col)
    for row, y in enumerate(range(int(y0) + 18, int(y1), 18)):
        d.line([(x0, y), (x1, y)], fill=mortar, width=2)
        off = 0 if row % 2 else 22
        for x in range(int(x0) + off, int(x1), 44):
            d.line([(x, y - 18), (x, y)], fill=mortar, width=2)


def _clapboard(d, x0, y0, x1, y1, col):
    d.rectangle([x0, y0, x1, y1], fill=col)
    for y in range(int(y0) + 16, int(y1), 16):
        d.line([(x0, y), (x1, y)], fill=_shade(col, 0.82), width=2)


def _door(d, x, w, h, col, frame, fanlight):
    d.rectangle([x - 10, GROUND - h - 10, x + w + 10, GROUND], fill=frame)
    d.rectangle([x, GROUND - h, x + w, GROUND], fill=col)
    d.pieslice([x - 4, GROUND - h - w / 2 - 6, x + w + 4, GROUND - h + w / 2 - 6], 180, 360, fill=fanlight)
    for k in range(1, 4):
        a = math.pi + k * math.pi / 4
        d.line([(x + w / 2, GROUND - h - 6), (x + w / 2 + w / 2 * math.cos(a), GROUND - h - 6 + w / 2 * math.sin(a))],
               fill=frame, width=2)
    for r in range(2):  # raised panels
        for q in range(2):
            d.rectangle([x + 8 + q * w / 2, GROUND - h + 14 + r * h / 2, x + w / 2 - 6 + q * w / 2, GROUND - h + h / 2 - 4 + r * h / 2],
                        outline=_shade(col, 0.75), width=3)
    d.ellipse([x + w - 16, GROUND - h / 2 - 4, x + w - 8, GROUND - h / 2 + 4], fill=(214, 178, 92, 255))
    for k in range(3):  # stone steps
        d.rectangle([x - 18 - k * 8, GROUND - 12 + k * 4 - 12, x + w + 18 + k * 8, GROUND - 12 + k * 4], fill=(196, 186, 168, 255))


def _sign(d, x, y, w, h, col, ink, mark):
    d.line([(x - 30, y - 30), (x + w * 0.5, y - 30)], fill=ink, width=6)  # iron bracket
    d.line([(x - 30, y - 30), (x - 30, y - 10)], fill=ink, width=6)
    for k in (0.15, 0.85):
        d.line([(x + w * k, y - 30), (x + w * k, y)], fill=ink, width=3)
    d.rounded_rectangle([x, y, x + w, y + h], 8, fill=col, outline=ink, width=4)
    cx, cy = x + w / 2, y + h / 2
    if mark == "book":
        d.rectangle([cx - 28, cy - 18, cx + 28, cy + 18], fill=ink)
        d.line([(cx, cy - 18), (cx, cy + 18)], fill=col, width=3)
    elif mark == "boot":
        d.polygon([(cx - 14, cy - 22), (cx + 4, cy - 22), (cx + 4, cy + 8), (cx + 26, cy + 14), (cx + 26, cy + 22), (cx - 14, cy + 22)], fill=ink)
    elif mark == "loaf":
        d.ellipse([cx - 30, cy - 14, cx + 30, cy + 18], fill=ink)
    elif mark == "anchor":
        d.line([(cx, cy - 22), (cx, cy + 18)], fill=ink, width=6)
        d.arc([cx - 22, cy - 6, cx + 22, cy + 24], 20, 160, fill=ink, width=6)
        d.line([(cx - 12, cy - 12), (cx + 12, cy - 12)], fill=ink, width=5)
    else:  # a kettle / tea
        d.ellipse([cx - 22, cy - 12, cx + 22, cy + 20], fill=ink)
        d.line([(cx + 18, cy - 4), (cx + 32, cy - 14)], fill=ink, width=5)


def _barrel(d, x, y, r, col, hoop):
    d.rounded_rectangle([x - r, y - r * 2.4, x + r, y], int(r * 0.5), fill=col)
    for k in (0.2, 0.5, 0.8):
        d.line([(x - r, y - r * 2.4 * k), (x + r, y - r * 2.4 * k)], fill=hoop, width=4)
    for k in (-0.5, 0, 0.5):
        d.line([(x + r * k, y - r * 2.4), (x + r * k, y)], fill=_shade(col, 0.82), width=2)


def _crate(d, x, y, s, col):
    d.rectangle([x, y - s, x + s, y], fill=col)
    d.rectangle([x, y - s, x + s, y], outline=_shade(col, 0.7), width=4)
    d.line([(x, y - s), (x + s, y)], fill=_shade(col, 0.7), width=4)


def _steeple(d, x, base, col, dark):
    d.rectangle([x - 40, base - 260, x + 40, base], fill=col)
    d.rectangle([x - 30, base - 330, x + 30, base - 260], fill=col)
    d.ellipse([x - 16, base - 315, x + 16, base - 283], fill=dark)  # clock
    d.rectangle([x - 22, base - 390, x + 22, base - 330], fill=col)
    d.polygon([(x - 26, base - 390), (x, base - 560), (x + 26, base - 390)], fill=dark)
    d.line([(x, base - 560), (x, base - 600)], fill=dark, width=4)
    for k in range(3):
        d.rectangle([x - 10, base - 240 + k * 70, x + 10, base - 200 + k * 70], fill=dark)


# ------------------------------------------------------------------ ambient
class Birds:
    """A few paper birds crossing the sky: pure function of time, wing flap by swapping two shapes."""

    def __init__(self, n, seed, color, y=(120, 360), speed=(60, 120), size=(10, 18)):
        rng = np.random.default_rng(seed)
        self.x0 = rng.uniform(0, W + 400, n)
        self.y = rng.uniform(*y, n)
        self.v = rng.uniform(*speed, n)
        self.s = rng.uniform(*size, n)
        self.ph = rng.uniform(0, 6.28, n)
        self.col = color

    def draw(self, fr, t):
        d = ImageDraw.Draw(fr)
        for x0, y, v, s, ph in zip(self.x0, self.y, self.v, self.s, self.ph, strict=True):
            x = (x0 + v * t) % (W + 400) - 200
            yy = y + 8 * math.sin(t * 0.7 + ph)
            up = math.sin(t * 9 + ph) > 0
            dy = -s * 0.6 if up else s * 0.3
            d.line([(x - s, yy + dy), (x, yy), (x + s, yy + dy)], fill=self.col, width=3, joint="curve")


class Smoke:
    """Soft puffs rising from chimney tops (screen x positions move with their parallax layer)."""

    def __init__(self, tops, factor, color):
        self.tops, self.f, self.col = tops, factor, color

    def draw(self, fr, t, cam):
        layer = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for i, (x, y) in enumerate(self.tops):
            sx = x - cam * self.f
            if not -100 < sx < W + 100:
                continue
            for k in range(6):
                age = (t * 0.35 + k / 6 + i * 0.13) % 1.0
                r = 10 + 34 * age
                px = sx + 40 * age + 10 * math.sin(t + k + i)
                py = y - 180 * age
                d.ellipse([px - r, py - r, px + r, py + r], fill=self.col[:3] + (int(120 * (1 - age)),))
        fr.alpha_composite(layer)


class Walkers:
    """Tiny townsfolk crossing behind the cast, on a far street line (parallax layer factor)."""

    def __init__(self, scene, n, seed, y, h, factor, coats):
        rng = np.random.default_rng(seed)
        self.people = [props.tiny_person(scene.style, int(h * rng.uniform(0.85, 1.1)), coats[i % len(coats)], seed + i)
                       for i in range(n)]
        self.x0 = rng.uniform(0, WIDE, n)
        self.v = rng.uniform(25, 55, n) * rng.choice([-1, 1], n)
        self.y, self.f = y, factor

    def draw(self, fr, t, cam):
        for sp, x0, v in zip(self.people, self.x0, self.v, strict=True):
            x = (x0 + v * t) % WIDE - cam * self.f
            bob = abs(math.sin(t * 6 + x0)) * 3
            sp.paste(fr, (x, self.y - bob))


# ------------------------------------------------------------------ sets
def build(painter, scene, name) -> bool:
    """Fill a SetPainter for `name` with the v2 dressing; False if this module has no v2 for it."""
    fn = SETS.get(name)
    if fn is None:
        return False
    painter.ambient = []
    fn(painter, scene)
    return True


def _town(p, scene):
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=300)
    # far skyline: roofs and two steeples, in pale teal
    im, d = _canvas()
    far = c("teal_grey")
    x = 0
    rng = np.random.default_rng(5)
    while x < WIDE:
        w = rng.integers(110, 200)
        h = rng.integers(260, 380)
        d.rectangle([x, GROUND - h, x + w, GROUND], fill=far)
        d.polygon([(x - 6, GROUND - h), (x + w / 2, GROUND - h - 60), (x + w + 6, GROUND - h)], fill=far)
        d.rectangle([x + w * 0.7, GROUND - h - 70, x + w * 0.7 + 22, GROUND - h - 20], fill=far)
        x += int(w)
    for sx in (520, 1900):
        _steeple(d, sx, GROUND - 300, far, _shade(far, 0.85))
    p.par.add(_sp(scene, im, 401), 0.2)
    # main row of brick and clapboard houses with shutters, doors, signs and chimneys
    im, d = _canvas()
    x, k = 0, 0
    tops = []
    marks = ["book", "boot", "loaf", "anchor", "kettle"]
    while x < WIDE:
        w = 300 + (k * 61) % 120
        h = 420 + (k * 83) % 160
        x1 = x + w - 16
        if k % 3 == 1:
            _clapboard(d, x, GROUND - h, x1, GROUND, c(("ochre", "parchment", "teal_grey")[k % 3]))
        else:
            _bricks(d, x, GROUND - h, x1, GROUND, c(("rust", "bark")[k % 2]) if k % 4 else _shade(c("rust"), 0.85),
                    _shade(c("rust"), 0.62))
        d.rectangle([x - 6, GROUND - h - 12, x1 + 6, GROUND - h], fill=c("cream"))  # cornice
        if k % 2:  # gambrel roof
            d.polygon([(x - 10, GROUND - h - 12), (x + 30, GROUND - h - 80), (x1 - 30, GROUND - h - 80), (x1 + 10, GROUND - h - 12)], fill=c("ink"))
            d.polygon([(x + 30, GROUND - h - 80), (x + w / 2, GROUND - h - 120), (x1 - 30, GROUND - h - 80)], fill=_shade(c("ink"), 1.3))
        else:
            d.polygon([(x - 10, GROUND - h - 12), (x + w / 2, GROUND - h - 120), (x1 + 10, GROUND - h - 12)], fill=c("ink"))
            d.rectangle([x + w / 2 - 30, GROUND - h - 100, x + w / 2 + 30, GROUND - h - 50], fill=c("cream"))  # dormer
            d.polygon([(x + w / 2 - 38, GROUND - h - 100), (x + w / 2, GROUND - h - 130), (x + w / 2 + 38, GROUND - h - 100)], fill=c("ink"))
        for cxp in (x + 26, x1 - 52):  # chimneys
            ch = GROUND - h - 150
            d.rectangle([cxp, ch, cxp + 34, GROUND - h - 40], fill=_shade(c("rust"), 0.8))
            d.rectangle([cxp - 4, ch - 8, cxp + 38, ch + 6], fill=c("bark"))
            if (k + int(cxp)) % 2 == 0:
                tops.append((cxp + 17, ch - 10))
        glass = c("sea_deep")
        shutter = c(("teal", "sea_deep", "bark", "teal_grey")[k % 4])
        for r in range(2):
            for q in range(3):
                wx = x + 40 + q * (w - 110) / 2.2
                wy = GROUND - h + 50 + r * 150
                if r == 1 and q == 1:
                    continue  # door below
                _window(d, wx, wy, 48, 84, c("cream"), glass, shutter if k % 2 == 0 else None)
        _door(d, x + w / 2 - 42, 70, 150, c(("teal", "rust", "sea_deep", "bark")[k % 4]), c("cream"), c("mustard"))
        if k % 2 == 0:
            _sign(d, x1 - 20, GROUND - h + 270, 120, 76, c("mustard"), c("ink"), marks[k // 2 % 5])
        x, k = x + w, k + 1
    p.par.add(_sp(scene, im, 402), 0.5)
    p.ambient.append(Smoke(tops, 0.5, (236, 232, 224)))
    # cobbled street, gutter, lamp posts, barrels and crates at the edges
    im, d = _canvas()
    d.rectangle([0, GROUND - 6, WIDE, H], fill=c("wood"))
    rng = np.random.default_rng(8)
    for y in range(GROUND + 4, H, 22):
        off = (y // 22 % 2) * 18
        for x in range(-20 + off, WIDE, 38):
            d.ellipse([x, y, x + 32 + rng.integers(-4, 5), y + 16], fill=_shade(c("wood"), 0.86 + 0.08 * rng.random()))
    d.rectangle([0, GROUND - 6, WIDE, GROUND + 6], fill=_shade(c("wood"), 0.7))
    for lx in (220, 1350, 2300):
        d.rectangle([lx - 7, GROUND - 330, lx + 7, GROUND], fill=c("ink"))
        d.polygon([(lx - 26, GROUND - 330), (lx + 26, GROUND - 330), (lx + 18, GROUND - 390), (lx - 18, GROUND - 390)], fill=c("mustard"))
        d.polygon([(lx - 30, GROUND - 390), (lx, GROUND - 420), (lx + 30, GROUND - 390)], fill=c("ink"))
    for bx in (60, 120, 2470):
        _barrel(d, bx, GROUND + 2, 30, c("wood"), c("ink"))
    _crate(d, 2510, GROUND + 2, 70, c("ochre"))
    _crate(d, 160, GROUND + 2, 60, c("ochre"))
    p.par.add(_sp(scene, im, 403, 0.3), 0.9)
    p.ambient.append(Birds(5, 404, (60, 70, 78, 255)))


def _study(p, scene):
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("cream"), st.color("parchment"), scene.bgst, seed=310)
    d = ImageDraw.Draw(p.bg)
    for x in range(0, W, 64):  # faint striped wallpaper
        d.rectangle([x, 0, x + 26, GROUND - 260], fill=_shade(c("parchment"), 0.97))
    d.rectangle([0, GROUND - 260, W, GROUND - 10], fill=c("ochre"))  # wainscot
    d.rectangle([0, GROUND - 272, W, GROUND - 250], fill=c("wood"))
    for x in range(30, W, 230):
        d.rectangle([x, GROUND - 230, x + 190, GROUND - 40], outline=_shade(c("ochre"), 0.8), width=5)
    d.rectangle([0, GROUND - 10, W, H], fill=c("wood"))  # floorboards
    for y in range(GROUND, H, 30):
        d.line([(0, y), (W, y)], fill=_shade(c("wood"), 0.82), width=2)
    d.ellipse([360, GROUND + 30, 1560, GROUND + 150], fill=c("rust"))  # rug
    d.ellipse([420, GROUND + 50, 1500, GROUND + 130], outline=c("mustard"), width=6)
    # window with curtains
    d.rectangle([1260, 170, 1620, 560], fill=c("sky_light"))
    for k in (1, 2):
        d.line([(1260 + 120 * k, 170), (1260 + 120 * k, 560)], fill=c("wood"), width=8)
    for yy in (300, 430):
        d.line([(1260, yy), (1620, yy)], fill=c("wood"), width=8)
    d.rectangle([1250, 160, 1630, 570], outline=c("bark"), width=18)
    d.polygon([(1210, 130), (1300, 130), (1270, 600), (1200, 610)], fill=c("sea_deep"))
    d.polygon([(1580, 130), (1670, 130), (1680, 610), (1610, 600)], fill=c("sea_deep"))
    d.rectangle([1190, 112, 1690, 136], fill=c("bark"))
    # bookshelf: three shelves of spines
    d.rectangle([80, 120, 660, GROUND - 270], fill=c("bark"))
    rng = np.random.default_rng(12)
    for r, sy in enumerate((140, 290, 440)):
        x = 100
        while x < 630:
            bw = int(rng.integers(18, 40))
            bh = int(rng.integers(90, 135))
            col = ("rust", "sea_deep", "mustard", "teal", "wood", "cream")[int(rng.integers(0, 6))]
            d.rectangle([x, sy + 140 - bh, x + bw, sy + 140], fill=c(col))
            d.line([(x + 4, sy + 140 - bh + 14), (x + bw - 4, sy + 140 - bh + 14)], fill=c("mustard"), width=2)
            x += bw + 3
        d.rectangle([80, sy + 140, 660, sy + 152], fill=_shade(c("bark"), 0.8))
    # framed portrait and a tall case clock
    d.rectangle([800, 190, 1040, 470], fill=c("mustard"))
    d.rectangle([818, 208, 1022, 452], fill=c("sky_light"))  # a framed seascape
    d.rectangle([818, 360, 1022, 452], fill=c("sea_deep"))
    d.polygon([(860, 372), (960, 372), (948, 392), (874, 392)], fill=c("bark"))
    d.rectangle([906, 262, 912, 372], fill=c("ink"))
    d.polygon([(914, 270), (914, 350), (970, 350)], fill=c("cream"))
    d.polygon([(904, 280), (904, 350), (866, 350)], fill=_shade(c("cream"), 0.9))
    for x in range(830, 1020, 40):
        d.arc([x, 404, x + 30, 420], 200, 340, fill=c("teal"), width=3)
    d.rectangle([1760, 250, 1880, GROUND - 10], fill=c("bark"))
    d.ellipse([1772, 270, 1868, 366], fill=c("cream"))
    d.line([(1820, 318), (1820, 286)], fill=c("ink"), width=4)
    d.line([(1820, 318), (1846, 330)], fill=c("ink"), width=4)
    d.rectangle([1790, 420, 1850, 700], fill=_shade(c("bark"), 0.8))
    p.pendulum = (1820, 440)
    # writing desk with quill, inkpot and papers at the right edge, candle on it
    d.rectangle([1440, GROUND - 230, 1740, GROUND - 205], fill=c("wood"))
    d.rectangle([1460, GROUND - 205, 1480, GROUND - 10], fill=c("bark"))
    d.rectangle([1700, GROUND - 205, 1720, GROUND - 10], fill=c("bark"))
    d.rectangle([1500, GROUND - 250, 1600, GROUND - 230], fill=c("cream"))
    d.polygon([(1520, GROUND - 252), (1610, GROUND - 246), (1600, GROUND - 236)], fill=_shade(c("cream"), 0.9))
    d.ellipse([1630, GROUND - 260, 1660, GROUND - 230], fill=c("ink"))
    d.line([(1645, GROUND - 255), (1690, GROUND - 330)], fill=c("cream"), width=5)
    d.rectangle([1690, GROUND - 300, 1704, GROUND - 230], fill=c("cream"))
    p.candles = [(1697, GROUND - 312)]
    p.ambient.append(Particles(26, 315, speed=(4, 10), drift=20, size=(1, 2), color=(250, 240, 210), alpha=(40, 90)))


def _hall(p, scene):
    """An 18th-century meeting house: tall arched windows, a high pulpit with a sounding board, box pews."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("cream"), st.color("parchment"), scene.bgst, seed=320)
    d = ImageDraw.Draw(p.bg)
    d.rectangle([0, 0, W, 70], fill=c("parchment"))
    d.rectangle([0, 360, W, 384], fill=c("wood"))  # gallery front
    for x in range(40, W, 120):
        d.rectangle([x, 384, x + 14, 520], fill=c("wood"))
    for x in (120, 520, 1340, 1740):  # arched windows
        d.rectangle([x, 90, x + 150, 330], fill=c("sky_light"))
        d.pieslice([x, 30, x + 150, 160], 180, 360, fill=c("sky_light"))
        d.line([(x + 75, 30), (x + 75, 330)], fill=c("cream"), width=6)
        for yy in (150, 230):
            d.line([(x, yy), (x + 150, yy)], fill=c("cream"), width=5)
    # high pulpit with a sounding board
    d.rectangle([880, 360, 1040, 620], fill=c("bark"))
    d.polygon([(850, 330), (1070, 330), (1040, 360), (880, 360)], fill=c("wood"))
    d.polygon([(860, 150), (1060, 150), (1030, 190), (890, 190)], fill=c("bark"))
    d.rectangle([950, 190, 970, 330], fill=c("bark"))
    d.rectangle([920, 400, 1000, 560], outline=c("wood"), width=5)
    d.polygon([(1040, 620), (1180, GROUND - 10), (1120, GROUND - 10), (1000, 640)], fill=c("wood"))  # stairs
    # box pews in rows
    d.rectangle([0, GROUND - 10, W, H], fill=c("wood"))
    for x in range(-40, W, 260):
        d.rectangle([x, GROUND - 190, x + 230, GROUND - 10], fill=c("parchment"))
        d.rectangle([x, GROUND - 200, x + 230, GROUND - 184], fill=c("wood"))
        d.rectangle([x + 20, GROUND - 160, x + 210, GROUND - 40], outline=_shade(c("parchment"), 0.85), width=4)
    # brass chandelier
    d.line([(W / 2, 0), (W / 2, 120)], fill=c("ink"), width=3)
    d.arc([W / 2 - 110, 90, W / 2 + 110, 170], 0, 180, fill=c("mustard"), width=8)
    p.candles = [(W / 2 + dx, 120) for dx in (-104, -52, 0, 52, 104)]
    p.ambient.append(Particles(30, 325, speed=(4, 10), drift=20, size=(1, 2), color=(250, 240, 210), alpha=(40, 90)))


def _harbor(p, scene):
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("parchment"), scene.bgst, seed=330)
    im, d = _canvas()
    far = c("teal_grey")
    for x in range(0, WIDE, 70):  # far town on the shore
        h = 60 + (x * 37) % 80
        d.rectangle([x, 690 - h, x + 60, 700], fill=far)
        d.polygon([(x - 4, 690 - h), (x + 30, 660 - h), (x + 64, 690 - h)], fill=far)
    _steeple(d, 900, 700, far, _shade(far, 0.85))
    d.rectangle([0, 696, WIDE, 712], fill=far)
    p.par.add(_sp(scene, im, 431), 0.15)
    for i, (y, col) in enumerate(((720, "teal_grey"), (790, "teal"), (860, "sea_deep"))):
        pts = [(x, y + 12 * math.sin(x / 70 + i)) for x in range(0, WIDE + 1, 20)] + [(WIDE, H), (0, H)]
        im, d = _canvas()
        d.polygon(pts, fill=c(col))
        for x in range(0, WIDE, 90):  # little wave crests
            yy = y + 30 + 12 * math.sin(x / 70 + i)
            d.arc([x, yy, x + 40, yy + 16], 200, 340, fill=_shade(c(col), 1.2), width=3)
        p.par.add(_sp(scene, im, 432 + i), 0.3 + 0.25 * i)
    p.ships, p.ships_after = [], 2  # between the far and the near waves
    for k, (x, y, s) in enumerate(((300, 640, 0.45), (1500, 600, 0.6))):
        p.ships.append((_ship(scene, 440 + k, s), x, y, 0.2 + 0.1 * k))
    # wharf in front: planks, piles, barrels, crates, a coil of rope, a bollard
    im, d = _canvas()
    d.rectangle([0, GROUND - 14, WIDE, H], fill=c("wood"))
    for x in range(0, WIDE, 70):
        d.line([(x, GROUND - 14), (x, H)], fill=_shade(c("wood"), 0.8), width=3)
    d.rectangle([0, GROUND - 20, WIDE, GROUND - 8], fill=_shade(c("wood"), 0.7))
    for bx in (60, 125, 2380, 2440):
        _barrel(d, bx, GROUND - 6, 30, c("bark"), c("ink"))
    _crate(d, 170, GROUND - 6, 80, c("ochre"))
    _crate(d, 2480, GROUND - 6, 90, c("ochre"))
    _crate(d, 2495, GROUND - 96, 60, c("mustard"))
    d.ellipse([2280, GROUND - 40, 2350, GROUND - 6], fill=c("cream"))
    d.ellipse([2296, GROUND - 32, 2334, GROUND - 14], fill=c("wood"))
    d.rounded_rectangle([1900, GROUND - 70, 1940, GROUND - 6], 12, fill=c("ink"))
    p.par.add(_sp(scene, im, 450, 0.3), 0.9)
    p.ambient.append(Birds(6, 451, (240, 240, 236, 255), y=(150, 420), speed=(40, 90), size=(12, 20)))


def _ship(scene, seed, s):
    """A full-rigged ship: hull with gunport stripe, three masts with square sails, rigging lines."""
    c = scene.c
    w, h = int(900 * s), int(760 * s)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(pts, col):
        d.polygon([(x * s, y * s) for x, y in pts], fill=col)

    def R(b, col):
        d.rectangle([v * s for v in b], fill=col)

    P([(40, 560), (860, 540), (800, 690), (120, 700)], c("bark"))
    P([(40, 560), (200, 560), (180, 520), (30, 520)], c("bark"))  # raised stern
    R((90, 590, 820, 612), c("mustard"))
    for x in range(140, 800, 70):
        R((x, 596, x + 24, 608), c("ink"))
    for x, top in ((240, 60), (470, 20), (680, 90)):
        R((x - 7, top, x + 7, 560), c("ink"))
        for k, (y0, y1, ww) in enumerate(((top + 40, top + 160, 150), (top + 175, top + 320, 190), (top + 335, top + 480, 220))):
            P([(x - ww / 2, y0), (x + ww / 2, y0), (x + ww / 2 + 10, y1), (x - ww / 2 - 10, y1)],
              c("cream") if k % 2 == 0 else _shade(c("cream"), 0.92))
        d.line([(x * s, top * s), (40 * s, 540 * s)], fill=c("ink"), width=max(1, int(2 * s * 2)))
        d.line([(x * s, top * s), (860 * s, 530 * s)], fill=c("ink"), width=max(1, int(2 * s * 2)))
    P([(860, 540), (900, 470), (880, 470), (840, 545)], c("ink"))  # bowsprit
    R((460, 0, 500, 22), c("rust"))  # pennant
    return _sp(scene, im, seed, 0.35)


# ------------------------------------------------------------------ Haudenosaunee country (A05)
def _pine(d, x, base, h, col, trunk):
    """A tall eastern white pine: straight trunk, tiers of long sideways branches ending in soft needle tufts."""
    d.rectangle([x - h * 0.018, base - h, x + h * 0.018, base], fill=trunk)
    dark = _shade(col, 0.8)
    n = 8
    for i in range(n):
        y = base - h * (0.3 + 0.68 * i / n)
        w = h * (0.34 - 0.032 * i)
        for side in (-1, 1):
            ww = w * (1.0 if (i + (side > 0)) % 2 else 0.7)
            ex = x + side * ww
            d.line([(x, y + h * 0.02), (ex, y - h * 0.01)], fill=trunk, width=max(3, int(h * 0.008)))
            for k in range(4):  # tufts along the branch, biggest at the tip
                t = 0.4 + 0.2 * k
                cx, cy = x + side * ww * t, y - h * 0.01 * t
                r = h * (0.025 + 0.012 * k)
                d.ellipse([cx - r * 1.4, cy - r, cx + r * 1.4, cy + r * 0.7], fill=dark if k % 2 else col)
    r = h * 0.035
    d.ellipse([x - r, base - h - r, x + r, base - h + r * 1.4], fill=col)


def _treeline(d, y, col, seed, step=(40, 90), hh=(90, 190)):
    rng = np.random.default_rng(seed)
    x = -40
    pts = [(0, H)]
    while x < WIDE + 80:
        w = int(rng.integers(*step))
        h = int(rng.integers(*hh))
        pts += [(x, y - h * 0.55), (x + w * 0.5, y - h), (x + w, y - h * 0.5)]
        x += w
    pts += [(WIDE, H)]
    d.polygon(pts, fill=col)


def _longhouse(d, x, base, w, h, bark, dark, door, smoke_tops, c):
    """Elm-bark longhouse: rounded roof, bark sheets in rows with lashing poles, end door, smoke holes."""
    d.rounded_rectangle([x, base - h, x + w, base], radius=int(h * 0.55), fill=bark)
    d.rectangle([x, base - h * 0.45, x + w, base], fill=bark)
    for r in range(1, 5):  # bark sheet seams
        yy = base - h * r / 5
        d.line([(x + 8, yy), (x + w - 8, yy)], fill=dark, width=3)
    for q in range(0, int(w), 46):
        d.line([(x + q + 20, base - h * 0.93), (x + q + 20, base)], fill=_shade(bark, 0.82), width=2)
    for xx in (x + 14, x + w - 14):  # outside poles at the ends
        d.line([(xx, base - h * 0.85), (xx, base)], fill=dark, width=6)
    d.rounded_rectangle([x + w * 0.04, base - h * 0.55, x + w * 0.04 + h * 0.3, base], radius=int(h * 0.12),
                        fill=door)
    d.line([(x + w * 0.04, base - h * 0.56), (x + w * 0.04 + h * 0.3, base - h * 0.56)], fill=c("cream"), width=3)
    for k in range(1, max(2, int(w // 260)) + 1):
        hx = x + w * k / (max(2, int(w // 260)) + 1)
        d.rectangle([hx - 18, base - h - 4, hx + 18, base - h + 10], fill=dark)
        smoke_tops.append((hx, base - h - 8))


def _corn(d, x, base, h, stalk, leaf, ear):
    d.line([(x, base), (x + 4, base - h)], fill=stalk, width=9)
    for i in range(5):
        y = base - h * (0.2 + 0.15 * i)
        sd = 1 if i % 2 else -1
        d.polygon([(x + 2, y), (x + sd * h * 0.2, y - h * 0.12), (x + sd * h * 0.34, y - h * 0.02),
                   (x + sd * h * 0.18, y - h * 0.06), (x + 2, y + 12)], fill=leaf)
    d.ellipse([x + 4, base - h * 0.62, x + 18, base - h * 0.44], fill=ear)
    d.line([(x + 4, base - h), (x - 6, base - h - 18)], fill=ear, width=3)


def _village(p, scene):
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=340)
    im, d = _canvas()
    _treeline(d, 640, c("teal_grey"), 341, hh=(120, 220))  # far wooded hills
    p.par.add(_sp(scene, im, 342), 0.15)
    im, d = _canvas()
    _treeline(d, 760, _shade(c("teal"), 0.9), 343)
    for x in (260, 980, 2140):
        _pine(d, x, 780, 470, _shade(c("sea_deep"), 1.05), c("bark"))
    p.par.add(_sp(scene, im, 344), 0.3)
    # palisade of sharpened posts with the longhouses inside
    im, d = _canvas()
    tops = []
    rng = np.random.default_rng(345)
    for x in range(0, WIDE, 22):
        hh = 250 + int(rng.integers(-18, 18))
        d.polygon([(x, GROUND - 120), (x, GROUND - 120 - hh + 20), (x + 9, GROUND - 120 - hh),
                   (x + 18, GROUND - 120 - hh + 20), (x + 18, GROUND - 120)], fill=_shade(c("wood"), 0.75 + 0.1 * rng.random()))
    d.line([(0, GROUND - 260), (WIDE, GROUND - 260)], fill=c("bark"), width=6)
    for x, w, h in ((80, 760, 300), (980, 900, 330), (2000, 560, 280)):
        _longhouse(d, x, GROUND - 60, w, h, c("ochre"), c("bark"), c("ink"), tops, c)
    p.par.add(_sp(scene, im, 346), 0.5)
    p.ambient.append(Smoke(tops, 0.5, (236, 232, 224)))
    # ground with a fire pit, drying rack, corn hills, a mortar and pestle, at the frame edges
    im, d = _canvas()
    d.rectangle([0, GROUND - 60, WIDE, H], fill=_shade(c("ochre"), 0.82))
    for x in range(0, WIDE, 64):
        d.line([(x, GROUND - 40), (x + 30, GROUND - 46)], fill=_shade(c("ochre"), 0.7), width=3)
    for x in list(range(30, 300, 58)) + list(range(2300, 2580, 58)):
        _corn(d, x, GROUND + 10, 260, (96, 112, 60, 255), (128, 146, 74, 255), c("mustard"))
        d.ellipse([x - 40, GROUND, x + 44, GROUND + 26], fill=_shade(c("wood"), 0.8))
        d.ellipse([x + 16, GROUND - 6, x + 46, GROUND + 18], fill=c("mustard"))  # squash
    rx = 420
    for xx in (rx, rx + 160):
        d.line([(xx, GROUND), (xx, GROUND - 190)], fill=c("bark"), width=8)
    d.line([(rx - 10, GROUND - 180), (rx + 170, GROUND - 180)], fill=c("bark"), width=7)
    for k in range(4):  # hanging corn braids and a hide
        hx = rx + 20 + k * 38
        d.polygon([(hx, GROUND - 178), (hx + 22, GROUND - 178), (hx + 14, GROUND - 100), (hx + 6, GROUND - 100)],
                  fill=c("mustard") if k != 2 else c("parchment"))
    d.rectangle([2140, GROUND - 120, 2190, GROUND], fill=c("bark"))  # wooden mortar
    d.line([(2165, GROUND - 120), (2190, GROUND - 260)], fill=c("wood"), width=10)
    p.par.add(_sp(scene, im, 347, 0.3), 0.9)
    p.ambient.append(Birds(4, 348, (60, 70, 78, 255)))


def _lakeshore(p, scene):
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("parchment"), scene.bgst, seed=350)
    im, d = _canvas()
    _treeline(d, 650, c("teal_grey"), 351, step=(30, 60), hh=(60, 130))  # far shore
    d.rectangle([0, 650, WIDE, H], fill=c("teal_grey"))
    p.par.add(_sp(scene, im, 352), 0.12)
    for i, (y, col) in enumerate(((680, "teal"), (760, "sea_deep"))):
        im, d = _canvas()
        pts = [(x, y + 8 * math.sin(x / 90 + i)) for x in range(0, WIDE + 1, 20)] + [(WIDE, H), (0, H)]
        d.polygon(pts, fill=c(col))
        for x in range(0, WIDE, 120):
            yy = y + 26 + (x * 7) % 40
            d.line([(x, yy), (x + 60, yy)], fill=_shade(c(col), 1.25), width=3)
        p.par.add(_sp(scene, im, 353 + i), 0.25 + 0.2 * i)
    # near shore: pines, rocks, reeds and a bark canoe pulled up on the beach
    im, d = _canvas()
    d.polygon([(0, GROUND - 90), (700, GROUND - 40), (1600, GROUND - 60), (WIDE, GROUND - 110), (WIDE, H), (0, H)],
              fill=c("ochre"))
    for x, h in ((120, 760), (330, 620), (2280, 800), (2470, 600)):
        _pine(d, x, GROUND - 40, h, c("sea_deep"), c("bark"))
    for x, r in ((560, 46), (640, 30), (1820, 52), (1900, 34)):
        d.ellipse([x - r, GROUND - 70 - r * 0.6, x + r, GROUND - 60 + r * 0.3], fill=c("teal_grey"))
    for x in range(700, 1000, 16):
        d.line([(x, GROUND - 40), (x + 6, GROUND - 130 - (x * 13) % 50)], fill=c("teal"), width=4)
    cx = 1980
    d.polygon([(cx, GROUND - 40), (cx + 40, GROUND - 70), (cx + 380, GROUND - 70), (cx + 420, GROUND - 40),
               (cx + 380, GROUND - 10), (cx + 40, GROUND - 10)], fill=c("parchment"))
    for q in range(6):
        d.line([(cx + 60 + q * 60, GROUND - 68), (cx + 60 + q * 60, GROUND - 12)], fill=c("bark"), width=3)
    d.line([(cx + 40, GROUND - 40), (cx + 380, GROUND - 40)], fill=c("rust"), width=4)
    p.par.add(_sp(scene, im, 355, 0.3), 0.9)
    p.ambient.append(Birds(5, 356, (60, 70, 78, 255), y=(120, 380)))


def _council(p, scene):
    """Inside a longhouse: arched bark ceiling on bent poles, sleeping platforms, a line of fires."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), _shade(st.color("bark"), 0.8)[:3], st.color("wood"), scene.bgst, seed=360)
    im, d = _canvas()
    for k in range(10):  # receding bark vault: each arch a little darker, toward a lit doorway
        f = 1 - k * 0.085
        cx, w, h = WIDE / 2, 2700 * f, 980 * f
        box = [cx - w / 2, GROUND - h * 1.1, cx + w / 2, GROUND + h * 0.9]
        d.pieslice(box, 180, 360, fill=_shade(c("wood"), 1.0 - 0.05 * k))
        d.arc(box, 180, 360, fill=_shade(c("bark"), 0.8), width=max(6, int(26 * f)))
        for q in range(-3, 4):  # bark sheet seams on the vault
            ang = math.radians(270 + q * 22)
            d.line([(cx + w / 2 * math.cos(ang) * 0.98, GROUND - 0.1 * h + h * math.sin(ang) * 0.98),
                    (cx + w / 2 * math.cos(ang) * 0.9, GROUND - 0.1 * h + h * math.sin(ang) * 0.9)],
                   fill=_shade(c("bark"), 0.9), width=3)
    p.par.add(_sp(scene, im, 361), 0.2)
    im, d = _canvas()
    for side in (0, 1):  # two-level sleeping platforms with baskets, pots and hanging corn
        x0, x1 = (0, 640) if side == 0 else (WIDE - 640, WIDE)
        for y in (GROUND - 330, GROUND - 120):
            d.rectangle([x0, y, x1, y + 22], fill=c("wood"))
            for xx in range(x0 + 40, x1, 150):
                d.line([(xx, y + 22), (xx, GROUND)], fill=c("bark"), width=9)
        for xx in range(x0 + 60, x1 - 40, 120):
            d.ellipse([xx, GROUND - 400, xx + 70, GROUND - 330], fill=c("ochre"))  # baskets
            d.polygon([(xx + 20, GROUND - 210), (xx + 50, GROUND - 210), (xx + 44, GROUND - 130), (xx + 26, GROUND - 130)],
                      fill=c("mustard"))  # hanging corn
            d.ellipse([xx + 10, GROUND - 100, xx + 80, GROUND - 10], fill=c("rust"))  # clay pots
    d.rectangle([0, GROUND, WIDE, H], fill=_shade(c("wood"), 0.8))
    p.par.add(_sp(scene, im, 362, 0.3), 0.6)
    p.fires = [(x, GROUND + 40) for x in (300, 1300, 2300)]
    tops = [(x, GROUND - 40) for x, _ in p.fires]
    p.ambient.append(Smoke(tops, 0.6, (200, 196, 190)))


# ------------------------------------------------------------------ Minnesota, 1898 (B08)
def _aspen(d, x, base, h, bark, leaf, rng):
    d.rectangle([x - 9, base - h, x + 9, base], fill=bark)
    for y in range(int(base - h + 30), int(base), 34):  # dark eye marks on the white bark
        d.ellipse([x - 7, y, x + 3, y + 6], fill=(70, 66, 60, 255))
    for _ in range(9):
        cx = x + rng.integers(-60, 60)
        cy = base - h + rng.integers(-40, 120)
        r = rng.integers(36, 60)
        d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=leaf)


def _farm(p, scene):
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=370)
    im, d = _canvas()
    pts = [(x, 700 - 40 * math.sin(x / 400) - 20 * math.sin(x / 150)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=c("teal_grey"))  # far rolling prairie
    p.par.add(_sp(scene, im, 371), 0.12)
    im, d = _canvas()
    rng = np.random.default_rng(372)
    pts = [(x, 770 - 30 * math.sin(x / 300 + 1)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=_shade(c("mustard"), 0.92))
    for x in range(0, WIDE, 46):  # stubble rows
        d.line([(x, 790), (x + 30, 860)], fill=_shade(c("mustard"), 0.8), width=3)
    # frame farmhouse with a porch, a red barn, a windmill
    hx = 1250
    d.rectangle([hx, 520, hx + 300, 780], fill=c("cream"))
    d.polygon([(hx - 20, 520), (hx + 150, 420), (hx + 320, 520)], fill=c("ink"))
    for wx in (hx + 40, hx + 200):
        _window(d, wx, 580, 50, 80, c("bark"), c("sea_deep"))
    d.rectangle([hx + 125, 650, hx + 175, 780], fill=c("bark"))
    d.rectangle([hx + 330, 560, hx + 340, 560], fill=c("ink"))
    bx = 1640
    d.rectangle([bx, 500, bx + 380, 790], fill=c("rust"))
    d.polygon([(bx - 20, 500), (bx + 60, 400), (bx + 320, 400), (bx + 400, 500)], fill=c("bark"))
    d.rectangle([bx + 130, 600, bx + 250, 790], fill=_shade(c("rust"), 0.75))
    d.line([(bx + 130, 600), (bx + 250, 790)], fill=c("cream"), width=6)
    d.line([(bx + 250, 600), (bx + 130, 790)], fill=c("cream"), width=6)
    wx = 640  # farm windmill: lattice tower, four sails, a tail vane
    d.polygon([(wx - 46, 790), (wx - 10, 420), (wx + 10, 420), (wx + 46, 790)], fill=(0, 0, 0, 0), outline=c("bark"))
    for k in range(6):
        y0, y1 = 790 - k * 62, 790 - (k + 1) * 62
        f0, f1 = 46 - k * 6, 46 - (k + 1) * 6
        d.line([(wx - f0, y0), (wx + f1, y1)], fill=c("bark"), width=4)
        d.line([(wx + f0, y0), (wx - f1, y1)], fill=c("bark"), width=4)
    d.line([(wx - 46, 790), (wx - 10, 420)], fill=c("bark"), width=7)
    d.line([(wx + 46, 790), (wx + 10, 420)], fill=c("bark"), width=7)
    for a in (20, 110, 200, 290):
        r = math.radians(a)
        ex, ey = wx + 110 * math.cos(r), 410 + 110 * math.sin(r)
        d.line([(wx, 410), (ex, ey)], fill=c("bark"), width=6)
        px, py = -math.sin(r) * 22, math.cos(r) * 22
        d.polygon([(wx + 30 * math.cos(r), 410 + 30 * math.sin(r)), (ex, ey), (ex + px, ey + py),
                   (wx + 30 * math.cos(r) + px, 410 + 30 * math.sin(r) + py)], fill=c("cream"))
    d.polygon([(wx + 10, 400), (wx + 120, 380), (wx + 120, 430)], fill=c("rust"))
    d.ellipse([wx - 12, 398, wx + 12, 422], fill=c("ink"))
    for x in (100, 260, 420, 2500):
        _aspen(d, x, 800, int(rng.integers(380, 470)), c("cream"), c("teal"), rng)
    p.par.add(_sp(scene, im, 373), 0.4)
    # foreground: rail fence, a haystack, a grubbing hoe, stumps
    im, d = _canvas()
    d.rectangle([0, GROUND - 40, WIDE, H], fill=c("wood"))
    for x in range(0, WIDE, 60):
        d.line([(x, GROUND - 30), (x + 40, GROUND - 36)], fill=_shade(c("wood"), 0.8), width=3)
    for x in range(1700, WIDE, 160):
        d.rectangle([x, GROUND - 170, x + 14, GROUND - 30], fill=c("bark"))
        for y in (GROUND - 150, GROUND - 100):
            d.line([(x - 10, y + 10), (x + 170, y - 10)], fill=c("bark"), width=10)
    d.pieslice([40, GROUND - 260, 380, GROUND + 60], 180, 360, fill=c("mustard"))
    for x in range(60, 360, 26):
        d.line([(x, GROUND - 60), (x + 10, GROUND - 180 + abs(x - 210) * 0.5)], fill=_shade(c("mustard"), 0.85), width=3)
    for x, r in ((560, 40), (1500, 30)):
        d.ellipse([x - r, GROUND - 50, x + r, GROUND - 20], fill=_shade(c("bark"), 1.1))
        d.rectangle([x - r * 0.8, GROUND - 70, x + r * 0.8, GROUND - 35], fill=c("bark"))
        d.ellipse([x - r * 0.8, GROUND - 82, x + r * 0.8, GROUND - 58], fill=c("parchment"))
    p.par.add(_sp(scene, im, 374, 0.3), 0.9)
    p.ambient.append(Birds(5, 375, (60, 70, 78, 255)))


def _museum(p, scene):
    """A museum gallery: framed maps and pictures, a glass case on a plinth, rope barriers, a parquet floor."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("parchment"), st.color("cream"), scene.bgst, seed=380)
    d = ImageDraw.Draw(p.bg)
    d.rectangle([0, 0, W, 60], fill=c("cream"))
    for x in range(0, W, 240):  # ceiling lights
        d.polygon([(x + 90, 60), (x + 150, 60), (x + 170, 90), (x + 70, 90)], fill=c("ink"))
        d.polygon([(x + 70, 90), (x + 170, 90), (x + 240, 300), (x, 300)], fill=(255, 246, 220, 40))
    d.rectangle([0, 640, W, 660], fill=c("wood"))  # dado rail
    d.rectangle([0, 660, W, GROUND], fill=_shade(c("teal_grey"), 0.9))
    frames = [(90, 190, 300, 220, "map"), (470, 160, 220, 280, "ship"), (1250, 170, 260, 240, "runes"),
              (1620, 190, 300, 220, "map")]
    for x, y, w, h, kind in frames:
        d.rectangle([x - 16, y - 16, x + w + 16, y + h + 16], fill=c("mustard"))
        d.rectangle([x, y, x + w, y + h], fill=c("cream"))
        if kind == "map":
            d.polygon([(x + 30, y + 160), (x + 80, y + 60), (x + 150, y + 90), (x + 200, y + 40), (x + 270, y + 120),
                       (x + 230, y + 200), (x + 120, y + 190)], fill=c("ochre"))
            d.line([(x + 60, y + 150), (x + 240, y + 80)], fill=c("rust"), width=4)
        elif kind == "ship":
            d.polygon([(x + 30, y + 190), (x + 190, y + 190), (x + 165, y + 230), (x + 55, y + 230)], fill=c("bark"))
            d.rectangle([x + 105, y + 60, x + 113, y + 190], fill=c("ink"))
            d.rectangle([x + 60, y + 70, x + 160, y + 160], fill=c("rust"))
            for k in range(4):
                d.line([(x + 60, y + 80 + k * 22), (x + 160, y + 80 + k * 22)], fill=c("cream"), width=5)
        else:
            for row in range(5):
                for q in range(8):
                    rx, ry = x + 26 + q * 28, y + 34 + row * 40
                    d.line([(rx, ry), (rx, ry + 28)], fill=c("ink"), width=4)
                    d.line([(rx, ry + 6 + (q % 3) * 6), (rx + 14, ry + (q % 2) * 18)], fill=c("ink"), width=4)
    # parquet floor
    d.rectangle([0, GROUND, W, H], fill=c("wood"))
    for x in range(-200, W + 200, 80):
        d.line([(x, GROUND), (x - 160, H)], fill=_shade(c("wood"), 0.85), width=3)
    im, d = _canvas()
    for cx in (900, 2300):  # glass case on a plinth with a grey stone slab inside
        d.rectangle([cx - 110, GROUND - 260, cx + 110, GROUND], fill=c("cream"))
        d.rectangle([cx - 130, GROUND - 280, cx + 130, GROUND - 260], fill=c("wood"))
        d.rectangle([cx - 120, GROUND - 600, cx + 120, GROUND - 280], fill=(210, 230, 236, 120))
        d.rectangle([cx - 120, GROUND - 600, cx + 120, GROUND - 280], outline=c("ink"), width=5)
        d.polygon([(cx - 50, GROUND - 285), (cx - 46, GROUND - 520), (cx + 40, GROUND - 530), (cx + 52, GROUND - 285)],
                  fill=c("teal_grey"))
        for y in range(GROUND - 500, GROUND - 300, 30):
            d.line([(cx - 34, y), (cx + 30, y)], fill=_shade(c("teal_grey"), 0.7), width=3)
    for x in (380, 1600):  # rope barriers
        for px in (x, x + 300):
            d.rectangle([px - 8, GROUND - 160, px + 8, GROUND], fill=c("mustard"))
            d.ellipse([px - 16, GROUND - 176, px + 16, GROUND - 146], fill=c("mustard"))
        d.arc([x, GROUND - 200, x + 300, GROUND - 60], 20, 160, fill=c("rust"), width=10)
    p.par.add(_sp(scene, im, 381, 0.3), 0.7)


# ------------------------------------------------------------------ the Norse North Atlantic (A06)
def _sodhouse(d, x, base, w, h, turf, wall, door):
    """Norse turf house: thick sod walls, a low rounded grass roof, a dark doorway, a smoke hole."""
    d.rounded_rectangle([x, base - h, x + w, base], radius=int(h * 0.6), fill=turf)
    d.rectangle([x + 10, base - h * 0.5, x + w - 10, base], fill=wall)
    for y in range(int(base - h * 0.5) + 14, int(base), 22):  # stacked sod strips, herringbone
        for q in range(int(x) + 14, int(x + w) - 20, 30):
            d.line([(q, y), (q + 14, y - 10)], fill=_shade(wall, 0.8), width=4)
            d.line([(q + 14, y - 10), (q + 28, y)], fill=_shade(wall, 0.9), width=4)
    for q in range(int(x) + 20, int(x + w) - 20, 24):  # grass tufts on the roof
        d.line([(q, base - h + 10 + abs(q - x - w / 2) * h / w * 0.5), (q + 6, base - h - 8 + abs(q - x - w / 2) * h / w * 0.5)],
               fill=_shade(turf, 1.25), width=4)
    d.rounded_rectangle([x + w * 0.42, base - h * 0.42, x + w * 0.42 + 54, base], 12, fill=door)
    d.rectangle([x + w * 0.6, base - h - 4, x + w * 0.6 + 30, base - h + 12], fill=_shade(turf, 0.7))


def _knarr(scene, seed, s, sail="rust"):
    """A Norse trading ship (knarr): high curved stem and stern, overlapping planks, one square striped sail."""
    c = scene.c
    w, h = int(900 * s), int(820 * s)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(pts, col):
        d.polygon([(x * s, y * s) for x, y in pts], fill=col)

    P([(60, 600), (140, 700), (760, 700), (840, 600), (870, 480), (820, 560), (80, 560), (30, 470)], c("bark"))
    for k in range(3):  # clinker strakes
        y = 590 + k * 34
        d.line([(100 * s, y * s), (800 * s, y * s)], fill=_shade(c("bark"), 0.75), width=max(2, int(6 * s)))
    P([(30, 470), (10, 410), (40, 420), (60, 470)], c("bark"))  # stern post
    P([(870, 480), (895, 405), (860, 420), (840, 480)], c("bark"))  # stem post
    for x in range(140, 780, 70):  # round shields are a longship thing; a knarr carries cargo: barrels and bales
        d.rectangle([x * s, 520 * s, (x + 44) * s, 560 * s], fill=c("ochre") if x % 140 else c("wood"))
    d.rectangle([443 * s, 90 * s, 457 * s, 560 * s], fill=c("ink"))  # mast
    P([(250, 110), (650, 110), (680, 470), (220, 470)], c(sail))
    for x in range(290, 640, 80):  # woven stripes in the wool sail
        P([(x, 110), (x + 36, 110), (x + 40, 470), (x + 2, 470)], c("cream"))
    d.line([(450 * s, 90 * s), (40 * s, 470 * s)], fill=c("ink"), width=max(1, int(3 * s)))
    d.line([(450 * s, 90 * s), (860 * s, 470 * s)], fill=c("ink"), width=max(1, int(3 * s)))
    return _sp(scene, im, seed, 0.35)


def _norse_camp(p, scene):
    """L'Anse aux Meadows: a grassy terrace by a cove, turf houses, a bog and a smithy, boats on the shore."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("parchment"), scene.bgst, seed=390)
    im, d = _canvas()
    d.rectangle([0, 600, WIDE, H], fill=c("sea_deep"))  # the sea behind
    for x in range(0, WIDE, 120):
        d.line([(x, 640 + (x * 7) % 30), (x + 60, 640 + (x * 7) % 30)], fill=_shade(c("sea_deep"), 1.3), width=3)
    d.polygon([(1700, 600), (1850, 520), (2050, 540), (2200, 600)], fill=c("teal_grey"))  # island
    p.par.add(_sp(scene, im, 391), 0.15)
    p.ships, p.ships_after = [(_knarr(scene, 392, 0.32), 900, 450, 0.2)], 1
    im, d = _canvas()
    pts = [(x, 720 - 18 * math.sin(x / 260)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=_shade(c("teal"), 0.95))  # grassy terrace
    for x, w, h in ((150, 520, 230), (900, 620, 250), (1800, 420, 200)):
        _sodhouse(d, x, 800, w, h, (112, 132, 70, 255), (118, 100, 74, 255), c("ink"))
    d.polygon([(1480, 800), (1500, 720), (1640, 720), (1660, 800)], fill=_shade(c("wood"), 0.9))  # small smithy hut
    p.par.add(_sp(scene, im, 393), 0.45)
    p.ambient.append(Smoke([(1570, 716), (1290, 560), (465, 580)], 0.45, (236, 232, 224)))
    im, d = _canvas()
    d.rectangle([0, GROUND - 40, WIDE, H], fill=(124, 140, 78, 255))
    rng = np.random.default_rng(394)
    for _ in range(260):  # grass and crowberry tufts
        x = int(rng.integers(0, WIDE))
        y = int(rng.integers(GROUND - 36, H))
        d.line([(x, y), (x + rng.integers(-6, 6), y - rng.integers(14, 30))], fill=(96, 112, 60, 255), width=3)
    for x, y in ((420, GROUND + 20), (2200, GROUND + 30)):  # bog pools, the source of bog iron
        d.ellipse([x - 120, y - 24, x + 120, y + 30], fill=_shade(c("sea_deep"), 0.9))
    d.rectangle([2350, GROUND - 120, 2380, GROUND], fill=c("bark"))  # drying rack with fish
    d.rectangle([2520, GROUND - 120, 2550, GROUND], fill=c("bark"))
    d.line([(2340, GROUND - 116), (2560, GROUND - 116)], fill=c("bark"), width=8)
    for x in range(2380, 2520, 30):
        d.polygon([(x, GROUND - 112), (x + 18, GROUND - 112), (x + 12, GROUND - 50), (x + 6, GROUND - 50)], fill=c("parchment"))
    p.par.add(_sp(scene, im, 395, 0.3), 0.9)
    p.ambient.append(Birds(6, 396, (240, 240, 236, 255), y=(150, 420), speed=(40, 90), size=(12, 20)))


def _greenland(p, scene):
    """A Greenland fjord: steep grey mountains with snow, icebergs, a green shore with a turf farm."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=400)
    im, d = _canvas()
    rng = np.random.default_rng(401)
    x = -100
    while x < WIDE:
        w = int(rng.integers(300, 520))
        h = int(rng.integers(320, 470))
        d.polygon([(x, 700), (x + w * 0.5, 700 - h), (x + w, 700)], fill=c("teal_grey"))
        d.polygon([(x + w * 0.38, 700 - h * 0.76), (x + w * 0.5, 700 - h), (x + w * 0.62, 700 - h * 0.76),
                   (x + w * 0.55, 700 - h * 0.7), (x + w * 0.45, 700 - h * 0.72)], fill=c("cream"))
        x += int(w * 0.7)
    d.rectangle([0, 690, WIDE, H], fill=c("sea_deep"))
    for bx, bw in ((300, 160), (1300, 110), (2100, 200)):  # icebergs
        d.polygon([(bx, 760), (bx + bw * 0.2, 700), (bx + bw * 0.5, 680), (bx + bw * 0.8, 710), (bx + bw, 760)], fill=c("cream"))
        d.polygon([(bx + bw * 0.5, 680), (bx + bw * 0.8, 710), (bx + bw, 760), (bx + bw * 0.6, 760)], fill=c("sky_light"))
    p.par.add(_sp(scene, im, 402), 0.15)
    im, d = _canvas()
    pts = [(x, 800 - 20 * math.sin(x / 300)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=(112, 132, 70, 255))
    _sodhouse(d, 1500, 830, 560, 220, (124, 142, 76, 255), (118, 100, 74, 255), c("ink"))
    d.rectangle([1100, 760, 1400, 830], outline=_shade(c("wood"), 0.8), width=10)  # stone-walled pen
    p.par.add(_sp(scene, im, 403), 0.45)
    p.ambient.append(Smoke([(1850, 610)], 0.45, (236, 232, 224)))
    im, d = _canvas()
    d.rectangle([0, GROUND - 30, WIDE, H], fill=(124, 140, 78, 255))
    for x, r in ((200, 50), (300, 34), (2300, 60)):
        d.ellipse([x - r, GROUND - r * 0.9, x + r, GROUND + r * 0.3], fill=c("teal_grey"))
    p.par.add(_sp(scene, im, 404, 0.3), 0.9)
    p.ambient.append(Birds(4, 405, (240, 240, 236, 255), y=(150, 420), speed=(40, 90), size=(12, 20)))


def _voyage(p, scene):
    """Open North Atlantic: heavy swell, a knarr riding the waves, low clouds."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("teal_grey"), st.color("sky_light"), scene.bgst, seed=410)
    d = ImageDraw.Draw(p.bg)
    for cx, cy, r in ((300, 160, 120), (520, 140, 160), (1300, 200, 140), (1560, 170, 110)):
        d.ellipse([cx - r * 1.6, cy - r * 0.6, cx + r * 1.6, cy + r * 0.6], fill=_shade(c("cream"), 0.95))
    im, d = _canvas()
    pts = [(x, 660 + 22 * math.sin(x / 120)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=c("teal"))
    p.par.add(_sp(scene, im, 411), 0.25)
    p.ships, p.ships_after = [(_knarr(scene, 412, 0.62), 700, 260, 0.3)], 1
    for i, (y, col) in enumerate(((800, "sea_deep"), (900, "night"))):
        im, d = _canvas()
        pts = [(x, y + 30 * math.sin(x / 160 + i * 2)) for x in range(0, WIDE + 1, 20)] + [(WIDE, H), (0, H)]
        d.polygon(pts, fill=c(col))
        for x in range(0, WIDE, 160):
            yy = y + 30 * math.sin(x / 160 + i * 2)
            d.arc([x - 20, yy - 16, x + 60, yy + 20], 200, 340, fill=c("cream"), width=5)
        p.par.add(_sp(scene, im, 413 + i), 0.5 + 0.3 * i)
    p.ambient.append(Birds(3, 415, (240, 240, 236, 255), y=(150, 380), speed=(40, 90), size=(12, 20)))


# ------------------------------------------------------------------ 1492 (B09, A07)
def _caravel(scene, seed, s, nao=False):
    """A 1490s ship: a caravela redonda (square sails on fore and main, lateen on the mizzen) or a heavier nao
    with castles fore and aft. Red crosses on the sails, as replicas and period pictures show."""
    c = scene.c
    w, h = int(900 * s), int(860 * s)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def P(pts, col):
        d.polygon([(x * s, y * s) for x, y in pts], fill=col)

    hull = c("bark")
    P([(40, 600), (130, 740), (760, 740), (860, 590), (880, 560), (20, 560)], hull)
    if nao:
        P([(20, 560), (20, 470), (230, 470), (240, 560)], hull)  # sterncastle
        P([(700, 560), (720, 500), (880, 500), (880, 560)], hull)  # forecastle
        d.rectangle([30 * s, 480 * s, 220 * s, 496 * s], fill=c("mustard"))
    else:
        P([(20, 560), (20, 500), (200, 500), (210, 560)], hull)
    d.rectangle([60 * s, 590 * s, 840 * s, 606 * s], fill=c("mustard"))
    for k in range(3):
        d.line([(110 * s, (640 + k * 30) * s), (800 * s, (640 + k * 30) * s)], fill=_shade(hull, 0.75), width=max(2, int(5 * s)))
    masts = ((640, 120), (440, 40), (190, 160))
    for i, (x, top) in enumerate(masts):
        d.rectangle([(x - 8) * s, top * s, (x + 8) * s, 560 * s], fill=c("ink"))
        if i < 2:  # square sails with a red cross on the main course
            for k, (y0, y1, ww) in enumerate(((top + 30, top + 150, 160 if i else 140), (top + 165, top + 400, 300 if i else 230))):
                P([(x - ww / 2, y0), (x + ww / 2, y0), (x + ww / 2 + 14, y1), (x - ww / 2 - 14, y1)], c("cream"))
                if k == 1:
                    cy = (y0 + y1) / 2
                    d.rectangle([(x - 14) * s, (cy - 70) * s, (x + 14) * s, (cy + 70) * s], fill=c("rust"))
                    d.rectangle([(x - 60) * s, (cy - 14) * s, (x + 60) * s, (cy + 14) * s], fill=c("rust"))
        else:  # lateen mizzen
            P([(x - 140, 480), (x + 40, top), (x + 70, 500)], c("cream"))
            d.line([((x - 150) * s, 500 * s), ((x + 50) * s, (top - 10) * s)], fill=c("ink"), width=max(2, int(6 * s)))
    d.line([(860 * s, 560 * s), (900 * s, 470 * s)], fill=c("ink"), width=max(2, int(8 * s)))  # bowsprit
    for x, top in masts[:2]:
        d.line([(x * s, top * s), (870 * s, 540 * s)], fill=c("ink"), width=max(1, int(2 * s)))
        d.line([(x * s, top * s), (30 * s, 470 * s)], fill=c("ink"), width=max(1, int(2 * s)))
    d.rectangle([435 * s, 0, 460 * s, 34 * s], fill=c("rust"))
    return _sp(scene, im, seed, 0.35)


def _fleet(p, scene):
    """Open Atlantic with the three ships of 1492 under sail; sargassum weed patches; flying birds."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=420)
    d = ImageDraw.Draw(p.bg)
    for cx, cy, r in ((300, 150, 110), (900, 110, 150), (1600, 180, 120)):
        d.ellipse([cx - r * 1.7, cy - r * 0.5, cx + r * 1.7, cy + r * 0.5], fill=c("cream"))
    im, d = _canvas()
    pts = [(x, 640 + 10 * math.sin(x / 140)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=c("teal"))
    p.par.add(_sp(scene, im, 421), 0.2)
    p.ships, p.ships_after = [(_caravel(scene, 422, 0.34), 250, 400, 0.22), (_caravel(scene, 423, 0.52, nao=True), 900, 280, 0.3),
                              (_caravel(scene, 424, 0.38), 1700, 380, 0.25)], 1
    for i, (y, col) in enumerate(((800, "sea_deep"), (900, "sea_deep"))):
        im, d = _canvas()
        pts = [(x, y + 24 * math.sin(x / 150 + i * 2)) for x in range(0, WIDE + 1, 20)] + [(WIDE, H), (0, H)]
        d.polygon(pts, fill=_shade(c(col), 1.0 - 0.15 * i))
        for x in range(60, WIDE, 330):  # floating sargassum weed
            yy = y + 40 + 20 * math.sin(x)
            for k in range(7):
                d.ellipse([x + k * 14, yy + (k % 3) * 6, x + k * 14 + 18, yy + (k % 3) * 6 + 10], fill=c("mustard"))
        p.par.add(_sp(scene, im, 425 + i), 0.5 + 0.3 * i)
    p.ambient.append(Birds(4, 427, (240, 240, 236, 255), y=(120, 360), speed=(40, 90), size=(12, 20)))


def _deck(p, scene):
    """On deck of a nao: planks, the mainmast and rigging, a hatch, barrels, the cook's firebox, the sea beyond."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=430)
    d = ImageDraw.Draw(p.bg)
    d.rectangle([0, 520, W, 560], fill=c("sea_deep"))  # horizon over the rail
    im, d = _canvas()
    d.rectangle([0, 560, WIDE, 640], fill=c("bark"))  # bulwark rail
    for x in range(0, WIDE, 140):
        d.rectangle([x, 560, x + 20, 640], fill=_shade(c("bark"), 0.8))
    wall = _shade(c("wood"), 0.78)  # inner face of the bulwark: planks, frames, scuppers
    d.rectangle([0, 640, WIDE, GROUND - 40], fill=wall)
    for y in range(668, GROUND - 40, 34):
        d.line([(0, y), (WIDE, y)], fill=_shade(wall, 0.85), width=3)
    for x in range(60, WIDE, 210):
        d.rectangle([x, 640, x + 26, GROUND - 40], fill=_shade(c("bark"), 0.9))
        d.ellipse([x + 9, 700, x + 17, 708], fill=c("ink"))
    for x in range(160, WIDE, 420):
        d.rectangle([x, GROUND - 70, x + 46, GROUND - 52], fill=_shade(wall, 0.55))
    for x in (720, 1950):  # a small lombard gun lashed at a gunport
        d.rectangle([x - 50, 650, x + 50, 720], fill=_shade(c("bark"), 0.7))
        d.rounded_rectangle([x - 60, 664, x + 70, 702], 16, fill=c("ink"))
        d.ellipse([x + 52, 668, x + 82, 698], fill=_shade(c("ink"), 1.4))
        d.rectangle([x - 70, 700, x - 20, 730], fill=c("bark"))
    for x in (380, 1720, 2480):  # buckets and coiled rope hung on pins
        d.line([(x, 650), (x, 690)], fill=c("ink"), width=4)
        d.ellipse([x - 36, 686, x + 36, 760], outline=c("cream"), width=9)
        d.ellipse([x - 20, 704, x + 20, 742], outline=_shade(c("cream"), 0.85), width=6)
    for x in (500, 1500, 2300):  # shrouds: ratlines up to the masts
        for k in range(5):
            d.line([(x + k * 30, 560), (x + 150, 0)], fill=c("ink"), width=4)
        for y in range(80, 560, 60):
            f = (560 - y) / 560
            d.line([(x + 150 * f, y), (x + 120 + 150 * f * 0.2, y)], fill=c("ink"), width=3)
    d.rectangle([1130, 0, 1170, GROUND], fill=c("wood"))  # mainmast
    for y in (200, 420):
        d.rectangle([1110, y, 1190, y + 20], fill=c("bark"))
    d.polygon([(900, 0), (1400, 0), (1380, 230), (920, 230)], fill=c("cream"))  # bottom of the main course
    d.rectangle([1135, 40, 1165, 230], fill=c("rust"))
    d.rectangle([1020, 110, 1280, 140], fill=c("rust"))
    p.par.add(_sp(scene, im, 431), 0.5)
    im, d = _canvas()
    d.polygon([(0, GROUND - 60), (WIDE, GROUND - 60), (WIDE, H), (0, H)], fill=c("wood"))
    for y in range(GROUND - 50, H, 26):
        d.line([(0, y), (WIDE, y)], fill=_shade(c("wood"), 0.82), width=3)
    for x in range(0, WIDE, 210):
        for y in range(GROUND - 50, H, 52):
            d.ellipse([x + (y // 52 % 2) * 100, y + 8, x + (y // 52 % 2) * 100 + 6, y + 14], fill=c("bark"))
    for bx in (80, 150, 115, 2420, 2490):
        _barrel(d, bx, GROUND - 40 - (28 if bx == 115 else 0), 34, c("bark"), c("ink"))
    for x in (560, 1820):  # deck hatch gratings
        d.polygon([(x, GROUND - 4), (x + 200, GROUND - 4), (x + 230, GROUND + 50), (x - 30, GROUND + 50)], fill=_shade(c("wood"), 0.62))
        for k in range(1, 8):
            d.line([(x - 4 * k + 29 * k * 0 + k * 29, GROUND - 4), (x - 30 + k * 36, GROUND + 50)], fill=_shade(c("wood"), 0.9), width=5)
        d.line([(x - 15, GROUND + 22), (x + 215, GROUND + 22)], fill=_shade(c("wood"), 0.9), width=5)
    _crate(d, 1990, GROUND - 40, 80, _shade(c("wood"), 0.9))
    _crate(d, 2070, GROUND - 40, 64, _shade(c("ochre"), 0.85))
    d.rectangle([1500, GROUND - 210, 1530, GROUND - 40], fill=c("bark"))  # bilge pump: tube and handle
    d.line([(1515, GROUND - 200), (1600, GROUND - 240)], fill=c("ink"), width=10)
    d.ellipse([1490, GROUND - 60, 1540, GROUND - 30], fill=c("sea_deep"))
    d.rectangle([2200, GROUND - 140, 2340, GROUND - 40], fill=c("rust"))  # firebox: an iron tray of sand for the cook fire
    d.rectangle([2190, GROUND - 150, 2350, GROUND - 136], fill=c("ink"))
    d.ellipse([280, GROUND - 60, 380, GROUND - 30], fill=c("cream"))  # coil of rope
    d.ellipse([300, GROUND - 54, 360, GROUND - 36], fill=c("wood"))
    p.par.add(_sp(scene, im, 432, 0.3), 0.9)
    p.fires = [(2270 - 0 * 1, GROUND - 150)]
    p.ambient.append(Birds(3, 433, (240, 240, 236, 255), y=(120, 380), speed=(40, 90), size=(12, 20)))


PALM = (92, 124, 66, 255)


def _palm(d, x, base, h, lean, trunk, leaf):
    """Coconut/royal palm: a curved ringed trunk and a crown of drooping, feathered fronds."""
    pts = [(x + lean * (k / 12) ** 1.6, base - h * k / 12) for k in range(13)]
    for (x0, y0), (x1, y1) in itertools.pairwise(pts):
        d.line([(x0, y0), (x1, y1)], fill=trunk, width=26)
        d.line([(x1 - 13, y1 + 4), (x1 + 13, y1 + 4)], fill=_shade(trunk, 0.8), width=3)
    tx, ty = pts[-1]
    for a in range(0, 360, 40):
        r = math.radians(a)
        L = h * 0.42
        ex, ey = tx + L * math.cos(r), ty + L * 0.5 * math.sin(r) + L * 0.35
        mx, my = (tx + ex) / 2, min(ty, ey) - L * 0.18
        d.line([(tx, ty), (mx, my), (ex, ey)], fill=_shade(leaf, 0.8), width=6, joint="curve")
        for k in range(1, 9):
            f = k / 9
            px = (1 - f) ** 2 * tx + 2 * (1 - f) * f * mx + f * f * ex
            py = (1 - f) ** 2 * ty + 2 * (1 - f) * f * my + f * f * ey
            ln = 46 * (1 - f * 0.6)
            d.line([(px, py), (px - ln * 0.4, py + ln)], fill=leaf, width=7)
            d.line([(px, py), (px + ln * 0.4, py + ln)], fill=_shade(leaf, 1.1), width=7)
    for k in range(3):
        d.ellipse([tx - 22 + k * 14, ty + 4, tx - 2 + k * 14, ty + 24], fill=(118, 92, 54, 255))  # coconuts


def _bohio(d, x, base, r, wall, thatch, door):
    """Round Taíno house: cane walls on posts, a tall conical palm-thatch roof."""
    d.rectangle([x - r, base - r * 1.1, x + r, base], fill=wall)
    for k in range(-r + 10, r, 18):
        d.line([(x + k, base - r * 1.1), (x + k, base)], fill=_shade(wall, 0.82), width=4)
    d.rectangle([x - r * 0.22, base - r * 0.8, x + r * 0.22, base], fill=door)
    d.polygon([(x - r * 1.25, base - r * 1.05), (x, base - r * 2.7), (x + r * 1.25, base - r * 1.05)], fill=thatch)
    for k in range(1, 6):
        y = base - r * 1.05 - (r * 1.65) * k / 6
        w = r * 1.25 * (1 - k / 6)
        d.line([(x - w, y), (x + w, y)], fill=_shade(thatch, 0.8), width=4)
    for k in range(-5, 6):
        d.line([(x + k * r * 0.22, base - r * 1.05), (x + k * r * 0.22 + 4, base - r * 0.92)], fill=_shade(thatch, 0.75), width=4)
    d.line([(x, base - r * 2.7), (x, base - r * 2.95)], fill=_shade(thatch, 0.6), width=6)


def _manioc(d, x, base, h, stem, leaf):
    """Manioc (cassava) bush on a conuco mound: knobbly stems and hand-shaped leaves."""
    for dx in (-18, 0, 20):
        top = (x + dx * 1.6, base - h)
        d.line([(x + dx * 0.3, base), top], fill=stem, width=6)
        for k in range(5):
            a = math.radians(-150 + k * 30)
            d.polygon([top, (top[0] + 46 * math.cos(a - 0.12), top[1] + 46 * math.sin(a - 0.12)),
                       (top[0] + 58 * math.cos(a), top[1] + 58 * math.sin(a)),
                       (top[0] + 46 * math.cos(a + 0.12), top[1] + 46 * math.sin(a + 0.12))], fill=leaf)


def _dugout(d, x, base, L, col, dark):
    d.polygon([(x, base - 30), (x + 30, base - 46), (x + L - 30, base - 46), (x + L, base - 30), (x + L - 40, base), (x + 40, base)],
              fill=col)
    d.line([(x + 30, base - 40), (x + L - 30, base - 40)], fill=dark, width=6)
    for k in (0.3, 0.7):
        d.line([(x + L * k, base - 44), (x + L * k + 60, base - 110)], fill=dark, width=6)  # paddle
        d.ellipse([x + L * k + 48, base - 140, x + L * k + 76, base - 96], fill=dark)


def _taino_village(p, scene):
    """A Taíno yucayeque on Hispaniola: hills, royal palms, round bohíos, the cacique's caney, the batey
    ball court lined with stones, conuco mounds of manioc, a hammock, a cassava griddle on the fire."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=440)
    im, d = _canvas()
    for k, (x0, top, col) in enumerate(((-200, 430, "teal_grey"), (900, 380, "teal"), (1800, 450, "teal_grey"))):
        d.polygon([(x0, 760), (x0 + 600, top), (x0 + 1300, 760)], fill=_shade(c(col), 1.0 - 0.05 * k))
    d.rectangle([0, 740, WIDE, H], fill=_shade(c("teal"), 0.9))
    for x in range(60, WIDE, 170):  # distant forest of palms: simple crowns, no fruit
        hh = 170 + (x * 7) % 90
        d.line([(x, 760), (x + 14, 760 - hh)], fill=_shade(c("teal_grey"), 0.85), width=10)
        for a in range(0, 360, 45):
            r = math.radians(a)
            d.line([(x + 14, 760 - hh), (x + 14 + 70 * math.cos(r), 760 - hh + 30 * math.sin(r) + 22)],
                   fill=_shade(c("teal"), 0.8), width=12)
    p.par.add(_sp(scene, im, 441), 0.15)
    im, d = _canvas()  # middle: houses and the caney
    d.polygon([(0, 820), (WIDE, 800), (WIDE, H), (0, H)], fill=(150, 152, 92, 255))
    thatch, wall = (186, 152, 92, 255), (170, 136, 88, 255)
    for x, r in ((260, 95), (620, 110), (1900, 100), (2300, 115)):
        _bohio(d, x, 830, r, wall, thatch, c("ink"))
    x0, x1 = 1020, 1560  # the caney: long rectangular house of the cacique
    d.rectangle([x0, 690, x1, 830], fill=wall)
    for x in range(x0 + 10, x1, 22):
        d.line([(x, 690), (x, 830)], fill=_shade(wall, 0.82), width=4)
    d.polygon([(x0 - 50, 700), ((x0 + x1) / 2, 520), (x1 + 50, 700)], fill=thatch)
    for k in range(1, 4):
        y = 700 - 180 * k / 4
        d.line([(x0 - 50 + 220 * k / 4 * 2.6, y), (x1 + 50 - 220 * k / 4 * 2.6, y)], fill=_shade(thatch, 0.8), width=4)
    d.rectangle([1260, 740, 1320, 830], fill=c("ink"))
    for x in (950, 1630):
        _palm(d, x, 830, 420, 40 if x > 1000 else -40, c("bark"), PALM)
    p.par.add(_sp(scene, im, 442), 0.5)
    im, d = _canvas()  # near: batey stones, conucos, hammock, cooking
    d.polygon([(0, GROUND - 70), (WIDE, GROUND - 80), (WIDE, H), (0, H)], fill=(196, 170, 118, 255))
    for k, x in enumerate(range(900, 1700, 70)):  # upright stone slabs lining the batey, some carved
        h = 70 + (k * 17) % 30
        d.polygon([(x, GROUND - 60), (x + 6, GROUND - 60 - h), (x + 40, GROUND - 66 - h), (x + 48, GROUND - 60)],
                  fill=_shade(c("teal_grey"), 1.1 - 0.06 * (k % 3)))
        if k % 3 == 1:  # petroglyph face
            cy = GROUND - 60 - h / 2
            d.ellipse([x + 10, cy - 18, x + 38, cy + 14], outline=c("ink"), width=3)
            d.ellipse([x + 14, cy - 10, x + 22, cy - 2], outline=c("ink"), width=2)
            d.ellipse([x + 26, cy - 10, x + 34, cy - 2], outline=c("ink"), width=2)
            d.ellipse([x + 19, cy + 3, x + 29, cy + 9], outline=c("ink"), width=2)
            d.line([(x + 24, cy - 18), (x + 24, cy - 30)], fill=c("ink"), width=3)
    for x in (80, 300, 2260, 2470):  # conuco mounds of manioc
        d.chord([x - 110, GROUND - 90, x + 110, GROUND + 10], 180, 360, fill=(132, 96, 60, 255))
        _manioc(d, x, GROUND - 80, 110, c("bark"), PALM)
    hx = 520  # hammock slung between two posts
    for px in (hx, hx + 300):
        d.rectangle([px - 8, GROUND - 260, px + 8, GROUND - 40], fill=c("bark"))
    d.chord([hx, GROUND - 330, hx + 300, GROUND - 130], 20, 160, fill=c("cream"))
    for k in range(6):
        d.line([(hx + 30 + k * 48, GROUND - 210), (hx + 40 + k * 44, GROUND - 160)], fill=c("rust"), width=3)
    bx = 1880  # burén: clay griddle for cassava bread over the fire
    d.ellipse([bx - 90, GROUND - 120, bx + 90, GROUND - 90], fill=(150, 96, 64, 255))
    d.ellipse([bx - 60, GROUND - 124, bx + 60, GROUND - 104], fill=c("cream"))
    for k in (-60, 0, 60):
        d.rectangle([bx + k - 14, GROUND - 92, bx + k + 14, GROUND - 60], fill=c("teal_grey"))
    for x in (2060, 2110):  # calabash gourds and a clay pot
        d.ellipse([x - 26, GROUND - 100, x + 26, GROUND - 52], fill=(170, 150, 70, 255))
    d.ellipse([2150, GROUND - 120, 2230, GROUND - 50], fill=(150, 96, 64, 255))
    p.par.add(_sp(scene, im, 443, 0.3), 0.9)
    p.fires = [(bx, GROUND - 90)]
    p.ambient.append(Birds(5, 444, (60, 70, 78, 255), y=(120, 360)))


def _caribbean_beach(p, scene):
    """Caribbean shore: turquoise shallows over sand, a reef line, palms, dugout canoes on the beach,
    and (scene "ships": true) the three Spanish ships anchored offshore."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=450)
    d = ImageDraw.Draw(p.bg)
    for cx, cy, r in ((380, 170, 120), (1300, 120, 150)):
        d.ellipse([cx - r * 1.7, cy - r * 0.5, cx + r * 1.7, cy + r * 0.5], fill=c("cream"))
    im, d = _canvas()
    d.rectangle([0, 600, WIDE, H], fill=c("sea_deep"))
    p.par.add(_sp(scene, im, 451), 0.15)
    if scene.sc.get("ships", True):
        p.ships, p.ships_after = [(_caravel(scene, 452, 0.26), 300, 470, 0.18),
                                  (_caravel(scene, 453, 0.36, nao=True), 760, 420, 0.22),
                                  (_caravel(scene, 454, 0.28), 1250, 470, 0.18)], 1
    im, d = _canvas()
    turq = _mix_rgba(c("teal"), (120, 200, 196, 255), 0.55)
    pts = [(x, 700 + 6 * math.sin(x / 80)) for x in range(0, WIDE + 1, 20)] + [(WIDE, H), (0, H)]
    d.polygon(pts, fill=turq)
    for x in range(0, WIDE, 90):  # reef breakers
        d.arc([x, 690, x + 70, 712], 180, 360, fill=c("cream"), width=4)
    for x in range(40, WIDE, 160):
        yy = 760 + (x * 11) % 50
        d.line([(x, yy), (x + 70, yy)], fill=_shade(turq, 1.15), width=3)
    p.par.add(_sp(scene, im, 455), 0.4)
    im, d = _canvas()
    sand = (226, 206, 160, 255)
    d.polygon([(0, GROUND - 90), (800, GROUND - 60), (1700, GROUND - 80), (WIDE, GROUND - 120), (WIDE, H), (0, H)], fill=sand)
    d.line([(0, GROUND - 88), (800, GROUND - 58), (1700, GROUND - 78), (WIDE, GROUND - 118)], fill=c("cream"), width=8)
    for x, h, lean in ((110, 640, 70), (300, 520, -40), (2250, 700, -90), (2480, 560, 50)):
        _palm(d, x, GROUND - 40, h, lean, c("bark"), PALM)
    _dugout(d, 1820, GROUND - 20, 360, c("bark"), c("ink"))
    _dugout(d, 560, GROUND, 300, _shade(c("bark"), 1.15), c("ink"))
    for x in (1450, 1500, 980):  # shells and a conch
        d.chord([x, GROUND - 40, x + 30, GROUND - 14], 180, 360, fill=(236, 190, 170, 255))
    for x in range(1080, 1300, 26):
        d.line([(x, GROUND - 30), (x + 8, GROUND - 76 - (x * 7) % 30)], fill=PALM, width=5)
    p.par.add(_sp(scene, im, 456, 0.3), 0.9)
    p.ambient.append(Birds(4, 457, (240, 240, 236, 255), y=(120, 360), speed=(40, 90), size=(12, 20)))


def _mix_rgba(a, b, f):
    return tuple(round(a[i] * (1 - f) + b[i] * f) for i in range(3)) + (255,)


def _steamboat(scene, seed, s):
    """1850s Mississippi sternwheeler: white decks with railings, pilothouse, two tall stacks, red paddle wheel."""
    c = scene.c
    w, h = int(900 * s), int(620 * s)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    white, rail = c("cream"), _shade(c("cream"), 0.7)
    hull = h - int(70 * s)
    d.polygon([(0, hull - 40 * s), (w * 0.86, hull - 40 * s), (w * 0.98, hull - 90 * s), (w, hull), (w * 0.02, hull)], fill=c("ink"))
    for k, (x0, x1, y0, y1) in enumerate(((0.04, 0.86, hull - 150 * s, hull - 40 * s), (0.1, 0.8, hull - 250 * s, hull - 150 * s),
                                          (0.32, 0.6, hull - 320 * s, hull - 250 * s))):
        d.rectangle([w * x0, y0, w * x1, y1], fill=white)
        d.rectangle([w * x0 - 10 * s, y0 - 10 * s, w * x1 + 10 * s, y0], fill=_shade(white, 0.85))  # deck roof edge
        for x in range(int(w * x0) + 8, int(w * x1), int(34 * s)):
            d.line([(x, y0 + 8 * s), (x, y1)], fill=rail, width=max(2, int(3 * s)))
        d.line([(w * x0, y1 - 22 * s), (w * x1, y1 - 22 * s)], fill=rail, width=max(2, int(4 * s)))
        if k == 0:
            for x in range(int(w * 0.1), int(w * 0.8), int(70 * s)):
                d.rectangle([x, y0 + 30 * s, x + 30 * s, y0 + 70 * s], fill=c("ochre"))
    d.rectangle([w * 0.42, hull - 400 * s, w * 0.52, hull - 320 * s], fill=white)  # pilothouse
    d.rectangle([w * 0.44, hull - 385 * s, w * 0.5, hull - 350 * s], fill=c("sea_deep"))
    d.polygon([(w * 0.4, hull - 400 * s), (w * 0.47, hull - 430 * s), (w * 0.54, hull - 400 * s)], fill=c("rust"))
    for sx in (0.66, 0.74):  # smokestacks with feathered crowns
        d.rectangle([w * sx, 0 + 60 * s, w * sx + 30 * s, hull - 250 * s], fill=c("ink"))
        d.polygon([(w * sx - 18 * s, 60 * s), (w * sx - 6 * s, 30 * s), (w * sx + 15 * s, 56 * s), (w * sx + 36 * s, 30 * s),
                   (w * sx + 48 * s, 60 * s)], fill=c("mustard"))
    cx, r = 0.05 * w, 120 * s  # stern paddle wheel
    d.pieslice([cx - r, hull - 2 * r + 30 * s, cx + r, hull + 30 * s], 90, 270, fill=c("rust"))
    for a in range(90, 271, 30):
        rr = math.radians(a)
        d.line([(cx, hull - r + 30 * s), (cx + r * math.cos(rr), hull - r + 30 * s + r * math.sin(rr))], fill=c("ink"), width=max(2, int(5 * s)))
    return _sp(scene, im, seed, 0.3)


def _cottonwood(d, x, base, h, bark, leaf, rng):
    d.polygon([(x - 16, base), (x - 8, base - h * 0.55), (x + 8, base - h * 0.55), (x + 16, base)], fill=bark)
    d.line([(x, base - h * 0.5), (x - 60, base - h * 0.75)], fill=bark, width=12)
    d.line([(x, base - h * 0.5), (x + 70, base - h * 0.8)], fill=bark, width=12)
    for _ in range(14):
        cx = x + rng.integers(-130, 130)
        cy = base - h * 0.7 + rng.integers(-130, 90)
        r = rng.integers(50, 80)
        d.ellipse([cx - r, cy - r * 0.75, cx + r, cy + r * 0.75], fill=_shade(leaf, 0.9 + rng.random() * 0.2))


def _riverbank(p, scene):
    """The lower Mississippi: a wide brown river, the far bank of cottonwoods and willows, a sandbar, a levee
    and landing on the near bank. Scene flags: "steamboat" (a sternwheeler passes), "flood" (water over the land)."""
    c, st = scene.c, scene.style
    flood = scene.sc.get("flood", False)
    rng = np.random.default_rng(460)
    p.bg = vertical_gradient((W, H), st.color("sky_light") if not flood else st.color("teal_grey"), st.color("cream"),
                             scene.bgst, seed=460)
    im, d = _canvas()
    _treeline(d, 600, c("teal_grey"), 461, step=(30, 60), hh=(50, 110))  # far bank
    d.rectangle([0, 600, WIDE, 640], fill=c("teal_grey"))
    p.par.add(_sp(scene, im, 462), 0.12)
    river = (146, 124, 92, 255)
    im, d = _canvas()
    top = 640 if not flood else 610
    d.rectangle([0, top, WIDE, H], fill=river)
    for x in range(0, WIDE, 110):  # current lines and eddies
        yy = top + 30 + (x * 13) % 150
        d.line([(x, yy), (x + 70, yy)], fill=_shade(river, 1.15), width=4)
        if x % 440 == 0:
            d.arc([x, yy + 20, x + 60, yy + 44], 0, 300, fill=_shade(river, 1.12), width=3)
    if not flood:
        d.ellipse([1500, top + 40, 2200, top + 110], fill=(206, 186, 140, 255))  # sandbar
        for x in range(1560, 2160, 40):
            d.line([(x, top + 70), (x + 4, top + 40)], fill=PALM, width=4)
    else:  # drowned farm: roofs and treetops above the water
        for x in (300, 1300, 2100):
            d.polygon([(x, top + 120), (x + 110, top + 50), (x + 220, top + 120)], fill=c("bark"))
            d.rectangle([x + 20, top + 120, x + 200, top + 140], fill=_shade(c("bark"), 0.7))
        for x in (700, 900, 1750):
            d.ellipse([x - 70, top + 20, x + 70, top + 110], fill=_shade(PALM, 0.85))
    p.par.add(_sp(scene, im, 463), 0.35)
    if scene.sc.get("steamboat"):
        p.ships, p.ships_after = [(_steamboat(scene, 464, 0.62), 700, 250, 0.25)], 1
    im, d = _canvas()
    bank = (150, 132, 86, 255)
    if not flood:
        d.polygon([(0, GROUND - 120), (WIDE, GROUND - 140), (WIDE, H), (0, H)], fill=bank)  # levee crown
        d.polygon([(0, GROUND - 120), (WIDE, GROUND - 140), (WIDE, GROUND - 100), (0, GROUND - 80)], fill=(120, 140, 70, 255))
        for x in (60, 330, 2300, 2520):
            _cottonwood(d, x, GROUND - 100, 640, c("bark"), PALM, rng)
        if scene.sc.get("wild"):  # before river towns: dugout canoes pulled up on the bank, a canebrake
            for x, L in ((1000, 420), (1500, 360)):
                _dugout(d, x, GROUND - 30, L, c("bark"), _shade(c("bark"), 0.6))
            for x in range(1800, 2250, 14):
                h = 150 + (x * 37) % 90
                d.line([(x, GROUND - 90), (x + 10, GROUND - 90 - h)], fill=(120, 140, 70, 255), width=5)
                d.polygon([(x + 10, GROUND - 90 - h * 0.7), (x + 50, GROUND - 100 - h * 0.75), (x + 12, GROUND - 84 - h * 0.66)],
                          fill=(100, 124, 60, 255))
            p.par.add(_sp(scene, im, 465, 0.3), 0.9)
            p.ambient.append(Birds(5, 466, (60, 70, 78, 255), y=(120, 360)))
            return
        d.rectangle([880, GROUND - 40, 1720, GROUND + 40], fill=c("wood"))  # plank landing with bales and barrels
        for x in range(900, 1720, 40):
            d.line([(x, GROUND - 40), (x, GROUND + 40)], fill=_shade(c("wood"), 0.8), width=4)
        for x in (900, 1300, 1700):
            d.rectangle([x - 8, GROUND - 90, x + 8, GROUND + 40], fill=c("bark"))  # mooring posts
        for x in (1760, 1850):
            d.rounded_rectangle([x, GROUND - 120, x + 80, GROUND - 40], 14, fill=c("cream"))  # cotton bales
            for k in (0.3, 0.6):
                d.line([(x, GROUND - 120 + 80 * k), (x + 80, GROUND - 120 + 80 * k)], fill=c("bark"), width=5)
        _barrel(d, 2000, GROUND - 40, 34, c("bark"), c("ink"))
        _barrel(d, 2070, GROUND - 40, 34, c("bark"), c("ink"))
    else:  # people waiting on the levee top, the only dry ground
        d.polygon([(0, GROUND - 60), (WIDE, GROUND - 80), (WIDE, H), (0, H)], fill=bank)
        d.polygon([(0, GROUND - 60), (WIDE, GROUND - 80), (WIDE, GROUND - 50), (0, GROUND - 30)], fill=(110, 120, 70, 255))
        for x in range(120, WIDE, 260):  # tents of a relief camp
            d.polygon([(x, GROUND - 60), (x + 90, GROUND - 200), (x + 180, GROUND - 60)], fill=c("cream"))
            d.line([(x + 90, GROUND - 200), (x + 90, GROUND - 60)], fill=_shade(c("cream"), 0.7), width=5)
        p.rain = None
    p.par.add(_sp(scene, im, 465, 0.3), 0.9)
    p.ambient.append(Birds(5, 466, (60, 70, 78, 255), y=(120, 360)))


def _animal(im, kind, x, base, scale, col, cream, seed, flip=False):
    """Paste a standing v2 paper animal (legs + body, uncut) with its feet on `base`, centred on x."""
    from . import animals
    from .kit import paste_clipped
    body = animals.art(kind, col, cream, seed)
    a = Image.new("RGBA", body.size, (0, 0, 0, 0))
    for far in (True, False):
        for hx, hy, ln, wd, f in animals.SPECS[kind]["legs"]:
            if f == far:
                leg, cc = animals.leg_image(kind, ln, wd, col, f)
                paste_clipped(a, leg, round(hx - cc), round(hy - cc))
    a.alpha_composite(body)
    a = a.resize((int(a.width * scale), int(a.height * scale)), Image.LANCZOS)
    if flip:
        a = a.transpose(Image.FLIP_LEFT_RIGHT)
    g = animals.SPECS[kind]["ground"] * scale
    im.alpha_composite(a, (int(x - a.width / 2), int(base - g)))


def _tipi(d, x, base, h, hide, paint, dark):
    w = h * 0.62
    d.polygon([(x - w / 2, base), (x, base - h), (x + w / 2, base)], fill=hide)
    for k in (-1, 1):  # poles crossing at the top
        d.line([(x, base - h), (x + k * 26, base - h - 60)], fill=dark, width=6)
    d.line([(x - 6, base - h), (x - 30, base - h - 50)], fill=dark, width=5)
    d.polygon([(x - w * 0.12, base), (x, base - h * 0.32), (x + w * 0.12, base)], fill=dark)  # door
    for k, y in enumerate((0.62, 0.72)):  # painted bands with triangles
        yy = base - h * (1 - y)
        hw = w / 2 * y
        d.line([(x - hw, yy), (x + hw, yy)], fill=paint, width=10)
        if k == 1:
            for j in range(-3, 4):
                tx = x + j * hw / 4
                d.polygon([(tx - 14, yy + 6), (tx, yy + 30), (tx + 14, yy + 6)], fill=paint)
    d.ellipse([x - 20, base - h * 0.55, x + 20, base - h * 0.55 + 40], fill=paint)


def _plains(p, scene):
    """The Great Plains in the horse era: tall grass to the horizon, a bison herd far off, a camp of painted
    tipis, horses grazing in the foreground, a meat drying rack."""
    c, st = scene.c, scene.style
    cream = c("cream")
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("parchment"), scene.bgst, seed=470)
    d = ImageDraw.Draw(p.bg)
    for cx, cy, r in ((420, 160, 130), (1500, 120, 160)):
        d.ellipse([cx - r * 1.8, cy - r * 0.45, cx + r * 1.8, cy + r * 0.45], fill=c("cream"))
    im, d = _canvas()
    pts = [(x, 640 + 22 * math.sin(x / 300)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=(176, 166, 104, 255))
    for k, x in enumerate(range(1400, 2400, 70)):  # distant bison herd
        _animal(im, "bison", x + (k % 3) * 20, 670 + (k % 2) * 14, 0.16, c("bark"), cream, 471 + k, flip=k % 2 == 0)
    p.par.add(_sp(scene, im, 472), 0.15)
    im, d = _canvas()
    d.polygon([(0, 760), (WIDE, 740), (WIDE, H), (0, H)], fill=(160, 150, 90, 255))
    hide = (226, 208, 170, 255)
    for x, h, paint in ((380, 330, c("rust")), (700, 380, c("sea_deep")), (1040, 320, c("mustard")), (1960, 360, c("rust"))):
        _tipi(d, x, 790, h, hide, paint, c("bark"))
    d.rectangle([1260, 640, 1270, 790], fill=c("bark"))  # drying rack
    d.rectangle([1470, 640, 1480, 790], fill=c("bark"))
    d.line([(1255, 650), (1485, 650)], fill=c("bark"), width=8)
    for x in range(1290, 1470, 34):
        d.rectangle([x, 652, x + 18, 720], fill=c("rust"))
    p.par.add(_sp(scene, im, 473), 0.45)
    im, d = _canvas()
    d.polygon([(0, GROUND - 80), (WIDE, GROUND - 100), (WIDE, H), (0, H)], fill=(150, 140, 80, 255))
    for x in range(0, WIDE, 18):  # grass blades
        h = 40 + (x * 37) % 50
        d.line([(x, GROUND - 60), (x + 8, GROUND - 60 - h)], fill=(120, 124, 64, 255), width=4)
    for x, col, flip in ((300, "ochre", False), (1700, "bark", True), (2350, "cream", True)):
        _animal(im, "horse", x, GROUND - 40, 1.05, c(col) if col != "cream" else (214, 200, 176, 255), cream, 474 + x, flip)
    p.par.add(_sp(scene, im, 475, 0.3), 0.9)
    p.ambient.append(Birds(4, 476, (60, 70, 78, 255), y=(120, 360)))


def _stall(d, x, base, w, awning, goods, c):
    d.rectangle([x, base - 170, x + w, base], fill=c("wood"))
    d.rectangle([x, base - 180, x + w, base - 160], fill=_shade(c("wood"), 0.8))
    for k in range(5):  # striped awning
        d.polygon([(x - 20 + k * (w + 40) / 5, base - 380), (x - 20 + (k + 1) * (w + 40) / 5, base - 380),
                   (x - 20 + (k + 1) * (w + 40) / 5, base - 320), (x - 20 + k * (w + 40) / 5, base - 320)],
                  fill=awning if k % 2 == 0 else c("cream"))
    for px in (x + 10, x + w - 20):
        d.rectangle([px, base - 380, px + 10, base - 170], fill=c("bark"))
    for k, (col, shape) in enumerate(goods):  # baskets of produce on the counter
        bx = x + 30 + k * (w - 60) / max(1, len(goods) - 1 or 1) if len(goods) > 1 else x + w / 2
        d.chord([bx - 50, base - 230, bx + 50, base - 150], 0, 180, fill=c("bark"))
        for j in range(5):
            ox, oy = (j - 2) * 16, -abs(j - 2) * 6
            if shape == "round":
                d.ellipse([bx + ox - 16, base - 214 + oy, bx + ox + 16, base - 182 + oy], fill=col)
            elif shape == "long":  # chilies / corn
                d.polygon([(bx + ox - 6, base - 230 + oy), (bx + ox + 8, base - 228 + oy), (bx + ox + 2, base - 184 + oy)], fill=col)
            else:  # lumpy potatoes
                d.ellipse([bx + ox - 18, base - 208 + oy, bx + ox + 18, base - 184 + oy], fill=col)


def _market(p, scene):
    """A European market square around 1600-1700: tall gabled houses, a church tower, market stalls with baskets
    of the new foods (tomatoes, peppers, potatoes, maize) beside the old (cabbages, onions, bread)."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=480)
    im, d = _canvas()
    _steeple(d, 1300, 700, _shade(c("teal_grey"), 1.05), c("sea_deep"))
    for k, x in enumerate(range(-40, WIDE, 230)):  # gabled town houses
        h = 360 + (k * 53) % 120
        col = (c("parchment"), _shade(c("ochre"), 1.05), c("cream"), _shade(c("rust"), 1.2))[k % 4]
        d.rectangle([x, 760 - h, x + 220, 760], fill=col)
        d.polygon([(x, 760 - h), (x + 110, 760 - h - 120), (x + 220, 760 - h)], fill=col)
        d.line([(x - 10, 760 - h + 6), (x + 110, 760 - h - 126), (x + 230, 760 - h + 6)], fill=c("bark"), width=12)
        for j in range(3):  # half-timbering
            d.line([(x + 20 + j * 80, 760 - h), (x + 20 + j * 80, 760)], fill=c("bark"), width=6)
        d.line([(x, 760 - h * 0.55), (x + 220, 760 - h * 0.55)], fill=c("bark"), width=6)
        for j in range(2):
            d.rectangle([x + 45 + j * 90, 760 - h * 0.85, x + 85 + j * 90, 760 - h * 0.65], fill=c("sea_deep"))
    p.par.add(_sp(scene, im, 481), 0.3)
    im, d = _canvas()
    d.polygon([(0, GROUND - 120), (WIDE, GROUND - 120), (WIDE, H), (0, H)], fill=(186, 170, 140, 255))
    for x in range(0, WIDE, 60):  # cobbles
        for y in range(GROUND - 110, H, 40):
            d.ellipse([x + (y // 40 % 2) * 30, y, x + (y // 40 % 2) * 30 + 46, y + 26], outline=_shade((186, 170, 140, 255), 0.85), width=3)
    red, green, yel = (200, 70, 50, 255), (96, 124, 66, 255), (220, 180, 70, 255)
    _stall(d, 120, GROUND - 60, 420, c("rust"), [(red, "round"), (red, "long"), (green, "round")], c)
    _stall(d, 700, GROUND - 60, 420, c("sea_deep"), [((176, 140, 96, 255), "lump"), (yel, "long"), ((236, 224, 190, 255), "round")], c)
    _stall(d, 1850, GROUND - 60, 460, c("mustard"), [((120, 70, 50, 255), "round"), (green, "round"), (red, "round")], c)
    for x in (1400, 1470):
        _barrel(d, x, GROUND - 60, 36, c("bark"), c("ink"))
    _crate(d, 1560, GROUND - 60, 80, c("wood"))
    p.par.add(_sp(scene, im, 482, 0.3), 0.9)
    p.ambient.append(Birds(3, 483, (60, 70, 78, 255), y=(120, 300)))


def _saltbox(d, x, base, w, h, wall, roof, c):
    """New England saltbox: two storeys at the front, a long roof sweeping down to one storey at the back,
    a big central chimney, small-paned sash windows, a plain board door."""
    d.rectangle([x, base - h, x + w, base], fill=wall)
    for y in range(int(base - h) + 14, int(base), 16):  # clapboards
        d.line([(x, y), (x + w, y)], fill=_shade(wall, 0.86), width=2)
    d.polygon([(x - 14, base - h), (x + w * 0.42, base - h - h * 0.55), (x + w + 60, base - h * 0.45),
               (x + w + 60, base - h * 0.38), (x + w, base - h * 0.38), (x + w, base - h)], fill=roof)
    d.rectangle([x + w * 0.36, base - h - h * 0.75, x + w * 0.5, base - h - h * 0.4], fill=_shade(c("rust"), 0.8))
    d.rectangle([x + w * 0.34, base - h - h * 0.78, x + w * 0.52, base - h - h * 0.72], fill=c("bark"))
    for r in range(2):
        for q in (0.12, 0.62, 0.82):
            _window(d, x + w * q, base - h + 24 + r * h * 0.48, 40, 58, c("cream"), c("sea_deep"))
    d.rectangle([x + w * 0.38, base - h * 0.42, x + w * 0.5, base], fill=c("bark"))
    d.rectangle([x + w * 0.36, base - h * 0.45, x + w * 0.52, base - h * 0.42], fill=c("cream"))


def _stonewall(d, x0, x1, base, h, col, rng):
    """Dry-laid New England field wall: irregular grey stones, two courses."""
    x = x0
    while x < x1:
        sw = rng.integers(24, 46)
        for row in range(2):
            y = base - (row + 1) * h / 2
            d.ellipse([x + row * 10, y, x + sw + row * 10, y + h / 2 + 6], fill=_shade(col, rng.uniform(0.8, 1.05)))
        x += int(sw * 0.85)


def _apple(d, x, base, h, bark, leaf, fruit, rng):
    d.line([(x, base), (x + 6, base - h * 0.55)], fill=bark, width=16)
    for a in (-0.9, -0.3, 0.4, 1.0):
        d.line([(x + 6, base - h * 0.5), (x + 6 + math.sin(a) * h * 0.32, base - h * 0.75)], fill=bark, width=7)
    for k in range(9):
        cx = x + rng.uniform(-h * 0.38, h * 0.42)
        cy = base - h * rng.uniform(0.62, 0.98)
        r = h * rng.uniform(0.16, 0.24)
        d.ellipse([cx - r, cy - r * 0.85, cx + r, cy + r * 0.85], fill=_shade(leaf, rng.uniform(0.85, 1.05)))
    for k in range(7):
        cx = x + rng.uniform(-h * 0.3, h * 0.34)
        cy = base - h * rng.uniform(0.62, 0.9)
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=fruit)


def _new_england_farm(p, scene):
    """Braintree, Massachusetts in the 1770s: Penn's Hill behind, saltbox farmhouses, stone walls, an orchard,
    cows and sheep in the pasture. Scene flag "battle_smoke": a column of smoke far off over Charlestown (1775)."""
    c, st = scene.c, scene.style
    p.bg = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=480)
    im, d = _canvas()
    pts = [(x, 560 - 120 * math.exp(-((x - 900) / 520) ** 2) - 30 * math.sin(x / 260)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=c("teal_grey"))  # Penn's Hill and the blue hills
    if scene.sc.get("battle_smoke"):
        for k in range(9):  # smoke rising and drifting over the far shore (Charlestown burning)
            r = 40 + k * 22
            d.ellipse([1250 + k * 30 - r, 520 - k * 55 - r * 0.6, 1250 + k * 30 + r, 520 - k * 55 + r * 0.6],
                      fill=(110, 104, 100, 200 - k * 12))
        d.rectangle([1050, 545, 1550, 580], fill=c("sea_deep"))  # the harbour glinting far off
        for x in range(1180, 1320, 22):
            d.polygon([(x, 548), (x + 8, 520), (x + 16, 548)], fill=(214, 110, 60, 230))
    p.par.add(_sp(scene, im, 481), 0.12)
    im, d = _canvas()
    rng = np.random.default_rng(482)
    pts = [(x, 700 - 25 * math.sin(x / 330 + 0.5)) for x in range(0, WIDE + 1, 20)]
    d.polygon(pts + [(WIDE, H), (0, H)], fill=(150, 162, 104, 255))
    for y in range(720, 800, 18):  # mown strips
        d.line([(0, y), (WIDE, y - 10)], fill=(138, 150, 94, 255), width=3)
    _saltbox(d, 420, 760, 300, 190, (152, 120, 92, 255), c("ink"), c)  # the farmhouse
    _saltbox(d, 860, 750, 260, 170, (130, 104, 82, 255), c("ink"), c)  # the next house along the road
    d.rectangle([1300, 620, 1560, 760], fill=_shade(c("bark"), 1.1))  # barn
    d.polygon([(1285, 620), (1430, 540), (1575, 620)], fill=c("ink"))
    d.rectangle([1395, 660, 1465, 760], fill=c("bark"))
    for x in range(1700, 2500, 130):
        _apple(d, x, 770, int(rng.integers(150, 190)), c("bark"), (96, 128, 70, 255), c("rust"), rng)
    _stonewall(d, 0, WIDE, 790, 34, (150, 148, 140, 255), rng)
    p.par.add(_sp(scene, im, 483), 0.4)
    im, d = _canvas()
    d.polygon([(0, GROUND - 90), (WIDE, GROUND - 110), (WIDE, H), (0, H)], fill=(134, 146, 88, 255))
    for x in range(0, WIDE, 16):
        h = 26 + (x * 37) % 34
        d.line([(x, GROUND - 70), (x + 6, GROUND - 70 - h)], fill=(112, 128, 70, 255), width=4)
    cream = (240, 232, 216, 255)
    _animal(im, "cow", 260, GROUND - 52, 0.9, (122, 74, 48, 255), cream, 484)
    _animal(im, "cow", 2330, GROUND - 60, 0.85, (70, 56, 48, 255), cream, 485, flip=True)
    for k, x in enumerate((1700, 1880, 2010)):
        _animal(im, "sheep", x, GROUND - 58 - (k % 2) * 8, 0.62, (200, 190, 170, 255), (236, 230, 216, 255), 486 + k, flip=k == 1)
    d.rectangle([600, GROUND - 210, 612, GROUND - 60], fill=c("bark"))  # well sweep
    d.line([(520, GROUND - 260), (720, GROUND - 160)], fill=c("bark"), width=9)
    d.line([(706, GROUND - 166), (706, GROUND - 80)], fill=c("ink"), width=3)
    d.rectangle([660, GROUND - 100, 750, GROUND - 60], fill=(150, 148, 140, 255))
    p.par.add(_sp(scene, im, 487, 0.3), 0.9)
    p.ambient.append(Birds(5, 488, (60, 70, 78, 255)))


def _east_room(p, scene):
    """The unfinished East Room of the President's House, November 1800: bare plaster and lath, tall windows,
    one small fire, sawhorses and lumber, and lines of washing hung across the great empty room."""
    c = scene.c
    wall = (222, 212, 192, 255)
    p.bg = vertical_gradient((W, H), wall, _shade(wall, 0.9), scene.bgst, seed=490)
    d = ImageDraw.Draw(p.bg)
    rng = np.random.default_rng(491)
    for k in range(7):  # patches of bare lath where plaster is missing
        x, y = rng.integers(60, W - 300), rng.integers(80, GROUND - 400)
        w, h = rng.integers(140, 280), rng.integers(80, 160)
        d.rectangle([x, y, x + w, y + h], fill=(176, 150, 112, 255))
        for yy in range(y + 6, y + h, 12):
            d.line([(x + 4, yy), (x + w - 4, yy)], fill=(140, 112, 80, 255), width=5)
    for wx in (180, 820, 1460):  # tall windows with bare frames, grey November light
        d.rectangle([wx, 120, wx + 280, 640], fill=(196, 206, 210, 255))
        for k in (1, 2):
            d.line([(wx + 93 * k, 120), (wx + 93 * k, 640)], fill=c("cream"), width=8)
        for yy in range(200, 640, 90):
            d.line([(wx, yy), (wx + 280, yy)], fill=c("cream"), width=8)
        d.rectangle([wx - 14, 108, wx + 294, 652], outline=c("cream"), width=16)
    d.rectangle([0, GROUND - 120, W, GROUND - 10], fill=_shade(wall, 0.85))  # unfinished dado: rough boards
    for x in range(0, W, 120):
        d.line([(x, GROUND - 120), (x, GROUND - 10)], fill=_shade(wall, 0.7), width=3)
    d.rectangle([0, GROUND - 10, W, H], fill=c("wood"))
    for y in range(GROUND, H, 30):
        d.line([(0, y), (W, y)], fill=_shade(c("wood"), 0.82), width=2)
    # a small fireplace with a low fire
    d.rectangle([1120, GROUND - 300, 1360, GROUND - 10], fill=(200, 190, 172, 255))
    d.rectangle([1160, GROUND - 230, 1320, GROUND - 10], fill=(40, 34, 30, 255))
    d.rectangle([1100, GROUND - 316, 1380, GROUND - 296], fill=c("cream"))
    p.candles = [(1240, GROUND - 60)]
    im, d = _canvas()
    # washing lines strung across the room: sheets, shirts, a petticoat, stockings
    for y0, x0, x1 in ((300, 40, 1300), (380, 1000, 2550)):
        d.line([(x0, y0), (x1, y0 + 30)], fill=(90, 80, 70, 255), width=4)
        x = x0 + 40
        while x < x1 - 120:
            yy = y0 + (x - x0) / (x1 - x0) * 30
            kind = rng.integers(0, 4)
            col = (244, 240, 230, 255) if kind != 2 else (214, 220, 226, 255)
            if kind <= 1:  # sheet
                w = int(rng.integers(150, 230))
                d.polygon([(x, yy), (x + w, yy + 3), (x + w - 6, yy + 260), (x + 6, yy + 254)], fill=col)
                d.line([(x + w * 0.5, yy + 4), (x + w * 0.5, yy + 255)], fill=_shade(col, 0.88), width=3)
            elif kind == 2:  # shirt
                w = 120
                d.polygon([(x, yy), (x + w, yy), (x + w + 30, yy + 50), (x + w, yy + 60), (x + w - 6, yy + 170),
                           (x + 6, yy + 170), (x, yy + 60), (x - 30, yy + 50)], fill=col)
            else:  # stockings
                w = 70
                for q in (0, 34):
                    d.polygon([(x + q, yy), (x + q + 22, yy), (x + q + 22, yy + 140), (x + q + 34, yy + 160),
                               (x + q + 6, yy + 162), (x + q, yy + 140)], fill=col)
            for q in (x + 4, x + w - 10):
                d.rectangle([q, yy - 8, q + 6, yy + 10], fill=c("bark"))  # pegs
            x += w + int(rng.integers(30, 70))
    # builders' leftovers: sawhorses, planks, a ladder, a laundry basket and a copper
    for sx in (200, 2250):
        d.line([(sx, GROUND - 120), (sx - 40, GROUND)], fill=c("bark"), width=10)
        d.line([(sx, GROUND - 120), (sx + 40, GROUND)], fill=c("bark"), width=10)
        d.line([(sx + 160, GROUND - 120), (sx + 120, GROUND)], fill=c("bark"), width=10)
        d.line([(sx + 160, GROUND - 120), (sx + 200, GROUND)], fill=c("bark"), width=10)
        d.rectangle([sx - 30, GROUND - 132, sx + 200, GROUND - 116], fill=c("wood"))
    d.line([(2050, GROUND), (2160, 200)], fill=c("bark"), width=10)
    d.line([(2110, GROUND), (2220, 200)], fill=c("bark"), width=10)
    for k in range(12):
        y = GROUND - 60 - k * 62
        d.line([(2058 + (GROUND - y) * 0.14, y), (2118 + (GROUND - y) * 0.14, y)], fill=c("bark"), width=6)
    d.ellipse([560, GROUND - 90, 760, GROUND - 10], fill=c("ochre"))  # basket
    for x in range(570, 750, 20):
        d.line([(x, GROUND - 80), (x + 6, GROUND - 16)], fill=_shade(c("ochre"), 0.8), width=3)
    d.ellipse([580, GROUND - 120, 740, GROUND - 80], fill=(244, 240, 230, 255))
    d.ellipse([1650, GROUND - 120, 1810, GROUND - 10], fill=(176, 104, 60, 255))  # copper wash kettle
    d.ellipse([1650, GROUND - 130, 1810, GROUND - 100], fill=(140, 80, 46, 255))
    p.par.add(_sp(scene, im, 492, 0.3), 0.6)
    p.ambient.append(Particles(30, 493, speed=(3, 8), drift=16, size=(1, 2), color=(250, 246, 236), alpha=(40, 90)))


def _wattle_house(d, x, base, w, h, wall, thatch, door):
    """Mississippian house: wattle-and-daub walls on posts, a steep hipped roof of grass thatch."""
    d.rectangle([x, base - h, x + w, base], fill=wall)
    for px in range(int(x) + 12, int(x + w), 34):
        d.line([(px, base - h), (px, base)], fill=_shade(wall, 0.84), width=4)
    d.polygon([(x - 22, base - h + 6), (x + w * 0.5, base - h - w * 0.7), (x + w + 22, base - h + 6)], fill=thatch)
    for k in range(1, 5):
        y = base - h + 6 - k * w * 0.14
        f = 1 - k * 0.2
        d.line([(x + w * 0.5 - (w * 0.5 + 22) * f, y), (x + w * 0.5 + (w * 0.5 + 22) * f, y)], fill=_shade(thatch, 0.84), width=3)
    d.rectangle([x + w * 0.4, base - h * 0.55, x + w * 0.6, base], fill=door)


def _mississippian_town(p, scene):
    """A Mississippian town of the 1540s: a flat-topped earthen mound with the chief's house, a plaza with a
    chunkey pole, thatched houses, granaries on posts, cornfields. Flags: "palisade" (a log wall with
    bastion towers, as at Mabila) and "burning" (the town on fire)."""
    c, st = scene.c, scene.style
    burning = scene.sc.get("burning", False)
    top = (150, 120, 110) if burning else st.color("sky_light")
    p.bg = vertical_gradient((W, H), top, st.color("cream"), scene.bgst, seed=500)
    im, d = _canvas()
    rng = np.random.default_rng(501)
    _treeline(d, 650, c("teal_grey"), 502)
    p.par.add(_sp(scene, im, 503), 0.12)
    im, d = _canvas()
    earth = (150, 120, 80, 255)
    grass = (128, 140, 82, 255)
    d.polygon([(0, 720), (WIDE, 712), (WIDE, H), (0, H)], fill=(168, 150, 104, 255))  # the plaza
    # the great platform mound with log steps and the chief's house on top
    mx = 1300
    d.polygon([(mx - 520, 730), (mx - 300, 440), (mx + 300, 440), (mx + 520, 730)], fill=grass)
    d.polygon([(mx - 300, 440), (mx + 300, 440), (mx + 330, 470), (mx - 330, 470)], fill=_shade(grass, 0.9))
    d.polygon([(mx - 70, 730), (mx - 40, 440), (mx + 40, 440), (mx + 70, 730)], fill=earth)  # ramp
    for k in range(12):
        y = 730 - k * 24
        hw = 70 - k * 2.6
        d.line([(mx - hw, y), (mx + hw, y)], fill=c("bark"), width=6)
    _wattle_house(d, mx - 150, 440, 300, 130, (196, 170, 130, 255), (176, 148, 84, 255), c("ink"))
    for x in (mx - 230, mx + 220):  # carved posts at the house corners
        d.rectangle([x, 330, x + 14, 440], fill=c("bark"))
        d.ellipse([x - 8, 316, x + 22, 340], fill=c("rust"))
    # a smaller mound with a temple
    d.polygon([(260, 730), (380, 590), (600, 590), (720, 730)], fill=_shade(grass, 0.95))
    _wattle_house(d, 410, 590, 160, 80, (180, 156, 120, 255), (160, 130, 76, 255), c("ink"))
    # chunkey pole and houses round the plaza
    d.rectangle([1980, 380, 1996, 740], fill=c("bark"))
    d.polygon([(1968, 380), (2008, 380), (1988, 350)], fill=c("rust"))
    for k, x in enumerate((60, 820, 1780, 2120, 2380)):
        _wattle_house(d, x, 760, int(rng.integers(150, 190)), int(rng.integers(80, 110)), (190, 164, 124, 255),
                      (170, 140, 80, 255), c("ink"))
    for x in (1660, 2560):  # granary on stilts
        for q in (0, 70):
            d.line([(x + q, 760), (x + q, 690)], fill=c("bark"), width=8)
        d.rectangle([x - 10, 640, x + 80, 690], fill=(184, 160, 120, 255))
        d.polygon([(x - 22, 644), (x + 35, 590), (x + 92, 644)], fill=(170, 140, 80, 255))
    tops = [(mx, 300), (490, 520)]
    if burning:
        for x in (mx, 490, 900, 1860, 2200):
            for k in range(6):
                r = 50 + k * 26
                d.ellipse([x + k * 14 - r, 420 - k * 60 - r * 0.6, x + k * 14 + r, 420 - k * 60 + r * 0.6],
                          fill=(80, 74, 72, 190 - k * 22))
    p.par.add(_sp(scene, im, 504), 0.42)
    im, d = _canvas()
    if scene.sc.get("palisade"):  # log palisade plastered with clay, with bastion towers for archers
        wall = (140, 110, 78, 255)
        d.rectangle([0, GROUND - 330, WIDE, GROUND - 40], fill=wall)
        for x in range(0, WIDE, 30):
            d.polygon([(x, GROUND - 330), (x + 15, GROUND - 360), (x + 30, GROUND - 330)], fill=_shade(wall, 0.85))
            d.line([(x, GROUND - 330), (x, GROUND - 40)], fill=_shade(wall, 0.78), width=3)
        for x in (300, 1050, 1800, 2450):
            d.rectangle([x - 70, GROUND - 470, x + 70, GROUND - 40], fill=_shade(wall, 0.92))
            d.polygon([(x - 90, GROUND - 470), (x, GROUND - 560), (x + 90, GROUND - 470)], fill=(170, 140, 80, 255))
            for q in (-30, 18):
                d.rectangle([x + q, GROUND - 420, x + q + 16, GROUND - 380], fill=c("ink"))  # arrow slits
        d.rectangle([1380, GROUND - 260, 1520, GROUND - 40], fill=_shade(wall, 0.5))  # the gate
    else:
        d.polygon([(0, GROUND - 70), (WIDE, GROUND - 90), (WIDE, H), (0, H)], fill=(150, 150, 90, 255))
        for x in range(30, 700, 56):
            _corn(d, x, GROUND - 40, int(rng.integers(170, 230)), (110, 130, 60, 255), (124, 150, 70, 255), c("mustard"))
        for x in range(1950, WIDE, 56):
            _corn(d, x, GROUND - 40, int(rng.integers(170, 230)), (110, 130, 60, 255), (124, 150, 70, 255), c("mustard"))
        for x, r in ((900, 46), (980, 34), (1600, 40)):  # storage jars
            d.ellipse([x - r, GROUND - 60 - r * 1.5, x + r, GROUND - 50], fill=(150, 98, 64, 255))
            d.rectangle([x - r * 0.45, GROUND - 70 - r * 1.6, x + r * 0.45, GROUND - 50 - r * 1.3], fill=(130, 84, 54, 255))
            d.line([(x - r * 0.8, GROUND - 60 - r * 0.8), (x + r * 0.8, GROUND - 60 - r * 0.8)], fill=c("cream"), width=4)
    d.rectangle([0, GROUND - 40, WIDE, H], fill=(160, 142, 98, 255))
    p.par.add(_sp(scene, im, 505, 0.3), 0.9)
    if burning:
        p.fires = [(x, GROUND - 330) for x in (420, 1180, 2000)] if scene.sc.get("palisade") else [(x, GROUND - 60) for x in (800, 1700)]
        tops += [(x, y - 40) for x, y in p.fires]
    p.ambient.append(Smoke(tops, 0.42, (210, 204, 196) if not burning else (90, 84, 80)))
    p.ambient.append(Birds(3 if burning else 5, 506, (60, 70, 78, 255)))


SETS = {"town": _town, "study": _study, "hall": _hall, "harbor": _harbor,
        "longhouses": _village, "lakeshore": _lakeshore, "council": _council,
        "farm": _farm, "museum": _museum,
        "norse_camp": _norse_camp, "greenland": _greenland, "voyage": _voyage,
        "fleet": _fleet, "deck": _deck, "taino_village": _taino_village, "caribbean_beach": _caribbean_beach, "riverbank": _riverbank, "plains": _plains, "market": _market,
        "new_england_farm": _new_england_farm, "east_room": _east_room,
        "mississippian_town": _mississippian_town}


def paint_ships(p, fr, t, cam):
    for sp, x, y, f in getattr(p, "ships", []):
        sp.paste(fr, (x - cam * f + 14 * math.sin(t * 0.3 + x), y + 6 * math.sin(t * 1.0 + x)))


def paint_extras(p, fr, t, cam):
    """Per-frame dressing: a pendulum, candle flames, then ambient life."""
    d = ImageDraw.Draw(fr)
    if getattr(p, "pendulum", None):
        px, py = p.pendulum
        a = 0.3 * math.sin(t * 2 * math.pi / 2.0)
        ex, ey = px + 180 * math.sin(a), py + 180 * math.cos(a)
        d.line([(px, py), (ex, ey)], fill=(214, 178, 92, 255), width=4)
        d.ellipse([ex - 18, ey - 18, ex + 18, ey + 18], fill=(214, 178, 92, 255))
    for i, (x, y) in enumerate(getattr(p, "candles", [])):
        fl = 1 + 0.12 * math.sin(t * 13 + i * 2) + 0.06 * math.sin(t * 29 + i)
        glow = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse([10, 10, 110, 110], fill=(255, 220, 140, 40))
        fr.alpha_composite(glow, (int(x - 60), int(y - 60)))
        d.ellipse([x - 7, y - 20 * fl, x + 7, y + 4], fill=(246, 190, 80, 255))
        d.ellipse([x - 3, y - 10 * fl, x + 3, y + 2], fill=(255, 246, 210, 255))
    for i, (x, y) in enumerate(getattr(p, "fires", [])):
        x -= cam * 0.6
        fl = 1 + 0.18 * math.sin(t * 11 + i * 3) + 0.1 * math.sin(t * 23 + i)
        glow = Image.new("RGBA", (360, 260), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse([0, 0, 360, 260], fill=(255, 170, 80, 46))
        fr.alpha_composite(glow, (int(x - 180), int(y - 190)))
        for k in range(3):  # stacked logs, then layered flames
            d.line([(x - 60 + k * 20, y + 10), (x + 40 + k * 10, y - 10 + k * 6)], fill=(70, 46, 30, 255), width=12)
        d.polygon([(x - 50, y), (x - 20, y - 90 * fl), (x, y - 40), (x + 22, y - 120 * fl), (x + 52, y)],
                  fill=(230, 120, 50, 255))
        d.polygon([(x - 26, y), (x + 4, y - 70 * fl), (x + 30, y)], fill=(250, 200, 90, 255))
    for a in getattr(p, "ambient", []):
        if isinstance(a, Particles):
            a.draw(fr, t, 0.8)
        elif isinstance(a, Birds):
            a.draw(fr, t)
        else:
            a.draw(fr, t, cam)
