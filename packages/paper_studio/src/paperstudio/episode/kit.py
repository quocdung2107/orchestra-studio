"""Shared building blocks for long-episode rendering: frame size, fonts, paper cut-outs, easing, particles.

Rules that keep a 15-minute render affordable on a 4-core CPU:
  * everything static is cut (paperized) once in `Scene.setup`, never per frame;
  * per frame we only paste pre-cut sprites (integer offsets) and draw a few cheap shapes;
  * full-frame resampling (camera zoom) happens at most once per frame.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .. import paper
from ..style import StylePack

W, H, FPS = 1920, 1080, 24
FONT_DIR = Path(__file__).resolve().parents[3] / "assets" / "fonts"
FONTS = {
    "title": "OldStandard-Bold.ttf", "serif": "OldStandard-Regular.ttf", "italic": "OldStandard-Italic.ttf",
    "type": "SpecialElite-Regular.ttf", "stamp": "BebasNeue-Regular.ttf", "hand": "PatrickHand-Regular.ttf",
}


@lru_cache(maxsize=64)
def font(role: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONT_DIR / FONTS[role]
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.truetype("DejaVuSerif-Bold.ttf", size)


# ------------------------------------------------------------------ easing
def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if x < a else min(x, b)


def smooth(t: float) -> float:
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 3


def back_out(t: float, s: float = 1.7) -> float:
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def window(t: float, a: float, b: float, fade: float = 0.4) -> float:
    """0 before a, ramps to 1, holds, ramps back to 0 at b."""
    if t <= a or t >= b:
        return 0.0
    return smooth(min((t - a) / fade, (b - t) / fade, 1.0))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


# ------------------------------------------------------------------ paper cut-outs
class Sprite:
    """A pre-cut piece of paper. `anchor` is the art point that `paste(at=...)` places (default top-left of art)."""

    def __init__(self, img: Image.Image, pad: int = 0, anchor: tuple[float, float] = (0, 0)):
        self.img, self.pad, self.anchor = img, pad, anchor

    @property
    def size(self) -> tuple[int, int]:
        return self.img.size

    def paste(self, frame: Image.Image, at: tuple[float, float], alpha: float = 1.0) -> None:
        if alpha <= 0.01:
            return
        x = round(at[0] - self.anchor[0] - self.pad)
        y = round(at[1] - self.anchor[1] - self.pad)
        img = self.img if alpha >= 0.99 else fade(self.img, alpha)
        paste_clipped(frame, img, x, y)


def fade(img: Image.Image, alpha: float) -> Image.Image:
    a = img.getchannel("A").point(lambda v: int(v * alpha))
    out = img.copy()
    out.putalpha(a)
    return out


def paste_clipped(dst: Image.Image, im: Image.Image, x: int, y: int) -> None:
    if x >= dst.width or y >= dst.height or x + im.width <= 0 or y + im.height <= 0:
        return
    cx0, cy0 = max(0, -x), max(0, -y)
    cx1, cy1 = min(im.width, dst.width - x), min(im.height, dst.height - y)
    if (cx0, cy0, cx1, cy1) != (0, 0, im.width, im.height):
        im = im.crop((cx0, cy0, cx1, cy1))
    dst.alpha_composite(im, (x + cx0, y + cy0))


def cut(size: tuple[int, int], draw: Callable[[ImageDraw.ImageDraw], None], style: StylePack, seed: int = 0,
        shadow: bool = True, rough: float = 0.6, anchor: tuple[float, float] = (0, 0)) -> Sprite:
    """Draw flat art with `draw(d)` on a transparent canvas and turn it into torn paper."""
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw(ImageDraw.Draw(im))
    img, pad = paper.paperize(im, style, seed=seed, shadow=shadow, roughness=rough)
    return Sprite(img, pad, anchor)


def cut_image(im: Image.Image, style: StylePack, seed: int = 0, shadow: bool = True, rough: float = 0.6,
              anchor: tuple[float, float] = (0, 0)) -> Sprite:
    img, pad = paper.paperize(im, style, seed=seed, shadow=shadow, roughness=rough)
    return Sprite(img, pad, anchor)


def rgba(style: StylePack, name: str, a: int = 255) -> tuple[int, int, int, int]:
    return tuple(style.color(name)) + (a,)


def vertical_gradient(size: tuple[int, int], top, bottom, style: StylePack, seed: int = 0) -> Image.Image:
    w, h = size
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    a, b = np.array(top[:3], np.float32), np.array(bottom[:3], np.float32)
    rgb = np.broadcast_to(a + (b - a) * t, (h, w, 3))
    tex = paper.texture(size, style, seed)[..., None]
    out = np.clip(rgb * tex, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB").convert("RGBA")


def radial_glow(radius: int, color, strength: float = 1.0) -> Image.Image:
    """Soft round light, drawn at quarter size and scaled up (cheap)."""
    q = max(4, radius // 2)
    yy, xx = np.mgrid[-q:q, -q:q].astype(np.float32)
    r = np.sqrt(xx * xx + yy * yy) / q
    a = np.clip(1 - r, 0, 1) ** 2 * 255 * strength
    arr = np.zeros((2 * q, 2 * q, 4), np.uint8)
    arr[..., :3] = color[:3]
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA").resize((2 * radius, 2 * radius), Image.BILINEAR)


def ridge(width: int, height: int, base_y: float, amp: float, seed: int, roughness: int = 6) -> list[tuple[float, float]]:
    """Polygon of a hill / mountain line across `width`, closed at the bottom."""
    rng = np.random.default_rng(seed)
    n = roughness + 2
    xs = np.linspace(-40, width + 40, n)
    ys = base_y - amp * (0.4 + 0.6 * rng.random(n))
    fine = np.linspace(-40, width + 40, 120)
    yf = np.interp(fine, xs, ys) + rng.normal(0, amp * 0.03, fine.size)
    # smooth a little so the cut looks hand-made, not noisy
    k = np.ones(5) / 5
    yf = np.convolve(np.pad(yf, 2, mode="edge"), k, mode="valid")
    return [(float(x), float(y)) for x, y in zip(fine, yf, strict=True)] + [(width + 40, height + 40), (-40, height + 40)]


# ------------------------------------------------------------------ particles
class Particles:
    """Deterministic drifting particles (snow, dust, sparks): position is a pure function of time."""

    def __init__(self, n: int, seed: int, area=(W, H), speed=(20, 60), drift=15.0, size=(2, 5), color=(241, 235, 220),
                 alpha=(120, 220), rise: bool = False):
        rng = np.random.default_rng(seed)
        self.x0 = rng.random(n) * area[0]
        self.y0 = rng.random(n) * area[1]
        self.v = rng.uniform(*speed, n) * (-1 if rise else 1)
        self.ph = rng.random(n) * 6.28
        self.s = rng.uniform(*size, n)
        self.a = rng.uniform(*alpha, n)
        self.area, self.drift, self.color = area, drift, color

    def draw(self, frame: Image.Image, t: float, alpha: float = 1.0, wind: float = 0.0) -> None:
        if alpha <= 0.01:
            return
        w, h = self.area
        x = (self.x0 + wind * t + self.drift * np.sin(t * 0.8 + self.ph)) % w
        y = (self.y0 + self.v * t) % h
        layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        for xi, yi, si, ai in zip(x, y, self.s, self.a, strict=True):
            d.ellipse([xi - si, yi - si, xi + si, yi + si], fill=self.color[:3] + (int(ai * alpha),))
        frame.alpha_composite(layer)


def soft_shadow(size: tuple[int, int], blur: int = 6, opacity: int = 90) -> Image.Image:
    """Ground shadow ellipse."""
    w, h = size
    im = Image.new("RGBA", (w + 4 * blur, h + 4 * blur), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([2 * blur, 2 * blur, 2 * blur + w, 2 * blur + h], fill=(20, 26, 30, opacity))
    return im.filter(ImageFilter.GaussianBlur(blur))


def wobble(t: float, seed: float, amp: float = 1.0, speed: float = 1.0) -> float:
    """Cheap smooth pseudo-noise for 'hand-held' paper movement."""
    return amp * (math.sin(t * 1.3 * speed + seed) * 0.6 + math.sin(t * 2.7 * speed + seed * 1.7) * 0.4)
