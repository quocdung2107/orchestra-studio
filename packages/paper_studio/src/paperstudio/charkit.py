"""Character kit: build a rig-ready paper character (profile humanoid.34.v1) from a small spec.

One spec (JSON) = one character. The kit draws every layer named in docs/paper/ART_SPEC.md on a
2000x2000 canvas, feet on y=1900, 3/4 view facing right, with the 13 pivot dots at fixed joint
positions, so any clip written for the profile animates any kit character. Colours are Style Pack
names (or #hex), so a character always matches the channel look.

  python -m paperstudio.charkit <spec.json | specs_dir> <out_dir>
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from .style import StylePack, load

PROFILE_ID = "humanoid.34.v1"
CANVAS = 2000
RED = (255, 0, 0, 255)

# Joint positions shared by every kit character (canvas px). Far side = _l, near side = _r.
JOINTS = {
    "neck": (1005, 590),
    "shoulder_l": (960, 645), "shoulder_r": (1040, 645),
    "elbow_l": (960, 910), "elbow_r": (1040, 910),
    "wrist_l": (960, 1145), "wrist_r": (1040, 1145),
    "hip_l": (965, 1135), "hip_r": (1035, 1135),
    "knee_l": (965, 1470), "knee_r": (1035, 1470),
    "ankle_l": (965, 1800), "ankle_r": (1035, 1800),
}

DEFAULTS: dict[str, Any] = {
    "build": "average",  # slim | average | stout
    "skin": "#E9BE96",
    "hair": {"style": "queue", "color": "bark"},  # queue | loose | bun | wig | short | crop | none
    "headwear": {"type": "tricorn", "color": "ink", "trim": None},  # tricorn | mob_cap | knit_cap | capotain | brim_hat | fur_hood | fur_cap | none
    "face": {"head_shape": "oval", "nose": "straight", "eyes": "oval", "iris": "bark", "brows": "normal", "brow_color": None,
             "mouth": "line", "facial_hair": "none", "facial_hair_color": None, "age": "adult", "glasses": False,
             "blush": True, "lashes": False, "freckles": False, "double_chin": False,
             "collar": None, "collar_color": "cream", "earrings": None},  # collar: ruff | band; earrings: colour
    "outfit": {"type": "coat", "coat": "#46607A", "waistcoat": "mustard", "shirt": "cream",
               "lapels": None, "crossbelts": None, "buttons": "mustard"},
    "legs": {"type": "breeches", "breeches": "parchment", "stockings": "cream", "shoes": "ink", "buckle": "mustard"},
}


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def _shade(rgb, f: float):
    return tuple(max(0, min(255, int(c * f))) for c in rgb[:3]) + (255,)


def _mix(a, b, t: float):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def _capsule(d: ImageDraw.ImageDraw, a, b, width, fill):
    d.line([a, b], fill=fill, width=width)
    r = width // 2
    for x, y in (a, b):
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


class _Builder:
    def __init__(self, spec: dict, style: StylePack):
        self.s = _merge(DEFAULTS, spec)
        self.style = style
        self.layers: dict[str, Image.Image] = {}

    def c(self, name):
        if name is None:
            return None
        rgb = self.style.color(name)
        return tuple(rgb) + (255,)

    def layer(self, name: str) -> ImageDraw.ImageDraw:
        self.layers[name] = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
        return ImageDraw.Draw(self.layers[name])

    # ------------------------------------------------------------ body parts
    def width(self) -> float:
        return {"slim": 1.2, "average": 1.35, "stout": 1.6}[self.s["build"]] * 1.0

    def arm(self, side: str):
        o = self.s["outfit"]
        x = JOINTS[f"shoulder_{side}"][0]
        far = side == "l"
        f = 0.82 if far else 1.0
        sleeve = self.c(o["coat"]) if o["type"] != "dress" else self.c(o.get("bodice", o["coat"]))
        if o["type"] == "taino":  # bare arms
            sleeve = self.c(self.s["skin"])
        sleeve = _shade(sleeve, f)
        w = int(92 * min(self.width(), 1.25))
        d = self.layer(f"upper_arm_{side}")
        _capsule(d, (x, 640), (x, 910), w, sleeve)
        if o["type"] == "taino" and o.get("trim"):  # woven cotton armband above the elbow
            d.rectangle([x - w // 2, 820, x + w // 2, 856], fill=_shade(self.c(o["trim"]), f))
        d = self.layer(f"forearm_{side}")
        _capsule(d, (x, 910), (x, 1140), w - 12, sleeve)
        cuff = _shade(self.c(o.get("lapels") or o["shirt"]), f)
        if o["type"] == "dress":  # elbow-length sleeve with a lace ruffle, bare forearm
            d.rectangle([x - 52, 960, x + 52, 1000], fill=_shade(self.c(o["shirt"]), f))
            skin = _shade(self.c(self.s["skin"]), f)
            _capsule(d, (x, 1000), (x, 1140), w - 30, skin)
        elif o["type"] == "taino":
            pass
        elif o["type"] == "parka":
            fur = _shade(self.c(o.get("trim") or "cream"), f)
            for k in range(4):
                d.ellipse([x - w // 2 - 10 + k * (w // 3), 1075, x - w // 2 + 26 + k * (w // 3), 1145], fill=fur)
        else:
            d.rounded_rectangle([x - w // 2 - 4, 1085, x + w // 2 + 4, 1140], 10, fill=cuff)
        skin = _shade(self.c(self.s["skin"]), f)
        d = self.layer(f"hand_{side}")
        d.ellipse([x - 36, 1140, x + 40, 1230], fill=skin)
        d.ellipse([x + 16, 1150, x + 52, 1190], fill=skin)
        if side == "r":
            ink = self.c("ink")
            d = self.layer("hand_r_fist")
            d.ellipse([x - 40, 1135, x + 42, 1215], fill=skin)
            for k in range(3):
                d.arc([x - 30 + k * 22, 1150, x - 6 + k * 22, 1180], 200, 340, fill=_mix(skin, ink, 0.5), width=4)
            d = self.layer("hand_r_point")
            d.ellipse([x - 36, 1140, x + 36, 1215], fill=skin)
            _capsule(d, (x + 10, 1195), (x + 10, 1290), 26, skin)

    def leg(self, side: str):
        lg = self.s["legs"]
        x = JOINTS[f"hip_{side}"][0]
        f = 0.82 if side == "l" else 1.0
        dress = self.s["outfit"]["type"] in ("dress", "habit")
        d = self.layer(f"thigh_{side}")
        if dress:
            # skirt panel: back half (far) / front half (near); swings with the hip like a paper puppet
            sk = _shade(self.c(self.s["outfit"].get("skirt") or self.s["outfit"]["coat"]), f)
            if side == "l":
                d.polygon([(905, 1100), (1000, 1100), (1010, 1500), (990, 1790), (800, 1790), (850, 1400)], fill=sk)
            else:
                d.polygon([(1000, 1100), (1100, 1100), (1150, 1400), (1215, 1790), (990, 1790), (1000, 1500)], fill=sk)
                ap = self.s["outfit"].get("apron")
                if ap:
                    d.polygon([(1010, 1120), (1095, 1120), (1140, 1460), (1170, 1720), (1020, 1720), (1005, 1400)],
                              fill=self.c(ap))
                    d.line([(1000, 1125), (1100, 1125)], fill=_shade(self.c(ap), 0.85), width=14)
        else:
            col = lg["breeches"] if lg["type"] == "breeches" else lg["trousers"]  # "hide" uses trousers too
            _capsule(d, (x, 1130), (x, 1470), int(104 * min(self.width(), 1.3)), _shade(self.c(col), f))
            if lg["type"] == "breeches":
                d.rectangle([x - 48, 1440, x + 48, 1468], fill=_shade(self.c(col), f * 0.85))  # knee band
            o = self.s["outfit"]
            if o["type"] == "taino" and not o.get("nagua") and side == "r":  # loin cloth over the near thigh
                cot = self.c(o.get("coat") or "cream")
                d.polygon([(x - 60, 1110), (x + 70, 1110), (x + 60, 1290), (x + 5, 1310), (x - 50, 1290)], fill=cot)
                d.rectangle([x - 70, 1100, x + 80, 1135], fill=self.c(o.get("trim") or "rust"))
        d = self.layer(f"shin_{side}")
        if lg["type"] == "hide" and not dress:  # hide leggings into tall fur-topped boots
            _capsule(d, (x, 1470), (x, 1790), 90, _shade(self.c(lg["trousers"]), f))
            boot = _shade(self.c(lg["shoes"]), f)
            d.rounded_rectangle([x - 50, 1590, x + 50, 1810], 24, fill=boot)
            fur = _shade(self.c(lg.get("boot_trim") or "cream"), f)
            for k in range(4):
                d.ellipse([x - 58 + k * 30, 1570, x - 20 + k * 30, 1615], fill=fur)
        elif lg["type"] == "trousers" and not dress:
            _capsule(d, (x, 1470), (x, 1790), 88, _shade(self.c(lg["trousers"]), f))
            d.rectangle([x - 46, 1760, x + 46, 1800], fill=_shade(self.c(lg["trousers"]), f * 0.85))
        else:
            _capsule(d, (x, 1470), (x, 1800), 76, _shade(self.c(lg["stockings"]), f))
            if lg.get("gaiters"):
                d.polygon([(x - 42, 1520), (x + 42, 1520), (x + 46, 1800), (x - 46, 1800)],
                          fill=_shade(self.c(lg["gaiters"]), f))
                for y in range(1560, 1790, 50):
                    d.ellipse([x + 26, y, x + 38, y + 12], fill=_shade(self.c("cream"), f))
        d = self.layer(f"foot_{side}")
        shoe = _shade(self.c(lg["shoes"]), f)
        d.ellipse([x - 40, 1765, x + 40, 1835], fill=shoe)
        d.polygon([(x - 38, 1800), (x + 95, 1850), (x + 100, 1900), (x - 40, 1900)], fill=shoe)
        if lg.get("buckle"):
            d.rectangle([x + 18, 1838, x + 46, 1858], fill=_shade(self.c(lg["buckle"]), f))

    def torso(self):
        o = self.s["outfit"]
        k = self.width()
        cx = 1005

        def X(x):  # widen around the body centre line
            return cx + (x - cx) * k

        d = self.layer("torso")
        t = o["type"]
        if t in ("coat", "regimental"):
            coat = self.c(o["coat"])
            d.polygon([(X(905), 575), (X(1105), 575), (X(1140), 1000), (X(1150), 1210), (X(1010), 1190),
                       (990, 1110), (965, 1210), (X(855), 1215), (X(875), 1000)], fill=coat)
            if o["waistcoat"]:
                d.polygon([(985, 590), (X(1080), 590), (X(1095), 1080), (1000, 1105)], fill=self.c(o["waistcoat"]))
            if o["lapels"]:
                lap = self.c(o["lapels"])
                d.polygon([(X(1070), 585), (X(1110), 600), (X(1105), 960), (X(1078), 960)], fill=lap)
                d.polygon([(985, 590), (1010, 590), (1005, 960), (980, 960)], fill=_shade(lap, 0.9))
            if o["buttons"]:
                for j in range(6 if t == "regimental" else 5):
                    y = 690 + j * 52 if t == "regimental" else 700 + j * 75
                    bx = X(1090) if o["lapels"] else X(1056)
                    d.ellipse([bx - 8, y, bx + 8, y + 16], fill=self.c(o["buttons"]))
            d.line([(1000, 600), (990, 1110)], fill=_shade(coat, 0.78), width=8)
            if o["crossbelts"]:
                cb = self.c(o["crossbelts"])
                d.line([(X(915), 600), (X(1120), 1060)], fill=cb, width=34)
                d.line([(X(1095), 600), (X(900), 1060)], fill=_shade(cb, 0.92), width=34)
                d.ellipse([1000, 820, 1040, 860], fill=self.c(o["buttons"] or "mustard"))
        elif t == "jacket":  # short sailor's jacket over a shirt, trousers show below
            d.polygon([(X(905), 575), (X(1105), 575), (X(1130), 1000), (X(1120), 1150), (X(880), 1150), (X(875), 1000)],
                      fill=self.c(o["shirt"]))
            if o.get("stripes"):
                for y in range(640, 1150, 46):
                    d.line([(X(880), y), (X(1125), y)], fill=self.c(o["stripes"]), width=16)
            jk = self.c(o["coat"])
            d.polygon([(X(905), 575), (X(1000), 585), (X(1005), 1050), (X(870), 1060), (X(875), 1000)], fill=jk)
            d.polygon([(X(1080), 585), (X(1108), 580), (X(1135), 1000), (X(1125), 1050), (X(1085), 1050)], fill=jk)
            d.rectangle([X(875), 1100, X(1125), 1150], fill=self.c(self.s["legs"]["trousers"]))  # waistband
            if o.get("neckerchief"):
                d.polygon([(990, 578), (1075, 578), (1040, 690)], fill=self.c(o["neckerchief"]))
        elif t == "dress":
            bod = self.c(o.get("bodice", o["coat"]))
            d.polygon([(X(915), 585), (X(1095), 585), (X(1085), 1000), (X(1100), 1140), (X(905), 1140), (X(925), 1000)],
                      fill=bod)
            d.polygon([(X(935), 585), (X(1090), 585), (X(1060), 720), (X(965), 720)], fill=self.c(o["shirt"]))  # fichu
            d.line([(X(910), 1110), (X(1095), 1110)], fill=_shade(bod, 0.75), width=12)
        elif t == "parka":  # Ice Age hide parka: long body, fur hem, sewn seams (Beringia topic pack)
            hide = self.c(o["coat"])
            fur = self.c(o.get("trim") or "cream")
            d.polygon([(X(900), 575), (X(1110), 575), (X(1150), 980), (X(1175), 1290), (X(835), 1290), (X(860), 980)],
                      fill=hide)
            for x0 in range(int(X(835)), int(X(1175)), 34):  # shaggy fur hem
                d.ellipse([x0 - 6, 1250, x0 + 40, 1320], fill=fur)
            seam = _shade(hide, 0.7)
            for y in range(620, 1240, 34):  # running stitches down the front seam
                d.line([(1062, y), (1064, y + 16)], fill=seam, width=6)
            d.line([(X(870), 1120), (X(1160), 1120)], fill=_shade(hide, 0.82), width=16)  # belt
            if o.get("pattern"):  # zigzag band of dyed hide above the fur hem
                pc = self.c(o["pattern"])
                xs = list(range(int(X(850)) + 20, int(X(1165)) - 20, 36))
                pts = [(x, 1190 if i % 2 else 1225) for i, x in enumerate(xs)]
                d.line(pts, fill=pc, width=14)
        elif t == "mantle":  # deerskin robe worn over one shoulder, fringed hem, optional wampum strings
            hide = self.c(o["coat"])
            d.polygon([(X(905), 575), (X(1105), 575), (X(1135), 1000), (X(1140), 1180), (X(865), 1180), (X(870), 1000)],
                      fill=self.c(o["shirt"]))
            d.polygon([(X(900), 575), (X(1010), 580), (X(1150), 1000), (X(1160), 1230), (X(1000), 1240),
                       (X(860), 1200), (X(865), 980)], fill=hide)
            for x0 in range(int(X(865)), int(X(1160)), 22):  # fringe
                d.line([(x0, 1205), (x0 + 4, 1262)], fill=_shade(hide, 0.78), width=7)
            d.line([(X(905), 600), (X(1150), 1010)], fill=_shade(hide, 0.8), width=8)  # robe edge
            if o.get("trim"):  # quill/paint band along the edge
                d.line([(X(915), 640), (X(1140), 1040)], fill=self.c(o["trim"]), width=12)
            if o.get("wampum"):  # strings of white and purple shell beads
                for k in range(3):
                    x = X(1010 + k * 26)
                    for j, y in enumerate(range(610, 900, 26)):
                        d.ellipse([x - 9, y, x + 9, y + 20],
                                  fill=self.c("cream") if (j + k) % 3 else self.c(o["wampum"]))
        elif t == "taino":  # Taíno dress: bare torso, cotton belt and loin cloth or nagua skirt, body paint, guanín
            skin = self.c(self.s["skin"])
            d.polygon([(X(905), 575), (X(1105), 575), (X(1125), 1000), (X(1120), 1150), (X(885), 1150), (X(880), 1000)],
                      fill=skin)
            d.line([(X(940), 760), (X(1080), 770)], fill=_shade(skin, 0.9), width=5)  # chest line
            if o.get("paint"):  # achiote red / jagua black bands
                pc = self.c(o["paint"])
                for y in (700, 740):
                    d.line([(X(900), y), (X(1110), y + 10)], fill=pc, width=12)
                for j in range(4):
                    d.ellipse([X(930) + j * 40, 880, X(930) + j * 40 + 20, 900], fill=pc)
            cot = self.c(o.get("coat") or "cream")
            if o.get("nagua"):  # women's cotton skirt; length showed rank in Spanish accounts
                d.polygon([(X(880), 1090), (X(1125), 1090), (X(1170), 1330), (X(840), 1330)], fill=cot)
                for x0 in range(int(X(850)), int(X(1165)), 34):
                    d.line([(x0, 1130), (x0 + 6, 1320)], fill=_shade(cot, 0.86), width=5)
            else:
                d.polygon([(X(985), 1110), (X(1065), 1110), (X(1075), 1270), (X(1025), 1290), (X(975), 1270)], fill=cot)
            d.rectangle([X(880), 1090, X(1125), 1130], fill=self.c(o.get("trim") or "rust"))
            if o.get("beads"):
                bc = self.c(o["beads"])
                for j in range(9):
                    a = math.radians(20 + j * 17.5)
                    bx, by = 1005 + 85 * math.cos(a), 590 + 90 * math.sin(a)
                    d.ellipse([bx - 11, by - 11, bx + 11, by + 11], fill=bc if j % 2 else self.c("cream"))
            if o.get("guanin"):  # gold-copper guanín disc, a mark of a cacique
                g = self.c(o["guanin"])
                gx = X(1100)
                d.line([(gx - 40, 600), (gx, 690)], fill=self.c("ink"), width=4)
                d.ellipse([gx - 40, 680, gx + 40, 760], fill=g)
                d.ellipse([gx - 20, 700, gx + 20, 740], outline=_shade(g, 0.7), width=5)
        elif t == "habit":  # friar's habit: long white tunic, scapular, black cape (Dominican)
            tun = self.c(o["coat"])
            d.polygon([(X(905), 575), (X(1105), 575), (X(1135), 1000), (X(1150), 1150), (X(865), 1150), (X(875), 1000)], fill=tun)
            d.polygon([(X(975), 585), (X(1045), 585), (X(1050), 1150), (X(970), 1150)], fill=_shade(tun, 0.92))  # scapular
            cape = self.c(o.get("cape") or "ink")
            d.polygon([(X(895), 575), (X(960), 575), (X(925), 1000), (X(900), 1300), (X(850), 1300), (X(865), 990)], fill=cape)
            d.polygon([(X(1060), 575), (X(1115), 575), (X(1150), 990), (X(1170), 1300), (X(1110), 1300), (X(1080), 1000)],
                      fill=_shade(cape, 1.1))
            d.chord([X(900), 520, X(1110), 660], 0, 180, fill=cape)  # hood folded at the neck
            d.line([(X(880), 1100), (X(1130), 1100)], fill=_shade(tun, 0.7), width=10)  # belt
        else:
            raise ValueError(f"outfit type {t!r}")
        if t in ("taino", "habit"):
            return
        if t == "mantle":
            return
        if t == "parka":
            return
        if t != "dress" and o.get("neckerchief") is None and t != "jacket":
            d.polygon([(995, 580), (1060, 580), (1030, 680)], fill=self.c(o["shirt"]))

    def head(self):
        s, fa = self.s, self.s["face"]
        skin = self.c(s["skin"])
        hair = self.c(s["hair"]["color"]) if s["hair"]["style"] != "none" else None
        style = s["hair"]["style"]
        # back hair (behind the head)
        d = self.layer("hair_back")
        drew_back = False
        if style in ("queue", "wig", "loose", "bun", "page"):
            d.ellipse([890, 330, 1060, 560], fill=hair)
            drew_back = True
        if style == "queue":
            _capsule(d, (905, 520), (895, 640), 36, hair)
            d.rectangle([880, 540, 915, 565], fill=self.c("ink"))
        elif style == "wig":
            for y in (455, 510):  # side rolls of a powdered wig
                d.ellipse([918, y - 28, 990, y + 28], fill=_shade(hair, 0.93))
            _capsule(d, (905, 520), (895, 640), 34, hair)
            d.rectangle([880, 540, 915, 565], fill=self.c("ink"))
        elif style == "loose":
            d.polygon([(890, 420), (965, 420), (985, 650), (880, 640)], fill=hair)
        elif style == "bun":
            d.ellipse([862, 400, 960, 500], fill=hair)
        elif style == "page":  # 1470s-1500s Florentine bob: full to the jaw, ends turned under
            d.polygon([(885, 400), (975, 400), (995, 600), (880, 600)], fill=hair)
            d.ellipse([872, 560, 1000, 625], fill=hair)
        if not drew_back:
            del self.layers["hair_back"]

        d = self.layer("head")
        d.rectangle([968, 520, 1045, 620], fill=_shade(skin, 0.93))  # neck
        shape = fa["head_shape"]
        if shape == "round":
            d.ellipse([898, 300, 1122, 560], fill=skin)
        elif shape == "long":
            d.ellipse([912, 290, 1108, 572], fill=skin)
        elif shape == "square":  # broad jaw
            d.ellipse([905, 305, 1115, 545], fill=skin)
            d.rounded_rectangle([935, 440, 1112, 568], 36, fill=skin)
        elif shape == "heart":  # wide cheeks, small pointed chin
            d.ellipse([903, 300, 1117, 520], fill=skin)
            d.polygon([(925, 470), (1110, 470), (1072, 556), (1030, 566)], fill=skin)
        else:
            d.ellipse([905, 305, 1115, 555], fill=skin)
        if fa["double_chin"]:
            d.arc([1010, 520, 1100, 590], 20, 150, fill=_shade(skin, 0.84), width=7)
        if fa["age"] == "old":
            d.arc([1050, 470, 1100, 520], 100, 190, fill=_shade(skin, 0.8), width=5)  # cheek line
            for k in range(2):  # forehead lines
                d.arc([1010, 350 + k * 18, 1100, 400 + k * 18], 200, 330, fill=_shade(skin, 0.84), width=4)
        nose = {"straight": [(1105, 410), (1150, 470), (1104, 482)],
                "round": [(1104, 415), (1140, 468), (1128, 486), (1104, 484)],
                "long": [(1102, 400), (1162, 480), (1102, 490)],
                "small": [(1108, 430), (1138, 470), (1106, 478)],
                "hook": [(1104, 400), (1146, 430), (1152, 478), (1132, 470), (1104, 486)],
                "button": [(1108, 440), (1134, 462), (1128, 480), (1106, 480)]}[fa["nose"]]
        d.polygon(nose, fill=skin)
        if fa["nose"] in ("round", "button"):
            d.ellipse([1112, 456, 1140, 484], fill=_mix(skin, self.c("rust"), 0.18))
        d.ellipse([948, 410, 990, 470], fill=_shade(skin, 0.86))  # ear
        if fa["blush"]:
            d.ellipse([1050, 455, 1095, 485], fill=_mix(skin, self.c("rust"), 0.28))
        if fa["freckles"]:
            for fx, fy in ((1062, 462), (1078, 470), (1088, 458), (1070, 476), (1096, 472)):
                d.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=_mix(skin, self.c("wood"), 0.5))
        if hair is not None and style != "none":
            if style == "short":
                d.pieslice([900, 298, 1112, 540], 165, 275, fill=hair)
            elif style == "crop":  # 1890s short cut with a full top, parted and brushed forward
                d.pieslice([898, 292, 1114, 520], 160, 320, fill=hair)
                d.chord([960, 290, 1100, 350], 180, 360, fill=hair)
            elif style == "page":  # full crown with a fringe over the brow
                d.pieslice([896, 288, 1116, 540], 150, 330, fill=hair)
                d.chord([985, 286, 1106, 392], 160, 360, fill=hair)
            elif style == "loose" and fa["age"] == "old":
                d.pieslice([900, 300, 1110, 520], 175, 230, fill=hair)  # receding: hair only at the back
            else:
                d.pieslice([900, 300, 1110, 520], 180, 300, fill=hair)
        fh = fa["facial_hair"]
        fh_col = self.c(fa["facial_hair_color"]) if fa["facial_hair_color"] else (hair or self.c("bark"))
        if fh == "stubble":
            stub = _mix(skin, fh_col, 0.32)
            d.chord([975, 440, 1116, 568], 15, 165, fill=stub)  # shadow along the jaw and chin
        elif fh in ("beard", "goatee"):
            if fh == "beard":
                d.polygon([(965, 455), (990, 470), (1060, 486), (1112, 486), (1120, 530), (1096, 586), (1040, 604),
                           (985, 572), (958, 515)], fill=fh_col)
            else:
                d.polygon([(1060, 520), (1112, 515), (1104, 572), (1072, 582)], fill=fh_col)
        if fh in ("mustache", "beard"):
            d.polygon([(1058, 492), (1082, 482), (1118, 488), (1124, 500), (1092, 497), (1062, 502)],
                      fill=_shade(fh_col, 0.92))
        if fh == "sideburns":
            d.polygon([(968, 420), (998, 420), (1018, 520), (1060, 540), (1040, 556), (990, 540), (966, 480)], fill=fh_col)
        if fh == "pointed":  # early-1600s style: mustache with a pointed chin beard (e.g. the 1616 John Smith engraving)
            d.polygon([(1030, 505), (1102, 498), (1122, 520), (1114, 562), (1088, 622), (1062, 584), (1030, 545)],
                      fill=fh_col)
            d.polygon([(1056, 492), (1084, 480), (1126, 486), (1134, 504), (1094, 498), (1060, 504)], fill=_shade(fh_col, 0.92))
        if fa["earrings"]:
            d.ellipse([958, 468, 980, 490], fill=self.c(fa["earrings"]))
            d.ellipse([962, 488, 976, 512], fill=self.c(fa["earrings"]))
        if fa["glasses"]:
            ink = self.c("ink")
            d.ellipse([1046, 404, 1094, 448], outline=ink, width=6)
            d.line([(1050, 418), (975, 430)], fill=ink, width=5)

        # eyebrows: (inner end y, outer end y) relative; inner end is the one toward the nose (right)
        by = 398
        brows = {"normal": ((1048, by), (1092, by - 6), 12), "high": ((1048, by - 8), (1092, by - 14), 11),
                 "heavy": ((1046, by + 2), (1094, by - 4), 18), "angled": ((1046, by - 1), (1094, by + 9), 14),
                 "arched": None, "worried": ((1048, by + 4), (1092, by - 12), 11)}
        brow_col = hair if hair is not None and s["hair"]["style"] != "wig" else _shade(skin, 0.6)
        if fa["age"] == "old" and hair is not None:
            brow_col = _shade(hair, 0.8)
        if fa["brow_color"]:
            brow_col = self.c(fa["brow_color"])
        ink = self.c("ink")
        white = self.c("cream")
        eye = fa["eyes"]
        for name in ("eyes_open", "eyes_closed"):
            d = self.layer(name)
            if name == "eyes_open":
                if eye == "dot":
                    d.ellipse([1060, 414, 1076, 432], fill=ink)
                elif eye == "white":  # almond white + iris looking forward
                    d.ellipse([1048, 408, 1090, 438], fill=white)
                    d.ellipse([1066, 410, 1088, 436], fill=self.c(fa["iris"]))
                    d.ellipse([1072, 416, 1084, 430], fill=ink)
                elif eye == "sleepy":  # heavy upper lid
                    d.ellipse([1054, 410, 1082, 440], fill=ink)
                    d.chord([1048, 402, 1088, 436], 180, 360, fill=_shade(skin, 0.9))
                    d.line([(1048, 420), (1088, 420)], fill=ink, width=5)
                elif eye == "narrow":
                    d.ellipse([1052, 416, 1086, 432], fill=ink)
                elif eye == "big":
                    d.ellipse([1052, 400, 1084, 442], fill=ink)
                    d.ellipse([1066, 406, 1078, 418], fill=white)
                    d.ellipse([1058, 428, 1064, 434], fill=white)
                else:  # "oval"
                    d.ellipse([1057, 408, 1079, 438], fill=ink)
                    d.ellipse([1066, 413, 1074, 421], fill=white)
                if fa["lashes"]:
                    d.line([(1078, 406), (1092, 396)], fill=ink, width=5)
                    d.line([(1070, 403), (1078, 392)], fill=ink, width=4)
            else:
                d.arc([1052, 408, 1084, 434], 10, 170, fill=ink, width=7)
                if fa["lashes"]:
                    d.line([(1082, 424), (1094, 430)], fill=ink, width=4)
            if fa["brows"] == "arched":
                d.arc([1042, 386, 1098, 420], 200, 330, fill=brow_col, width=10)
            else:
                (x0, y0), (x1, y1), bw = brows[fa["brows"]]
                d.line([(x0, y0), (x1, y1)], fill=brow_col, width=bw)

        lip = _mix(skin, self.c("bark"), 0.75)
        dark = _shade(lip, 0.6)
        m = fa["mouth"]
        mx0, mx1, my = {"small": (1068, 1094, 503), "wide": (1052, 1110, 503)}.get(m, (1060, 1100, 501))
        d = self.layer("mouth_closed")
        if m == "smile":
            d.arc([1054, 476, 1104, 510], 25, 150, fill=lip, width=10)
        elif m == "frown":
            d.arc([1058, 496, 1102, 524], 205, 330, fill=lip, width=10)
        elif m == "full":  # fuller lips
            d.ellipse([1062, 494, 1100, 510], fill=_mix(skin, self.c("rust"), 0.6))
            d.line([(1062, 502), (1100, 500)], fill=dark, width=4)
        else:
            d.line([(mx0, my), (mx1, my - 4)], fill=lip, width=9 if m == "thin" else 13)
        d = self.layer("mouth_half")
        d.ellipse([mx0 + 4, 490, mx1, 512], fill=lip)
        d = self.layer("mouth_open")
        d.ellipse([mx0 + 2, 482, mx1 + 2, 522], fill=lip)
        d.ellipse([mx0 + 12, 500, mx1 - 6, 518], fill=dark)
        if m in ("smile", "wide"):
            d.rectangle([mx0 + 10, 484, mx1 - 4, 492], fill=white)  # teeth

    def collar(self):
        fa = self.s["face"]
        if not fa["collar"]:
            return
        col = self.c(fa["collar_color"])
        edge = _shade(col, 0.82)
        d = ImageDraw.Draw(self.layers["torso"])  # on the shoulders, behind the chin and beard
        if fa["collar"] == "ruff":  # pleated lace ruff (1590s-1620s portraits)
            d.ellipse([905, 530, 1135, 650], fill=col)
            for a in range(0, 360, 15):
                rx, ry = 1020 + 108 * math.cos(math.radians(a)), 590 + 54 * math.sin(math.radians(a))
                d.ellipse([rx - 16, ry - 14, rx + 16, ry + 14], fill=col, outline=edge, width=3)
            for x in range(930, 1115, 18):
                d.line([(x, 555), (x + 6, 628)], fill=edge, width=3)
        elif fa["collar"] == "band":  # flat falling band collar (1620s, plainer dress)
            d.polygon([(960, 560), (1080, 560), (1110, 640), (1020, 660), (940, 640)], fill=col)
            d.line([(1020, 565), (1020, 655)], fill=edge, width=4)
        elif fa["collar"] == "fur":  # fur-trimmed coat collar over a white stock (Duplessis 1778 portrait)
            fur = _shade(self.c(self.s["outfit"]["coat"]), 0.62)
            for k, (x, y) in enumerate([(905, 590), (930, 618), (1068, 600), (1088, 632), (1098, 668), (1102, 706),
                                        (1100, 744), (1096, 782)]):  # round the back of the neck, then down the front edge
                d.ellipse([x - 32, y - 26, x + 32, y + 26], fill=_shade(fur, 0.9 + 0.1 * (k % 2)))
            d.polygon([(1012, 556), (1066, 556), (1078, 600), (1052, 640), (1018, 616)], fill=col)  # white stock
            d.line([(1040, 590), (1046, 630)], fill=edge, width=3)
        elif fa["collar"] == "jabot":  # white neckcloth with a lace ruffle down the shirt front (1790s)
            d.polygon([(1040, 556), (1100, 556), (1112, 600), (1050, 610)], fill=col)
            for k, y in enumerate(range(600, 740, 24)):
                d.ellipse([1092 - k * 3, y - 16, 1146 - k * 3, y + 18], fill=col, outline=edge, width=3)
        elif fa["collar"] == "pearls":  # low neckline with a choker of pearls (Blyth pastel, 1766)
            d = ImageDraw.Draw(self.layers["head"])  # round the neck, which belongs to the head layer
            for j in range(9):  # the visible front of the string, hanging just under the chin
                a = math.radians(40 + j * 15)
                px, py = 1015 + 62 * math.cos(a), 560 + 36 * math.sin(a)
                d.ellipse([px - 15, py - 15, px + 15, py + 15], fill=col, outline=edge, width=3)
        elif fa["collar"] == "fichu":  # white neck kerchief crossed over the bodice (1780s-1800s)
            d.polygon([(925, 565), (1120, 565), (1095, 650), (1035, 760), (985, 700), (935, 640)], fill=col)
            d.line([(1035, 600), (1035, 755)], fill=edge, width=4)
            d.line([(950, 600), (1030, 690)], fill=edge, width=3)
            d.line([(1105, 600), (1042, 690)], fill=edge, width=3)
        else:
            raise ValueError(f"collar {fa['collar']!r}")

    def hat(self):
        hw = self.s["headwear"]
        if hw["type"] == "none":
            return
        col = self.c(hw["color"])
        d = self.layer("hat")
        if hw["type"] == "tricorn":
            d.ellipse([945, 262, 1090, 350], fill=col)
            d.polygon([(862, 372), (930, 300), (1010, 318), (1090, 296), (1182, 352), (1070, 382), (960, 386)], fill=col)
            trim = self.c(hw["trim"]) if hw["trim"] else _shade(col, 1.6)
            d.line([(866, 372), (960, 384), (1070, 380), (1178, 353)], fill=trim, width=10)
            if hw.get("cockade"):
                d.ellipse([1066, 312, 1096, 342], fill=self.c(hw["cockade"]))
        elif hw["type"] == "mob_cap":  # soft linen cap with a frill
            d.ellipse([890, 255, 1100, 395], fill=col)
            for x in range(895, 1105, 26):
                d.ellipse([x - 15, 352, x + 15, 380], fill=col)
            if hw.get("trim"):
                d.line([(905, 358), (1095, 358)], fill=self.c(hw["trim"]), width=10)
        elif hw["type"] == "knit_cap":
            d.pieslice([898, 280, 1112, 470], 180, 360, fill=col)
            d.rounded_rectangle([895, 362, 1115, 400], 14, fill=_shade(col, 0.85))
        elif hw["type"] == "fur_hood":  # parka hood with a fur ruff framing the face
            d.ellipse([872, 268, 1128, 600], fill=col)
            d.polygon([(880, 470), (960, 620), (1060, 640), (1110, 560)], fill=col)
            ruff = self.c(hw.get("trim") or "cream")
            for a in range(0, 360, 20):  # tufts on the rim of the face opening
                rx, ry = 1060 + 88 * math.cos(math.radians(a)), 445 + 120 * math.sin(math.radians(a))
                d.ellipse([rx - 30, ry - 30, rx + 30, ry + 30], fill=ruff)
            d.ellipse([985, 335, 1140, 560], fill=(0, 0, 0, 0))  # face opening (transparent)
        elif hw["type"] == "fur_cap":  # soft marten-fur cap (Franklin in Paris, 1777 Cochin engraving)
            d.chord([905, 250, 1105, 450], 180, 360, fill=col)
            for x in range(915, 1100, 22):  # ragged fur edge over the brow
                d.ellipse([x - 16, 330, x + 16, 372], fill=_shade(col, 0.9 + 0.08 * ((x // 22) % 2)))
            for x, y in ((960, 290), (1010, 275), (1055, 292), (990, 315), (1040, 318)):
                d.arc([x - 14, y - 10, x + 14, y + 10], 200, 340, fill=_shade(col, 0.75), width=4)
        elif hw["type"] == "capotain":  # tall crowned hat of the 1600s-1620s with a band
            d.polygon([(945, 345), (965, 175), (1080, 170), (1095, 345)], fill=col)
            d.ellipse([960, 155, 1085, 195], fill=_shade(col, 1.12))
            d.ellipse([845, 325, 1195, 380], fill=_shade(col, 0.88))
            d.rectangle([948, 300, 1092, 330], fill=self.c(hw.get("trim") or "mustard"))
        elif hw["type"] == "brim_hat":  # 1920s field hat
            d.ellipse([930, 255, 1095, 365], fill=col)
            d.ellipse([850, 335, 1185, 395], fill=_shade(col, 0.88))
            d.rectangle([935, 330, 1092, 352], fill=self.c(hw.get("trim") or "bark"))
        elif hw["type"] in ("headband", "antlers"):  # woven band; chiefs: deer antlers (Haudenosaunee)
            d.rounded_rectangle([905, 318, 1105, 352], 12, fill=col)
            if hw.get("trim"):
                for x in range(915, 1100, 30):
                    d.rectangle([x, 326, x + 14, 344], fill=self.c(hw["trim"]))
            if hw["type"] == "antlers":
                ant = self.c(hw.get("antler") or "parchment")
                for sd, bx in ((-1, 955), (1, 1055)):
                    pts = [(bx, 322), (bx + sd * 30, 260), (bx + sd * 70, 200), (bx + sd * 90, 150)]
                    d.line(pts, fill=ant, width=16, joint="curve")
                    for k, (tx, ty) in enumerate(pts[1:3]):
                        d.line([(tx, ty), (tx - sd * 20, ty - 60 - k * 10)], fill=ant, width=12)
            elif hw.get("feather"):
                fc = self.c(hw["feather"])
                d.polygon([(1080, 330), (1120, 210), (1140, 140), (1150, 215), (1100, 335)], fill=fc)
                d.line([(1090, 330), (1140, 150)], fill=_shade(fc, 0.6), width=4)
        elif hw["type"] == "morion":  # 16th-century Spanish soldier's helmet: comb crest, upturned brim
            d.chord([915, 230, 1100, 420], 180, 360, fill=col)
            d.polygon([(965, 240), (1005, 175), (1050, 240)], fill=_shade(col, 0.9))  # comb
            d.polygon([(840, 300), (905, 330), (1110, 330), (1175, 300), (1150, 345), (865, 345)], fill=_shade(col, 0.85))
            d.line([(950, 300), (1080, 300)], fill=_shade(col, 1.2), width=6)
        elif hw["type"] == "feather_crown":  # cacique's band of upright parrot feathers
            d.rounded_rectangle([905, 318, 1105, 356], 12, fill=col)
            cols = [self.c(x) for x in (hw.get("feathers") or ["rust", "mustard", "teal"])]
            for k, x in enumerate(range(915, 1105, 26)):
                fc = cols[k % len(cols)]
                h = 120 + 30 * math.sin(k * 0.9)
                d.polygon([(x, 330), (x + 12, 330 - h), (x + 24, 330)], fill=fc)
                d.line([(x + 12, 328), (x + 12, 336 - h)], fill=_shade(fc, 0.65), width=3)
            for x in range(925, 1100, 40):
                d.ellipse([x, 328, x + 18, 346], fill=self.c(hw.get("trim") or "cream"))
        elif hw["type"] == "snakes":  # Tadodaho in the oral tradition: snakes twisting in his hair
            for k, (x0, a0) in enumerate(((900, 0.0), (950, 1.3), (1010, 2.2), (1070, 0.7), (1110, 1.9))):
                pts = [(x0 + 40 * math.sin(a0 + j * 0.7), 360 - j * 22) for j in range(9)]
                d.line(pts, fill=col if k % 2 else _shade(col, 1.25), width=18, joint="curve")
                hx, hy = pts[-1]
                d.ellipse([hx - 16, hy - 12, hx + 16, hy + 12], fill=col)
                d.ellipse([hx + 2, hy - 6, hx + 8, hy], fill=self.c("mustard"))
        else:
            raise ValueError(f"headwear {hw['type']!r}")

    HEAD_LAYERS = ("hair_back", "head", "eyes_open", "eyes_closed", "mouth_closed", "mouth_half", "mouth_open", "hat")

    def scale_head(self, k: float = 1.3, centre=(1008, 575)):
        """Storybook proportions: enlarge the head group around the neck (the neck pivot stays put)."""
        cx, cy = centre
        for n in self.HEAD_LAYERS:
            if n in self.layers:
                im = self.layers[n]
                # inverse affine: output (x, y) samples input ((x - cx) / k + cx, (y - cy) / k + cy)
                self.layers[n] = im.transform(im.size, Image.AFFINE, (1 / k, 0, cx - cx / k, 0, 1 / k, cy - cy / k),
                                              resample=Image.BICUBIC)

    # ------------------------------------------------------------ assemble
    def build(self) -> tuple[dict[str, Image.Image], list[str]]:
        dress = self.s["outfit"]["type"] in ("dress", "habit")
        self.arm("l")
        self.leg("l")
        self.torso()
        self.leg("r")
        self.head()
        self.hat()
        self.arm("r")
        self.scale_head()
        self.collar()
        mouth_eyes = ["eyes_open", "eyes_closed", "mouth_closed", "mouth_half", "mouth_open"]
        back = ["hair_back"] if "hair_back" in self.layers else []
        hat = ["hat"] if "hat" in self.layers else []
        arm_l = ["upper_arm_l", "forearm_l", "hand_l"]
        arm_r = ["upper_arm_r", "forearm_r", "hand_r", "hand_r_fist", "hand_r_point"]
        if dress:  # legs under the skirt; the near skirt panel goes over the bodice's hem
            order = (arm_l + ["shin_l", "foot_l", "shin_r", "foot_r", "thigh_l"] + back + ["torso", "thigh_r", "head"]
                     + mouth_eyes + hat + arm_r)
        else:
            order = (arm_l + ["thigh_l", "shin_l", "foot_l"] + back + ["torso", "thigh_r", "shin_r", "foot_r", "head"]
                     + mouth_eyes + hat + arm_r)
        assert set(order) == set(self.layers), set(order) ^ set(self.layers)
        return self.layers, order


def pivots_image() -> Image.Image:
    im = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x, y in JOINTS.values():
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=RED)
    return im


def build_character(spec: dict, out: Path, style: StylePack) -> Path:
    """Write one character folder in ART_SPEC layout: <layer>.png, pivots.png, layers.json, character.json."""
    layers, order = _Builder(spec, style).build()
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    for name, im in layers.items():
        im.save(out / f"{name}.png")
    pivots_image().save(out / "pivots.png")
    (out / "layers.json").write_text(json.dumps({"order": order, "profile": PROFILE_ID}, indent=1))
    meta = {k: spec[k] for k in ("id", "handle", "name", "role", "period", "notes", "sources") if k in spec}
    meta.update({"profile": PROFILE_ID, "style_pack": f"{style.id}@{style.version}", "kit_spec": spec})
    (out / "character.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def rest_pose(folder: Path) -> Image.Image:
    """Flat composite of the default layers (first sprite of each swap slot) in z order."""
    order = json.loads((folder / "layers.json").read_text())["order"]
    skip = {"eyes_closed", "mouth_half", "mouth_open", "hand_r_fist", "hand_r_point"}
    im = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    for n in order:
        if n not in skip:
            im.alpha_composite(Image.open(folder / f"{n}.png").convert("RGBA"))
    return im


def main(src: Path, out: Path) -> None:
    style = load()
    specs = sorted(src.glob("*.json")) if src.is_dir() else [src]
    for p in specs:
        spec = json.loads(p.read_text(encoding="utf-8"))
        build_character(spec, out / spec["handle"], style)
        print("built", spec["id"], spec["handle"])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))


def paper_pose(folder: Path, style: StylePack, scale: float = 0.5, swaps: dict[str, str] | None = None) -> Image.Image:
    """Rest pose with every layer cut as its own piece of paper (as the renderer does), at `scale`."""
    order = json.loads((folder / "layers.json").read_text())["order"]
    swap_slots = {"eyes": ["eyes_open", "eyes_closed"], "mouth": ["mouth_closed", "mouth_half", "mouth_open"],
                  "hand_r": ["hand_r", "hand_r_fist", "hand_r_point"]}
    want = {slot: names[0] for slot, names in swap_slots.items()}
    want.update(swaps or {})
    hidden = {n for slot, names in swap_slots.items() for n in names if n != want[slot]}
    from . import paper as _paper

    size = int(CANVAS * scale)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for z, n in enumerate(order):
        if n in hidden:
            continue
        part = Image.open(folder / f"{n}.png").convert("RGBA")
        bbox = part.getbbox()
        if bbox is None:
            continue
        piece = part.crop(bbox)
        piece = piece.resize((max(1, round(piece.width * scale)), max(1, round(piece.height * scale))), Image.LANCZOS)
        small = n.startswith(("eyes", "mouth"))
        p, pad = _paper.paperize(piece, style, seed=z + 11, shadow=not small, roughness=0.0 if small else 0.45)
        im.alpha_composite(p, (round(bbox[0] * scale) - pad, round(bbox[1] * scale) - pad))
    return im
