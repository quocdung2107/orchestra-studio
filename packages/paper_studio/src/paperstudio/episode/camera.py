"""Virtual camera for side-view scenes: a shot per narration line, tempo from the line's mood.

Shot grammar (what a human editor does with a still-ish illustration):
  * wonder / bright / tense  -> fast push-in to a close framing (snap with overshoot), small punch;
  * calm / warm              -> medium framing, slow drift across the line;
  * hushed / grave           -> slow creep in from wide over the whole line;
  * every third line         -> back to wide, to re-establish the place;
  * stamps                   -> a short shake ("impact").
Focus points come from the scene (characters, props) or from the line's "focus" in script.json.
The camera crops and rescales the painted frame (zoom <= 1.45), then sharpens a little.

Safe frame: a scene registers "keep" boxes (charts, gauges, boards, any painted text) with the time they are
on screen. While a box is live the camera widens and slides so the box plus a 5% margin stays in view; it eases
into that framing over KEEP_EASE seconds before the box appears, so the fix never reads as a jump. The camera is a
pure function of t (workers render chunks in parallel), so no state is carried between frames.
"""

from __future__ import annotations

import math

from PIL import Image, ImageFilter

from .kit import H, W, back_out, clamp, smooth

FAST = {"wonder", "bright", "tense"}
KEEP_EASE = 0.6
MARGIN = 0.05  # of the frame, kept clear around every keep box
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
        self.keeps: list[tuple[float, float, tuple[float, float, float, float]]] = []

    def keep(self, t0: float, t1: float, box: tuple[float, float, float, float]) -> None:
        """Box (x0, y0, x1, y1, painted-frame px) must stay fully in view from t0 to t1 (local seconds)."""
        self.keeps.append((t0, t1, box))

    def keep_weight(self, t: float) -> tuple[float, tuple[float, float, float, float] | None]:
        w, ux0, uy0, ux1, uy1 = 0.0, W, H, 0.0, 0.0
        for t0, t1, (x0, y0, x1, y1) in self.keeps:
            k = smooth(clamp((t - (t0 - KEEP_EASE)) / KEEP_EASE)) * smooth(clamp(((t1 + KEEP_EASE) - t) / KEEP_EASE))
            if k <= 0:
                continue
            w = max(w, k)
            ux0, uy0, ux1, uy1 = min(ux0, x0), min(uy0, y0), max(ux1, x1), max(uy1, y1)
        return (w, (ux0, uy0, ux1, uy1)) if w > 0 else (0.0, None)

    def viewport(self, t: float, track: tuple[float, float] | None = None) -> tuple[float, float, float]:
        """(x0, y0, zoom) of the crop actually used at t, after tracking, shake and the safe frame."""
        x, y, z = self.state(t)
        if track is not None:  # follow a moving subject, keep the shot's zoom
            x, y = x * 0.35 + track[0] * 0.65, y * 0.35 + track[1] * 0.65
        sx, sy = self.shake(t)
        w, u = self.keep_weight(t)
        if u is not None:
            mx, my = MARGIN * W, MARGIN * H
            zfit = max(1.0, min(W / (u[2] - u[0] + 2 * mx), H / (u[3] - u[1] + 2 * my)))
            z = z + (min(z, zfit) - z) * w
        vw, vh = W / z, H / z
        x0 = min(max(x - vw / 2 + sx, 0), W - vw)
        y0 = min(max(y - vh / 2 + sy, 0), H - vh)
        if u is not None:  # slide (never zoom past fit) so the union sits inside the margins
            mx, my = MARGIN * W, MARGIN * H
            lo_x, hi_x = u[2] + mx - vw, u[0] - mx
            lo_y, hi_y = u[3] + my - vh, u[1] - my
            fx = min(max(x0, lo_x), hi_x) if lo_x <= hi_x else (lo_x + hi_x) / 2
            fy = min(max(y0, lo_y), hi_y) if lo_y <= hi_y else (lo_y + hi_y) / 2
            x0 += (min(max(fx, 0), W - vw) - x0) * w
            y0 += (min(max(fy, 0), H - vh) - y0) * w
        return x0, y0, z

    def violations(self, t: float, track=None) -> list[tuple[float, float, float, float]]:
        """Keep boxes that are live (not easing) at t but not fully inside the crop. Empty list = frame is safe."""
        x0, y0, z = self.viewport(t, track)
        vw, vh = W / z, H / z
        return [b for t0, t1, b in self.keeps if t0 <= t <= t1 and
                (b[0] < x0 - 0.5 or b[1] < y0 - 0.5 or b[2] > x0 + vw + 0.5 or b[3] > y0 + vh + 0.5)]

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
        x0, y0, z = self.viewport(t, track)
        if z < 1.005 and abs(x0) + abs(y0) < 0.5:
            return fr
        vw, vh = W / z, H / z
        out = fr.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + vw, y0 + vh))
        if z > 1.12:
            out = out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=int(40 + 60 * (z - 1)), threshold=2))
        return out
