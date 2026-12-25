"""Scene painters for the Ice Age episode. One class per scene `kind` in script.json.

A scene gets its script entry and its timeline entry, cuts all paper once in __init__, and paints any
local time t (seconds from scene start) in `paint(t)`. `Scene.frame(t)` adds the shared overlays
(chapter card, kinetic text, torn-paper wipes) on top.
"""

from __future__ import annotations

import dataclasses
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ..motion import PaperRig, Pose
from ..style import StylePack
from . import props
from .camera import Camera
from .inserts import Inserts
from .kinetic import Kinetic, wipe
from .kit import (
    H,
    Particles,
    Sprite,
    W,
    back_out,
    clamp,
    cut,
    ease_out,
    font,
    paste_clipped,
    radial_glow,
    rgba,
    ridge,
    smooth,
    vertical_gradient,
    window,
)
from .mapview import COAST_ROUTE, CORRIDOR_ROUTE, MH, MW, SITES, PaperMap, draw_route, pin, project, region_labels

WIPE_S = 0.5


@lru_cache(maxsize=1)
def vignette() -> Image.Image:
    """Soft dark edges: pulls the eye to the centre and gives the flat paper some depth."""
    q = 4
    yy, xx = np.mgrid[0:H // q, 0:W // q].astype(np.float32)
    r = np.sqrt(((xx - W / q / 2) / (W / q / 2)) ** 2 + ((yy - H / q / 2) / (H / q / 2)) ** 2)
    a = (np.clip((r - 0.75) / 0.7, 0, 1) ** 1.6 * 110).astype(np.uint8)
    arr = np.zeros((H // q, W // q, 4), np.uint8)
    arr[..., :3] = (20, 22, 26)
    arr[..., 3] = a
    return Image.fromarray(arr, "RGBA").resize((W, H), Image.BILINEAR)


# ------------------------------------------------------------------ poses
def walk(t: float, period: float = 1.0, phase: float = 0.0, carry: bool = False) -> Pose:
    p = 2 * math.pi * (t / period + phase)
    s, c2 = math.sin(p), math.cos(2 * p)
    rot = {"thigh_r": -24 * s, "thigh_l": 24 * s,
           "shin_r": 32 * max(0.0, math.sin(p + 1.2)) + 4, "shin_l": 32 * max(0.0, math.sin(p + 1.2 + math.pi)) + 4,
           "foot_r": -10 * s, "foot_l": 10 * s,
           "upper_arm_r": 18 * s, "upper_arm_l": -18 * s, "forearm_r": -12 - 8 * max(0, s), "forearm_l": -12 - 8 * max(0, -s),
           "torso": 4 + 1.5 * c2, "head": -1.5 * c2, "hat": -1.0 * c2}
    if carry:
        rot.update({"upper_arm_r": -35, "forearm_r": -75, "upper_arm_l": -30, "forearm_l": -70})
    return Pose(rot=rot, root=(0, -9 * c2))


def idle(t: float, seed: float = 0.0, look: float = 0.0) -> Pose:
    b = math.sin(t * 1.6 + seed)
    blink = (t + seed) % 4.3 < 0.13
    return Pose(rot={"torso": 1.2 * b, "head": look + 1.5 * math.sin(t * 0.7 + seed), "upper_arm_r": 3 * b,
                     "upper_arm_l": -2 * b, "forearm_r": -6, "forearm_l": -6},
                swap={"eyes": "eyes_closed" if blink else "eyes_open"})


def gesture(t: float, seed: float = 0.0, amount: float = 1.0) -> Pose:
    """Story-telling: the near arm rises and sweeps, the hand opens."""
    p = idle(t, seed)
    g = amount * (0.5 + 0.5 * math.sin(t * 1.1 + seed))
    p.rot.update({"upper_arm_r": -40 - 50 * g, "forearm_r": -30 - 25 * math.sin(t * 2.2 + seed), "head": 4 * g})
    p.swap["mouth"] = "mouth_half" if math.sin(t * 9 + seed) > 0.2 and amount > 0.2 else "mouth_closed"
    p.swap["hand_r"] = "hand_r_point" if g > 0.8 else "hand_r"
    return p


def sew(t: float, seed: float = 0.0) -> Pose:
    p = idle(t, seed, look=8)
    k = math.sin(t * 3.0)
    p.rot.update({"upper_arm_r": -55, "forearm_r": -60 + 25 * k, "upper_arm_l": -45, "forearm_l": -70})
    return p


# ------------------------------------------------------------------ context + base scene
class Ctx:
    """Shared, expensive things: style, characters, the paper map."""

    def __init__(self, style: StylePack, chars: Path, geojson: Path, map_details: bool = False):
        self.style, self.chars, self.geojson, self.map_details = style, chars, geojson, map_details
        self.kin = Kinetic(style)
        self._rigs: dict = {}
        self._map: PaperMap | None = None

    def rig(self, handle: str, scale: float, seed: int = 0) -> PaperRig:
        key = (handle, round(scale, 3))
        if key not in self._rigs:
            self._rigs[key] = PaperRig(self.chars / handle, self.style, scale, seed=seed)
        return self._rigs[key]

    @property
    def map(self) -> PaperMap:
        if self._map is None:
            self._map = PaperMap(self.style, self.geojson, details=self.map_details)
        return self._map


class Scene:
    def __init__(self, ctx: Ctx, sc: dict, tl: dict):
        self.ctx, self.sc, self.tl, self.style = ctx, sc, tl, ctx.style
        self.start, self.end = tl["start"], tl["end"]
        self.dur = self.end - self.start
        self.lines = [(ln["start"] - self.start, ln["end"] - self.start) for ln in tl["lines"]]
        self.by_id = {ln["id"]: (ln["start"] - self.start, ln["end"] - self.start) for ln in tl["lines"]}
        # backgrounds: same paper, less mottling, so big areas read crisp instead of cloudy
        self.bgst = dataclasses.replace(ctx.style, paper={**ctx.style.paper, "mottle_strength": 0.02,
                                                          "grain_strength": 0.05})
        self.focus: list[tuple[float, float]] = [(W / 2, H / 2)]
        self.max_zoom = 1.42
        self.setup()
        moods = {ln["id"]: ln["mood"] for ln in sc["lines"]}
        cam_lines = [(a, b, moods[ln["id"]]) for (a, b), ln in zip(self.lines, tl["lines"], strict=True)]
        over = {i: {k: ln[k] for k in ("focus", "zoom") if k in ln} for i, ln in enumerate(sc["lines"]) if
                "focus" in ln or "zoom" in ln}
        impacts = [self.by_id[k["line"]][0] + 0.47 for k in sc.get("kinetic", []) if k["style"] == "stamp"]
        self.camera = Camera(cam_lines, self.focus, self.dur, over, impacts, self.max_zoom)
        for t0, t1, box in self.keep_boxes():
            self.camera.keep(t0, t1, box)
        self.inserts = Inserts(self, sc.get("inserts", []))

    def setup(self) -> None:  # cut paper here
        pass

    def L(self, i: int) -> tuple[float, float]:
        """(start, end) of the i-th line of this scene, local seconds; negative i counts from the end."""
        return self.lines[i]

    def paint(self, t: float) -> Image.Image:
        raise NotImplementedError

    def frame(self, t: float, first: bool, last: bool) -> Image.Image:
        fr = self.camera.apply(self.paint(t), t, self.track(t))
        if fr.mode != "RGBA":
            fr = fr.convert("RGBA")
        fr.alpha_composite(vignette())
        self.inserts.draw(fr, t)
        if self.sc.get("chapter_en"):
            self.ctx.kin.chapter(fr, self.sc["chapter_en"], t - 0.5)
        for k in self.sc.get("kinetic", []):
            t0 = self.by_id[k["line"]][0] + 0.15
            self.ctx.kin.draw(fr, k["style"], k["text"], t - t0, pos=self.kinetic_pos(k))
        if not first and t < WIPE_S:
            wipe(fr, self.style, t / WIPE_S, entering=False)
        if not last and t > self.dur - WIPE_S:
            wipe(fr, self.style, (t - (self.dur - WIPE_S)) / WIPE_S, entering=True)
        return fr

    def keep_boxes(self) -> list[tuple[float, float, tuple[float, float, float, float]]]:
        """Painted elements the camera must never crop: (t0, t1, (x0, y0, x1, y1)), local seconds, frame px."""
        return []

    def track(self, t: float):
        """Optional moving subject the camera should follow (screen px of the painted frame)."""
        return

    def kinetic_pos(self, k: dict):
        return {"label": (90, 150), "stamp": (W * 0.5, H * 0.3), "title": (W * 0.5, H * 0.18), "quote": (W * 0.5, H * 0.86)}.get(
            k["style"])

    # helpers
    def sheet(self, size, color, seed):
        from .. import paper
        return paper.sheet(size, self.style.color(color), self.bgst, seed=seed)

    def c(self, name, a=255):
        return rgba(self.style, name, a)


def _hills(style, width, height, base_y, amp, color, seed, rough=6) -> Sprite:
    pts = ridge(width, height, base_y, amp, seed, rough)
    return cut((width, height), lambda d: d.polygon(pts, fill=rgba(style, color)), style, seed=seed, rough=0.7)


class Parallax:
    """Layers of wide paper strips; camera x moves them at different speeds."""

    def __init__(self):
        self.layers: list[tuple[Sprite, float, float]] = []

    def add(self, sp: Sprite, factor: float, y: float = 0.0):
        self.layers.append((sp, factor, y))

    def draw(self, frame, cam_x: float, upto: int | None = None, start: int = 0):
        for sp, f, y in self.layers[start:upto]:
            sp.paste(frame, (-cam_x * f, y))


# ------------------------------------------------------------------ S01 / S12: White Sands
class Footprints(Scene):
    dawn = False

    def setup(self):
        st = self.style
        top, mid = (("rust", "mustard") if self.dawn else ("night", "sea_deep"))
        self.sky = vertical_gradient((W, H), st.color(top), st.color(mid if self.dawn else "teal_grey"), self.bgst, seed=11)
        if not self.dawn:
            d = ImageDraw.Draw(self.sky)
            rng = np.random.default_rng(3)
            for _ in range(160):
                x, y, r = rng.random() * W, rng.random() * 520, rng.random() * 2.2 + 0.6
                d.ellipse([x - r, y - r, x + r, y + r], fill=self.c("cream", int(120 + rng.random() * 120)))
        self.sun = cut((260, 260), lambda d: d.ellipse([0, 0, 260, 260], fill=self.c("cream" if not self.dawn else "mustard")),
                       st, seed=12, shadow=False, rough=0.4)
        self.glow = radial_glow(420, st.color("cream" if not self.dawn else "mustard"), 0.35)
        wide = 3400
        self.par = Parallax()
        self.par.add(_hills(st, wide, H, 610, 170, "teal_grey" if not self.dawn else "wood", 13, 9), 0.15)
        self.par.add(_hills(st, wide, H, 690, 80, "sky_light" if not self.dawn else "ochre", 14, 12), 0.3)
        self.par.add(_hills(st, wide, H, 760, 60, "cream", 15, 14), 0.55)
        self.par.add(cut((wide, 420), lambda d: d.rectangle([0, 0, wide, 420], fill=self.c("parchment")), st, seed=16,
                         rough=1.2), 1.0, 790)
        self.prints = [props.footprint(st, 34, 20 + i, left=bool(i)) for i in range(2)]
        self.trail = [(240 + i * 40, 965 - 60 * math.sin(i * 0.12) - (i % 2) * 20) for i in range(52)]
        self.adult = self.ctx.rig("mother", 0.3, seed=2)
        self.child = self.ctx.rig("child", 0.2, seed=3)
        water = Image.new("RGBA", (W + 200, 330), self.c("teal", 170))
        wd = ImageDraw.Draw(water)
        for k in range(9):  # ripples
            y = 20 + k * 36
            wd.line([(x, y + 6 * math.sin(x / 90 + k)) for x in range(0, W + 201, 30)], fill=self.c("sky_light", 150), width=4)
        self.water = Sprite(water)
        self.focus = [(W * 0.5, 760), (W * 0.55, 820), (W * 0.5, 600)]
        self.dust = Particles(40, 5, speed=(-6, 6), drift=30, size=(1.5, 3), color=st.color("cream"), alpha=(60, 140))

    def cam(self, t):
        return 40 + 700 * smooth(t / self.dur)

    def paint(self, t):
        fr = self.sky.copy()
        cam = self.cam(t)
        sx = 1450 - cam * 0.05
        paste_clipped(fr, self.glow, int(sx + 130 - 420), 210 + 130 - 420)
        self.sun.paste(fr, (sx, 210 if not self.dawn else 360 - 120 * smooth(t / self.dur)))
        self.par.draw(fr, cam)
        walker_t = self.walker_time(t)
        n_prints = int(len(self.trail) * clamp(walker_t))
        for i in range(n_prints):
            x, y = self.trail[i]
            age = (clamp(walker_t) * len(self.trail) - i)
            a = clamp(age / 2) * (1 - 0.5 * self.ghost(t))
            self.prints[i % 2].paste(fr, (x - cam, y), alpha=a)
        g = self.ghost(t)
        if g < 0.98 and walker_t > 0:
            k = min(len(self.trail) - 1, int(clamp(walker_t) * (len(self.trail) - 1)))
            x, y = self.trail[k]
            layer = Image.new("RGBA", fr.size, (0, 0, 0, 0))
            self.adult.draw(layer, walk(t, 0.95), (x - cam + 30, y + 10))
            cx = x - cam - 40
            self.child.draw(layer, walk(t, 0.6, 0.3), (cx, y + 18))
            if g > 0.01:
                layer.putalpha(layer.getchannel("A").point(lambda v: int(v * (1 - g))))
            fr.alpha_composite(layer)
        if not self.dawn:  # the ancient lake, then it drains away
            a, b = self.L(1)
            self.water.paste(fr, (-100, 800), alpha=window(t, a - 0.3, b + 1.2, 0.8))
        self.dust.draw(fr, t, 0.8, wind=14)
        return fr

    def track(self, t):
        w = self.walker_time(t)
        if 0 < w < 1 and self.ghost(t) < 0.5:
            k = min(len(self.trail) - 1, int(w * (len(self.trail) - 1)))
            x, y = self.trail[k]
            return (x - self.cam(t), y - 200)
        return None

    def walker_time(self, t):  # 0..1 progress of the walk along the trail
        a, _ = self.L(2)
        _, b = self.L(3)
        return (t - a) / (b - a + 6)

    def ghost(self, t):
        return smooth((t - self.L(4)[0]) / 2.0)


class Closing(Footprints):
    dawn = True

    def walker_time(self, t):
        return (t - 0.5) / (self.L(3)[1] + 2)

    def ghost(self, t):
        return smooth((t - self.L(5)[0]) / 1.5)

    def paint(self, t):
        fr = super().paint(t)
        a0 = self.L(5)[0]
        if t > a0:
            u = ease_out((t - a0) / 0.8)
            veil = Image.new("RGBA", fr.size, self.c("night", int(150 * u)))
            fr.alpha_composite(veil)
            d = ImageDraw.Draw(fr)
            d.text((W / 2, 380), "THE FIRST AMERICANS", font=font("title", 104), fill=self.c("cream", int(255 * u)),
                   anchor="mm")
            d.text((W / 2, 500), "Next: the first farmers of the Americas", font=font("italic", 54),
                   fill=self.c("parchment", int(255 * u)), anchor="mm")
            bx = W / 2
            pulse = 1 + 0.04 * math.sin(t * 5)
            w, h = 340 * pulse, 90 * pulse
            d.rounded_rectangle([bx - w / 2, 640 - h / 2, bx + w / 2, 640 + h / 2], 20, fill=self.c("rust", int(255 * u)))
            d.text((bx, 640), "SUBSCRIBE", font=font("stamp", 64), fill=self.c("cream", int(255 * u)), anchor="mm")
            d.text((W / 2, 1000), "Test build · narration Kokoro-82M · art made in code",
                   font=font("type", 26), fill=self.c("parchment", int(200 * u)), anchor="mm")
        return fr


# ------------------------------------------------------------------ S02 title
class Title(Scene):
    def setup(self):
        st = self.style
        self.sky = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), self.bgst, seed=21)
        self.sun = cut((300, 300), lambda d: d.ellipse([0, 0, 300, 300], fill=self.c("mustard")), st, seed=22, rough=0.4)
        self.par = Parallax()
        self.par.add(_hills(st, 2600, H, 640, 300, "teal_grey", 23, 7), 0.2)
        self.par.add(_hills(st, 2600, H, 760, 200, "sea_deep", 24, 9), 0.45)
        self.par.add(_hills(st, 2600, H, 900, 70, "cream", 25, 12), 0.8)
        self.snow = Particles(140, 26, speed=(25, 70), drift=25, size=(2, 5), color=st.color("cream"))

    def paint(self, t):
        fr = self.sky.copy()
        cam = 250 * t / self.dur
        self.sun.paste(fr, (1240, 250 - 40 * smooth(t / self.dur)))
        self.par.draw(fr, cam)
        self.snow.draw(fr, t, 1.0, wind=-30)
        kin = self.ctx.kin
        kin.draw(fr, "title", "THE FIRST AMERICANS", t - 0.6, pos=(W / 2, H * 0.36), dur=self.dur)
        d = ImageDraw.Draw(fr)
        sub = self.sc.get("subtitle_en") or "How people reached a new world in the Ice Age"
        n = int(len(sub) * clamp((t - 2.0) / 1.6))
        d.text((W / 2, H * 0.36 + 110), sub[:n], font=font("italic", 50), fill=self.c("ink"), anchor="mm")
        return fr


# ------------------------------------------------------------------ S03 map: world of ice
class MapIce(Scene):
    def setup(self):
        self.m = self.ctx.map
        self.f_reg = font("type", 34)
        self.gauge = cut((150, 560), lambda d: d.rectangle([0, 0, 150, 560], fill=self.c("cream")), self.style, seed=31)
        self.max_zoom = 1.15

    def keep_boxes(self):  # the sea-level gauge and its "−120 m" label (v2 cropped it at 1:35)
        return [(self.L(3)[0] + 0.2, self.L(6)[1], (W - 236, 254, W - 74, 860))]

    def paint(self, t):
        m = self.m
        a = smooth((t - self.L(4)[0]) / (self.L(6)[1] - self.L(4)[0]))
        c0, c1 = m.center_of(-160, 52), m.center_of(-170, 64)
        center = (c0[0] + (c1[0] - c0[0]) * a, c0[1] + (c1[1] - c0[1]) * a)
        zoom = 1.9 + 1.3 * a + 0.04 * t / self.dur
        ice = smooth((t - self.L(1)[0]) / (self.L(3)[1] - self.L(1)[0] + 0.01))
        ber = smooth((t - self.L(5)[0]) / (self.L(6)[1] - self.L(5)[0]))
        fr, ts = m.render(center, zoom, ice=ice, beringia=ber)
        region_labels(fr, ts, self.style, self.f_reg, names={"SIBERIA", "ALASKA", "NORTH AMERICA", "PACIFIC OCEAN"})
        # sea-level gauge
        g = window(t, self.L(3)[0] - 0.3, self.L(6)[1], 0.5)
        if g > 0:
            x0, y0 = W - 230 + (1 - g) * 300, 260
            self.gauge.paste(fr, (x0, y0))
            lvl = smooth((t - self.L(3)[0]) / (self.L(3)[1] - self.L(3)[0]))
            d = ImageDraw.Draw(fr)
            top = y0 + 60 + 400 * lvl
            d.rectangle([x0 + 40, top, x0 + 110, y0 + 500], fill=self.c("teal"))
            d.line([(x0 + 30, y0 + 60), (x0 + 120, y0 + 60)], fill=self.c("ink"), width=3)
            d.text((x0 + 75, y0 + 30), "SEA", font=font("type", 28), fill=self.c("ink"), anchor="mm")
            d.text((x0 + 75, y0 + 530), f"−{int(130 * lvl)} m", font=font("stamp", 44), fill=self.c("rust"), anchor="mm")
        lab = window(t, self.L(3)[0], self.L(5)[0] + 1.0, 0.5)
        if lab > 0:
            d = ImageDraw.Draw(fr)
            for name, lo, la in (("LAURENTIDE", -92, 58), ("CORDILLERAN", -133, 58.5)):
                x, y = ts(lo, la)
                d.text((x, y), name, font=font("title", 46), fill=self.c("sea_deep", int(255 * lab)), anchor="mm",
                       stroke_width=3, stroke_fill=self.c("cream", int(230 * lab)))
        if ber > 0.6:
            x, y = ts(-170, 64.5)
            d = ImageDraw.Draw(fr)
            d.text((x, y), "BERINGIA", font=font("title", 72), fill=self.c("bark", int(255 * (ber - 0.6) / 0.4)),
                   anchor="mm", stroke_width=3, stroke_fill=self.c("cream", int(200 * (ber - 0.6) / 0.4)))
        return fr

    def kinetic_pos(self, k):
        if k["style"] == "title":
            return (W / 2, H * 0.85)
        return super().kinetic_pos(k)


# ------------------------------------------------------------------ S04 mammoth steppe
class Steppe(Scene):
    def setup(self):
        st = self.style
        self.sky = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), self.bgst, seed=41)
        wide = 3600
        self.par = Parallax()
        self.par.add(_hills(st, wide, H, 520, 150, "teal_grey", 42, 8), 0.12)
        self.par.add(_hills(st, wide, H, 620, 80, "teal", 43, 10), 0.25)
        self.par.add(_hills(st, wide, H, 700, 60, "ochre", 44, 12), 0.5)  # far grass
        self.par.add(_hills(st, wide, H, 840, 30, "mustard", 45, 16), 1.0)  # near grass
        self.mammoths = [props.Quadruped("mammoth", st, 0.9, 46, "wood"), props.Quadruped("mammoth", st, 0.72, 47, "bark")]
        self.bison = [props.Quadruped("bison", st, 0.42, 48 + i, "bark") for i in range(3)]
        self.storm = Particles(260, 40, speed=(160, 320), drift=60, size=(2, 6), color=st.color("cream"), alpha=(150, 240))
        self.focus = [(760, 760), (1300, 680), (W / 2, 700), (600, 860)]
        self.horses = [props.Quadruped("horse", st, 0.3, 52 + i, "ochre") for i in range(3)]
        rng = np.random.default_rng(49)
        tufts = []
        for i in range(60):
            h = int(30 + rng.random() * 40)

            def draw(d, h=h):
                for k in range(5):
                    d.polygon([(10 + k * 9, h), (16 + k * 9, h), (k * 14 + rng.random() * 6, 0)], fill=self.c("ochre"))
            tufts.append((cut((70, h), draw, st, seed=60 + i, rough=0.3, anchor=(35, h)), rng.random() * wide, 870 + rng.random() * 200))
        self.tufts = sorted(tufts, key=lambda x: x[2])
        self.people = [(self.ctx.rig(h, s, seed=i), s, ph) for i, (h, s, ph) in
                       enumerate([("elder", 0.3, 0.1), ("hunter", 0.32, 0.0), ("mother", 0.3, 0.45), ("child", 0.2, 0.7)])]
        self.snow = Particles(50, 41, speed=(20, 40), drift=30, size=(1.5, 3.5), color=st.color("cream"), alpha=(90, 180))

    def paint(self, t):
        fr = self.sky.copy()
        cam = 60 + 900 * t / self.dur
        self.par.draw(fr, cam, upto=3)
        # far herd (moves with the far grass layer)
        for i, b in enumerate(self.bison):
            b.draw(fr, 500 + i * 260 - cam * 0.5, 712 + (i % 2) * 8, t + i, walk=0.0, graze=6 * math.sin(t + i))
        for i, h in enumerate(self.horses):
            x = (1100 + i * 140 + 160 * t) - cam * 0.5
            h.draw(fr, x % 3400 - 400, 720, t * 1.6 + i * 0.3, walk=1.0, stride_hz=1.6)
        self.par.draw(fr, cam, upto=4, start=3)
        for i, mm in enumerate(self.mammoths):
            x = 300 + i * 480 + 28 * t - cam * 0.85
            mm.draw(fr, x, 960 + i * 25, t + i * 0.4, walk=1.0, stride_hz=0.55)
        for sp, x, y in self.tufts:
            sp.paste(fr, ((x - cam) % 3600 - 200 + 4 * math.sin(t * 2 + x), y))
        a = self.L(4)[0] - 1.5
        if t > a:
            for k, (rig, s, ph) in enumerate(self.people):
                x = -260 + 110 * (t - a) - k * 190
                rig.draw(fr, walk(t, 0.95 if s > 0.25 else 0.65, ph), (x, 1060 + (k % 2) * 6))
        self.snow.draw(fr, t, 0.6, wind=-20)
        a, b = self.L(0)  # "a frozen wasteland?" -> a blizzard that clears on "It was not."
        storm = window(t, -1, a + (b - a) * 0.6, 0.8)
        if storm > 0:
            fr.alpha_composite(Image.new("RGBA", fr.size, self.c("cream", int(120 * storm))))
            self.storm.draw(fr, t, storm, wind=-260)
        return fr


# ------------------------------------------------------------------ S05 night camp
class Camp(Scene):
    def setup(self):
        st = self.style
        self.sky = vertical_gradient((W, H), st.color("night"), st.color("sea_deep"), self.bgst, seed=51)
        d = ImageDraw.Draw(self.sky)
        rng = np.random.default_rng(52)
        for _ in range(220):
            x, y, r = rng.random() * W, rng.random() * 600, rng.random() * 2 + 0.5
            d.ellipse([x - r, y - r, x + r, y + r], fill=self.c("cream", int(100 + rng.random() * 140)))
        # aurora ribbons: soft bands, pre-drawn on a wide strip and slid sideways
        au = np.zeros((360, 2600, 4), np.uint8)
        xs = np.arange(2600)
        for k, col in enumerate(("teal", "sky_light")):
            yc = 150 + 60 * np.sin(xs / 260 + k) + 30 * np.sin(xs / 90 + 2 * k)
            yy = np.arange(360)[:, None]
            band = np.exp(-((yy - yc[None, :]) / (28 + 10 * k)) ** 2) * (0.5 + 0.5 * np.sin(xs / 150 + k))[None, :]
            au[..., :3] = np.maximum(au[..., :3], np.array(st.color(col), np.uint8))
            au[..., 3] = np.maximum(au[..., 3], (band * 120).astype(np.uint8))
        self.aurora = Image.fromarray(au, "RGBA")
        self.par = Parallax()
        self.par.add(_hills(st, 2400, H, 690, 110, "night", 53, 8), 0.2)
        self.par.add(cut((2400, 400), lambda d: d.rectangle([0, 0, 2400, 400], fill=self.c("#2E2A2A")), st, seed=54), 1.0, 760)
        self.tent = props.tent(st, 420, 380, 55)
        self.fire = props.Fire(st, 130, 56)
        self.glow = radial_glow(520, st.color("mustard"), 0.55)
        self.sparks = Particles(36, 57, area=(200, 520), speed=(40, 90), drift=12, size=(1.5, 3.5), color=st.color("mustard"),
                                rise=True)
        self.elder = self.ctx.rig("elder", 0.33, seed=5)
        self.mother = self.ctx.rig("mother", 0.31, seed=6)
        self.child = self.ctx.rig("child", 0.21, seed=7)
        self.hunter = self.ctx.rig("hunter", 0.34, seed=8)
        self.focus = [(980, 760), (690, 640), (1150, 650), (860, 760)]
        self.needle = props.bone_needle(st, 260, 58)
        self.inset = cut((520, 520), lambda d: d.ellipse([0, 0, 520, 520], fill=self.c("parchment")), st, seed=59)
        self.hide = cut((380, 220), lambda d: d.rounded_rectangle([0, 0, 380, 220], 30, fill=self.c("wood")), st, seed=60)

    def paint(self, t):
        fr = self.sky.copy()
        cam = 30 * t / self.dur
        paste_clipped(fr, self.aurora, int(-300 - 18 * t), 40)
        self.par.draw(fr, cam)
        fx, fy = 980 - cam, 900
        flick = 0.8 + 0.2 * math.sin(t * 11) * math.sin(t * 7.3)
        g = self.glow.copy()
        g.putalpha(g.getchannel("A").point(lambda v: int(v * flick)))
        paste_clipped(fr, g, int(fx - 520), int(fy - 560))
        self.tent.paste(fr, (1540 - cam, 860))
        vign = self.L(6)[0] - 0.5  # dramatized vignette: the elder tells the story
        talking = window(t, vign, self.L(8)[1], 0.6)
        self.elder.draw(fr, gesture(t, 1.0, 0.3 + 0.7 * talking), (660 - cam, 1010))
        self.child.draw(fr, idle(t, 2.0, look=-6), (850 - cam, 1020), facing=-1)
        self.hunter.draw(fr, idle(t, 3.0), (1340 - cam, 1012), facing=-1)
        self.mother.draw(fr, sew(t) if t < self.L(5)[0] else idle(t, 4.0), (1160 - cam, 1008), facing=-1)
        self.fire.draw(fr, fx, fy, t)
        self._sparks(fr, t, fx, fy)
        # needle close-up inset during the "bone needles" line
        a, b = self.L(3)
        u = window(t, a, b + 0.6, 0.4)
        if u > 0:
            cx, cy = 360, 330
            s = back_out(clamp((t - a) / 0.5), 1.4)
            self.inset.paste(fr, (cx - 260, cy - 260 + (1 - s) * -600))
            self.hide.paste(fr, (cx - 190, cy - 110 + (1 - s) * -600))
            d = ImageDraw.Draw(fr)
            for k in range(int(6 * clamp((t - a) / (b - a)))):
                d.line([(cx - 150 + k * 50, cy + 10), (cx - 120 + k * 50, cy + 10)], fill=self.c("cream"), width=6)
            nx = cx - 150 + 300 * ((t - a) / (b - a) % 1)
            self.needle.paste(fr, (nx, cy + 10 + 14 * math.sin(t * 6) + (1 - s) * -600))
        return fr

    def _sparks(self, fr, t, fx, fy):
        layer = Image.new("RGBA", (200, 520), (0, 0, 0, 0))
        self.sparks.draw(layer, t, 1.0)
        paste_clipped(fr, layer, int(fx - 100), int(fy - 560))


# ------------------------------------------------------------------ S06 DNA board
class DNA(Scene):
    def setup(self):
        st = self.style
        self.bg = self.sheet((W, H), "parchment", 61)
        d = ImageDraw.Draw(self.bg)
        for x in range(0, W, 60):
            d.line([(x, 0), (x, H)], fill=self.c("ochre", 50), width=2)
        for y in range(0, H, 60):
            d.line([(0, y), (W, y)], fill=self.c("ochre", 50), width=2)
        self.sci = self.ctx.rig("scientist", 0.34, seed=9)
        self.focus = [(1100, 540), (1100, 500), (1135, 450), (1135, 820)]
        self.max_zoom = 1.3

        def card(text, sub, color, seed, w=430):
            def draw(d):
                d.rectangle([0, 0, w, 150], fill=self.c(color))
                d.text((w / 2, 58), text, font=font("title", 40), fill=self.c("ink"), anchor="mm")
                d.text((w / 2, 108), sub, font=font("type", 26), fill=self.c("bark"), anchor="mm")
            return cut((w, 150), draw, st, seed=seed, anchor=(w / 2, 75))
        self.c_ea = card("East Asians", "ancestral population", "cream", 62)
        self.c_ane = card("Ancient North", "Eurasians (Mal'ta)", "cream", 63)
        self.c_anc = card("Ancestral Native", "Americans", "mustard", 64, 470)
        self.c_malta = card("Mal'ta boy", "~24,000 years ago", "cream", 65)
        self.person = props.tiny_person(st, 70, "wood", 66, hood="rust")

    def helix(self, fr, t, cx, cy, a):
        d = ImageDraw.Draw(fr)
        for i in range(26):
            y = cy - 390 + i * 30
            ph = t * 1.6 + i * 0.45
            x1, x2 = cx + 140 * math.sin(ph), cx - 140 * math.sin(ph)
            front = math.cos(ph) > 0
            d.line([(x1, y), (x2, y)], fill=self.c("teal_grey", int(200 * a)), width=6)
            for x, col in ((x1, "rust" if front else "wood"), (x2, "teal" if not front else "sea_deep")):
                d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=self.c(col, int(255 * a)))

    def kinetic_pos(self, k):
        if k["style"] == "label":
            return (90, 40)
        if k["style"] == "title":
            return (W * 0.5, H * 0.08)
        return super().kinetic_pos(k)

    def paint(self, t):
        fr = self.bg.copy()
        self.sci.draw(fr, gesture(t, 0.5, 0.6), (300, 1010))
        h = window(t, 0.3, self.L(2)[1] + 0.5, 0.6)
        if h > 0:
            self.helix(fr, t, 1100, 540, h)
            if t > self.L(1)[0]:
                u = back_out(clamp((t - self.L(1)[0]) / 0.5))
                self.c_malta.paste(fr, (1550, 300 + (1 - u) * -400))
        if t > self.L(3)[0] - 0.3:
            t0 = self.L(3)[0] - 0.3
            pos = {"ea": (820, 230), "ane": (1450, 230), "anc": (1135, 560)}
            u1 = back_out(clamp((t - t0) / 0.5))
            self.c_ea.paste(fr, (pos["ea"][0], pos["ea"][1] + (1 - u1) * -400))
            u2 = back_out(clamp((t - t0 - 0.8) / 0.5))
            self.c_ane.paste(fr, (pos["ane"][0], pos["ane"][1] + (1 - u2) * -400))
            lu = clamp((t - t0 - 1.6) / 1.2)
            d = ImageDraw.Draw(fr)
            for p in (pos["ea"], pos["ane"]):
                end = (p[0] + (pos["anc"][0] - p[0]) * lu, p[1] + 75 + (pos["anc"][1] - 75 - p[1] - 75) * lu)
                if lu > 0:
                    d.line([(p[0], p[1] + 75), end], fill=self.c("bark"), width=8)
            if lu >= 1:
                self.c_anc.paste(fr, pos["anc"])
            # standstill: a ring of people, clock ticking
            a, _ = self.L(4)
            s = window(t, a, self.dur, 0.5)
            if s > 0:
                cx, cy = 1135, 820
                d.ellipse([cx - 230, cy - 120, cx + 230, cy + 120], outline=self.c("rust", int(255 * s)), width=8)
                for k in range(7):
                    ang = k / 7 * 2 * math.pi + t * 0.15
                    self.person.paste(fr, (cx + 150 * math.cos(ang), cy + 30 + 60 * math.sin(ang)), alpha=s)
                d.text((cx, cy - 150), "BERINGIA", font=font("type", 34), fill=self.c("bark", int(255 * s)), anchor="mm")
                hx, hy = cx + 300, cy - 40
                d.ellipse([hx - 50, hy - 50, hx + 50, hy + 50], outline=self.c("ink", int(255 * s)), width=6)
                ang = t * 3
                d.line([(hx, hy), (hx + 40 * math.sin(ang), hy - 40 * math.cos(ang))], fill=self.c("rust", int(255 * s)), width=6)
            b = self.L(6)[0]
            if t > b:  # descendants fan out across the continents
                u = ease_out((t - b) / 2.5)
                for k in range(12):
                    ang = math.radians(200 + 140 * k / 11)
                    end = (1135 + 700 * u * math.cos(ang) * 1.3, 820 - 300 * u * math.sin(ang) * -1)
                    d.line([(1135, 940), end], fill=self.c("wood"), width=5)
                    self.person.paste(fr, end, alpha=u)
        return fr


# ------------------------------------------------------------------ S07 routes (map + coast)
class Coast:
    """Side view of the Ice Age Pacific shore: kelp, boat, rising sea over a beach camp."""

    def __init__(self, scene: Scene):
        st = scene.style
        self.s = scene
        self.sky = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), scene.bgst, seed=71)
        self.par = Parallax()
        self.par.add(_hills(st, 2600, H, 520, 260, "teal_grey", 72, 6), 0.15)  # coastal mountains
        self.par.add(_hills(st, 2600, H, 610, 120, "wood", 73, 9), 0.3)
        def headland(d):
            d.polygon([(0, 520), (0, 300), (90, 170), (230, 95), (400, 60), (560, 110), (700, 240), (700, 520)],
                      fill=scene.c("wood"))
            d.polygon([(0, 300), (90, 170), (230, 95), (400, 60), (560, 110), (700, 240), (700, 290), (560, 160),
                       (400, 110), (230, 145), (90, 220), (0, 350)], fill=scene.c("teal_grey"))  # grass and scrub on top
        self.cliff = cut((700, 520), headland, st, seed=74)
        self.beach = cut((900, 200), lambda d: d.polygon([(0, 60), (900, 120), (900, 200), (0, 200)], fill=scene.c("parchment")),
                         st, seed=75)
        self.waves = [cut((2600, 260), lambda d, k=k: d.polygon(
            [(x, 40 + 14 * math.sin(x / 70 + k)) for x in range(0, 2601, 20)] + [(2600, 260), (0, 260)],
            fill=scene.c(["teal", "teal_grey", "sea_deep"][k])), st, seed=76 + k, rough=0.5) for k in range(3)]
        self.kelp = []
        for i in range(9):
            hgt = 160 + (i * 37) % 120

            def draw(d, hgt=hgt):
                pts = [(20 + 12 * math.sin(y / 30), y) for y in range(0, hgt, 8)]
                d.line(pts, fill=scene.c("wood"), width=10)
                for y in range(10, hgt, 34):
                    d.ellipse([22, y, 52, y + 18], fill=scene.c("ochre"))
            self.kelp.append(cut((60, hgt), draw, st, seed=80 + i, rough=0.3, anchor=(20, hgt)))
        self.boat = props.Boat(st, 360, 90)
        self.tent = props.tent(st, 160, 140, 95, "wood")
        self.fire = props.Fire(st, 50, 96, 4)
        self.gulls = Particles(6, 97, speed=(0, 0), drift=40, size=(0, 0))

    def paint(self, t, local, rise: float = 0.0):
        s = self.s
        fr = self.sky.copy()
        cam = 40 * local
        self.par.draw(fr, cam)
        sea_y = 700 - 130 * rise
        self.waves[0].paste(fr, (-200 - 20 * math.sin(t * 0.5) - cam * 0.3, sea_y - 30))
        lx = 1180 - cam * 0.4  # the shore (static land; the sea rises over it)
        self.cliff.paste(fr, (lx + 220, 230))
        self.beach.paste(fr, (lx - 120, 640))
        if rise < 0.95:
            self.tent.paste(fr, (lx + 160, 712))
            self.fire.draw(fr, lx + 20, 712, t)
        for i, k in enumerate(self.kelp):
            k.paste(fr, (60 + i * 130 - cam * 0.5 + 8 * math.sin(t * 1.2 + i), sea_y + 250))
        bx = -380 + min(70 * local, 640)
        self.boat.draw(fr, bx, sea_y + 20 + 6 * math.sin(t * 1.4), t)
        self.waves[1].paste(fr, (-260 + 30 * math.sin(t * 0.7) - cam * 0.5, sea_y + 70))
        self.waves[2].paste(fr, (-300 - 30 * math.sin(t * 0.9) - cam * 0.8, sea_y + 190))
        d = ImageDraw.Draw(fr)
        for g in range(5):  # gulls
            gx = (300 + g * 330 + 60 * t) % (W + 200) - 100
            gy = 260 + 40 * math.sin(g * 2 + t * 0.6)
            f = 14 * math.sin(t * 6 + g)
            d.line([(gx - 26, gy - f), (gx, gy), (gx + 26, gy - f)], fill=s.c("ink"), width=5)
        return fr


class Routes(Scene):
    def setup(self):
        self.m = self.ctx.map
        self.coast = Coast(self)
        self.f_reg = font("type", 34)
        self.focus = [(W * 0.45, H * 0.5), (W * 0.55, H * 0.45), (W * 0.4, H * 0.6)]
        self.max_zoom = 1.25

    def view_of(self, t):
        """Which view is on screen: map for most lines, coast side view for lines 5-7 and 9."""
        if self.L(5)[0] - 0.3 <= t < self.L(8)[0] - 0.3 or t >= self.L(9)[0] - 0.3:
            return "coast"
        return "map"

    def paint(self, t):
        v = self.view_of(t)
        if v == "coast":
            seg0 = self.L(5)[0] - 0.3 if t < self.L(8)[0] else self.L(9)[0] - 0.3
            rise = smooth((t - self.L(9)[0] - 2.5) / 5.0) if t >= self.L(9)[0] - 0.3 else 0.0
            fr = self.coast.paint(t, t - seg0, rise)
            if t >= self.L(9)[0] - 0.3 and rise > 0.05:
                d = ImageDraw.Draw(fr)
                d.text((W / 2, 140), "Ice Age shoreline: now under the sea", font=font("type", 40),
                       fill=self.c("ink", int(255 * min(1, rise * 2))), anchor="mm")
            return fr
        m = self.m
        center = m.center_of(-128, 55)
        fr, ts = m.render(center, 2.5 + 0.1 * math.sin(t * 0.05), ice=1.0, beringia=1.0,
                          corridor=window(t, self.L(1)[0], self.L(3)[0] + 1.0, 1.0))
        region_labels(fr, ts, self.style, self.f_reg, names={"ALASKA", "NORTH AMERICA", "PACIFIC OCEAN"})
        cp = smooth((t - self.L(1)[0] - 0.5) / 4.0)
        draw_route(fr, [ts(*p) for p in CORRIDOR_ROUTE], cp * (1 - 0.6 * smooth((t - self.L(3)[0]) / 1.0)),
                   self.c("bark"))
        if t > self.L(3)[0]:
            x, y = ts(-116, 57)
            d = ImageDraw.Draw(fr)
            a = int(255 * window(t, self.L(3)[0], self.L(4)[0] + 0.5, 0.3))
            d.line([(x - 60, y - 60), (x + 60, y + 60)], fill=self.c("rust", a), width=16)
            d.line([(x - 60, y + 60), (x + 60, y - 60)], fill=self.c("rust", a), width=16)
        cs = smooth((t - self.L(4)[0] - 0.3) / 3.5)
        draw_route(fr, [ts(*p) for p in COAST_ROUTE], cs * 0.45, self.c("rust"))
        return fr

    def kinetic_pos(self, k):
        if k["style"] == "stamp":
            return (W * 0.62, H * 0.62)
        return super().kinetic_pos(k)


# ------------------------------------------------------------------ S08 Folsom / Clovis / dating
class Dig(Scene):
    def setup(self):
        st = self.style
        self.sky = vertical_gradient((W, H), st.color("sky_light"), st.color("cream"), self.bgst, seed=81)
        self.mesa = _hills(st, 2400, H, 470, 120, "ochre", 82, 4)
        strata = ["mustard", "ochre", "wood", "parchment", "bark"]
        self.strata = [cut((2200, 160), lambda d, c=c, i=i: d.polygon(
            [(x, 20 + 10 * math.sin(x / 140 + i)) for x in range(0, 2201, 40)] + [(2200, 160), (0, 160)],
            fill=self.c(c)), st, seed=83 + i, rough=0.6) for i, c in enumerate(strata)]
        self.ribs = props.bones_rib(st, 420, 150, 88)
        self.point = props.clovis_point(st, 90, 89)
        self.big_point = props.clovis_point(st, 620, 90)
        self.exc = self.ctx.rig("excavator", 0.33, seed=10)
        self.focus = [(800, 620), (1120, 860), (W / 2, H / 2), (W / 2, 520)]
        self.board = self.sheet((W, H), "parchment", 91)
        self.book = props.book(st, 520, 680, 92, "AMERICAN\nPREHISTORY\n\nClovis First", font("title", 54))
        self.atom = cut((40, 40), lambda d: d.ellipse([0, 0, 40, 40], fill=self.c("rust")), st, seed=93, anchor=(20, 20))
        self.atom_off = cut((40, 40), lambda d: d.ellipse([0, 0, 40, 40], fill=self.c("teal_grey")), st, seed=94,
                            anchor=(20, 20))

    def section(self, t):
        if t < self.L(5)[0] - 0.3:
            return "dig"
        if t < self.L(7)[0] - 0.3:
            return "point"
        if t < self.L(11)[0] - 0.3:
            return "carbon"
        return "book"

    def paint(self, t):
        sec = self.section(t)
        if sec == "dig":
            fr = self.sky.copy()
            cam = 20 * t
            self.mesa.paste(fr, (-cam * 0.2, 0))
            for i, s in enumerate(self.strata):
                s.paste(fr, (-150 - cam * 0.6, 560 + i * 110))
            reveal = smooth((t - self.L(3)[0]) / 3.0)
            self.ribs.paste(fr, (900 - cam * 0.6, 800))
            self.point.paste(fr, (1120 - cam * 0.6, 880), alpha=0.3 + 0.7 * reveal)
            if reveal > 0:
                d = ImageDraw.Draw(fr)
                x, y = 1120 - cam * 0.6, 880
                r = 50 + 20 * math.sin(t * 3)
                d.ellipse([x - r, y - r, x + r, y + r], outline=self.c("rust", int(220 * reveal)), width=6)
            pose = gesture(t, 2.0, 0.9) if self.L(2)[0] < t < self.L(4)[1] else idle(t, 1.0, look=-10)
            self.exc.draw(fr, pose, (700 - cam * 0.6, 790))
            return fr
        if sec == "point":
            fr = self.board.copy()
            t0 = self.L(5)[0] - 0.3
            u = back_out(clamp((t - t0) / 0.7))
            img = self.big_point.img.rotate(8 * math.sin(t * 0.6), resample=Image.BICUBIC, expand=False)
            paste_clipped(fr, img, int(W / 2 - img.width / 2), int(H / 2 - img.height / 2 + (1 - u) * 700))
            d = ImageDraw.Draw(fr)
            if t > t0 + 1.5:
                a = int(255 * clamp((t - t0 - 1.5) / 0.6))
                d.line([(W / 2 + 40, H / 2 + 220), (W / 2 + 330, H / 2 + 300)], fill=self.c("bark", a), width=5)
                d.text((W / 2 + 345, H / 2 + 300), "the flute", font=font("hand", 60), fill=self.c("bark", a), anchor="lm")
                d.text((W / 2 - 520, H / 2 + 160), "CLOVIS POINT", font=font("type", 54), fill=self.c("ink", a), anchor="mm")
                d.text((W / 2 - 520, H / 2 + 220), "~13,000 years ago", font=font("type", 38), fill=self.c("rust", a),
                       anchor="mm")
            return fr
        if sec == "carbon":
            fr = self.board.copy()
            d = ImageDraw.Draw(fr)
            t0 = self.L(7)[0] - 0.3
            d.text((W / 2, 130), "RADIOCARBON CLOCK", font=font("title", 72), fill=self.c("ink"), anchor="mm")
            d.text((W / 2, 205), "carbon-14 halves about every 5,730 years", font=font("type", 38), fill=self.c("bark"),
                   anchor="mm")
            steps = clamp((t - self.L(8)[0] - 1.0) / max(1.0, self.L(9)[1] - self.L(8)[0] - 1.0)) * 4
            alive = 64 / (2 ** int(steps))
            for i in range(64):
                x, y = 660 + (i % 16) * 40, 400 + (i // 16) * 50
                sp = self.atom if i < alive else self.atom_off
                sp.paste(fr, (x, y), alpha=1.0 if t > t0 + i * 0.02 else 0.0)
            years = int(steps) * 5730
            d.text((W / 2, 690), f"{years:,} years", font=font("stamp", 96), fill=self.c("rust"), anchor="mm")
            if t > self.L(10)[0]:
                a = int(255 * clamp((t - self.L(10)[0]) / 0.5))
                for k, q in enumerate(("charcoal from a human fire?", "older material mixed in?", "younger roots?")):
                    d.text((W / 2, 820 + k * 70), "? " + q, font=font("hand", 54), fill=self.c("sea_deep", a), anchor="mm")
            return fr
        fr = self.board.copy()
        t0 = self.L(11)[0] - 0.3
        u = back_out(clamp((t - t0) / 0.6))
        self.book.paste(fr, (W / 2 + 420, H / 2 + (1 - u) * 900))
        return fr

    def kinetic_pos(self, k):
        if k["style"] == "title":
            return (W * 0.36, H * 0.45)
        if k["style"] == "label":
            return (90, 120)
        return (W * 0.5, H * 0.18)


# ------------------------------------------------------------------ S09 evidence against Clovis First
class Evidence(Scene):
    def setup(self):
        st = self.style
        self.m = self.ctx.map
        self.board = self.sheet((W, H), "teal_grey", 101)
        self.sign = cut((1100, 300), lambda d: (d.rectangle([0, 0, 1100, 300], fill=self.c("cream")),
                                               d.text((550, 150), "CLOVIS FIRST", font=font("title", 150), fill=self.c("ink"),
                                                      anchor="mm")), st, seed=102)
        img = self.sign.img
        half = img.width // 2
        self.left = img.crop((0, 0, half + 20, img.height))
        self.right = img.crop((half - 20, 0, img.width, img.height))
        self.f_card = font("type", 30)
        self.max_zoom = 1.0  # pins and cards sit near the edges; the map itself pushes in instead
        self.cards = {}
        for c in self.sc.get("cards", []):
            def draw(d, c=c):
                d.rectangle([0, 0, 460, 130], fill=self.c("cream"))
                d.text((230, 45), c["place"], font=font("type", 30), fill=self.c("ink"), anchor="mm")
                d.text((230, 95), c["age"], font=font("stamp", 50), fill=self.c("rust"), anchor="mm")
            self.cards[c["line"]] = cut((460, 130), draw, st, seed=103 + len(self.cards))

    def paint(self, t):
        if t < self.L(1)[0] - 0.3 or self.L(5)[0] - 0.3 <= t < self.L(6)[0] - 0.3:
            fr = self.board.copy()
            cx, cy = W / 2 - 550 - self.sign.pad, H / 2 - 150 - self.sign.pad
            if t < self.L(1)[0]:
                self.sign.paste(fr, (W / 2 - 550, H / 2 - 150))
                u = clamp((t - 0.3) / 2.0)
                d = ImageDraw.Draw(fr)
                pts = [(W / 2 - 40 + 30 * math.sin(k), H / 2 - 160 + k * 32) for k in range(int(11 * u))]
                if len(pts) > 1:
                    d.line(pts, fill=self.c("ink"), width=7)
            else:
                u = smooth((t - self.L(5)[0]) / 1.4)
                lft = self.left.rotate(-18 * u, resample=Image.BICUBIC, expand=True)
                rgt = self.right.rotate(22 * u, resample=Image.BICUBIC, expand=True)
                paste_clipped(fr, lft, int(cx - 80 * u), int(cy + 400 * u * u))
                paste_clipped(fr, rgt, int(cx + self.left.width - 40 + 80 * u), int(cy + 460 * u * u))
            return fr
        m = self.m
        # follow the evidence: south for Monte Verde, then north for Oregon / New Mexico
        if t < self.L(5)[0]:
            center, zoom = m.center_of(-80, -15), 1.9 + 0.12 * smooth(t / self.L(5)[0])
        else:
            center, zoom = m.center_of(-112, 38), 2.8 + 0.15 * smooth((t - self.L(5)[0]) / (self.dur - self.L(5)[0]))
        fr, ts = m.render(center, zoom, ice=0.6, beringia=0.8)
        for c in self.sc.get("cards", []):
            t0 = self.by_id[c["line"]][0]
            if t >= t0 - 0.2:
                key = [k2 for k2, v in SITES.items() if v[0].upper() in c["place"]]
                lon, lat = SITES[key[0]][1:] if key else (-100, 30)
                x, y = ts(lon, lat)
                pin(fr, (x, y), t - t0 + 0.2, self.style)
                u = back_out(clamp((t - t0) / 0.5))
                card = self.cards[c["line"]]
                card.paste(fr, (min(W - 500, x + 50), y - 80 + (1 - u) * -300))
        if self.L(4)[0] < t < self.L(5)[0]:
            self.ctx.kin.draw(fr, "stamp", "VERIFIED 1997", t - self.L(4)[0] - 1.5, pos=(W * 0.3, H * 0.75))
        if t > self.L(8)[0]:
            d = ImageDraw.Draw(fr)
            x, y = ts(-106.3, 32.9)
            for k2 in range(3):
                a = int(255 * window(t, self.L(8)[0] + k2 * 0.4, self.L(9)[0], 0.3))
                d.text((x - 120 + k2 * 120, y + 110 - 14 * math.sin(t * 2 + k2)), "?", font=font("title", 90),
                       fill=self.c("rust", a), anchor="mm")
        if t > self.L(9)[0]:
            draw_route(fr, [ts(*p) for p in COAST_ROUTE], smooth((t - self.L(9)[0]) / 4) * 0.5, self.c("rust"))
        return fr

    def kinetic_pos(self, k):
        return (W / 2, H * 0.2)


# ------------------------------------------------------------------ S10 spread + megafauna
class Spread(Scene):
    def setup(self):
        st = self.style
        self.m = self.ctx.map
        rng = np.random.default_rng(111)
        land_rgb = np.asarray(self.m.base.resize((MW // 4, MH // 4)), np.int16)
        land = (np.abs(land_rgb - np.array(st.color("parchment"))).sum(axis=2) < 60)
        ys, xs = np.nonzero(land)
        west, east = project(-172, 0)[0] / 4, project(-45, 0)[0] / 4
        keep = (xs > west) & (xs < east)  # the Americas only
        xs, ys = xs[keep], ys[keep]
        pts = []
        for _ in range(500):
            i = rng.integers(len(xs))
            pts.append((xs[i] * 4, ys[i] * 4))
        bx, by = self.m.center_of(-165, 64)
        self.dots = sorted(pts, key=lambda p: math.dist(p, (bx, by)))
        self.board = self.sheet((W, H), "parchment", 112)
        self.max_zoom = 1.0
        self.beasts = [(n, props.silhouette(k, st, s, 113 + i, "bark")) for i, (n, k, s) in enumerate(
            [("mammoth", "mammoth", 0.75), ("mastodon", "mastodon", 0.65), ("ground sloth", "sloth", 0.8),
             ("horse", "horse", 0.75), ("camel", "camel", 0.75)])]

    def paint(self, t):
        if t < self.L(6)[0] - 0.3:
            m = self.m
            z = 1.55 + 0.1 * smooth(t / self.L(6)[0])
            fr, ts = m.render(m.center_of(-95, 12), z, ice=1 - smooth(t / self.dur * 1.5), beringia=0.7)
            prog = smooth((t - self.L(1)[0]) / (self.L(3)[1] - self.L(1)[0]))
            n = int(len(self.dots) * prog)
            x0, y0, vw, _vh = m.view(m.center_of(-95, 12), z)
            s = W / vw
            d = ImageDraw.Draw(fr)
            for x, y in self.dots[:n]:
                sx, sy = (x - x0) * s, (y - y0) * s
                d.ellipse([sx - 5, sy - 5, sx + 5, sy + 5], fill=self.c("rust", 200))
            if t > self.L(4)[0]:
                pin(fr, ts(*SITES["anzick"][1:]), t - self.L(4)[0], self.style, "Anzick", font("type", 30))
            return fr
        fr = self.board.copy()
        d = ImageDraw.Draw(fr)
        a, b = self.L(7)
        for i, (name, sp) in enumerate(self.beasts):
            x = 120 + i * 360
            gone = smooth((t - a - 0.8 - i * (b - a) / 6) / 0.8)
            if gone < 1:
                sp.paste(fr, (x, 380 - gone * 60), alpha=1 - gone)
                d.text((x + 150, 800), name, font=font("hand", 54), fill=self.c("ink", int(255 * (1 - gone))), anchor="mm")
            else:
                cx0, cy0 = x + 150, 560
                d.line([(cx0 - 50, cy0 - 50), (cx0 + 50, cy0 + 50)], fill=self.c("rust", 170), width=12)
                d.line([(cx0 - 50, cy0 + 50), (cx0 + 50, cy0 - 50)], fill=self.c("rust", 170), width=12)
        d.text((W / 2, 130), "GONE FROM NORTH AMERICA BY ~11,000 YEARS AGO", font=font("type", 44), fill=self.c("bark"),
               anchor="mm")
        return fr

    def kinetic_pos(self, k):
        if k["style"] == "quote":
            return (W / 2, H * 0.88)
        return super().kinetic_pos(k)


# ------------------------------------------------------------------ S11 analysis board
class Analysis(Scene):
    def setup(self):
        st = self.style
        self.board = self.sheet((W, H), "sea_deep", 121)
        self.cols = [cut((820, 840), lambda d: d.rectangle([0, 0, 820, 840], fill=self.c("cream")), st, seed=122 + i)
                     for i in range(2)]
        b = self.sc.get("board", {})
        notes = [("solid", b.get("solid_en", [])[0]), ("solid", b.get("solid_en", ["", ""])[1]),
                 ("argued", b.get("argued_en", [])[0]), ("argued", b.get("argued_en", ["", ""])[1]),
                 ("argued", b.get("argued_en", ["", "", ""])[2])]
        self.notes = []
        for i, (kind, text) in enumerate(notes):
            col = "mustard" if kind == "solid" else "sky_light"
            self.notes.append((kind, cut((700, 110), lambda d, text=text, col=col: (
                d.rectangle([0, 0, 700, 110], fill=self.c(col)),
                d.text((350, 55), text, font=font("hand", 54), fill=self.c("ink"), anchor="mm")), st, seed=130 + i)))
        self.reject = cut((700, 110), lambda d: (d.rectangle([0, 0, 700, 110], fill=self.c("parchment")),
                                                 d.text((350, 55), "From Ice Age Europe?", font=font("hand", 54),
                                                        fill=self.c("ink"), anchor="mm")), st, seed=140)
        # dawn landscape with an elder and a child for the "whose history" lines
        self.dawn = vertical_gradient((W, H), st.color("mustard"), st.color("cream"), self.bgst, seed=141)
        self.hills = [_hills(st, 2400, H, 700, 160, "wood", 142, 6), _hills(st, 2400, H, 820, 80, "bark", 143, 9)]
        self.elder = self.ctx.rig("elder", 0.32, seed=11)
        self.child = self.ctx.rig("child", 0.2, seed=12)
        self.sun = radial_glow(380, st.color("cream"), 0.8)
        self.focus = [(W / 2, H / 2), (520, 450), (1400, 450), (W / 2, 560)]
        self.max_zoom = 1.1

    def paint(self, t):
        if self.L(6)[0] - 0.3 <= t < self.L(8)[0] - 0.3:
            fr = self.dawn.copy()
            paste_clipped(fr, self.sun, 1100, 200)
            for i, h in enumerate(self.hills):
                h.paste(fr, (-40 * t * (0.2 + 0.3 * i) / 10, 0))
            self.elder.draw(fr, gesture(t, 3.0, 0.5), (760, 960))
            self.child.draw(fr, idle(t, 4.0, look=-5), (930, 965), facing=-1)
            return fr
        fr = self.board.copy()
        d = ImageDraw.Draw(fr)
        if t < self.L(8)[0] - 0.3:
            self.cols[0].paste(fr, (110, 160))
            self.cols[1].paste(fr, (990, 160))
            d.text((520, 220), "SOLID", font=font("stamp", 80), fill=self.c("sea_deep"), anchor="mm")
            d.text((1400, 220), "STILL ARGUED", font=font("stamp", 80), fill=self.c("rust"), anchor="mm")
            when = [self.L(1)[0], self.L(2)[0], self.L(3)[0], self.L(3)[0] + 2.5, self.L(4)[0]]
            slots = {"solid": 0, "argued": 0}
            for (kind, sp), t0 in zip(self.notes, when, strict=True):
                k = slots[kind]
                slots[kind] += 1
                if t > t0:
                    u = back_out(clamp((t - t0) / 0.5))
                    x = 170 if kind == "solid" else 1050
                    sp.paste(fr, (x, 300 + k * 150 + (1 - u) * -500))
            if t > self.L(5)[0]:
                u = back_out(clamp((t - self.L(5)[0]) / 0.5))
                self.reject.paste(fr, (170, 640 + (1 - u) * 500))
                if t > self.L(5)[0] + 1.5:
                    d.line([(180, 700), (860, 700)], fill=self.c("rust"), width=12)
                    d.text((520, 800), "NOT SUPPORTED by genetics", font=font("type", 38), fill=self.c("rust"), anchor="mm")
            return fr
        # evidence cycle
        cx, cy, r = W / 2, H / 2 + 40, 300
        labels = ["theory", "new evidence", "careful tests", "better theory"]
        d.text((W / 2, 110), "HOW THE SCIENCE MOVED", font=font("title", 70), fill=self.c("cream"), anchor="mm")
        for i, lab in enumerate(labels):
            a = -math.pi / 2 + i * math.pi / 2 + 0.1 * math.sin(t * 0.5)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            u = clamp((t - self.L(8)[0] - i * 0.8) / 0.5)
            d.rounded_rectangle([x - 190, y - 50, x + 190, y + 50], 18, fill=self.c("cream", int(255 * u)))
            d.text((x, y), lab, font=font("hand", 56), fill=self.c("ink", int(255 * u)), anchor="mm")
        ang = t * 0.9
        d.arc([cx - r + 60, cy - r + 60, cx + r - 60, cy + r - 60], math.degrees(ang), math.degrees(ang) + 250,
              fill=self.c("mustard"), width=10)
        if t > self.L(9)[0]:
            u = clamp((t - self.L(9)[0]) / 0.8)
            d.text((cx, cy), "next clue?", font=font("italic", 60), fill=self.c("mustard", int(255 * u)), anchor="mm")
        return fr


SCENES = {"footprints": Footprints, "title": Title, "map": MapIce, "steppe": Steppe, "camp": Camp, "dna": DNA,
          "routes": Routes, "dig": Dig, "evidence": Evidence, "spread": Spread, "analysis": Analysis, "closing": Closing}

__all__ = ["SCENES", "Ctx", "Scene"]
