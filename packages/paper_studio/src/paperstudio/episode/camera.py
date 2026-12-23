"""Virtual camera for side-view scenes: a shot per narration line, tempo from the line's mood.

Shot grammar (what a human editor does with a still-ish illustration):
  * wonder / bright / tense  -> fast push-in to a close framing (snap with overshoot), small punch;
  * calm / warm              -> medium framing, slow drift across the line;
  * hushed / grave           -> slow creep in from wide over the whole line;
  * every third line         -> back to wide, to re-establish the place;
  * stamps                   -> a short shake ("impact").
Focus points come from the scene (characters, props) or from the line's "focus" in script.json.
The camera crops and rescales the painted frame (zoom <= 1.45), then sharpens a little.
"""

from __future__ import annotations

import math

from PIL import Image, ImageFilter

from .kit import H, W, back_out, clamp, smooth

FAST = {"wonder", "bright", "tense"}
CREEP = {"hushed", "grave"}


class Shot:
    __slots__ = ("fx", "fy", "kind", "t0", "t1", "z0", "z1")

    def __init__(self, t0, t1, fx, fy, z0, z1, kind):
        self.t0, self.t1, self.fx, self.fy, self.z0, self.z1, self.kind = t0, t1, fx, fy, z0, z1, kind


class Camera:
    def __init__(self, lines: list[tuple[float, float, str]], focus: list[tuple[float, float]], scene_dur: float,
                 overrides: dict[int, dict] | None = None, impacts: list[float] | None = None, max_zoom: float = 1.45):
        """lines: (start, end, mood) local seconds. focus: points of interest (screen px of the painted frame)."""
        self.shots: list[Shot] = []
        self.impacts = impacts or []
        overrides = overrides or {}
        prev = (W / 2, H / 2, 1.0)
        for i, (a, b, mood) in enumerate(lines):
            o = overrides.get(i, {})
            fx, fy = o.get("focus") or focus[i % len(focus)]
            if o.get("zoom"):
                z1 = o["zoom"]
            elif i % 3 == 2 and mood not in FAST:
                z1, fx, fy = 1.0, W / 2, H / 2
            else:
                z1 = {"wonder": 1.38, "bright": 1.32, "tense": 1.4, "calm": 1.15, "warm": 1.22, "hushed": 1.2,
                      "grave": 1.25}.get(mood, 1.15)
            z1 = min(z1, max_zoom)
            kind = "snap" if mood in FAST else "creep" if mood in CREEP else "drift"
            start = a - 0.25 if i else 0.0
            self.shots.append(Shot(start, b, fx, fy, prev[2], z1, kind))
            prev = (fx, fy, z1)
        self.dur = scene_dur

    def state(self, t: float) -> tuple[float, float, float]:
        j = -1
        for i, s in enumerate(self.shots):
            if s.t0 <= t:
                j = i
        if j < 0:
            return W / 2, H / 2, 1.0
        cur = self.shots[j]
        px, py, pz = (self.shots[j - 1].fx, self.shots[j - 1].fy, self.shots[j - 1].z1) if j else (W / 2, H / 2, 1.0)
        span = max(0.5, cur.t1 - cur.t0)
        if cur.kind == "snap":
            u = back_out(clamp((t - cur.t0) / 0.55), 1.1)
            drift = 0.03 * clamp((t - cur.t0) / span)
        elif cur.kind == "creep":
            u = smooth(clamp((t - cur.t0) / span))
            drift = 0.0
        else:
            u = smooth(clamp((t - cur.t0) / 1.6))
            drift = 0.04 * clamp((t - cur.t0) / span)
        z = pz + (cur.z1 - pz) * u + drift
        return px + (cur.fx - px) * u, py + (cur.fy - py) * u, max(1.0, z)

    def shake(self, t: float) -> tuple[float, float]:
        dx = dy = 0.0
        for ti in self.impacts:
            e = t - ti
            if 0 <= e < 0.45:
                a = 14 * (1 - e / 0.45) ** 2
                dx += a * math.sin(e * 70)
                dy += a * math.cos(e * 53)
        return dx, dy

    def apply(self, fr: Image.Image, t: float, track: tuple[float, float] | None = None) -> Image.Image:
        x, y, z = self.state(t)
        if track is not None:  # follow a moving subject, keep the shot's zoom
            x, y = x * 0.35 + track[0] * 0.65, y * 0.35 + track[1] * 0.65
        sx, sy = self.shake(t)
        if z < 1.005 and abs(sx) + abs(sy) < 0.5:
            return fr
        vw, vh = W / z, H / z
        x0 = min(max(x - vw / 2 + sx, 0), W - vw)
        y0 = min(max(y - vh / 2 + sy, 0), H - vh)
        out = fr.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + vw, y0 + vh))
        if z > 1.12:
            out = out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=int(40 + 60 * (z - 1)), threshold=2))
        return out
