"""Paper map of the world, Pacific-centred (NE Asia, the Americas, the Atlantic and Europe) (Natural Earth 1:50m land, public domain) with Ice Age layers.

Layers are cut once at map resolution; a camera (centre + zoom) crops and scales them per frame.
Ice sheet and Beringia outlines are simplified hand traces of the standard Last Glacial Maximum
reconstructions, good for storytelling, not for measurement.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .. import paper
from ..style import StylePack
from .kit import H, W, font, rgba

SPAN0 = 240.0  # degrees of longitude across the screen at zoom 1 (the original 95E..25W map), kept so old episodes frame the same
MW, MH = 10800, 4880  # same px per degree both ways (MH was left at the old 3600-wide value: maps came out squashed)
LON0, LON1 = 95.0, 455.0  # the full circle from 95E, Pacific-centred: Americas, Atlantic, Europe (lon wraps)
LAT0, LAT1 = -57.0, 78.0


def _miller(lat: float) -> float:
    return 1.25 * math.log(math.tan(math.pi / 4 + 0.4 * math.radians(lat)))


_Y0, _Y1 = _miller(LAT1), _miller(LAT0)


def project(lon: float, lat: float) -> tuple[float, float]:
    lon = lon % 360
    if lon < LON0:
        lon += 360
    x = (lon - LON0) / (LON1 - LON0) * MW
    y = (_miller(max(min(lat, 85), -85)) - _Y0) / (_Y1 - _Y0) * MH
    return x, y


LAURENTIDE = [(-112, 72), (-95, 80), (-70, 82), (-60, 78), (-55, 62), (-60, 52), (-66, 44), (-70, 41.5), (-74, 40.5),
              (-80, 41), (-85, 39.5), (-90, 38.5), (-96, 41), (-100, 45), (-105, 48), (-110, 49), (-113, 52), (-117, 57),
              (-122, 62), (-128, 68), (-125, 72)]
CORDILLERAN = [(-117, 57), (-122, 62), (-132, 63.5), (-142, 62.5), (-151, 62), (-155, 58.5), (-151, 57.5), (-140, 58.6),
               (-134, 54.5), (-130, 50), (-125, 46.5), (-121, 46.5), (-117, 48.5), (-114, 50), (-113, 52)]
CORRIDOR = [(-127, 67), (-121, 63), (-117.5, 58.5), (-114.5, 54), (-112.5, 50), (-110.5, 48.5),
            (-108.5, 49.5), (-111, 54), (-114, 58.5), (-117.5, 63), (-123, 67.5)]
BERINGIA = [(150, 72.5), (180, 74), (-160, 73.2), (-150, 71.5), (-155, 66), (-160, 60), (-158, 57), (-165, 55.5),
            (-172, 58.5), (-178, 61.5), (175, 62.5), (165, 60), (160, 63), (155, 68)]
COAST_ROUTE = [(-172, 63), (-165, 60), (-156, 57.5), (-148, 59.2), (-140, 58.8), (-135, 56.5), (-131, 53), (-126.5, 49),
               (-124.8, 44), (-124, 39), (-120.6, 34.3), (-115, 29), (-110, 23), (-104, 18.5), (-95, 15.4), (-87, 12.5),
               (-81, 7.5), (-80, 0), (-81, -6), (-76.5, -14), (-71, -19), (-71.5, -30), (-73.5, -41.5)]
CORRIDOR_ROUTE = [(-160, 66.5), (-147, 66.5), (-136, 66), (-126, 65), (-119.5, 60.5), (-115.5, 55.5), (-112.5, 51),
                  (-109.5, 45), (-107, 38.5), (-106.2, 33.2)]
SITES = {
    "white_sands": ("White Sands", -106.3, 32.9), "monte_verde": ("Monte Verde", -73.2, -41.5),
    "paisley": ("Paisley Caves", -120.5, 42.75), "clovis": ("Clovis", -103.2, 34.3), "folsom": ("Folsom", -104.0, 36.85),
    "anzick": ("Anzick", -110.6, 45.9), "yana": ("Yana", 135.5, 70.7), "malta": ("Mal'ta", 103.0, 52.8),
}
REGIONS = [("SIBERIA", 125, 63), ("ALASKA", -153, 64.5), ("NORTH AMERICA", -100, 50), ("SOUTH AMERICA", -60, -12),
           ("PACIFIC OCEAN", -150, 25), ("ATLANTIC", -45, 28)]


def _smooth(pts: list[tuple[float, float]], n: int = 8) -> list[tuple[float, float]]:
    """Closed Catmull-Rom curve through the points (softer, hand-cut outline)."""
    out = []
    m = len(pts)
    for i in range(m):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(2)))
    return out


def _poly(coords) -> list[tuple[float, float]]:
    return [project(lo, la) for lo, la in coords]


class PaperMap:
    def __init__(self, style: StylePack, geojson: Path, seed: int = 400, details: bool | str = False, ice_age: bool = True):
        """details: True draws lakes, big rivers and today's state/province lines (Natural Earth 1:50m files next to
        `geojson`); "water" draws only lakes and rivers (for periods where modern borders would be wrong).
        ice_age: also build the sea-level, ice and corridor layers (only the First Americans episode uses them).
        With PAPERSTUDIO_CACHE set, finished layers are kept there, so only the first episode pays for the map."""
        self.style = style
        self.label_font = font("type", 30)
        self.base_lgm = self.ice = self.corridor = None
        names = ["base", "base_lgm", "ice", "corridor"] if ice_age else ["base"]
        cache = self._cache_dir(geojson, seed, details)
        if cache and all((cache / f"{n}.npy").exists() for n in names):
            for n in names:
                setattr(self, n, Image.fromarray(np.load(cache / f"{n}.npy")))
            return
        self._build(geojson, seed, details, ice_age)
        if cache:
            cache.mkdir(parents=True, exist_ok=True)
            for n in names:
                tmp = cache / f"{n}.{os.getpid()}.tmp"
                with tmp.open("wb") as f:
                    np.save(f, np.asarray(getattr(self, n)))
                tmp.replace(cache / f"{n}.npy")  # never leave a half-written layer behind

    def _cache_dir(self, geojson: Path, seed: int, details) -> Path | None:
        root = os.environ.get("PAPERSTUDIO_CACHE")
        if not root:
            return None
        h = hashlib.sha1(f"{seed}|{details}|{self.style}".encode())
        for f in [Path(__file__), Path(paper.__file__), *sorted(geojson.parent.glob("ne_50m_*.geojson"))]:
            h.update(f.read_bytes())  # new code or new map data means a new map
        return Path(root) / "maps" / h.hexdigest()[:16]

    def _build(self, geojson: Path, seed: int, details, ice_age: bool) -> None:
        style = self.style
        sea = paper.sheet((MW, MH), style.color("teal"), style, seed=seed)
        d = ImageDraw.Draw(sea)
        line = rgba(style, "teal_grey", 70)
        for lat in range(-50, 80, 10):
            y = project(180, lat)[1]
            d.line([(0, y), (MW, y)], fill=line, width=2)
        for lon in range(100, 455, 20):
            x = project(lon, 0)[0]
            d.line([(x, 0), (x, MH)], fill=line, width=2)
        land = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
        ld = ImageDraw.Draw(land)
        col = rgba(style, "parchment")
        feats = json.loads(geojson.read_text())["features"]
        for f in feats:
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                ring = poly[0]
                if min(p[1] for p in ring) < -60:  # Antarctica: off the map
                    continue
                # unwrap longitudes so a ring never jumps across the seam, then draw it at -360/0/+360
                lons, prev = [], None
                for lo, _la in ring:
                    L = lo % 360
                    if prev is not None:
                        while L - prev > 180:
                            L -= 360
                        while prev - L > 180:
                            L += 360
                    lons.append(L)
                    prev = L
                for shift in (-360, 0, 360):
                    pts = [((L + shift - LON0) / (LON1 - LON0) * MW, project(0, la)[1]) for L, (_lo, la) in zip(lons, ring)]
                    xs = [q[0] for q in pts]
                    if len(pts) > 2 and max(xs) > -50 and min(xs) < MW + 50:
                        ld.polygon(pts, fill=col)
        land_cut, pad = paper.paperize(land, style, seed=seed + 1, shadow=True, roughness=0.25)
        land_cut = land_cut.crop((pad, pad, pad + MW, pad + MH))
        del land, ld
        if ice_age:
            # the exposed shelf sits UNDER today's coastline, so it seems to rise out of the sea
            shelf = self._cut_layer([_smooth(_poly(BERINGIA))], "#C9A46A", seed + 2, rough=0.6)
            lgm = sea.copy()
            lgm.alpha_composite(shelf)
            lgm.alpha_composite(land_cut)
            self.base_lgm = lgm.convert("RGB")
            del shelf, lgm
        sea.alpha_composite(land_cut)
        del land_cut
        if details:
            self._draw_details(sea, geojson.parent, borders=details is True)
        self.base = sea.convert("RGB")
        del sea, d
        if ice_age:  # overlays (RGBA, map-sized)
            self.ice = self._cut_layer([_smooth(_poly(LAURENTIDE)), _smooth(_poly(CORDILLERAN))], "cream", seed + 3, rough=0.8, tint="sky_light")
            self.corridor = self._cut_layer([_smooth(_poly(CORRIDOR))], "parchment", seed + 4, rough=0.6, shadow=False)

    def _lines(self, path: Path):
        if not path.exists():
            return []
        out = []
        for f in json.loads(path.read_text())["features"]:
            g = f["geometry"]
            if g is None:
                continue
            parts = g["coordinates"] if g["type"].startswith("Multi") else [g["coordinates"]]
            for part in parts:
                ring = part[0] if g["type"].endswith("Polygon") else part
                lons, prev = [], None
                for lo, _la in ring:
                    L = lo % 360
                    if L < LON0:
                        L += 360
                    if prev is not None and abs(L - prev) > 180:  # do not draw across the seam
                        out.append(lons)
                        lons = []
                    lons.append((L, _la))
                    prev = L
                out.append(lons)
        return [[((L - LON0) / (LON1 - LON0) * MW, project(0, la)[1]) for L, la in pts] for pts in out if len(pts) > 1]

    def _draw_details(self, im: Image.Image, folder: Path, borders: bool = True) -> None:
        d = ImageDraw.Draw(im)
        water = rgba(self.style, "teal")
        for pts in self._lines(folder / "ne_50m_lakes.geojson"):
            if len(pts) > 2:
                d.polygon(pts, fill=water)
        for pts in self._lines(folder / "ne_50m_rivers_lake_centerlines.geojson"):
            d.line(pts, fill=water, width=4, joint="curve")
        if not borders:
            return
        border = rgba(self.style, "wood", 150)
        for pts in self._lines(folder / "ne_50m_admin_1_states_provinces_lines.geojson"):
            for a, b in itertools.pairwise(pts):  # dotted: every other short segment
                if int(a[0] + a[1]) % 3:
                    d.line([a, b], fill=border, width=2)

    def _cut_layer(self, polys, color, seed, rough=0.6, tint=None, shadow=True) -> Image.Image:
        im = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for p in polys:
            d.polygon(p, fill=rgba(self.style, color))
        if tint:  # bluish shading toward the ice centre
            alpha = im.getchannel("A")
            m = alpha.filter(ImageFilter.GaussianBlur(40))
            blue = Image.new("RGBA", im.size, rgba(self.style, tint))
            blue.putalpha(m.point(lambda v: int(max(0, v - 120) * 0.9)))
            im.alpha_composite(blue)
            im.putalpha(alpha)
        out, pad = paper.paperize(im, self.style, seed=seed, shadow=shadow, roughness=rough)
        return out.crop((pad, pad, pad + MW, pad + MH))

    # ------------------------------------------------------------ camera
    @staticmethod
    def view(center: tuple[float, float], zoom: float) -> tuple[float, float, float, float]:
        """zoom 1 = SPAN0 degrees of longitude across the screen (the original Pacific-to-Atlantic view)."""
        vw = MW * SPAN0 / (LON1 - LON0) / zoom
        vh = vw * H / W
        if vh > MH:  # the map is only MH tall: wide views zoom in just enough to stay on paper
            vh = MH
            vw = vh * W / H
        cx = min(max(center[0], vw / 2), MW - vw / 2) if vw < MW else MW / 2
        cy = min(max(center[1], vh / 2), MH - vh / 2) if vh < MH else MH / 2
        return max(0.0, cx - vw / 2), max(0.0, cy - vh / 2), vw, vh

    def render(self, center, zoom, ice: float = 0.0, beringia: float = 0.0, corridor: float = 0.0) -> tuple[Image.Image, callable]:
        if self.ice is None and max(ice, beringia, corridor) > 0.01:
            raise ValueError("this map was built without the Ice Age layers (ice_age=False)")
        x0, y0, vw, vh = self.view(center, zoom)
        box = (x0, y0, x0 + vw, y0 + vh)
        if beringia <= 0.01:
            frame = self.base.resize((W, H), Image.BILINEAR, box=box)
        elif beringia >= 0.99:
            frame = self.base_lgm.resize((W, H), Image.BILINEAR, box=box)
        else:
            frame = Image.blend(self.base.resize((W, H), Image.BILINEAR, box=box),
                                self.base_lgm.resize((W, H), Image.BILINEAR, box=box), beringia)
        frame = frame.convert("RGBA")
        for layer, a in ((self.ice, ice), (self.corridor, corridor)):
            if a > 0.01:
                lay = layer.resize((W, H), Image.BILINEAR, box=box)
                if a < 0.99:
                    lay.putalpha(lay.getchannel("A").point(lambda v, a=a: int(v * a)))
                frame.alpha_composite(lay)
        s = W / vw

        def to_screen(lon, lat):
            x, y = project(lon, lat)
            return (x - x0) * s, (y - y0) * s
        return frame, to_screen

    def center_of(self, lon, lat):
        return project(lon, lat)


def draw_route(frame: Image.Image, pts: list[tuple[float, float]], progress: float, color, width: int = 9,
               dash: int = 26) -> None:
    """Dashed route drawn up to `progress` (0..1) of its length, with an arrow head."""
    if progress <= 0 or len(pts) < 2:
        return
    seg = [math.dist(a, b) for a, b in itertools.pairwise(pts)]
    total = sum(seg)
    goal = total * min(progress, 1.0)
    d = ImageDraw.Draw(frame)
    done, cur = 0.0, []
    for (a, b), L in zip(itertools.pairwise(pts), seg, strict=True):
        if done + L >= goal:
            u = (goal - done) / L if L else 0
            cur.append(a)
            cur.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
            break
        cur.append(a)
        done += L
    else:
        cur.append(pts[-1])
    # dashes along the drawn polyline
    acc = 0.0
    for a, b in itertools.pairwise(cur):
        L = math.dist(a, b)
        n = max(1, int(L // 4))
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n
            if int((acc + L * u0) // dash) % 2 == 0:
                p0 = (a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0)
                p1 = (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)
                d.line([p0, p1], fill=(241, 235, 220, 255), width=width + 6)
                d.line([p0, p1], fill=color, width=width)
        acc += L
    if len(cur) >= 2:
        (ax, ay), (bx, by) = cur[-2], cur[-1]
        ang = math.atan2(by - ay, bx - ax)
        tip = (bx + math.cos(ang) * 18, by + math.sin(ang) * 18)
        left = (bx + math.cos(ang + 2.5) * 26, by + math.sin(ang + 2.5) * 26)
        right = (bx + math.cos(ang - 2.5) * 26, by + math.sin(ang - 2.5) * 26)
        d.polygon([tip, left, right], fill=color, outline=(241, 235, 220, 255))


def pin(frame: Image.Image, at, t_since: float, style: StylePack, label: str | None = None, fnt=None) -> None:
    """Map pin that drops in with a bounce; `t_since` seconds after it appears."""
    if t_since < 0:
        return
    u = min(1.0, t_since / 0.5)
    drop = (1 - u) ** 2 * -90
    x, y = at[0], at[1] + drop
    d = ImageDraw.Draw(frame)
    d.ellipse([at[0] - 14, at[1] - 5, at[0] + 14, at[1] + 7], fill=(20, 26, 30, int(110 * u)))
    d.polygon([(x - 15, y - 32), (x + 15, y - 32), (x, y)], fill=rgba(style, "rust"))
    d.ellipse([x - 20, y - 58, x + 20, y - 18], fill=rgba(style, "rust"), outline=rgba(style, "cream"), width=4)
    d.ellipse([x - 7, y - 45, x + 7, y - 31], fill=rgba(style, "cream"))
    if label and fnt and t_since > 0.3:
        a = int(255 * min(1, (t_since - 0.3) / 0.4))
        tw = d.textlength(label, font=fnt)
        d.rounded_rectangle([x + 26, y - 62, x + 46 + tw, y - 18], 8, fill=rgba(style, "cream", min(a, 235)))
        d.text((x + 36, y - 40), label, font=fnt, fill=rgba(style, "ink", a), anchor="lm")


def region_labels(frame: Image.Image, to_screen, style: StylePack, fnt, alpha: float = 1.0, names=None) -> None:
    d = ImageDraw.Draw(frame)
    for name, lon, lat in REGIONS:
        if names and name not in names:
            continue
        x, y = to_screen(lon, lat)
        if -200 < x < W + 200 and -50 < y < H + 50:
            col = rgba(style, "sea_deep" if "OCEAN" in name or name == "ATLANTIC" else "bark", int(200 * alpha))
            d.text((x, y), name, font=fnt, fill=col, anchor="mm")


def np_smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)
