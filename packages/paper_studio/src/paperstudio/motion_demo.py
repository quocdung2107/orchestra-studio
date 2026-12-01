"""Motion test: the same jump in 4 levels of polish, then a walk cycle, with kit characters.

  python -m paperstudio.motion_demo <characters_dir> <out.mp4>
"""

from __future__ import annotations

import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from . import paper
from .motion import PaperRig, Pose, curve
from .preview import _font
from .style import load

W, H, FPS = 1280, 720, 30
JUMP = 1.6  # s, one loop
HJ = -300.0  # jump height in canvas px


def jump_pose(level: int, t: float) -> tuple[Pose, dict]:
    """level 1 linear, 2 ease, 3 ease + details, 4 + exaggeration. Returns pose and fx flags."""
    t %= JUMP
    fx: dict = {}
    if level == 1:
        y = curve([[0, 0, "linear"], [0.65, HJ, "linear"], [1.3, 0, "linear"], [JUMP, 0]], t)
        return Pose(root=(0, y)), fx
    up, apex, land = 0.32, 0.66, 1.0
    y = curve([[0, 0], [up, 0, "out"], [apex, HJ, "in"], [land, 0], [JUMP, 0]], t)
    if level == 2:
        return Pose(root=(0, y)), fx
    # crouch (anticipation) -> extend -> tuck in the air -> reach for the ground -> absorb -> settle
    k = [[0, 0], [0.24, 1, "out"], [up, -0.2], [0.5, 0.55], [0.86, 0.1], [land, -0.1, "out"], [1.12, 0.85], [1.42, 0], [JUMP, 0]]
    c = curve(k, t)  # 1 = deep crouch / tuck, <0 = fully extended
    arm = curve([[0, 0], [0.24, 45, "out"], [up, -150], [0.6, -120], [0.95, -40, "out"], [1.12, 30], [1.42, 0], [JUMP, 0]], t)
    rot = {"thigh_l": -58 * c, "thigh_r": -64 * c, "shin_l": 100 * c, "shin_r": 106 * c,
           "foot_l": -40 * max(c, 0), "foot_r": -40 * max(c, 0), "torso": 22 * max(c, 0) if t < up or t > land else 6 * c,
           "upper_arm_l": arm * 0.9, "upper_arm_r": arm, "forearm_l": -20 * max(0, -arm / 150),
           "forearm_r": -25 * max(0, -arm / 150)}
    pose = Pose(rot=rot, root=(0, y))
    if level == 3:
        return pose, fx
    # exaggeration: squash & stretch, overlapping head/hat, face swaps, dust on landing
    sq = curve([[0, 1], [0.24, 0.86, "out"], [up, 1.14], [0.5, 1.0], [0.9, 1.08], [land, 0.8, "out"], [1.16, 1.05],
                [1.36, 1.0], [JUMP, 1]], t)
    pose.squash = (1 / math.sqrt(sq) ** 0.9, sq)
    dt = 0.06  # head follows the body's vertical speed with a little delay
    vy = (curve([[0, 0], [up, 0, "out"], [apex, HJ, "in"], [land, 0], [JUMP, 0]], max(0, t - dt)) - y) / dt
    rot["head"] = max(-14, min(14, vy * 0.012))
    rot["hat"] = rot["head"] * 0.8
    rot["torso"] += 0.004 * vy
    pose.swap = {"mouth": "mouth_open" if up < t < land else "mouth_closed",
                 "eyes": "eyes_closed" if land <= t < land + 0.12 else "eyes_open",
                 "hand_r": "hand_r_fist" if up < t < 0.8 else "hand_r"}
    if land <= t < land + 0.45:
        fx["dust"] = (t - land) / 0.45
    return pose, fx


def walk_pose(t: float, period: float = 1.0, phase: float = 0.0) -> Pose:
    p = 2 * math.pi * (t / period + phase)
    s, c2 = math.sin(p), math.cos(2 * p)
    rot = {"thigh_r": -26 * s, "thigh_l": 26 * s,
           "shin_r": 34 * max(0.0, math.sin(p + 1.2)) + 4, "shin_l": 34 * max(0.0, math.sin(p + 1.2 + math.pi)) + 4,
           "foot_r": -10 * s, "foot_l": 10 * s,
           "upper_arm_r": 20 * s, "upper_arm_l": -20 * s, "forearm_r": -12 - 8 * max(0, s), "forearm_l": -12 - 8 * max(0, -s),
           "torso": 4 + 1.5 * c2, "head": -1.5 * c2, "hat": -1.0 * c2}
    return Pose(rot=rot, root=(0, -10 * c2))


def _dust(frame: Image.Image, at, u: float, style) -> None:
    d = ImageDraw.Draw(frame)
    col = style.color("cream") + (int(220 * (1 - u)),)
    for side in (-1, 1):
        for k in range(3):
            r = 10 + 12 * u + k * 3
            x = at[0] + side * (30 + 70 * u + k * 24)
            y = at[1] - 6 - k * 10 * u
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def render(chars: Path, out: Path) -> None:
    style = load()
    bg = paper.sheet((W, H), style.color("teal"), style, seed=70)
    floor = paper.sheet((W, 120), style.color("parchment"), style, seed=71)
    f_title, f_lab = _font(style, "title", 30), _font(style, "body", 22)
    s = 0.2
    jumpers = [PaperRig(chars / h, style, s, seed=i) for i, h in enumerate(
        ["colonist-worker", "sailor", "redcoat", "merchant"])]
    labels = ["1. Linear", "2. Ease", "3. Ease + details", "4. + Squash, overlap, dust"]
    walkers = [(PaperRig(chars / "colonial-woman", style, 0.23, seed=7), 0.0, 1.05),
               (PaperRig(chars / "elder-scholar", style, 0.22, seed=8), 0.35, 1.2),
               (PaperRig(chars / "redcoat", style, 0.25, seed=9), 0.6, 0.9)]
    n_jump, n_walk = int(JUMP * 2 * FPS), int(4.0 * FPS)
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n_jump + n_walk):
            fr = bg.copy()
            fr.alpha_composite(floor, (0, 600))
            dr = ImageDraw.Draw(fr)
            if i < n_jump:
                t = i / FPS
                dr.text((40, 30), "Same jump, 4 levels of polish (one rig, no redraw)", font=f_title, fill=style.color("ink"))
                for k, (rig, lab) in enumerate(zip(jumpers, labels, strict=True)):
                    x = 170 + k * 315
                    pose, fx = jump_pose(k + 1, t)
                    rig.draw(fr, pose, (x, 610))
                    if "dust" in fx:
                        _dust(fr, (x, 610), fx["dust"], style)
                    ImageDraw.Draw(fr).text((x - 110, 640), lab, font=f_lab, fill=style.color("ink"))
            else:
                t = (i - n_jump) / FPS
                dr.text((40, 30), "Walk cycle: eased gait, body bob, arm swing", font=f_title, fill=style.color("ink"))
                for k, (rig, ph, per) in enumerate(walkers):
                    speed = 0.48 * 1600 * rig.px_scale / per  # ~ one stride length per half cycle
                    x = (120 + k * 300 + speed * t) % (W + 300) - 150
                    rig.draw(fr, walk_pose(t, per, ph), (x, 640 - k * 22))
            fr.convert("RGB").save(Path(tmp) / f"f{i:05d}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", str(Path(tmp) / "f%05d.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(out)], check=True)


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
    print("wrote", sys.argv[2])
