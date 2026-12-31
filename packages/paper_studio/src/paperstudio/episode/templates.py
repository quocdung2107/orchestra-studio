"""Reusable scene templates: any episode is built from script.json data, no per-episode painting code.

T01 proved the pipeline with bespoke scenes. These templates are the Style Pack's scene vocabulary for
regular episodes (CHANNEL_PLAN §3): an episode only writes data.

  stage     a set (town, shop, study, storm, hall, harbor, field, mounds, kitchen, cliff, fort, village, greathouse) + a cast of kit characters + props;
            per line: {"act": {"who": 0, "do": "walk|gesture|idle|point", "to": 0.7}, "show": "kite"}
  cards     paper cards with an icon, a title and a short line, one card per line that has "card"
  document  a parchment page: headline, a typed quote per line ("quote"), optional "snake" (Join, or Die)
  timeline  a strip of years; per line {"year": "1776", "label": "..."}, the strip slides to the current year
  board     two columns of notes; per line {"note": {"col": 0, "text": "..."}}, column titles in sc["columns"]
  titlecard a set behind the episode title and subtitle
  mapscene  a full-screen paper map; per line "view", "pin", "route", "label"
  portrait  a character's head and shoulders in an oval frame, with name, source line and per-line "fact"

Everything that carries words registers a keep box, so the camera can push in without cropping it.
"""

from __future__ import annotations

import math

from PIL import Image, ImageDraw

from . import dressing, props
from .inserts import icon_image
from .kit import H, Particles, W, back_out, clamp, cut, ease_out, font, smooth, vertical_gradient, window
from .scenes import Parallax, Scene, _hills, gesture, idle, walk

GROUND = 935


def _wrap(text: str, fnt, width: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if fnt.getlength(nxt) <= width:
            cur = nxt
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ sets
class SetPainter:
    """Cuts one set once; paint(t, cam) returns a fresh frame."""

    def __init__(self, scene: Scene, name: str):
        self.s, self.name, st = scene, name, scene.style
        self.par = Parallax()
        self.rain = self.flash = None
        c = scene.c
        self.extra = {}
        if dressing.build(self, scene, name):  # v2 dressed set (denser, with ambient life)
            self.v2 = True
            return
        self.v2 = False
        if name in ("town", "harbor", "field", "storm", "mounds", "cliff", "fort", "village", "greathouse"):
            sky = {"town": ("sky_light", "cream"), "harbor": ("sky_light", "parchment"), "field": ("mustard", "cream"),
                   "storm": ("night", "sea_deep"), "mounds": ("mustard", "cream"),
                   "cliff": ("sky_light", "cream"), "fort": ("sky_light", "parchment"),
                   "village": ("mustard", "cream"), "greathouse": ("sky_light", "cream")}[name]
            self.bg = vertical_gradient((W, H), st.color(sky[0]), st.color(sky[1]), scene.bgst, seed=300)
            far = "sea_deep" if name == "storm" else "teal_grey"
            self.par.add(_hills(st, 2600, H, 700, 160, far, 301, 7), 0.15)
        else:
            wall = {"shop": ("parchment", "ochre"), "study": ("cream", "parchment"), "hall": ("cream", "parchment"),
                    "kitchen": ("ochre", "wood"), "smokehouse": ("bark", "night")}[name]
            self.bg = vertical_gradient((W, H), st.color(wall[0]), st.color(wall[1]), scene.bgst, seed=310)
        d = ImageDraw.Draw(self.bg)
        if name == "town":
            houses = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            hd = ImageDraw.Draw(houses)
            x, k = 0, 0
            while x < 2600:
                w, h = 230 + (k * 53) % 90, 330 + (k * 97) % 170
                col = ("rust", "wood", "bark", "ochre")[k % 4]
                hd.rectangle([x, GROUND - h, x + w - 12, GROUND], fill=c(col))
                hd.polygon([(x - 10, GROUND - h), (x + (w - 12) / 2, GROUND - h - 90), (x + w - 2, GROUND - h)], fill=c("ink"))
                for r in range(2):
                    for q in range(3):
                        wx, wy = x + 26 + q * (w - 70) / 2.6, GROUND - h + 50 + r * 110
                        hd.rectangle([wx, wy, wx + 38, wy + 60], fill=c("cream"))
                hd.rectangle([x + w / 2 - 34, GROUND - 120, x + w / 2 + 22, GROUND], fill=c("ink"))
                x, k = x + w, k + 1
            self.par.add(_cutimg(scene, houses, 302), 0.5)
            self.par.add(_band(scene, "bark", GROUND - 5, 303), 0.9)
        elif name == "harbor":
            for i, (y, col) in enumerate(((760, "teal_grey"), (840, "teal"), (920, "sea_deep"))):
                self.par.add(_waves(scene, y, col, 320 + i), 0.3 + 0.3 * i)
            self.ship = _ship(scene, 330)
            self.shore = _band(scene, "ochre", GROUND - 5, 324)  # sand in front, so the cast stands on land
        elif name == "mounds":  # Cahokia: a terraced platform mound, smaller cones, a palisade of posts
            im = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            md = ImageDraw.Draw(im)
            md.polygon([(700, GROUND), (860, 560), (1060, 560), (1110, 470), (1500, 470), (1640, GROUND)], fill=c("wood"))
            md.rectangle([1180, 400, 1320, 470], fill=c("bark"))
            md.polygon([(1170, 400), (1250, 340), (1330, 400)], fill=c("ink"))
            for x0, w, h in ((150, 380, 170), (1850, 300, 220), (2250, 260, 130)):
                md.ellipse([x0, GROUND - h, x0 + w, GROUND + h], fill=c("ochre"))
            self.par.add(_cutimg(scene, im, 340), 0.45)
            posts = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            pd = ImageDraw.Draw(posts)
            for x in range(0, 2600, 34):
                pd.rectangle([x, GROUND - 150 - (x * 7) % 25, x + 22, GROUND], fill=c("bark"))
            self.par.add(_cutimg(scene, posts, 341), 0.75)
            self.par.add(_band(scene, "wood", GROUND - 5, 342), 0.9)
        elif name == "cliff":  # Mesa Verde: a sandstone cliff, an alcove with stone rooms, towers and T-shaped doors
            im = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            cd = ImageDraw.Draw(im)
            cd.rectangle([300, 150, 2300, GROUND], fill=c("ochre"))
            for y in range(190, GROUND, 70):
                cd.line([(300, y), (2300, y + 6)], fill=c("wood"), width=3)
            cd.ellipse([620, 330, 1980, 980], fill=c("bark"))
            cd.rectangle([560, 700, 2040, GROUND], fill=c("ochre"))
            for k, (x0, w, h) in enumerate(((760, 150, 150), (900, 120, 210), (1010, 170, 130), (1170, 90, 300),
                                            (1250, 210, 170), (1450, 130, 240), (1570, 180, 140), (1740, 120, 190))):
                y1 = 712
                cd.rectangle([x0, y1 - h, x0 + w, y1], fill=c("parchment" if k % 2 else "cream"))
                for r in range(y1 - h + 20, y1, 34):
                    cd.line([(x0, r), (x0 + w, r)], fill=c("mustard"), width=2)
                dx = x0 + w / 2
                cd.rectangle([dx - 22, y1 - h + 40, dx + 22, y1 - h + 64], fill=c("ink"))
                cd.rectangle([dx - 11, y1 - h + 64, dx + 11, y1 - h + 104], fill=c("ink"))
                for bx in range(int(x0 + 14), int(x0 + w - 8), 30):
                    cd.line([(bx, y1 - h + 8), (bx, y1 - h - 6)], fill=c("bark"), width=5)
            self.par.add(_cutimg(scene, im, 350), 0.4)
            near = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            nd = ImageDraw.Draw(near)
            for x in range(60, 2600, 310):
                nd.rectangle([x + 34, GROUND - 90, x + 46, GROUND], fill=c("bark"))
                nd.ellipse([x, GROUND - 190, x + 80, GROUND - 70], fill=c("teal_grey"))
            self.par.add(_cutimg(scene, near, 351), 0.7)
            self.par.add(_band(scene, "wood", GROUND - 5, 352), 0.9)
        elif name == "fort":  # Jamestown 1607-1610: a log palisade with a gate, roofs and a small church behind it
            im = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            fd = ImageDraw.Draw(im)
            for x0, w, h in ((420, 260, 170), (760, 300, 200), (1150, 230, 160), (1560, 280, 190), (1950, 240, 170)):
                fd.rectangle([x0, GROUND - 160 - h, x0 + w, GROUND - 160], fill=c("wood"))
                fd.polygon([(x0 - 20, GROUND - 160 - h), (x0 + w / 2, GROUND - 250 - h), (x0 + w + 20, GROUND - 160 - h)],
                           fill=c("bark"))
            fd.rectangle([1300, 330, 1400, 600], fill=c("parchment"))
            fd.polygon([(1290, 330), (1350, 250), (1410, 330)], fill=c("bark"))
            fd.line([(1350, 200), (1350, 250)], fill=c("ink"), width=8)
            fd.line([(1330, 220), (1370, 220)], fill=c("ink"), width=8)
            self.par.add(_cutimg(scene, im, 360), 0.45)
            posts = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            pd = ImageDraw.Draw(posts)
            for x in range(0, 2600, 30):
                if 1180 < x < 1420:
                    continue  # the gate
                top = GROUND - 330 - (x * 13) % 30
                pd.rectangle([x, top, x + 24, GROUND], fill=c("bark"))
                pd.polygon([(x, top), (x + 12, top - 22), (x + 24, top)], fill=c("bark"))
            self.par.add(_cutimg(scene, posts, 361), 0.75)
            self.par.add(_band(scene, "ochre", GROUND - 5, 362), 0.9)
        elif name == "greathouse":  # Chaco Canyon: a pale canyon wall and a terraced great house, stepped back in storeys
            im = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(im)
            gd.rectangle([0, 260, 2600, GROUND], fill=c("ochre"))
            for y in range(300, GROUND, 64):
                gd.line([(0, y), (2600, y + 4)], fill=c("wood"), width=3)
            self.par.add(_cutimg(scene, im, 380), 0.25)
            gh = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            hd = ImageDraw.Draw(gh)
            x0, x1 = 500, 2100
            for k in range(4):  # storeys step back toward the canyon wall
                top = GROUND - 120 - k * 110
                hd.rectangle([x0 + k * 120, top, x1 - k * 120, GROUND - k * 110 + 10], fill=c("parchment" if k % 2 else "cream"))
                for r in range(top + 18, GROUND - k * 110, 22):
                    hd.line([(x0 + k * 120, r), (x1 - k * 120, r)], fill=c("mustard"), width=2)
                for x in range(x0 + k * 120 + 60, x1 - k * 120 - 40, 150):
                    hd.rectangle([x, top + 34, x + 34, top + 74], fill=c("ink"))
                for x in range(x0 + k * 120 + 20, x1 - k * 120, 46):
                    hd.line([(x, top), (x, top - 14)], fill=c("bark"), width=6)
            for x in (820, 1460):  # ladders
                hd.line([(x, GROUND), (x + 40, GROUND - 260)], fill=c("bark"), width=8)
                hd.line([(x + 50, GROUND), (x + 90, GROUND - 260)], fill=c("bark"), width=8)
                for y in range(GROUND - 240, GROUND, 40):
                    u = (GROUND - y) / 260
                    hd.line([(x + 40 * u, y), (x + 50 + 40 * u, y)], fill=c("bark"), width=6)
            hd.ellipse([1150, GROUND - 60, 1450, GROUND + 40], fill=c("wood"))  # a great kiva in the plaza
            self.par.add(_cutimg(scene, gh, 381), 0.5)
            self.par.add(_band(scene, "wood", GROUND - 5, 382), 0.9)
        elif name == "village":  # a Powhatan town: arched houses covered in bark mats, cornfields, tall trees
            im = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            vd = ImageDraw.Draw(im)
            for x in range(80, 2600, 260):
                vd.rectangle([x + 40, 300, x + 70, GROUND], fill=c("bark"))
                vd.ellipse([x - 40, 150, x + 150, 420], fill=c("teal_grey"))
            self.par.add(_cutimg(scene, im, 370), 0.3)
            hs = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            hd = ImageDraw.Draw(hs)
            for k, (x0, w, h) in enumerate(((300, 420, 260), (900, 620, 320), (1700, 380, 240), (2200, 300, 210))):
                hd.chord([x0, GROUND - 2 * h, x0 + w, GROUND + 10], 180, 360, fill=c("wood" if k % 2 else "ochre"))
                for r in range(1, 4):
                    hd.arc([x0 + 10, GROUND - 2 * h + r * h * 0.35, x0 + w - 10, GROUND + 10], 180, 360, fill=c("bark"), width=4)
                hd.rectangle([x0 + w / 2 - 34, GROUND - 120, x0 + w / 2 + 34, GROUND], fill=c("night"))
            self.par.add(_cutimg(scene, hs, 371), 0.5)
            corn = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
            cd2 = ImageDraw.Draw(corn)
            for x in range(20, 2600, 46):
                if any(a < x < b for a, b in ((280, 740), (880, 1540))):
                    continue
                cd2.line([(x, GROUND), (x + 6, GROUND - 150)], fill=c("teal"), width=7)
                cd2.ellipse([x - 10, GROUND - 110, x + 22, GROUND - 60], fill=c("mustard"))
            self.par.add(_cutimg(scene, corn, 372), 0.7)
            self.par.add(_band(scene, "wood", GROUND - 5, 373), 0.9)
        elif name in ("field", "storm"):
            self.par.add(_hills(st, 2600, H, 860, 90, "wood" if name == "field" else "teal_grey", 304, 9), 0.6)
            self.par.add(_band(scene, "bark" if name == "field" else "night", GROUND - 5, 305), 0.9)
            if name == "storm":
                self.rain = Particles(260, 306, speed=(600, 900), drift=-120, size=(2, 3), color=st.color("sky_light"))
        else:  # interiors
            d.rectangle([0, GROUND - 10, W, H], fill=c("wood"))
            for x in range(0, W, 160):
                d.line([(x, GROUND - 10), (x - 60, H)], fill=c("bark"), width=4)
            if name != "smokehouse":  # a smokehouse has no window
                d.rectangle([1260, 170, 1620, 560], fill=c("sky_light"))
                d.line([(1440, 170), (1440, 560)], fill=c("wood"), width=14)
                d.line([(1260, 365), (1620, 365)], fill=c("wood"), width=14)
                d.rectangle([1250, 160, 1630, 570], outline=c("bark"), width=18)
            if name == "smokehouse":  # plank walls, rails of hanging hams and bacon, a smouldering pit in the middle
                for x in range(0, W, 120):
                    d.line([(x, 0), (x, GROUND - 10)], fill=c("night"), width=5)
                for ry in (170, 330):
                    d.rectangle([60, ry, W - 60, ry + 16], fill=c("wood"))
                    for i, x in enumerate(range(140, W - 120, 150)):
                        d.line([(x, ry + 16), (x, ry + 56)], fill=c("cream"), width=3)
                        if i % 3 == 2:  # a slab of bacon
                            d.rounded_rectangle([x - 34, ry + 56, x + 34, ry + 150], 10, fill=c("rust"))
                            d.line([(x - 26, ry + 90), (x + 26, ry + 90)], fill=c("cream"), width=6)
                        else:  # a ham
                            d.polygon([(x - 8, ry + 56), (x + 8, ry + 56), (x + 46, ry + 150), (x, ry + 176), (x - 46, ry + 150)],
                                      fill=c("wood" if i % 2 else "bark"))
                            d.ellipse([x - 46, ry + 120, x + 46, ry + 180], fill=c("rust"))
                d.ellipse([820, GROUND - 40, 1100, GROUND + 10], fill=c("ink"))
                self.fire = props.Fire(st, 150, 160)
            if name in ("study", "shop"):
                d.rectangle([90, 250, 640, 268], fill=c("bark"))
                for i in range(9):
                    col = ("rust", "sea_deep", "mustard", "bark", "teal")[i % 5]
                    d.rectangle([110 + i * 56, 140 + (i % 3) * 14, 150 + i * 56, 250], fill=c(col))
            if name == "kitchen":  # a deep brick hearth with a crane and a hanging pot, the fire is animated
                d.rectangle([520, 210, 1400, GROUND - 10], fill=c("rust"))
                for r in range(0, GROUND - 220, 46):
                    for q in range(0, 880, 92):
                        d.rectangle([520 + q + (46 if r // 46 % 2 else 0), 210 + r, 520 + q + 84 + (46 if r // 46 % 2 else 0), 210 + r + 38],
                                    outline=c("bark"), width=3)
                d.rectangle([600, 330, 1320, GROUND - 10], fill=c("night"))
                d.rectangle([480, 170, 1440, 222], fill=c("bark"))
                d.line([(640, 360), (640, 520), (1000, 520)], fill=c("ink"), width=12)
                d.line([(960, 520), (960, 600)], fill=c("ink"), width=6)
                d.ellipse([880, 590, 1040, 730], fill=c("ink"))
                for x in (560, 700, 1240, 1340):
                    d.line([(x, 222), (x, 300)], fill=c("ink"), width=4)
                    d.ellipse([x - 22, 290, x + 22, 334], fill=c("ink"))
                self.fire = props.Fire(st, 260, 340)
            if name == "hall":
                for x in (140, 560, 1700):
                    d.rectangle([x, 80, x + 90, GROUND - 10], fill=c("parchment"))
                    d.rectangle([x - 20, 60, x + 110, 100], fill=c("ochre"))
        self.extra = {}

    def paint(self, t: float, cam: float, flash: float = 0.0) -> Image.Image:
        fr = self.bg.copy()
        if self.v2:
            k = getattr(self, "ships_after", None)
            if k is not None:
                self.par.draw(fr, cam, upto=k)
                dressing.paint_ships(self, fr, t, cam)
                self.par.draw(fr, cam, start=k)
            else:
                self.par.draw(fr, cam)
            dressing.paint_extras(self, fr, t, cam)
            if flash > 0:
                fr.alpha_composite(Image.new("RGBA", fr.size, (235, 240, 255, int(170 * flash))))
            return fr
        self.par.draw(fr, cam)
        if self.name == "harbor":
            self.ship.paste(fr, (1180 - 0.4 * cam + 20 * math.sin(t * 0.4), 520 + 8 * math.sin(t * 1.1)))
        if getattr(self, "shore", None) is not None:
            self.shore.paste(fr, (-0.9 * cam, 0))
        if getattr(self, "fire", None) is not None:
            self.fire.draw(fr, 960, GROUND - 30, t)
        if self.rain is not None:
            self.rain.draw(fr, t, 0.8, wind=-140)
        if flash > 0:
            fr.alpha_composite(Image.new("RGBA", fr.size, (235, 240, 255, int(170 * flash))))
        return fr


def _cutimg(scene, im, seed):
    from .kit import Sprite, cut_image
    sp = cut_image(im, scene.style, seed=seed, rough=0.5)
    return sp if isinstance(sp, Sprite) else Sprite(sp)


def _band(scene, col, y, seed):
    return cut((2600, H), lambda d: d.rectangle([0, int(y), 2600, H], fill=scene.c(col)), scene.style, seed=seed, rough=0.5)


def _waves(scene, y, col, seed):
    pts = [(x, y + 14 * math.sin(x / 70 + seed)) for x in range(0, 2601, 20)] + [(2600, H), (0, H)]
    im = Image.new("RGBA", (2600, H), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon(pts, fill=scene.c(col))
    return _cutimg(scene, im, seed)


def _ship(scene, seed):
    def draw(d):
        d.polygon([(0, 260), (520, 260), (460, 340), (60, 340)], fill=scene.c("bark"))
        for x, h in ((140, 250), (290, 300), (420, 220)):
            d.rectangle([x, 260 - h, x + 10, 260], fill=scene.c("ink"))
            d.polygon([(x + 12, 260 - h + 20), (x + 12, 230), (x + 110, 225)], fill=scene.c("cream"))
    return cut((540, 360), draw, scene.style, seed=seed, rough=0.5)


# ------------------------------------------------------------------ props
def make_prop(scene: Scene, kind: str, seed: int):
    c = scene.c
    if kind == "kite":
        def draw(d):
            d.polygon([(70, 0), (140, 80), (70, 190), (0, 80)], fill=c("rust"))
            d.line([(70, 0), (70, 190)], fill=c("cream"), width=4)
            d.line([(0, 80), (140, 80)], fill=c("cream"), width=4)
            d.line([(70, 0), (70, -40)], fill=c("ink"), width=3)
        return cut((140, 200), draw, scene.style, seed=seed, rough=0.4)
    if kind == "key":
        return cut((60, 120), lambda d: (d.ellipse([10, 0, 50, 40], outline=c("mustard"), width=9),
                                         d.rectangle([26, 36, 34, 110], fill=c("mustard")),
                                         d.rectangle([34, 86, 52, 96], fill=c("mustard"))), scene.style, seed=seed)
    if kind == "press":
        def draw(d):
            d.rectangle([0, 0, 40, 520], fill=c("bark"))
            d.rectangle([300, 0, 340, 520], fill=c("bark"))
            d.rectangle([0, 0, 340, 50], fill=c("wood"))
            d.rectangle([40, 300, 300, 340], fill=c("wood"))
            d.rectangle([150, 50, 190, 260], fill=c("ink"))
            d.rectangle([70, 250, 270, 290], fill=c("ink"))
            d.line([(170, 140), (400, 90)], fill=c("ink"), width=14)
            d.rectangle([60, 340, 280, 360], fill=c("cream"))
        return cut((420, 530), draw, scene.style, seed=seed, rough=0.4)
    if kind == "table":
        return cut((620, 260), lambda d: (d.rectangle([0, 0, 620, 40], fill=c("teal")), d.rectangle([30, 40, 70, 260], fill=c("bark")),
                                          d.rectangle([550, 40, 590, 260], fill=c("bark")),
                                          d.rectangle([120, -20, 260, 4], fill=c("cream")), d.rectangle([330, -14, 470, 4],
                                                                                                          fill=c("cream"))),
                   scene.style, seed=seed, rough=0.4)
    if kind == "candle":
        return cut((60, 170), lambda d: (d.rectangle([18, 60, 42, 170], fill=c("cream")),
                                         d.ellipse([16, 0, 44, 60], fill=c("mustard"))), scene.style, seed=seed)
    if kind == "jar":  # Leyden jar
        return cut((120, 220), lambda d: (d.rectangle([10, 60, 110, 220], fill=c("sky_light")),
                                          d.rectangle([10, 140, 110, 220], fill=c("mustard")),
                                          d.rectangle([54, 0, 66, 60], fill=c("ink")), d.ellipse([44, -6, 76, 22], fill=c("ink"))),
                   scene.style, seed=seed)
    if kind == "bread":
        return cut((260, 90), lambda d: [d.ellipse([i * 80, 0, i * 80 + 100, 80], fill=c("ochre")) for i in range(3)],
                   scene.style, seed=seed)
    if kind == "stone_canoe":  # the Peacemaker's white stone canoe (oral tradition)
        def draw(d):
            d.polygon([(0, 40), (40, 70), (420, 70), (460, 40), (430, 110), (30, 110)], fill=c("cream"))
            for x in range(60, 420, 50):
                d.line([(x, 72), (x + 14, 108)], fill=c("teal_grey"), width=4)
            d.line([(30, 74), (430, 74)], fill=c("teal_grey"), width=3)
        return cut((470, 120), draw, scene.style, seed=seed, rough=0.5)
    if kind == "sandglass":  # the half-hour ampolleta
        def draw(d):
            d.rectangle([0, 0, 160, 22], fill=c("wood"))
            d.rectangle([0, 278, 160, 300], fill=c("wood"))
            for x in (10, 140):
                d.rectangle([x, 20, x + 10, 280], fill=c("bark"))
            d.polygon([(30, 24), (130, 24), (88, 150), (72, 150)], fill=(220, 236, 240, 255))
            d.polygon([(72, 150), (88, 150), (130, 276), (30, 276)], fill=(220, 236, 240, 255))
            d.polygon([(50, 70), (110, 70), (86, 146), (74, 146)], fill=c("mustard"))
            d.polygon([(48, 276), (112, 276), (80, 220)], fill=c("mustard"))
            d.line([(80, 150), (80, 220)], fill=c("mustard"), width=3)
        return cut((160, 300), draw, scene.style, seed=seed, rough=0.4)
    if kind == "runestone":  # grey greywacke slab with rows of runes (the Kensington stone, simplified)
        def draw(d):
            d.polygon([(10, 400), (0, 40), (40, 0), (200, 6), (215, 60), (220, 400)], fill=c("teal_grey"))
            d.line([(14, 395), (6, 45), (42, 6)], fill=(110, 120, 124, 255), width=6)
            for row in range(9):
                for q in range(7):
                    x, y = 26 + q * 26, 40 + row * 38
                    d.line([(x, y), (x, y + 26)], fill=c("ink"), width=4)
                    if (row + q) % 3 == 0:
                        d.line([(x, y + 4), (x + 12, y + 14)], fill=c("ink"), width=4)
                    elif (row + q) % 3 == 1:
                        d.ellipse([x + 4, y + 8, x + 12, y + 16], fill=c("ink"))
        return cut((230, 410), draw, scene.style, seed=seed, rough=0.6)
    if kind == "wampum":  # Hiawatha-style belt: purple ground, white figures
        def draw(d):
            d.rectangle([0, 0, 520, 130], fill=(91, 62, 120, 255))
            for x in (40, 150, 360, 470):
                d.rectangle([x - 26, 40, x + 26, 92], outline=c("cream"), width=12)
            d.polygon([(260, 22), (300, 66), (260, 110), (220, 66)], fill=c("cream"))
            d.line([(66, 66), (124, 66)], fill=c("cream"), width=10)
            d.line([(176, 66), (220, 66)], fill=c("cream"), width=10)
            d.line([(300, 66), (334, 66)], fill=c("cream"), width=10)
            d.line([(386, 66), (444, 66)], fill=c("cream"), width=10)
            for x in range(0, 520, 13):
                for y in (6, 118):
                    d.ellipse([x + 2, y, x + 11, y + 8], fill=(120, 92, 150, 255))
        return cut((520, 130), draw, scene.style, seed=seed, rough=0.4)
    if kind == "books":
        return props.book(scene.style, 260, 70, seed, "ALMANACK", font("stamp", 30))
    raise KeyError(kind)


# ------------------------------------------------------------------ stage
class Stage(Scene):
    """A set, a cast that walks and gestures on cue, props that pop in on their line."""

    def setup(self):
        sc = self.sc
        self.set = SetPainter(self, sc.get("set", "town"))
        self.cast = []
        for i, m in enumerate(sc.get("cast", [])):
            rig = self.ctx.rig(m["char"], m.get("scale", 0.4), seed=40 + i)
            self.cast.append({"rig": rig, "x": m.get("x", 0.5) * W, "facing": m.get("facing", 1), "y": m.get("y", GROUND)})
        self.props = []
        for j, p in enumerate(sc.get("props", [])):
            sp = make_prop(self, p["kind"], 500 + j)
            t0 = self.by_id[p["line"]][0] if p.get("line") else -1.0
            self.props.append((sp, p, t0))
        # cues: per cast member, sorted (t0, t1, act)
        self.cues = {i: [] for i in range(len(self.cast))}
        for ln in sc["lines"]:
            a = ln.get("act")
            if a and a.get("who", 0) < len(self.cast):
                t0, t1 = self.by_id[ln["id"]]
                self.cues[a.get("who", 0)].append((t0, t1, a))
        self.focus = [(m["x"], m["y"] - 330) for m in self.cast] or [(W / 2, H / 2)]
        self.storm = sc.get("set") == "storm"
        self.flashes = [self.by_id[f][0] + 0.3 for f in sc.get("lightning", [])]
        self.max_zoom = 1.42

    def pos(self, i: int, t: float) -> tuple[float, str, tuple[float, float, dict] | None]:
        """x of cast member i at t, current action, current cue."""
        m = self.cast[i]
        x, act, cur = m["x"], "idle", None
        for t0, t1, a in self.cues[i]:
            if t < t0:
                break
            to = a.get("to")
            if a.get("do") == "walk" and to is not None:
                span = min(t1 - t0, abs(to * W - x) / 260 + 0.3)
                u = clamp((t - t0) / span)
                if u < 1:
                    act, cur = "walk", (t0, t1, a)
                    return x + (to * W - x) * smooth(u), act, cur
                x = to * W
            if t <= t1:
                act, cur = a.get("do", "idle"), (t0, t1, a)
        return x, act, cur

    def track(self, t):
        for i in range(len(self.cast)):
            x, act, _ = self.pos(i, t)
            if act == "walk":
                return (x, self.cast[i]["y"] - 330)
        return None

    def flash(self, t):
        f = 0.0
        for t0 in self.flashes:
            e = t - t0
            if 0 <= e < 0.5:
                f = max(f, (1 - e / 0.5) * (1 if e < 0.08 or 0.16 < e < 0.24 else 0.3))
        return f

    def paint(self, t):
        fr = self.set.paint(t, 120 * t / max(self.dur, 1), self.flash(t))
        for sp, p, t0 in self.props:
            if t < t0:
                continue
            u = back_out(clamp((t - t0) / 0.5))
            x, y = p.get("x", 0.5) * W, p.get("y", 0.5) * H
            if p["kind"] == "kite":
                x += 30 * math.sin(t * 0.9)
                y += 18 * math.sin(t * 1.4)
            sp.paste(fr, (x, y + (1 - u) * 220), alpha=clamp((t - t0) / 0.3))
            if p.get("string_to") is not None and self.cast:
                hx, _, _ = self.pos(p["string_to"], t)
                ImageDraw.Draw(fr).line([(x + 70, y + 190), (hx + 40, self.cast[p["string_to"]]["y"] - 300)],
                                        fill=self.c("ink"), width=3)
        for i, m in enumerate(self.cast):
            x, act, cur = self.pos(i, t)
            facing = m["facing"]
            if cur and cur[2].get("face"):
                facing = cur[2]["face"]
            if act == "walk":
                to = cur[2].get("to", 0.5) * W
                facing = 1 if to >= m["x"] else -1
                pose = walk(t, 0.95, i * 0.3)
            elif act in ("gesture", "point"):
                pose = gesture(t, 1.3 * i, 1.0 if act == "gesture" else 0.6)
            else:
                pose = idle(t, 1.7 * i)
            m["rig"].draw(fr, pose, (x, m["y"]), facing=facing)
        return fr


# ------------------------------------------------------------------ cards
class Cards(Scene):
    """One paper card per line that has a "card": icon + title + one short line. Up to 6 on a 3x2 grid."""

    def setup(self):
        st = self.style
        self.bg = self.sheet((W, H), self.sc.get("bg", "sea_deep"), 600)
        self.items = []
        cw, ch = 520, 360
        for k, ln in enumerate([ln for ln in self.sc["lines"] if ln.get("card")]):
            cd = ln["card"]
            x = 110 + (k % 3) * (cw + 70)
            y = 170 + (k // 3 % 2) * (ch + 60)
            ft, fs = font("title", 52), font("type", 30)

            def draw(d, cd=cd, ft=ft, fs=fs):
                d.rectangle([0, 0, cw, ch], fill=self.c("cream"))
                ic = icon_image(cd.get("icon", "book"), st, 150)
                d._image.paste(ic, (cw // 2 - 75, 24), ic)
                d.text((cw / 2, 215), cd["title"], font=ft, fill=self.c("ink"), anchor="mm")
                for r, row in enumerate(_wrap(cd.get("sub", ""), fs, cw - 60)[:3]):
                    d.text((cw / 2, 268 + r * 36), row, font=fs, fill=self.c("bark"), anchor="mm")
            t0, t1 = self.by_id[ln["id"]]
            self.items.append((cut((cw, ch), draw, st, seed=610 + k), x, y, t0, t1))
        self.focus = [(x + cw / 2, y + ch / 2) for _, x, y, _, _ in self.items] or [(W / 2, H / 2)]
        self.cw, self.ch = cw, ch
        self.max_zoom = 1.35

    def keep_boxes(self):
        # a card stays readable from the moment it lands until the scene ends (no half-cut cards); so does the heading
        head = [(0.0, self.dur, (W / 2 - 520, 40, W / 2 + 520, 140))] if self.sc.get("heading") else []
        return head + [(t0, self.dur, (x - 10, y - 10, x + self.cw + 10, y + self.ch + 10)) for _, x, y, t0, _t1 in self.items]

    def paint(self, t):
        fr = self.bg.copy()
        d = ImageDraw.Draw(fr)
        if self.sc.get("heading"):
            d.text((W / 2, 90), self.sc["heading"], font=font("title", 66), fill=self.c("cream"), anchor="mm")
        for sp, x, y, t0, t1 in self.items:
            if t < t0 - 0.2:
                continue
            u = back_out(clamp((t - t0 + 0.2) / 0.5))
            lift = -14 if t0 <= t <= t1 else 0
            sp.paste(fr, (x, y + lift + (1 - u) * 600))
        return fr

    def track(self, t):
        for _, x, y, t0, t1 in self.items:
            if t0 <= t <= t1:
                return (x + self.cw / 2, y + self.ch / 2)
        return None


# ------------------------------------------------------------------ document
class Document(Scene):
    """A parchment page with a headline; each line with "quote" types its text on the page."""

    PX, PY, PW, PH = 360, 90, 1200, 900

    def setup(self):
        st = self.style
        self.bg = self.sheet((W, H), self.sc.get("bg", "bark"), 700)
        self.page = cut((self.PW, self.PH), lambda d: d.rectangle([0, 0, self.PW, self.PH], fill=self.c("parchment")), st,
                        seed=701)
        self.snake = None
        if self.sc.get("snake"):
            self.snake = self._snake()
        self.quotes = []
        fq = font("italic", 46)
        for ln in self.sc["lines"]:
            if ln.get("quote"):
                t0, t1 = self.by_id[ln["id"]]
                self.quotes.append((_wrap(ln["quote"], fq, self.PW - 160), t0, t1, ln.get("cite", "")))
        self.focus = [(W / 2, 420), (W / 2, 650), (W / 2, H / 2)]
        self.max_zoom = 1.3

    def _snake(self):
        labels = ["S.C.", "N.C.", "V.", "M.", "P.", "N.J.", "N.Y.", "N.E."]
        segs = []
        for i, lab in enumerate(labels):
            def draw(d, i=i, lab=lab):
                d.ellipse([0, 0, 120, 60], fill=self.c("ink"))
                if i == len(labels) - 1:
                    d.polygon([(110, 10), (160, 0), (150, 40), (110, 50)], fill=self.c("ink"))
                    d.ellipse([128, 12, 138, 22], fill=self.c("cream"))
                d.text((60, 92), lab, font=font("type", 30), fill=self.c("ink"), anchor="mm")
            segs.append(cut((170, 120), draw, self.style, seed=720 + i, rough=0.3))
        return segs

    def keep_boxes(self):
        return [(0, self.dur, (self.PX, self.PY, self.PX + self.PW, self.PY + self.PH))]

    def paint(self, t):
        fr = self.bg.copy()
        u = ease_out(clamp(t / 0.7))
        self.page.paste(fr, (self.PX, self.PY + (1 - u) * 300))
        d = ImageDraw.Draw(fr)
        head = self.sc.get("headline", "")
        d.text((W / 2, self.PY + 90), head, font=font("title", 64 if len(head) < 26 else 46), fill=self.c("ink"), anchor="mm")
        d.line([(self.PX + 120, self.PY + 140), (self.PX + self.PW - 120, self.PY + 140)], fill=self.c("bark"), width=3)
        y = self.PY + 200
        if self.snake:
            n = len(self.snake)
            for i, sp in enumerate(self.snake):
                a = clamp((t - 1.0 - i * 0.35) / 0.4)
                if a > 0:
                    sp.paste(fr, (self.PX + 110 + i * 130, y + 40 + 40 * math.sin(i * 0.9 + t * 0.6) + (1 - a) * -60), alpha=a)
            d.text((W / 2, y + 260), "JOIN, or DIE.", font=font("title", 72), fill=self.c("ink",
                                                                                         int(255 * clamp((t - 1.0 - n * 0.35) / 0.5))),
                   anchor="mm")
            y += 340
        cur = None
        for q in self.quotes:
            if q[1] <= t:
                cur = q
        if cur:
            rows, t0, t1, cite = cur
            total = sum(len(r) for r in rows)
            n = int(total * clamp((t - t0) / max(1.0, (t1 - t0) * 0.7)))
            for r, row in enumerate(rows):
                take = max(0, min(len(row), n))
                n -= len(row)
                d.text((W / 2, y + r * 60), row[:take], font=font("italic", 46), fill=self.c("ink"), anchor="mm")
            if cite and t > t0 + 1.0:
                d.text((W / 2, y + len(rows) * 60 + 40), cite, font=font("type", 30), fill=self.c("rust"), anchor="mm")
        return fr


# ------------------------------------------------------------------ timeline
class Timeline(Scene):
    """Years on a paper strip; the strip slides so the current year sits in the middle."""

    STEP = 560

    def setup(self):
        self.bg = vertical_gradient((W, H), self.style.color("teal"), self.style.color("sea_deep"), self.bgst, seed=800)
        self.events = []
        fl = font("type", 36)
        for ln in self.sc["lines"]:
            if ln.get("year"):
                t0, t1 = self.by_id[ln["id"]]
                self.events.append((ln["year"], _wrap(ln.get("label", ""), fl, 460), t0, t1))
        self.strip = cut((self.STEP * (len(self.events) + 2), 26),
                         lambda d: d.rectangle([0, 0, self.STEP * (len(self.events) + 2), 26], fill=self.c("cream")),
                         self.style, seed=801)
        self.max_zoom = 1.25

    def idx(self, t):
        k = 0.0
        for i, (_, _, t0, _) in enumerate(self.events):
            if t >= t0:
                k = i + smooth(clamp((t - t0) / 0.9)) - 1 if i else smooth(clamp((t - t0) / 0.9)) * 0
        return max(0.0, k)

    def keep_boxes(self):
        head = [(0.0, self.dur, (W / 2 - 520, 90, W / 2 + 520, 190))] if self.sc.get("heading") else []
        return head + [(t0 + 0.9, t1, (W / 2 - 260, 330, W / 2 + 260, 820)) for _, _, t0, t1 in self.events]

    def paint(self, t):
        fr = self.bg.copy()
        k = 0.0
        for i, (_, _, t0, _) in enumerate(self.events):
            if t >= t0 - 0.9 and i:
                k = (i - 1) + smooth(clamp((t - (t0 - 0.9)) / 0.9))
        ox = W / 2 - k * self.STEP
        self.strip.paste(fr, (ox - self.STEP, 560))
        d = ImageDraw.Draw(fr)
        for i, (year, rows, t0, t1) in enumerate(self.events):
            x = ox + i * self.STEP
            if x < -400 or x > W + 400:
                continue
            on = clamp((t - t0 + 0.6) / 0.5)
            d.ellipse([x - 26, 547, x + 26, 599], fill=self.c("rust" if t0 <= t else "cream"))
            d.text((x, 470), year, font=font("title", 96), fill=self.c("cream", int(120 + 135 * on)), anchor="mm")
            for r, row in enumerate(rows):
                d.text((x, 660 + r * 44), row, font=font("type", 36), fill=self.c("parchment", int(255 * on)), anchor="mm")
        if self.sc.get("heading"):
            d.text((W / 2, 140), self.sc["heading"], font=font("title", 64), fill=self.c("cream"), anchor="mm")
        return fr


# ------------------------------------------------------------------ board
class Board(Scene):
    """Two columns of paper notes; each line with "note" pins one note."""

    def setup(self):
        st = self.style
        self.bg = self.sheet((W, H), "sea_deep", 900)
        self.cols = [cut((820, 860), lambda d: d.rectangle([0, 0, 820, 860], fill=self.c("cream")), st, seed=901 + i)
                     for i in range(2)]
        self.notes = []
        fn = font("hand", 46)
        slots = [0, 0]
        for k, ln in enumerate(self.sc["lines"]):
            nt = ln.get("note")
            if not nt:
                continue
            col = nt.get("col", 0)
            rows = _wrap(nt["text"], fn, 660)[:2]
            h = 60 + 56 * len(rows)
            color = ("mustard", "sky_light")[col]

            def draw(d, rows=rows, h=h, color=color):
                d.rectangle([0, 0, 720, h], fill=self.c(color))
                for r, row in enumerate(rows):
                    d.text((360, 58 + r * 56), row, font=fn, fill=self.c("ink"), anchor="mm")
            t0, t1 = self.by_id[ln["id"]]
            y = 310 + slots[col]
            slots[col] += h + 26
            self.notes.append((cut((720, h), draw, st, seed=910 + k), 160 + col * 880, y, t0, t1, h))
        self.titles = self.sc.get("columns", ["", ""])
        self.focus = [(x + 360, y + h / 2) for _, x, y, _, _, h in self.notes] or [(W / 2, H / 2)]
        self.max_zoom = 1.3

    def keep_boxes(self):
        heads = [(0.0, self.dur, (300, 180, 1620, 270))]  # both column titles stay readable the whole scene
        return heads + [(t0, self.dur, (x - 20, y - 20, x + 740, y + h + 20)) for _, x, y, t0, _t1, h in self.notes]

    def paint(self, t):
        fr = self.bg.copy()
        self.cols[0].paste(fr, (110, 150))
        self.cols[1].paste(fr, (990, 150))
        d = ImageDraw.Draw(fr)
        d.text((520, 225), self.titles[0], font=font("stamp", 64), fill=self.c("sea_deep"), anchor="mm")
        d.text((1400, 225), self.titles[1], font=font("stamp", 64), fill=self.c("rust"), anchor="mm")
        for sp, x, y, t0, _t1, _h in self.notes:
            if t > t0:
                u = back_out(clamp((t - t0) / 0.5))
                sp.paste(fr, (x, y + (1 - u) * -500))
        return fr

    def track(self, t):
        for _, x, y, t0, t1, h in self.notes:
            if t0 <= t <= t1:
                return (x + 360, y + h / 2)
        return None


# ------------------------------------------------------------------ title card
class TitleCard(Scene):
    def setup(self):
        self.set = SetPainter(self, self.sc.get("set", "town"))
        self.max_zoom = 1.0

    def paint(self, t):
        fr = self.set.paint(t, 200 * t / max(self.dur, 1))
        veil = Image.new("RGBA", fr.size, self.c("night", 90))
        fr.alpha_composite(veil)
        self.ctx.kin.draw(fr, "title", self.sc.get("title_en", "").upper(), t - 0.4, pos=(W / 2, H * 0.38), dur=self.dur)
        sub = self.sc.get("subtitle_en", "")
        n = int(len(sub) * clamp((t - 1.6) / 1.4))
        ImageDraw.Draw(fr).text((W / 2, H * 0.38 + 115), sub[:n], font=font("italic", 50), fill=self.c("cream"), anchor="mm")
        return fr


class ClosingCard(Stage):
    """The stage, then the end card: title, next episode, subscribe."""

    def keep_boxes(self):  # the end card is painted into the frame, so the camera must not crop it (v2 cut long titles)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        half = max(d.textlength(self.sc.get("end_title", ""), font=font("title", 96)),
                   d.textlength(self.sc.get("next_en", ""), font=font("italic", 52)), 340) / 2 + 40
        return [*super().keep_boxes(), (self.L(-1)[0], self.dur, (W / 2 - half, 310, W / 2 + half, 700))]

    def paint(self, t):
        fr = super().paint(t)
        a0 = self.L(-1)[0]
        if t > a0:
            u = ease_out((t - a0) / 0.8)
            fr.alpha_composite(Image.new("RGBA", fr.size, self.c("night", int(160 * u))))
            d = ImageDraw.Draw(fr)
            d.text((W / 2, 380), self.sc.get("end_title", ""), font=font("title", 96), fill=self.c("cream", int(255 * u)),
                   anchor="mm")
            d.text((W / 2, 500), self.sc.get("next_en", ""), font=font("italic", 52), fill=self.c("parchment", int(255 * u)),
                   anchor="mm")
            pulse = 1 + 0.04 * math.sin(t * 5)
            w, h = 340 * pulse, 90 * pulse
            d.rounded_rectangle([W / 2 - w / 2, 640 - h / 2, W / 2 + w / 2, 640 + h / 2], 20, fill=self.c("rust", int(255 * u)))
            d.text((W / 2, 640), "SUBSCRIBE", font=font("stamp", 64), fill=self.c("cream", int(255 * u)), anchor="mm")
        return fr



# ------------------------------------------------------------------ map
class MapScene(Scene):
    """A full-screen paper map. sc: "center" [lon, lat], "zoom". Per line (all optional):
    "view": {"center": [lon, lat], "zoom": z} glides there during the line; "pin": [label, lon, lat] stays;
    "route": [[lon, lat], ...] draws during the line and stays; "label": text on a cream tag at the bottom."""

    def setup(self):
        self.m = self.ctx.map
        self.max_zoom = 1.0  # the map moves itself; the frame camera stays wide so pins and labels are never cut
        views, cur = [], (tuple(self.sc.get("center", [-75, 38])), self.sc.get("zoom", 3.0))
        self.pins, self.routes, self.tags = [], [], []
        for ln in self.sc["lines"]:
            t0, t1 = self.by_id[ln["id"]]
            if ln.get("view"):
                nxt = (tuple(ln["view"]["center"]), ln["view"].get("zoom", cur[1]))
                views.append((t0, min(t1, t0 + 3.0), cur, nxt))
                cur = nxt
            if ln.get("pin"):
                self.pins.append((t0 + 0.4, ln["pin"]))
            if ln.get("route"):
                self.routes.append((t0 + 0.3, max(t0 + 1.5, t1 - 0.5), ln["route"]))
            if ln.get("label"):
                self.tags.append((t0, t1, ln["label"]))
        self.views, self.first = views, (tuple(self.sc.get("center", [-75, 38])), self.sc.get("zoom", 3.0))

    def _view(self, t):
        c, z = self.first
        for t0, t1, a, b in self.views:
            if t < t0:
                break
            u = smooth(clamp((t - t0) / max(0.1, t1 - t0)))
            c = (a[0][0] + (b[0][0] - a[0][0]) * u, a[0][1] + (b[0][1] - a[0][1]) * u)
            z = a[1] * (b[1] / a[1]) ** u
        return c, z

    def paint(self, t):
        from .mapview import draw_route, pin
        (lon, lat), z = self._view(t)
        fr, ts = self.m.render(self.m.center_of(lon, lat), z)
        for t0, t1, pts in self.routes:
            if t > t0:
                draw_route(fr, [ts(a, b) for a, b in pts], clamp((t - t0) / max(0.5, t1 - t0)), self.c("rust"), width=8)
        for t0, (label, plon, plat) in self.pins:
            pin(fr, ts(plon, plat), t - t0, self.style, label, font("type", 32))
        d = ImageDraw.Draw(fr)
        for t0, t1, text in self.tags:
            if t0 - 0.1 <= t <= t1 + 0.3:
                a = int(255 * min(1, (t - t0 + 0.1) / 0.4) * (1 - clamp((t - t1) / 0.3)))
                fnt = font("type", 40)
                tw = d.textlength(text, font=fnt)
                d.rounded_rectangle([W / 2 - tw / 2 - 30, H - 150, W / 2 + tw / 2 + 30, H - 80], 12,
                                    fill=self.c("cream", min(a, 240)))
                d.text((W / 2, H - 115), text, font=fnt, fill=self.c("ink", a), anchor="mm")
        return fr


# ------------------------------------------------------------------ portrait
class Portrait(Scene):
    """Head-and-shoulders of a cast character in an oval paper frame, with a name plate and a source line.
    sc: "char", "name", "source" (e.g. "After Simon van de Passe's 1616 engraving" or "Reconstruction: no portrait
    from life"). Lines with "fact" add a short note beside the frame (up to 4)."""

    def setup(self):
        from ..charkit import paper_pose
        st = self.style
        self.bg = self.sheet((W, H), self.sc.get("bg", "bark"), 640)
        pose = paper_pose(self.ctx.chars / self.sc["char"], st, 0.9)
        face = pose.crop((int(700 * 0.9 / 0.9), 140, 1300, 900)).resize((560, 710), Image.LANCZOS)
        fw, fh = 640, 800

        def frame(d):
            d.ellipse([0, 0, fw, fh], fill=self.c("mustard"))
            d.ellipse([22, 22, fw - 22, fh - 22], fill=self.c("cream"))
        self.oval = cut((fw, fh), frame, st, seed=641, rough=0.5)
        mask = Image.new("L", (fw, fh), 0)
        ImageDraw.Draw(mask).ellipse([30, 30, fw - 30, fh - 30], fill=255)
        inner = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        inner.alpha_composite(face, (40, 70))
        inner.putalpha(Image.composite(inner.getchannel("A"), Image.new("L", (fw, fh), 0), mask))
        self.face = inner
        self.fx, self.fy = 150, 120
        self.facts = [(self.by_id[ln["id"]][0], ln["fact"]) for ln in self.sc["lines"] if ln.get("fact")][:4]
        self.focus = [(self.fx + fw / 2, self.fy + fh / 2)]
        self.max_zoom = 1.12

    def keep_boxes(self):
        return [(0.0, self.dur, (self.fx - 20, self.fy - 20, W - 90, self.fy + 940))]

    def paint(self, t):
        fr = self.bg.copy()
        u = back_out(clamp(t / 0.7))
        y = self.fy + (1 - u) * 500
        self.oval.paste(fr, (self.fx, y))
        fr.alpha_composite(self.face, (int(self.fx + self.oval.pad), int(y + self.oval.pad)))
        d = ImageDraw.Draw(fr)
        name = self.sc.get("name", "")
        fnt = font("title", 58)
        d.text((self.fx + 320, y + 860), name, font=fnt, fill=self.c("cream"), anchor="mm")
        for r, row in enumerate(_wrap(self.sc.get("source", ""), font("type", 26), 700)[:2]):
            d.text((self.fx + 320, y + 915 + r * 34), row, font=font("type", 26), fill=self.c("parchment"), anchor="mm")
        for k, (t0, text) in enumerate(self.facts):
            if t < t0:
                continue
            a = int(255 * min(1, (t - t0) / 0.4))
            yy = 220 + k * 170
            rows = _wrap(text, font("hand", 46), 880)[:2]
            d.rounded_rectangle([900, yy - 20, 1800, yy + 40 + 56 * (len(rows) - 1) + 30], 14, fill=self.c("cream", min(a, 240)))
            for r, row in enumerate(rows):
                d.text((930, yy + 25 + r * 56), row, font=font("hand", 46), fill=self.c("ink", a), anchor="lm")
        return fr


TEMPLATES = {"stage": Stage, "cards": Cards, "document": Document, "timeline": Timeline, "board": Board,
             "titlecard": TitleCard, "closingcard": ClosingCard,
             "mapscene": MapScene, "portrait": Portrait}

_ = window  # re-exported helpers kept for template authors
