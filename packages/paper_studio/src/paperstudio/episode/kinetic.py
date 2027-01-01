"""Moving text on paper: chapter cards, typed labels, ink stamps, rising titles, word-by-word quotes,
and the torn-paper wipe between scenes. Every element is a pure function of time, so any frame can be
rendered on its own (parallel chunks, re-renders of one scene)."""

from __future__ import annotations

from zlib import crc32

from PIL import Image, ImageDraw

from .. import paper
from ..style import StylePack
from .kit import H, Sprite, W, back_out, cut, ease_out, font, paste_clipped, rgba, smooth

HOLD = {"label": 4.5, "stamp": 3.6, "title": 4.2, "quote": 5.5}


class Kinetic:
    def __init__(self, style: StylePack):
        self.style = style
        self._cache: dict = {}

    # ------------------------------------------------------------ chapter card
    def chapter(self, frame: Image.Image, text: str, t: float, dur: float = 4.4) -> None:
        """Torn banner drops from the top, holds, lifts away."""
        if t < 0 or t > dur:
            return
        sp = self._banner(text)
        u_in = back_out(t / 0.7, 1.2)
        u_out = smooth((t - (dur - 0.6)) / 0.6)
        y = -sp.size[1] + (sp.size[1] + 90) * u_in - (sp.size[1] + 120) * u_out
        sp.paste(frame, (W / 2 - (sp.size[0] - 2 * sp.pad) / 2, y))

    def _banner(self, text: str) -> Sprite:
        key = ("banner", text)
        if key not in self._cache:
            f = font("title", 64)
            num, _, rest = text.partition(". ")
            tw = int(ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(rest or text, font=f))
            w, h = tw + 220, 170

            def draw(d):
                d.rectangle([0, 0, w, h], fill=rgba(self.style, "cream"))
                d.rectangle([14, 14, w - 14, h - 14], outline=rgba(self.style, "rust"), width=4)
                if rest:
                    d.text((w / 2, 46), f"CHAPTER {num}", font=font("type", 30), fill=rgba(self.style, "rust"), anchor="mm")
                d.text((w / 2, 108 if rest else h / 2), rest or text, font=f, fill=rgba(self.style, "ink"), anchor="mm")
            self._cache[key] = cut((w, h), draw, self.style, seed=crc32(text.encode()) % 997, rough=0.9)
        return self._cache[key]

    # ------------------------------------------------------------ kinetic styles
    def draw(self, frame: Image.Image, style_name: str, text: str, t: float, pos: tuple[float, float] | None = None,
             dur: float | None = None) -> None:
        dur = dur or HOLD[style_name]
        if t < 0 or t > dur:
            return
        getattr(self, "_" + style_name)(frame, text, t, dur, pos)

    def _label(self, frame, text, t, dur, pos):
        """Paper tag slides in from the left, text types on, tag slides out."""
        f = font("type", 40)
        x0, y0 = pos or (90, 120)
        tw = ImageDraw.Draw(frame).textlength(text, font=f)
        tag = self._tag(int(tw) + 90, 84)
        slide = (1 - ease_out(t / 0.45)) * -(tw + 200) + smooth((t - dur + 0.45) / 0.45) * -(tw + 200)
        tag.paste(frame, (x0 + slide, y0))
        n = int(len(text) * min(1, max(0, (t - 0.3) / 0.9)))
        d = ImageDraw.Draw(frame)
        d.text((x0 + slide + 52, y0 + 42), text[:n], font=f, fill=rgba(self.style, "ink"), anchor="lm")
        d.ellipse([x0 + slide + 16, y0 + 32, x0 + slide + 36, y0 + 52], fill=rgba(self.style, "rust"))  # pin

    def _tag(self, w, h) -> Sprite:
        key = ("tag", w // 20)
        if key not in self._cache:
            ww = (w // 20 + 1) * 20
            self._cache[key] = cut((ww, h), lambda d: d.rectangle([0, 0, ww, h], fill=rgba(self.style, "cream")),
                                   self.style, seed=w % 101, rough=0.8)
        return self._cache[key]

    def _stamp(self, frame, text, t, dur, pos):
        """Ink stamp: falls from large to size with a small overshoot and a tilt, then fades."""
        key = ("stamp", text)
        if key not in self._cache:
            f = font("stamp", 120)
            tw = int(ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(text, font=f))
            im = Image.new("RGBA", (tw + 80, 170), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            col = rgba(self.style, "rust")
            d.rounded_rectangle([6, 6, tw + 74, 164], 18, outline=col, width=10)
            d.text((tw / 2 + 40, 88), text, font=f, fill=col, anchor="mm")
            tex = paper.texture(im.size, self.style, seed=len(text))  # patchy ink
            a = im.getchannel("A")
            import numpy as np
            arr = np.asarray(a, np.float32) * np.clip((tex - 0.86) * 6, 0.45, 1.0)
            im.putalpha(Image.fromarray(arr.astype("uint8")))
            self._cache[key] = im.rotate(-5, expand=True, resample=Image.BICUBIC)
        im = self._cache[key]
        u = t / 0.32
        s = 1.0 + (1.9 * (1 - min(u, 1)) ** 2 if u < 1 else 0.0)
        a = min(1.0, u * 1.5) * (1 - smooth((t - dur + 0.5) / 0.5))
        cx, cy = pos or (W / 2, H * 0.3)
        if s > 1.01:
            im2 = im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
        else:
            im2 = im
        if a < 0.99:
            im2 = im2.copy()
            im2.putalpha(im2.getchannel("A").point(lambda v: int(v * a)))
        paste_clipped(frame, im2, int(cx - im2.width / 2), int(cy - im2.height / 2))

    def _title(self, frame, text, t, dur, pos):
        """Letters rise and settle one after another."""
        f = font("title", 96)
        cx, cy = pos or (W / 2, H * 0.22)
        d = ImageDraw.Draw(frame)
        total = d.textlength(text, font=f)
        x = cx - total / 2
        out = smooth((t - dur + 0.6) / 0.6)
        for i, ch in enumerate(text):
            u = ease_out((t - i * 0.04) / 0.5)
            if u > 0:
                a = int(255 * u * (1 - out))
                y = cy + (1 - u) * 50 - out * 30
                d.text((x + 4, y + 5), ch, font=f, fill=(20, 26, 30, a // 3), anchor="lm")
                d.text((x, y), ch, font=f, fill=rgba(self.style, "cream", a), anchor="lm",
                       stroke_width=3, stroke_fill=rgba(self.style, "ink", a))
            x += d.textlength(ch, font=f)

    def _quote(self, frame, text, t, dur, pos):
        """Italic line on a paper strip, words appear one at a time."""
        f = font("italic", 54)
        words = text.split()
        d = ImageDraw.Draw(frame)
        tw = d.textlength(text, font=f)
        cx, cy = pos or (W / 2, H * 0.8)
        strip = self._tag(int(tw) + 120, 110)
        a_out = smooth((t - dur + 0.5) / 0.5)
        strip.paste(frame, (cx - (strip.size[0] - 2 * strip.pad) / 2, cy - 55 + a_out * 160))
        x = cx - tw / 2
        for i, wd in enumerate(words):
            u = smooth((t - 0.25 - i * 0.22) / 0.3)
            if u > 0:
                d.text((x, cy + (1 - u) * 14 + a_out * 160), wd, font=f, fill=rgba(self.style, "ink", int(255 * u)),
                       anchor="lm")
            x += d.textlength(wd + " ", font=f)


# ------------------------------------------------------------------ transitions
_SHEETS: dict = {}


def _wipe_sheet(style_id: str, seed: int, style: StylePack) -> Image.Image:
    if (style_id, seed) in _SHEETS:
        return _SHEETS[(style_id, seed)]
    w = W + 260
    im = Image.new("RGBA", (w, H + 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle([0, 0, w, H + 40], fill=rgba(style, "parchment"))
    out, _pad = paper.paperize(im, style, seed=seed, shadow=True, roughness=2.2)
    _SHEETS[(style_id, seed)] = out
    return out


def wipe(frame: Image.Image, style: StylePack, u: float, entering: bool) -> None:
    """Torn paper sheet: u 0..1. entering=True covers the frame from the right; False uncovers to the left."""
    if u <= 0 or u >= 1 and not entering:
        return
    sheet = _wipe_sheet(style.id, 77, style)
    e = smooth(u)
    x = (W + 40) * (1 - e) - 130 if entering else -(W + 400) * e - 130
    paste_clipped(frame, sheet, int(x), -40)
