"""Cut-out rig with smooth motion: forward kinematics, eased curves, root motion, squash & stretch.

The S0 renderer only rotated joints. Smooth "animated" motion needs more (the classic principles):
  * easing: curves with ease-in/out or custom bezier per segment, not linear steps
  * root motion: the whole body moves (jump arc, walk bob), with feet planted on the ground
  * squash & stretch: non-uniform scale of the body about the feet
  * anticipation / overlap: crouch before a jump, head and hat that lag a few frames behind

A Pose is {joint: degrees} + root (dx, dy) + squash (sx, sy). Clips are functions or key lists that
produce poses over time; `PaperRig.draw` renders a pose with the Style Pack paper look.
"""

from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from . import paper
from .charkit import JOINTS
from .style import StylePack

# slot -> (parent slot, pivot joint name)
PARENT = {
    "torso": (None, None),
    "head": ("torso", "neck"),
    "upper_arm_l": ("torso", "shoulder_l"), "forearm_l": ("upper_arm_l", "elbow_l"), "hand_l": ("forearm_l", "wrist_l"),
    "upper_arm_r": ("torso", "shoulder_r"), "forearm_r": ("upper_arm_r", "elbow_r"), "hand_r": ("forearm_r", "wrist_r"),
    "thigh_l": ("torso", "hip_l"), "shin_l": ("thigh_l", "knee_l"), "foot_l": ("shin_l", "ankle_l"),
    "thigh_r": ("torso", "hip_r"), "shin_r": ("thigh_r", "knee_r"), "foot_r": ("shin_r", "ankle_r"),
    "hat": ("head", "neck"), "hair_back": ("head", "neck"), "eyes": ("head", "neck"), "mouth": ("head", "neck"),
}
SWAPS = {"eyes": ["eyes_open", "eyes_closed"], "mouth": ["mouth_closed", "mouth_half", "mouth_open"],
         "hand_r": ["hand_r", "hand_r_fist", "hand_r_point"]}
HIP = (1000.0, 1135.0)
GROUND = 1900.0


def slot_of(layer: str) -> str:
    for s, names in SWAPS.items():
        if layer in names:
            return s
    return layer


# ------------------------------------------------------------------ easing
def ease_in_out(t: float) -> float:
    return t * t * (3 - 2 * t)


def ease_out(t: float) -> float:
    return 1 - (1 - t) ** 2


def ease_in(t: float) -> float:
    return t * t


def back_out(t: float, s: float = 1.6) -> float:
    """Overshoot then settle."""
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


EASES = {"linear": lambda t: t, "ease": ease_in_out, "in": ease_in, "out": ease_out, "back": back_out}


def curve(keys: list, t: float) -> float:
    """keys: [[time_s, value, ease_of_segment_after_this_key], ...] sorted by time."""
    if t <= keys[0][0]:
        return keys[0][1]
    for a, b in itertools.pairwise(keys):
        if t < b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            e = EASES[a[2] if len(a) > 2 else "ease"](u)
            return a[1] + (b[1] - a[1]) * e
    return keys[-1][1]


# ------------------------------------------------------------------ pose + rig
@dataclass
class Pose:
    rot: dict[str, float] = field(default_factory=dict)
    root: tuple[float, float] = (0.0, 0.0)  # canvas px; +y = down
    squash: tuple[float, float] = (1.0, 1.0)  # about the ground point under the hips
    swap: dict[str, str] = field(default_factory=dict)
    plant_feet: bool = True  # shift the body so the lowest foot touches the ground (before root.y)


def _t(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], float)


def _r(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def _s(sx, sy):
    return np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1]], float)


@dataclass
class _Piece:
    layer: str
    slot: str
    img: Image.Image
    to_canvas: np.ndarray  # piece px -> canvas px
    foot_pts: np.ndarray | None = None  # canvas points on the sole, for planting


class PaperRig:
    def __init__(self, folder: Path, style: StylePack, px_scale: float, seed: int = 0):
        """px_scale: output pixels per canvas pixel (e.g. 0.3 makes a 1600 px figure 480 px tall)."""
        self.order = json.loads((folder / "layers.json").read_text())["order"]
        self.pieces: list[_Piece] = []
        for z, n in enumerate(self.order):
            im = Image.open(folder / f"{n}.png").convert("RGBA")
            bb = im.getbbox()
            if bb is None:
                continue
            crop = im.crop(bb)
            crop = crop.resize((max(1, round(crop.width * px_scale)), max(1, round(crop.height * px_scale))), Image.LANCZOS)
            small = n.startswith(("eyes", "mouth"))
            p, pad = paper.paperize(crop, style, seed=seed * 100 + z, shadow=not small, roughness=0.0 if small else 0.45)
            to_c = _t(bb[0], bb[1]) @ _s(1 / px_scale, 1 / px_scale) @ _t(-pad, -pad)
            foot = None
            if n.startswith("foot_"):
                a = np.asarray(im.getchannel("A")) > 20
                ys, xs = np.nonzero(a)
                low = ys >= ys.max() - 4
                foot = np.stack([xs[low], ys[low], np.ones(low.sum())]).astype(float)[:, :: max(1, low.sum() // 20)]
            self.pieces.append(_Piece(n, slot_of(n), p, to_c, foot))
        self.px_scale = px_scale

    def matrices(self, pose: Pose) -> dict[str, np.ndarray]:
        mats: dict[str, np.ndarray] = {}

        def m(slot: str) -> np.ndarray:
            if slot in mats:
                return mats[slot]
            parent, joint = PARENT[slot]
            if parent is None:
                mats[slot] = _t(*HIP) @ _r(pose.rot.get("torso", 0)) @ _t(-HIP[0], -HIP[1])
            else:
                px, py = JOINTS[joint]
                mats[slot] = m(parent) @ _t(px, py) @ _r(pose.rot.get(slot, 0)) @ _t(-px, -py)
            return mats[slot]

        for s in PARENT:
            m(s)
        return mats

    def world(self, pose: Pose) -> dict[str, np.ndarray]:
        mats = self.matrices(pose)
        lift = 0.0
        if pose.plant_feet:
            lows = [(mats[p.slot] @ p.foot_pts)[1].max() for p in self.pieces if p.foot_pts is not None]
            lift = GROUND - max(lows) if lows else 0.0
        sx, sy = pose.squash
        body = _t(pose.root[0], pose.root[1]) @ _t(HIP[0], GROUND) @ _s(sx, sy) @ _t(-HIP[0], -GROUND) @ _t(0, lift)
        return {k: body @ v for k, v in mats.items()}

    def draw(self, frame: Image.Image, pose: Pose, at: tuple[float, float], facing: int = 1) -> None:
        """Draw onto `frame` with the character's ground point (x=1000, y=1900 canvas) at output `at`."""
        w = self.world(pose)
        flip = _s(facing, 1)
        view = _t(at[0], at[1]) @ flip @ _s(self.px_scale, self.px_scale) @ _t(-HIP[0], -GROUND)
        want = {s: names[0] for s, names in SWAPS.items()}
        want.update(pose.swap)
        for p in self.pieces:
            if p.slot in SWAPS and p.layer != want[p.slot]:
                continue
            full = view @ w[p.slot] @ p.to_canvas  # piece px -> output px
            # bounding box of the piece in the output, so we only resample that region
            cw, ch = p.img.size
            corners = full @ np.array([[0, cw, 0, cw], [0, 0, ch, ch], [1, 1, 1, 1]], float)
            x0, y0 = np.floor(corners[:2].min(axis=1)).astype(int)
            x1, y1 = np.ceil(corners[:2].max(axis=1)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0)
            x1, y1 = min(x1, frame.width), min(y1, frame.height)
            if x1 <= x0 or y1 <= y0:
                continue
            inv = np.linalg.inv(_t(-x0, -y0) @ full)
            tile = p.img.transform((x1 - x0, y1 - y0), Image.AFFINE, tuple(inv[:2].ravel()), resample=Image.BICUBIC)
            frame.alpha_composite(tile, (x0, y0))
