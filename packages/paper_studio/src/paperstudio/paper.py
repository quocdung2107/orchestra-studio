"""Handmade-paper look: fibrous embossed texture, torn edges, lighter torn fringe, soft drop shadow.

All randomness is seeded, so the same asset + seed renders identically every time (a re-render of
one shot never changes how a piece of paper looks).
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from .style import StylePack


def _box(a: np.ndarray, r: int, axis: int) -> np.ndarray:
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def _blur(a: np.ndarray, r: float) -> np.ndarray:
    """Gaussian-like blur (three box passes) of a float array; r ~ the Gaussian sigma in px."""
    a = a.astype(np.float32)
    if r <= 0.3:
        return a
    box = max(1, round((float(np.sqrt(4 * r * r + 1)) - 1) / 2))  # 3 boxes of radius b ~ sigma
    for _ in range(3):
        a = _box(_box(a, box, 0), box, 1)
    return a


def _value_noise(h: int, w: int, scale: float, rng: np.random.Generator) -> np.ndarray:
    """Smooth noise in [-1, 1] with features of about `scale` px."""
    gh, gw = max(2, int(h / scale) + 2), max(2, int(w / scale) + 2)
    g = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8))
    n = np.asarray(g.resize((w, h), Image.BICUBIC), dtype=np.float32) / 127.5 - 1
    return n


def texture(size: tuple[int, int], style: StylePack, seed: int = 0) -> np.ndarray:
    """Multiplicative shade map (H, W), about 1.0 on average, for a sheet of handmade paper."""
    w, h = size
    p = style.paper
    rng = np.random.default_rng(seed)
    height = _blur(rng.standard_normal((h, w)).astype(np.float32), 1.2) * 2.2  # pebbled grain
    # fibres: short random strokes raised above the sheet
    fib = Image.new("F", (w, h), 0.0)
    d = ImageDraw.Draw(fib)
    lo, hi = p["fiber_length"]
    for _ in range(int(w * h * p["fiber_density"] / 10)):
        x, y = rng.random() * w, rng.random() * h
        ln, ang = rng.uniform(lo, hi), rng.uniform(0, np.pi)
        bend = rng.uniform(-0.25, 0.25)
        pts = [(x + np.cos(ang + bend * t) * ln * t, y + np.sin(ang + bend * t) * ln * t) for t in np.linspace(0, 1, 5)]
        d.line(pts, fill=float(rng.uniform(0.5, 1.0)), width=1)
    fibers = _blur(np.asarray(fib, dtype=np.float32), 0.6)
    height = height + fibers * 1.5
    # emboss: light from the top-left
    gy, gx = np.gradient(height)
    shade = 1 + p["emboss_strength"] * 0.12 * (-gx - gy)
    shade += p["grain_strength"] * _blur(rng.standard_normal((h, w)).astype(np.float32), 0.5) * 0.5
    shade += p["fiber_strength"] * fibers * 0.6
    shade += p["mottle_strength"] * _value_noise(h, w, 60, rng)
    return shade.astype(np.float32)


def torn_alpha(alpha: np.ndarray, style: StylePack, seed: int = 0, roughness: float = 1.0) -> np.ndarray:
    """Alpha (0..1) with a rough, torn-looking outline instead of a clean cut. `roughness` scales the
    tear (use < 1 for thin pieces such as masts or ropes)."""
    e = style.edge
    amp = float(e["torn_amplitude_px"]) * roughness
    sc = max(3.0, float(e["torn_scale_px"]) * roughness)
    if amp < 0.5:
        return alpha.astype(np.float32)
    rng = np.random.default_rng(seed + 7)
    h, w = alpha.shape
    soft = _blur(alpha, amp * 0.9)
    noise = 0.6 * _value_noise(h, w, sc, rng) + 0.4 * _value_noise(h, w, sc / 3, rng)
    out = np.clip((soft - 0.5 + noise * 0.3) * 5 + 0.5, 0, 1)
    return out.astype(np.float32)


def _bleed(rgb: np.ndarray, alpha: np.ndarray, r: float) -> np.ndarray:
    """Extend edge colours into transparent pixels so a tear that grows outward never shows black."""
    w = _blur(alpha, r)
    spread = np.dstack([_blur(rgb[..., i] * alpha, r) for i in range(3)]) / np.maximum(w, 1e-4)[..., None]
    return np.where(alpha[..., None] > 0.99, rgb, spread)


def paperize(im: Image.Image, style: StylePack, seed: int = 0, shadow: bool = True,
             roughness: float = 1.0) -> tuple[Image.Image, int]:
    """Flat RGBA art -> a piece of handmade paper. Returns (image, pad) where pad is the margin added
    on every side for the torn edge and shadow (the art's (0,0) lands at (pad, pad))."""
    sh = style.shadow
    ox, oy = sh["offset_px"]
    pad = int(max(abs(ox), abs(oy)) + sh["blur_px"] * 3 + style.edge["torn_amplitude_px"] * 2 + 4)
    w, h = im.size
    base = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    base.paste(im.convert("RGBA"), (pad, pad))
    arr = np.asarray(base, dtype=np.float32) / 255
    a = torn_alpha(arr[..., 3], style, seed, roughness)
    rgb = _bleed(arr[..., :3], arr[..., 3], style.edge["torn_amplitude_px"] + 2)
    # lighter fibrous fringe where the paper was torn
    fr = style.edge["fringe_px"]
    if fr > 0:
        inner = _blur((a > 0.5).astype(np.float32), fr)
        fringe = np.clip((1 - inner) * 2, 0, 1) * (a > 0.05)
        rgb = rgb + (1 - rgb) * fringe[..., None] * style.edge["fringe_lighten"]
    tex = texture(base.size, style, seed)
    rgb = np.clip(rgb * tex[..., None], 0, 1)
    paper = np.dstack([rgb, a])
    out = Image.fromarray((paper * 255).astype(np.uint8), "RGBA")
    if not shadow:
        return out, pad
    s_alpha = _blur(a, sh["blur_px"]) * sh["opacity"]
    sc = np.array(style.color(sh["color"]), dtype=np.float32) / 255
    s_img = np.dstack([np.broadcast_to(sc, a.shape + (3,)), s_alpha])
    s = Image.fromarray((s_img * 255).astype(np.uint8), "RGBA")
    canvas = Image.new("RGBA", base.size, (0, 0, 0, 0))
    canvas.alpha_composite(s, (int(ox), int(oy)))
    canvas.alpha_composite(out)
    return canvas, pad


def sheet(size: tuple[int, int], color: tuple[int, int, int], style: StylePack, seed: int = 0) -> Image.Image:
    """A full background sheet (no edge, no shadow), e.g. the watercolour-paper sky."""
    w, h = size
    rng = np.random.default_rng(seed + 3)
    base = np.ones((h, w, 3), np.float32) * (np.array(color, np.float32) / 255)
    wash = 0.05 * _value_noise(h, w, 180, rng)[..., None]  # uneven watercolour wash
    rgb = np.clip((base + wash) * texture(size, style, seed)[..., None], 0, 1)
    return Image.fromarray((rgb * 255).astype(np.uint8), "RGB").convert("RGBA")
