"""Style Pack preview: a palette sheet and one 1920x1080 test frame in the channel look.

  python -m paperstudio.preview <out_dir> [pack_id]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import paper
from .style import PACKS_DIR, StylePack, load

W, H = 1920, 1080


def _font(style: StylePack, role: str, size: int) -> ImageFont.ImageFont:
    for cand in (style.fonts[role], "DejaVuSerif-Bold.ttf", "DejaVuSerif.ttf"):
        try:
            return ImageFont.truetype(cand, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _piece(size, draw_fn) -> Image.Image:
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im))
    return im


def _place(canvas: Image.Image, art: Image.Image, xy, style: StylePack, seed: int, roughness: float = 1.0) -> None:
    p, pad = paper.paperize(art, style, seed, roughness=roughness)
    canvas.alpha_composite(p, (int(xy[0] - pad), int(xy[1] - pad)))


def _wave(w: int, h: int, amp: float, period: float, phase: float, color) -> Image.Image:
    def fn(d):
        pts = [(x, amp + amp * math.sin(x / period * 2 * math.pi + phase) + amp * 0.35 * math.sin(x / period * 5.1 + phase * 2))
               for x in range(0, w + 1, 8)]
        d.polygon(pts + [(w, h), (0, h)], fill=color)
    return _piece((w, h), fn)


def _cloud(w: int, h: int, color) -> Image.Image:
    def fn(d):
        d.ellipse([0, h * 0.35, w * 0.45, h], fill=color)
        d.ellipse([w * 0.2, 0, w * 0.65, h * 0.9], fill=color)
        d.ellipse([w * 0.5, h * 0.2, w, h], fill=color)
        d.rectangle([w * 0.15, h * 0.6, w * 0.85, h], fill=color)
    return _piece((w, h), fn)


def _leaf(w: int, h: int, color, vein) -> Image.Image:
    def fn(d):
        pts = [(w / 2 + math.sin(t) * w / 2 * (1 - abs(math.cos(t)) * 0.1), h * (1 - (t / math.pi))) for t in np.linspace(0, math.pi, 30)]
        pts += [(w - x, y) for x, y in reversed(pts)]
        d.polygon(pts, fill=color)
        d.line([(w / 2, h), (w / 2, h * 0.05)], fill=vein, width=5)
        for k in range(1, 6):
            y = h * (1 - k / 6.5)
            d.line([(w / 2, y + 40), (w * 0.15, y)], fill=vein, width=3)
            d.line([(w / 2, y + 40), (w * 0.85, y)], fill=vein, width=3)
    return _piece((w, h), fn)


def frame(style: StylePack) -> Image.Image:
    c = style.color
    cv = paper.sheet((W, H), c("teal"), style, seed=1)
    # lighter sky band at the top
    sky = paper.sheet((W, 520), c("sky_light"), style, seed=2)
    mask = Image.linear_gradient("L").resize((W, 520)).point(lambda v: 255 - v)
    cv.paste(sky, (0, 0), mask)
    _place(cv, _piece((150, 150), lambda d: d.ellipse([0, 0, 150, 150], fill=c("mustard"))), (1540, 110), style, 3)
    _place(cv, _cloud(420, 170, c("cream")), (120, 90), style, 4)
    _place(cv, _cloud(330, 140, c("cream")), (1180, 210), style, 5)
    # distant town
    def town(d):
        for i, (x, ww, hh) in enumerate([(0, 120, 120), (110, 90, 170), (190, 140, 110), (320, 70, 230), (380, 130, 140), (500, 110, 100)]):
            d.rectangle([x, 240 - hh, x + ww, 240], fill=c("teal_grey"))
            d.polygon([(x - 6, 240 - hh), (x + ww / 2, 240 - hh - 40), (x + ww + 6, 240 - hh)], fill=c("teal_grey"))
        d.polygon([(345, 10), (355, -40), (365, 10)], fill=c("teal_grey"))
    _place(cv, _piece((620, 240), town), (1100, 420), style, 6)
    # ship
    def hull(d):
        d.polygon([(0, 40), (560, 40), (500, 170), (60, 170)], fill=c("wood"))
        for y in range(60, 170, 22):
            d.line([(20 + (y - 40) * 0.46, y), (540 - (y - 40) * 0.46, y)], fill=c("bark"), width=4)
        d.rectangle([380, 0, 560, 45], fill=c("parchment"))
        for x in (420, 470, 520):
            d.ellipse([x - 12, 10, x + 12, 34], fill=c("ink"))
    _place(cv, _piece((8, 380), lambda d: d.rectangle([0, 0, 8, 380], fill=c("bark"))), (615, 230), style, 7, 0.3)
    _place(cv, _piece((8, 300), lambda d: d.rectangle([0, 0, 8, 300], fill=c("bark"))), (800, 310), style, 8, 0.3)
    _place(cv, _piece((260, 200), lambda d: d.polygon([(0, 0), (260, 0), (240, 200), (20, 200)], fill=c("cream"))), (490, 260), style, 9)
    _place(cv, _piece((200, 170), lambda d: d.polygon([(0, 0), (200, 20), (180, 170), (10, 160)], fill=c("parchment"))), (712, 330), style, 10)
    _place(cv, _piece((160, 190), lambda d: d.polygon([(0, 0), (160, 190), (0, 190)], fill=c("rust"))), (830, 340), style, 11)
    _place(cv, _piece((120, 130), lambda d: d.polygon([(120, 0), (120, 130), (0, 130)], fill=c("mustard"))), (480, 470), style, 12)
    _place(cv, _piece((60, 34), lambda d: d.polygon([(0, 0), (60, 8), (44, 17), (60, 30), (0, 34)], fill=c("rust"))), (623, 210), style, 13)
    _place(cv, _piece((560, 170), hull), (400, 600), style, 14)
    # sea, three layers back to front
    _place(cv, _wave(W + 40, 330, 26, 360, 0.4, c("sea_deep")), (-20, 720), style, 15)
    _place(cv, _wave(W + 40, 260, 30, 300, 2.0, c("teal_grey")), (-20, 830), style, 16)
    _place(cv, _wave(W + 40, 180, 34, 420, 4.1, c("night")), (-20, 930), style, 17)
    # foreground leaves
    _place(cv, _leaf(220, 430, c("rust"), c("ochre")), (1660, 740), style, 18)
    _place(cv, _leaf(170, 360, c("ochre"), c("parchment")), (1540, 820), style, 19)
    _place(cv, _leaf(200, 380, c("mustard"), c("wood")), (-40, 760), style, 20)
    # caption strip
    f = _font(style, "title", 46)
    text = "Boston Harbor, 1773"
    tw = int(ImageDraw.Draw(cv).textlength(text, font=f))
    strip = _piece((tw + 90, 86), lambda d: d.rectangle([0, 0, tw + 90, 86], fill=c(style.roles["caption_strip"])))
    _place(cv, strip, ((W - tw - 90) / 2, 120), style, 21)
    ImageDraw.Draw(cv).text(((W - tw) / 2, 135), text, font=f, fill=c(style.roles["text_on_light"]))
    return cv.convert("RGB")


def palette_sheet(style: StylePack) -> Image.Image:
    cols = 5
    names = list(style.palette)
    rows = math.ceil(len(names) / cols)
    cw, ch = 340, 260
    cv = paper.sheet((cols * cw + 40, rows * ch + 260), style.color("cream"), style, seed=30)
    f, fs = _font(style, "title", 30), _font(style, "body", 26)
    d = ImageDraw.Draw(cv)
    d.text((30, 20), f"Style Pack: {style.raw['name']} v{style.version}", font=f, fill=style.color("ink"))
    for i, n in enumerate(names):
        x, y = 30 + (i % cols) * cw, 90 + (i // cols) * ch
        _place(cv, _piece((300, 160), lambda dd, n=n: dd.rectangle([0, 0, 300, 160], fill=style.color(n))), (x, y), style, 40 + i)
        d = ImageDraw.Draw(cv)
        hx = "#{:02X}{:02X}{:02X}".format(*style.palette[n])
        d.text((x, y + 178), f"{n}  {hx}", font=fs, fill=style.color("ink"))
    y = 90 + rows * ch + 10
    checks = ", ".join(f"{a} on {b} {r:.1f}:1" for a, b, r in style.text_checks())
    d.text((30, y), "Contrast: " + checks, font=_font(style, "body", 22), fill=style.color("ink"))
    return cv.convert("RGB")


def main(out: Path, pack_id: str = "paper_storybook") -> None:
    style = load(pack_id, PACKS_DIR)
    out.mkdir(parents=True, exist_ok=True)
    frame(style).save(out / "style_frame.png")
    palette_sheet(style).save(out / "palette_sheet.png")
    print(f"wrote {out}/style_frame.png, palette_sheet.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]), *(sys.argv[2:3]))
