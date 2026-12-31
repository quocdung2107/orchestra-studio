"""Set dressing v2: denser, more detailed paper sets plus ambient motion.

Dung's note (2027-01-01): sets felt empty. Each set here is built from more layers (far skyline, buildings
with brick, shutters, signs and chimneys, a textured street, props along the edges) and has something
alive in it (chimney smoke, birds, tiny passers-by, gulls, candle flicker). Everything is cut once at setup;
per frame only a few pastes and particles are drawn, so render speed stays close to v1.

Foreground dressing stays at the frame edges and below knee height, so it never covers the cast.
"""

from __future__ import annotations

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


SETS = {"town": _town, "study": _study, "hall": _hall, "harbor": _harbor}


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
    for a in getattr(p, "ambient", []):
        if isinstance(a, Particles):
            a.draw(fr, t, 0.8)
        elif isinstance(a, Birds):
            a.draw(fr, t)
        else:
            a.draw(fr, t, cam)
