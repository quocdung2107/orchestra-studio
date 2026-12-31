"""Topic-specific thumbnail layouts, so episodes don't all share one look.

Selected with "layout" in the youtube.json thumbnail block (default "classic", the original look):

  cameo     coloured paper with torn rays, the character in an oval frame (portrait episodes)
  document  a tilted parchment sheet with handwriting and signatures, a red stamp, the character cut out
  split     a sharp episode still on one side behind a torn edge, a solid paper slab with the hook
  evidence  a sharp still (map or object) under a pinned label card and a red circle
  plate     a paper dinner plate piled with food icons beside the hook (food and everyday-life topics)
  banner    a full-bleed sharp still crossed by a tilted torn paper banner carrying the hook (places, maps)
  letter    a handwritten letter page with the quoted line, a wax seal and quill, the character beside it
  versus    two characters face to face across a torn diagonal between two paper colours (encounters)

Shared keys: "text" (lines), "accent_lines", "tag", "bg" (palette name), "font" (stamp|title|hand|type).
"""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .. import paper
from ..episode.kit import font

W, H = 3840, 2160


def _col(style, v):
    return tuple(v) if isinstance(v, (list, tuple)) else style.color(v)


def paper_bg(style, base, seed: int, grain: float = 10.0) -> Image.Image:
    rng = np.random.default_rng(seed)
    c = np.array(_col(style, base), np.float32)
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    r = np.hypot(xx / (W / 4) - 0.5, yy / (H / 4) - 0.5)
    shade = 1.08 - 0.45 * r ** 1.4
    a = c[None, None, :] * shade[..., None] + rng.normal(0, grain, (H // 4, W // 4, 1))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB").resize((W, H), Image.BICUBIC)
    fib = Image.fromarray((rng.random((H, W)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    im = Image.blend(im, Image.merge("RGB", (fib, fib, fib)), 0.05)
    return im.convert("RGBA")


def torn(size, color, style, seed, rough=1.0) -> Image.Image:
    img, _ = paper.paperize(Image.new("RGBA", size, tuple(color) + (255,)), style, seed=seed, shadow=True,
                            roughness=rough)
    return img


def rays(canvas, centre, color, n, seed, alpha=90):
    rng = random.Random(seed)
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = centre
    R = W * 1.2
    for i in range(n):
        a0 = (i / n) * 2 * math.pi + rng.uniform(-0.03, 0.03)
        w = (math.pi / n) * rng.uniform(0.55, 0.8)
        pts = [(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
               (cx + R * math.cos(a0 + w), cy + R * math.sin(a0 + w))]
        d.polygon(pts, fill=tuple(color) + (alpha,))
    canvas.alpha_composite(lay)


def fit_lines(d, lines, role, max_w, size0, min_size=150):
    out = []
    for line in lines:
        size = size0
        f = font(role, size)
        while d.textlength(line, font=f) > max_w and size > min_size:
            size -= 8
            f = font(role, size)
        out.append((line, f, size))
    return out


def hook(canvas, spec, style, x, y, max_w, size0=430, align="left", role=None, dark=False):
    d = ImageDraw.Draw(canvas)
    role = role or spec.get("font", "stamp")
    ink, cream = style.color("ink"), style.color("cream")
    accent = _col(style, spec.get("accent", "rust"))
    fill_main = ink if dark else cream
    lead = 0.93 if role == "stamp" else 1.08
    for i, (line, f, size) in enumerate(fit_lines(d, spec["text"], role, max_w, size0)):
        tw = d.textlength(line, font=f)
        tx = x if align == "left" else x + (max_w - tw) / 2
        col = accent if i in spec.get("accent_lines", []) else fill_main
        if not dark:
            d.text((tx + 16, y + 20), line, font=f, fill=(20, 26, 30), stroke_width=20, stroke_fill=(20, 26, 30))
            d.text((tx, y), line, font=f, fill=col, stroke_width=20, stroke_fill=ink)
        else:
            d.text((tx + 8, y + 10), line, font=f, fill=(0, 0, 0, 90))
            d.text((tx, y), line, font=f, fill=col)
        y += round(size * lead)
    return y


def tag_strip(canvas, text, style, x, y, color, seed=7, size=140):
    d = ImageDraw.Draw(canvas)
    tf = font("stamp", size)
    tw = d.textlength(text, font=tf)
    strip = torn((round(tw + 110), round(size * 1.38)), _col(style, color), style, seed)
    canvas.alpha_composite(strip, (x - 40, y - 30))
    ImageDraw.Draw(canvas).text((x + 15, y - 2), text, font=tf, fill=style.color("cream"))
    return y + round(size * 1.7)


def oval_mask(w, h, ss=2):
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).ellipse((0, 0, w * ss - 1, h * ss - 1), fill=255)
    return m.resize((w, h), Image.LANCZOS)


def cameo(canvas, fig, style, box, ring="ochre", inner="parchment", seed=3, zoom=2.1, flip=False):
    """Oval portrait frame: torn ring, inner paper, the figure's upper body clipped to the oval."""
    x0, y0, w, h = box
    sh = Image.new("RGBA", (w + 160, h + 160), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((80, 100, w + 80, h + 100), fill=(10, 14, 18, 150))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)), (x0 - 80, y0 - 60))
    for pad, col in ((70, ring), (44, "ink"), (30, "cream")):
        m = oval_mask(w + 2 * pad, h + 2 * pad)
        lay = Image.new("RGBA", m.size, _col(style, col) + (255,))
        lay.putalpha(m)
        canvas.alpha_composite(lay, (x0 - pad, y0 - pad))
    inside = paper_bg(style, inner, seed, grain=6).resize((w, h))
    # soft stipple ring like an engraving's oval
    iw = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    di = ImageDraw.Draw(iw)
    rng = random.Random(seed)
    for _ in range(2200):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.78, 1.0)
        px, py = w / 2 + math.cos(a) * w / 2 * rr, h / 2 + math.sin(a) * h / 2 * rr
        di.ellipse((px - 3, py - 3, px + 3, py + 3), fill=_col(style, "bark") + (110,))
    inside.alpha_composite(iw)
    k = (h * zoom) / fig.height
    f = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
    if flip:
        f = f.transpose(Image.FLIP_LEFT_RIGHT)
    inside.alpha_composite(f, (round(w / 2 - f.width / 2), round(h * 0.12)))
    inside.putalpha(oval_mask(w, h))
    canvas.alpha_composite(inside, (x0, y0))


def parchment_sheet(style, size, seed, lines=9, signatures=0, title=None):
    w, h = size
    sheet = paper_bg(style, "parchment", seed, grain=7).resize((w, h))
    d = ImageDraw.Draw(sheet)
    rng = random.Random(seed)
    ink = style.color("bark")
    y = 120
    if title:
        tf = font("title", 120)
        d.text(((w - d.textlength(title, font=tf)) / 2, y), title, font=tf, fill=style.color("ink"))
        y += 220
    for _ in range(lines):  # scribbled handwriting rows
        x = 110
        while x < w - 160:
            seg = rng.randint(60, 210)
            pts = [(x + i * 6, y + 18 * math.sin(i * 0.9 + rng.random()) + rng.uniform(-4, 4))
                   for i in range(seg // 6)]
            d.line(pts, fill=ink + (200,), width=7)
            x += seg + rng.randint(30, 60)
        y += 92
    for i in range(signatures):  # loopy signatures in two columns
        cx = 140 + (i % 2) * (w // 2)
        cy = y + 40 + (i // 2) * 105
        if cy > h - 90:
            break
        pts = []
        for t in range(70):
            u = t / 69
            pts.append((cx + u * (w * 0.36), cy + 30 * math.sin(u * rng.uniform(9, 15)) * (1 - u * 0.4)))
        d.line(pts, fill=style.color("ink") + (230,), width=8)
    img, _ = paper.paperize(sheet, style, seed=seed, shadow=True, roughness=0.8)
    return img


def stamp(text, style, size=260, color="rust", angle=-12):
    f = font("stamp", size)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    tw = tmp.textlength(text, font=f)
    w, h = round(tw + size * 0.9), round(size * 1.45)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = _col(style, color)
    d.rounded_rectangle((12, 12, w - 12, h - 12), radius=30, outline=c + (235,), width=22)
    d.text(((w - tw) / 2, size * 0.18), text, font=f, fill=c + (235,))
    rng = np.random.default_rng(5)
    a = np.asarray(im).copy()
    holes = rng.random(a.shape[:2]) < 0.12
    a[..., 3] = np.where(holes, a[..., 3] * 0.25, a[..., 3]).astype(np.uint8)
    return Image.fromarray(a, "RGBA").rotate(angle, expand=True, resample=Image.BICUBIC)


def sharp_frame(frame, zoom, centre, size):
    fw, fh = frame.size
    tw, th = size
    ar = tw / th
    ch = fh / zoom
    cw = ch * ar
    if cw > fw:
        cw = fw
        ch = cw / ar
    x0 = min(max(0, centre[0] * fw - cw / 2), fw - cw)
    y0 = min(max(0, centre[1] * fh - ch / 2), fh - ch)
    return frame.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize(size, Image.LANCZOS)


# ---------------------------------------------------------------------------- layouts
def layout_cameo(spec, frame, figs, style):
    canvas = paper_bg(style, spec.get("bg", "sea_deep"), 11)
    side = spec.get("char_side", "right")
    cw, chh = round(W * 0.36), round(H * 0.82)
    cx0 = W - cw - 230 if side == "right" else 230
    rays(canvas, (cx0 + cw / 2, H * 0.5), _col(style, spec.get("ray", "mustard")), 22, 4, alpha=46)
    for i, pr in enumerate(spec.get("sheets", [])):  # loose papers behind the cameo
        sh = parchment_sheet(style, (900, 1150), 20 + i, lines=7, signatures=pr.get("signatures", 0))
        sh = sh.rotate(pr.get("angle", 8), expand=True, resample=Image.BICUBIC)
        canvas.alpha_composite(sh, (round(W * pr["x"]), round(H * pr["y"])))
    cameo(canvas, figs[0], style, (cx0, round(H * 0.09), cw, chh), ring=spec.get("ring", "ochre"),
          zoom=spec.get("cameo_zoom", 2.1), flip=spec.get("flip", side == "right"))
    tx = 170 if side == "right" else cx0 + cw + 200
    max_w = (cx0 - 330) if side == "right" else W - tx - 150
    y = round(H * 0.12)
    if spec.get("tag"):
        y = tag_strip(canvas, spec["tag"], style, tx, y, spec.get("accent", "rust"))
    hook(canvas, spec, style, tx, y, max_w, size0=spec.get("size", 380), role=spec.get("font", "title"))
    if spec.get("stamp"):
        st = stamp(spec["stamp"], style, 210, spec.get("stamp_color", "rust"), -9)
        canvas.alpha_composite(st, (round(cx0 + cw * 0.45), round(H * 0.72)))
    return canvas


def layout_document(spec, frame, figs, style):
    canvas = paper_bg(style, spec.get("bg", "bark"), 12)
    sheet = parchment_sheet(style, (2500, 2500), 31, lines=6, signatures=spec.get("signatures", 18),
                            title=spec.get("doc_title"))
    sheet = sheet.rotate(spec.get("angle", -5), expand=True, resample=Image.BICUBIC)
    canvas.alpha_composite(sheet, (round(W * 0.2), -260))
    fig = figs[0]
    k = H * spec.get("char_height", 0.95) / fig.height
    fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
    canvas.alpha_composite(fig, (round(W * spec.get("char_x", 0.78) - fig.width / 2), H - fig.height + 60))
    y = 150
    if spec.get("tag"):
        y = tag_strip(canvas, spec["tag"], style, 150, y, spec.get("accent", "rust"))
    hook(canvas, spec, style, 150, y, W * 0.55, size0=spec.get("size", 420))
    if spec.get("stamp"):
        canvas.alpha_composite(stamp(spec["stamp"], style, 300), (round(W * 0.42), round(H * 0.6)))
    return canvas


def layout_split(spec, frame, figs, style):
    canvas = paper_bg(style, spec.get("bg", "teal"), 13)
    side = spec.get("photo_side", "right")
    pw = round(W * 0.56)
    ph = sharp_frame(frame, spec.get("frame_zoom", 1.25), tuple(spec.get("frame_xy", [0.5, 0.5])), (pw, H))
    ph = ph.convert("RGBA")
    edge = torn((pw + 80, H + 200), (255, 255, 255), style, 9, rough=1.6).getchannel("A")
    edge = edge.crop((40, 100, pw + 40, H + 100))
    ph.putalpha(edge)
    px = W - pw if side == "right" else 0
    canvas.alpha_composite(ph, (px, 0))
    if figs:
        fig = figs[0]
        k = H * spec.get("char_height", 0.9) / fig.height
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        if side == "right":
            fig = fig.transpose(Image.FLIP_LEFT_RIGHT)
        fx = px - fig.width * 0.45 if side == "right" else pw - fig.width * 0.55
        canvas.alpha_composite(fig, (round(fx), H - fig.height + 40))
    tx = 150 if side == "right" else pw + 150
    y = 200
    if spec.get("tag"):
        y = tag_strip(canvas, spec["tag"], style, tx, y, spec.get("accent", "rust"))
    hook(canvas, spec, style, tx, y, W - pw - 330, size0=spec.get("size", 400), role=spec.get("font", "stamp"))
    return canvas


def layout_evidence(spec, frame, figs, style):
    ph = sharp_frame(frame, spec.get("frame_zoom", 1.15), tuple(spec.get("frame_xy", [0.5, 0.5])), (W, H))
    canvas = ph.convert("RGBA")
    a = np.asarray(canvas, np.float32)
    x = np.linspace(0, 1, W, dtype=np.float32)
    a[..., :3] *= (0.55 + 0.45 * np.clip(x * 1.6, 0, 1))[None, :, None]
    canvas = Image.fromarray(a.astype(np.uint8), "RGBA")
    if spec.get("circle"):
        cx, cy, r = spec["circle"]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for k in range(3):
            o = k * 14
            d.ellipse((W * cx - r - o, H * cy - r * 0.8 + o, W * cx + r + o, H * cy + r * 0.8 - o),
                      outline=_col(style, "rust") + (230,), width=26)
        canvas.alpha_composite(lay)
    card = torn((round(W * 0.47), round(H * 0.74)), style.color("cream"), style, 21)
    card = card.rotate(2.5, expand=True, resample=Image.BICUBIC)
    canvas.alpha_composite(card, (90, 120))
    pin = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    ImageDraw.Draw(pin).ellipse((10, 10, 110, 110), fill=_col(style, "rust") + (255,))
    canvas.alpha_composite(pin, (round(W * 0.24), 120))
    y = 380
    if spec.get("tag"):
        y = tag_strip(canvas, spec["tag"], style, 260, y, spec.get("accent", "teal"))
    hook(canvas, spec, style, 260, y, W * 0.4, size0=spec.get("size", 360), dark=True)
    return canvas


def layout_versus(spec, frame, figs, style):
    """Encounter episodes: left and right halves in two paper colours split by a torn diagonal, a character
    on each side facing the other, the hook across the top and an optional stamp between them."""
    left = paper_bg(style, spec.get("bg", "teal"), 17)
    right = paper_bg(style, spec.get("bg2", "rust"), 19)
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    rng = random.Random(5)
    top, bot = W * 0.56, W * 0.44
    pts = [(top + rng.uniform(-30, 30), 0)]
    for k in range(1, 24):
        f = k / 24
        pts.append((top + (bot - top) * f + rng.uniform(-36, 36), H * f))
    pts += [(bot, H), (W, H), (W, 0)]
    md.polygon(pts, fill=255)
    canvas = Image.composite(right, left, mask.filter(ImageFilter.GaussianBlur(2)))
    edge = ImageDraw.Draw(canvas)
    edge.line(pts[:25], fill=style.color("cream") + (255,), width=26)
    for i, fig in enumerate(figs[:2]):
        k = H * spec.get("char_height", 1.25) / fig.height
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        if i == 0:
            fx = W * spec.get("left_x", 0.19) - fig.width / 2
        else:
            fig = fig.transpose(Image.FLIP_LEFT_RIGHT)
            fx = W * spec.get("right_x", 0.81) - fig.width / 2
        canvas.alpha_composite(fig, (round(fx), round(H * spec.get("head_y", 0.1))))
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for y in range(0, 900, 6):
        sd.rectangle([0, y, W, y + 6], fill=(10, 14, 18, round(150 * (1 - y / 900) ** 1.5)))
    canvas.alpha_composite(shade)
    hook(canvas, spec, style, round(W * 0.3), 160, round(W * 0.4), size0=spec.get("size", 380), align="center")
    if spec.get("stamp"):
        st = stamp(spec["stamp"], style, spec.get("stamp_size", 300), color=spec.get("stamp_color", "cream"), angle=-8)
        canvas.alpha_composite(st, (round(W / 2 - st.width / 2), round(H * 0.7)))
    return canvas


def layout_banner(spec, frame, figs, style):
    ph = sharp_frame(frame, spec.get("frame_zoom", 1.2), tuple(spec.get("frame_xy", [0.5, 0.5])), (W, H))
    canvas = ph.convert("RGBA")
    band = torn((round(W * 0.74), round(H * 0.56)), _col(style, spec.get("band", "cream")), style, 23, rough=1.3)
    lay = Image.new("RGBA", band.size, (0, 0, 0, 0))
    lay.alpha_composite(band)
    if spec.get("tag"):
        tag_strip(lay, spec["tag"], style, 120, 70, spec.get("accent", "rust"))
    hook(lay, spec, style, 120, 250 if spec.get("tag") else 120, band.width - 240, size0=spec.get("size", 360), dark=True)
    lay = lay.rotate(spec.get("angle", 4), expand=True, resample=Image.BICUBIC)
    canvas.alpha_composite(lay, (60, round(H * 0.42 - lay.height / 2)))
    if figs:
        fig = figs[0]
        k = H * spec.get("char_height", 0.95) / fig.height
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS).transpose(Image.FLIP_LEFT_RIGHT)
        canvas.alpha_composite(fig, (round(W * spec.get("char_x", 0.86) - fig.width / 2), H - fig.height + 40))
    if spec.get("stamp"):
        st = stamp(spec["stamp"], style, spec.get("stamp_size", 280), color=spec.get("stamp_color", "rust"), angle=-10)
        canvas.alpha_composite(st, (round(W * 0.5), round(H * 0.7)))
    return canvas


def layout_plate(spec, frame, figs, style):
    from ..episode.inserts import icon_image
    canvas = paper_bg(style, spec.get("bg", "rust"), 29)
    rays(canvas, (W * 0.7, H * 0.52), _col(style, spec.get("ray", "mustard")), 22, 6, alpha=40)
    r = round(H * 0.42)
    cx, cy = round(W * 0.7), round(H * 0.54)
    plate = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    pd.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=style.color("cream") + (255,))
    pd.ellipse([r * 0.16, r * 0.16, r * 1.84, r * 1.84], outline=_col(style, "parchment") + (255,), width=26)
    plate, _ = paper.paperize(plate, style, seed=31, shadow=True, roughness=0.4)
    canvas.alpha_composite(plate, (cx - plate.width // 2, cy - plate.height // 2))
    icons = spec.get("icons", ["tomato", "potato", "corn", "chili"])
    n = len(icons)
    for i, name in enumerate(icons):
        a = math.radians(-90 + 360 * i / n + 20)
        size = round(r * 0.78)
        ic = icon_image(name, style, size)
        ic = ic.rotate(-25 + 50 * (i % 2), expand=True, resample=Image.BICUBIC)
        canvas.alpha_composite(ic, (round(cx + r * 0.42 * math.cos(a) - ic.width / 2), round(cy + r * 0.42 * math.sin(a) - ic.height / 2)))
    y = 260
    if spec.get("tag"):
        y = tag_strip(canvas, spec["tag"], style, 180, y, spec.get("accent", "mustard"))
    hook(canvas, spec, style, 180, y, round(W * 0.42), size0=spec.get("size", 400))
    if spec.get("stamp"):
        st = stamp(spec["stamp"], style, spec.get("stamp_size", 260), color=spec.get("stamp_color", "cream"), angle=-8)
        canvas.alpha_composite(st, (200, round(H * 0.72)))
    return canvas


def layout_letter(spec, frame, figs, style):
    """A big handwritten letter page with a wax seal and a quill; the hook is the quoted line in a hand font,
    a short torn tag answers it, the character stands at the side (letters, diaries, speeches)."""
    canvas = paper_bg(style, spec.get("bg", "sea_deep"), 41)
    rays(canvas, (W * 0.38, H * 0.5), _col(style, spec.get("ray", "teal")), 20, 9, alpha=36)
    pw, ph = round(W * 0.6), round(H * 0.86)
    sheet = paper_bg(style, "parchment", 42, grain=7).resize((pw, ph))
    d = ImageDraw.Draw(sheet)
    ink = style.color("bark")
    rng = random.Random(43)
    d.text((110, 70), spec.get("dateline", ""), font=font("hand", 120), fill=ink + (220,))
    y = 260
    for _ in range(3):  # scribbled lines above the quote
        x = 110
        while x < pw - 160:
            seg = rng.randint(80, 240)
            d.line([(x + i * 7, y + 16 * math.sin(i * 0.8 + rng.random())) for i in range(seg // 7)], fill=ink + (150,), width=7)
            x += seg + rng.randint(30, 60)
        y += 100
    qy = y + 30
    for line, f, size in fit_lines(d, spec["text"], "hand", pw - 260, spec.get("size", 420), 200):
        d.text((130, qy), line, font=f, fill=style.color("ink"))
        qy += round(size * 1.0)
    d.line([(130, qy + 10), (pw - 300, qy + 24)], fill=_col(style, spec.get("accent", "rust")) + (255,), width=22)
    for _ in range(2):
        x, y = 110, qy + 120
        while x < pw - 160 and y < ph - 80:
            seg = rng.randint(80, 240)
            d.line([(x + i * 7, y + 16 * math.sin(i * 0.8 + rng.random())) for i in range(seg // 7)], fill=ink + (150,), width=7)
            x += seg + rng.randint(30, 60)
        qy += 100
    seal = Image.new("RGBA", (360, 360), (0, 0, 0, 0))
    sd = ImageDraw.Draw(seal)
    rc = _col(style, "rust")
    sd.ellipse([20, 20, 340, 340], fill=rc + (255,))
    sd.ellipse([70, 70, 290, 290], outline=tuple(max(0, v - 50) for v in rc) + (255,), width=16)
    sd.text((180, 180), spec.get("seal", "A"), font=font("title", 170), fill=tuple(max(0, v - 60) for v in rc) + (255,), anchor="mm")
    sheet.alpha_composite(seal, (pw - 420, 60))
    sheet, _ = paper.paperize(sheet, style, seed=44, shadow=True, roughness=0.6)
    sheet = sheet.rotate(spec.get("angle", 3), expand=True, resample=Image.BICUBIC)
    canvas.alpha_composite(sheet, (90, round(H * 0.5 - sheet.height / 2)))
    qd = ImageDraw.Draw(canvas)  # a quill lying across the corner of the page
    qx, qy0 = round(W * 0.53), round(H * 0.3)
    qd.line([(qx, qy0 + 700), (qx + 330, qy0)], fill=style.color("ink") + (255,), width=12)
    qd.polygon([(qx + 120, qy0 + 420), (qx + 330, qy0 - 20), (qx + 380, qy0 + 60), (qx + 200, qy0 + 450)], fill=style.color("cream") + (255,))
    if figs:
        fig = figs[0]
        k = H * spec.get("char_height", 0.98) / fig.height
        fig = fig.resize((round(fig.width * k), round(fig.height * k)), Image.LANCZOS)
        if spec.get("flip", True):
            fig = fig.transpose(Image.FLIP_LEFT_RIGHT)
        canvas.alpha_composite(fig, (round(W * spec.get("char_x", 0.82) - fig.width / 2), H - fig.height + 50))
    if spec.get("tag"):
        tag_strip(canvas, spec["tag"], style, round(W * spec.get("tag_x", 0.46)), round(H * spec.get("tag_y", 0.8)),
                  spec.get("tag_color", "rust"), size=spec.get("tag_size", 190))
    return canvas


LAYOUTS = {"cameo": layout_cameo, "document": layout_document, "split": layout_split, "evidence": layout_evidence, "versus": layout_versus, "banner": layout_banner, "plate": layout_plate, "letter": layout_letter}
