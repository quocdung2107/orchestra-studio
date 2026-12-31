"""YouTube thumbnail in the channel's paper style: an episode still as backdrop, a large paper-cut
character, and a short hook in big type.

  python -m paperstudio.publish.thumbnail <episode_dir> <video.mp4> <chars_dir> <out.jpg> [--preview]

Reads the "thumbnail" block of <episode_dir>/youtube.json:
  {"frame_s": 95.0, "char": "franklin", "text": ["FROM RUNAWAY", "TO FOUNDER"], "tag": "PHILADELPHIA, 1752",
   "char_side": "right", "char_height": 1.25, "char_y": 0.08, "accent": "rust", "frame_zoom": 1.0, "frame_xy": [0.5, 0.5]}
"layout" picks a topic-specific composition (cameo, document, split, evidence; see thumblayouts.py).
Output is 3840x2160 (YouTube's current recommendation) plus a 1280x720 copy under 2 MB.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .. import paper
from ..charkit import paper_pose
from ..episode.kit import font
from ..style import load

W, H = 3840, 2160


def grab_frame(video: Path, t: float) -> Image.Image:
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "f.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", str(out)],
                       check=True)
        return Image.open(out).convert("RGB")


def backdrop(frame: Image.Image, zoom: float, centre: tuple[float, float], side: str, blur: float) -> Image.Image:
    fw, fh = frame.size
    cw, ch = fw / zoom, fh / zoom
    x0 = min(max(0, centre[0] * fw - cw / 2), fw - cw)
    y0 = min(max(0, centre[1] * fh - ch / 2), fh - ch)
    bg = frame.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((W, H), Image.LANCZOS)
    bg = bg.filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(bg, np.float32)
    # darken toward the text side so the hook reads at phone size; keep the character side brighter
    x = np.linspace(0, 1, W, dtype=np.float32)
    ramp = (1 - x) if side == "right" else x
    shade = 0.42 + 0.58 * (1 - np.clip(ramp * 1.5 - 0.15, 0, 1))
    yy = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    vign = 1 - 0.28 * yy ** 2
    a = a * (shade[None, :] * vign)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def glow(size: int, color, strength: float) -> Image.Image:
    yy, xx = np.mgrid[-1:1:complex(size), -1:1:complex(size)]
    r = np.sqrt(xx ** 2 + yy ** 2)
    a = np.clip(1 - r, 0, 1) ** 1.6 * 255 * strength
    im = np.zeros((size, size, 4), np.uint8)
    im[..., :3] = color
    im[..., 3] = a.astype(np.uint8)
    return Image.fromarray(im, "RGBA")


def character(chars: Path, handle: str, height_px: int, style) -> Image.Image:
    pose = paper_pose(chars / handle, style, scale=1.0)
    pose = pose.crop(pose.getbbox())
    k = height_px / pose.height
    return pose.resize((round(pose.width * k), height_px), Image.LANCZOS)


def sticker(fig: Image.Image, color, width: int) -> Image.Image:
    """Cream paper border around a figure so it separates from a busy backdrop at phone size."""
    pad = width * 2
    big = Image.new("RGBA", (fig.width + 2 * pad, fig.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(fig, (pad, pad))
    a = big.getchannel("A").point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(width * 2 + 1))
    a = a.filter(ImageFilter.GaussianBlur(2))
    border = Image.new("RGBA", big.size, tuple(color) + (0,))
    border.putalpha(a)
    shadow = Image.new("RGBA", big.size, (20, 26, 30, 0))
    shadow.putalpha(a.filter(ImageFilter.GaussianBlur(18)).point(lambda v: v * 0.55))
    out = Image.new("RGBA", big.size, (0, 0, 0, 0))
    out.alpha_composite(shadow, (14, 20))
    out.alpha_composite(border)
    out.alpha_composite(big)
    return out


def outlined(d: ImageDraw.ImageDraw, xy, text, f, fill, outline, width):
    d.text(xy, text, font=f, fill=fill, stroke_width=width, stroke_fill=outline)


def torn_strip(size, color, style, seed) -> Image.Image:
    flat = Image.new("RGBA", size, tuple(color) + (255,))
    img, _ = paper.paperize(flat, style, seed=seed, shadow=True, roughness=1.0)
    return img


def compose(spec: dict, frame: Image.Image, chars: Path) -> Image.Image:
    style = load()
    if spec.get("layout", "classic") != "classic":
        from .thumblayouts import LAYOUTS

        handles = spec["char"] if isinstance(spec["char"], list) else [spec["char"]]
        figs = [character(chars, h, 1600, style) for h in handles if h]
        return LAYOUTS[spec["layout"]](spec, frame, figs, style).convert("RGB")
    side = spec.get("char_side", "right")
    canvas = backdrop(frame, spec.get("frame_zoom", 1.0), tuple(spec.get("frame_xy", [0.5, 0.5])), side,
                      spec.get("blur", 9))
    accent = style.color(spec.get("accent", "rust"))
    cream, ink = style.color("cream"), style.color("ink")

    handles = spec["char"] if isinstance(spec["char"], list) else [spec["char"]]
    ch_h = round(H * spec.get("char_height", 1.75))
    figs = [character(chars, h, round(ch_h * (1 if i == 0 else 0.8)), style) for i, h in enumerate(handles)]
    cx = W * (0.74 if side == "right" else 0.26) + spec.get("char_dx", 0) * W
    top = round(H * spec.get("char_y", 0.05))
    flip = spec.get("flip", side == "right")  # kit characters face right; turn them toward the hook text
    figs = [sticker(f.transpose(Image.FLIP_LEFT_RIGHT) if flip else f, style.color("cream"), 16) for f in figs]
    g = glow(round(H * 1.3), style.color(spec.get("glow", "mustard")), 0.55)
    canvas.alpha_composite(g, (round(cx - g.width / 2), round(top + H * 0.25 - g.height / 2)))
    # secondary figures behind and beside the main one
    for i, fig in enumerate(figs[1:], 1):
        off = spec.get("second_dx", 0.2) * i * W * (1 if side == "right" else -1)
        canvas.alpha_composite(fig, (round(cx + off - fig.width / 2), top + round(ch_h * 0.16)))
    main = figs[0]
    canvas.alpha_composite(main, (round(cx - main.width / 2), top))

    d = ImageDraw.Draw(canvas)
    lines = spec["text"]
    tx0 = 150 if side == "right" else round(W * 0.48)
    max_w = W * 0.5 - 150
    y = spec.get("text_y", 330)
    if spec.get("tag"):
        tf = font("stamp", 150)
        tw = d.textlength(spec["tag"], font=tf)
        strip = torn_strip((round(tw + 110), 205), accent, style, seed=7)
        canvas.alpha_composite(strip, (tx0 - 40, y - 30))
        d = ImageDraw.Draw(canvas)
        d.text((tx0 + 15, y - 2), spec["tag"], font=tf, fill=cream)
        y += 250
    for i, line in enumerate(lines):
        size = 470
        f = font("stamp", size)
        while d.textlength(line, font=f) > max_w and size > 200:
            size -= 10
            f = font("stamp", size)
        col = accent if i in spec.get("accent_lines", []) else cream
        # hard paper shadow, then cream type with ink outline
        outlined(d, (tx0 + 18, y + 22), line, f, (20, 26, 30), (20, 26, 30), 22)
        outlined(d, (tx0, y), line, f, col, ink, 22)
        y += round(size * 0.93)
    return canvas.convert("RGB")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("video")
    ap.add_argument("chars")
    ap.add_argument("out")
    a = ap.parse_args()
    spec = json.loads((Path(a.episode) / "youtube.json").read_text(encoding="utf-8"))["thumbnail"]
    img = compose(spec, grab_frame(Path(a.video), spec["frame_s"]), Path(a.chars))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    small = img.resize((1280, 720), Image.LANCZOS)
    small.save(out.with_name(out.stem + "_1280.jpg"), quality=90)
    print("wrote", out, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
