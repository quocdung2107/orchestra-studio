"""S0 option B: deterministic paper-cutout compositor (Pillow + numpy) -> FFmpeg.

  python render_b.py scene.json <work> [--out out.mp4] [--special special.mov]

Reads the art in <work>/inbox (make_art.py), narration in <work>/audio (voice.py), builds a rig
from the red pivot dots, evaluates animation clips (clips.json), composites every frame and pipes
raw RGB into FFmpeg. With --special, the EffectCraft render replaces the special-shot window
(the hybrid version). Everything is seeded, so the same inputs give the same frames.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import sys
import time
import wave
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT_SCALE = 0.5  # stage units (3840x2160 view) -> 1920x1080 output
VIEW_W = 3840

# Rig profile humanoid.34.v1: child -> parent. Rigid slots (eyes, mouth, hat, hair) follow the head.
PROFILE = {
    "torso": None,
    "head": "torso", "hair_back": "head", "hat": "head", "eyes": "head", "mouth": "head",
    "upper_arm_l": "torso", "forearm_l": "upper_arm_l", "hand_l": "forearm_l",
    "upper_arm_r": "torso", "forearm_r": "upper_arm_r", "hand_r": "forearm_r",
    "thigh_l": "torso", "shin_l": "thigh_l", "foot_l": "shin_l",
    "thigh_r": "torso", "shin_r": "thigh_r", "foot_r": "shin_r",
}
# Swappable sprites per slot; the first one is the default.
SLOTS = {"eyes": ["eyes_open", "eyes_closed"],
         "mouth": ["mouth_closed", "mouth_half", "mouth_open"],
         "hand_r": ["hand_r", "hand_r_fist", "hand_r_point"]}
RIGID = {"hair_back", "hat", "eyes", "mouth"}


def slot_of(layer: str) -> str:
    for s, names in SLOTS.items():
        if layer in names:
            return s
    return layer


# ---------------------------------------------------------------- paper look
def paper_texture(seed: int = 7, size: int = 512) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (size, size)).astype(np.float32)
    img = Image.fromarray(((n * 18) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    fib = np.asarray(img, dtype=np.float32) / 128.0  # ~1.0 mean
    return 0.94 + (fib - 1.0) * 0.5 + 0.03  # multiply factor around 0.97..1.0


TEX = paper_texture()


def paperize(im: Image.Image, edge_px: int = 3, shadow: bool = True) -> Image.Image:
    """Flat art -> cut paper: texture multiply, white cut edge, short drop shadow."""
    pad = edge_px + 12
    w, h = im.size
    base = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    base.paste(im, (pad, pad))
    a = base.getchannel("A")
    out = Image.new("RGBA", base.size, (0, 0, 0, 0))
    if shadow:
        sh = a.filter(ImageFilter.MaxFilter(2 * edge_px + 1)).filter(ImageFilter.GaussianBlur(4))
        sh = sh.point(lambda v: int(v * 0.38))
        shadow_img = Image.new("RGBA", base.size, (20, 14, 10, 0))
        shadow_img.putalpha(sh)
        out.alpha_composite(shadow_img, (4, 6))
    edge = a.filter(ImageFilter.MaxFilter(2 * edge_px + 1))
    edge_img = Image.new("RGBA", base.size, (246, 240, 228, 0))
    edge_img.putalpha(edge)
    out.alpha_composite(edge_img)
    arr = np.asarray(base, dtype=np.float32)
    th, tw = TEX.shape
    reps = (math.ceil(arr.shape[0] / th), math.ceil(arr.shape[1] / tw))
    tex = np.tile(TEX, reps)[: arr.shape[0], : arr.shape[1]]
    arr[..., :3] *= tex[..., None]
    out.alpha_composite(Image.fromarray(arr.clip(0, 255).astype(np.uint8)))
    return out, pad


# ---------------------------------------------------------------- rig
@dataclass
class Part:
    name: str
    slot: str
    sprite: Image.Image  # paperized, pre-scaled
    origin: tuple[float, float]  # canvas coords of sprite pixel (0,0)
    z: int


@dataclass
class Rig:
    pivots: dict[str, tuple[float, float]]  # slot -> canvas coords of its pivot
    parts: list[Part]
    anchor: tuple[float, float] = (1000.0, 1900.0)
    warnings: list[str] = field(default_factory=list)


def red_dots(path: Path) -> list[tuple[float, float]]:
    arr = np.asarray(Image.open(path).convert("RGBA"))
    mask = (arr[..., 0] > 200) & (arr[..., 1] < 60) & (arr[..., 2] < 60) & (arr[..., 3] > 128)
    ys, xs = np.nonzero(mask)
    dots: list[list[float]] = []
    for x, y in zip(xs, ys):  # cluster pixels into dots (they are small and far apart)
        for d in dots:
            if abs(d[0] / d[2] - x) < 20 and abs(d[1] / d[2] - y) < 20:
                d[0] += x
                d[1] += y
                d[2] += 1
                break
        else:
            dots.append([float(x), float(y), 1.0])
    return [(d[0] / d[2], d[1] / d[2]) for d in dots]


def build_rig(folder: Path) -> tuple[dict, dict[str, np.ndarray]]:
    """Pivot dot -> joint: the dot that lies inside both the child's and the parent's alpha."""
    order = json.loads((folder / "layers.json").read_text())["order"]
    alpha = {n: np.asarray(Image.open(folder / f"{n}.png").getchannel("A")) > 20 for n in order}
    slot_alpha: dict[str, np.ndarray] = {}
    for n in order:
        s = slot_of(n)
        slot_alpha[s] = alpha[n] if s not in slot_alpha else (slot_alpha[s] | alpha[n])
    dots = red_dots(folder / "pivots.png")
    pivots, warnings = {}, []
    for child, parent in PROFILE.items():
        if parent is None or child in RIGID:
            continue
        ca, pa = slot_alpha.get(child), slot_alpha.get(parent)
        if ca is None or pa is None:
            warnings.append(f"thiếu mảnh {child} hoặc {parent}")
            continue
        hits = [d for d in dots if ca[int(d[1]), int(d[0])] and pa[int(d[1]), int(d[0])]]
        if hits:
            # Several dots can sit inside both parts (an elbow dot inside a long coat). The joint is
            # the one nearest the parent's own pivot, or the parent's top for the root.
            if parent in pivots:
                ref = pivots[parent]
            else:
                ys, xs = np.nonzero(pa)
                ref = (float(xs.mean()), float(ys.min()))
            pivots[child] = min(hits, key=lambda d: (d[0] - ref[0]) ** 2 + (d[1] - ref[1]) ** 2)
        else:
            both = np.argwhere(ca & pa)
            if both.size == 0:
                warnings.append(f"{child}: không có vùng chồng mép với {parent}")
                continue
            y, x = both.mean(axis=0)
            pivots[child] = (float(x), float(y))
            warnings.append(f"{child}: không thấy chấm đỏ, dùng tâm vùng chồng mép — cần Dung kiểm tra")
    for r in RIGID:
        pivots[r] = pivots.get("head", (1000.0, 600.0))
    torso = np.argwhere(slot_alpha["torso"])
    pivots["torso"] = (float(torso[:, 1].mean()), float(torso[:, 0].max()) - 60)  # hips
    rig = {"profile": "humanoid.34.v1", "anchor": [1000, 1900], "order": order,
           "pivots": {k: [round(v[0], 1), round(v[1], 1)] for k, v in pivots.items()},
           "parents": PROFILE, "slots": SLOTS, "warnings": warnings}
    return rig, alpha


def load_rig(folder: Path, scale: float, tint: dict[str, list[int]] | None, cache: dict) -> Rig:
    key = (str(folder), scale, json.dumps(tint, sort_keys=True))
    if key in cache:
        return cache[key]
    rig_json, _ = build_rig(folder)
    (folder / "rig.json").write_text(json.dumps(rig_json, indent=1, ensure_ascii=False))
    parts = []
    for z, n in enumerate(rig_json["order"]):
        im = Image.open(folder / f"{n}.png").convert("RGBA")
        bbox = im.getbbox()
        im = im.crop(bbox)
        if tint and n in tint:  # scene override: recolour without touching the canonical file
            r, g, b = tint[n]
            arr = np.asarray(im).copy()
            lum = arr[..., :3].astype(np.float32).mean(axis=2, keepdims=True) / 110.0
            arr[..., :3] = (np.array([r, g, b], np.float32) * lum).clip(0, 255).astype(np.uint8)
            im = Image.fromarray(arr)
        sw, sh = max(1, round(im.width * scale)), max(1, round(im.height * scale))
        im = im.resize((sw, sh), Image.LANCZOS)
        spr, pad = paperize(im, edge_px=2, shadow=False)
        origin = (bbox[0] - pad / scale, bbox[1] - pad / scale)
        parts.append(Part(n, slot_of(n), spr, origin, z))
    rig = Rig({k: tuple(v) for k, v in rig_json["pivots"].items()}, parts,
              tuple(rig_json["anchor"]), rig_json["warnings"])
    cache[key] = rig
    return rig


# ---------------------------------------------------------------- animation
def lerp(a, b, t):
    return a + (b - a) * t


def ease(t):
    return t * t * (3 - 2 * t)


def sample(keys: list, t: float) -> float:
    """keys: [[t_norm, value, interp]], interp of the segment starting at that key."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0, *m), (t1, v1, *_) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 1
            mode = m[0] if m else "ease"
            if mode == "step":
                return v0
            return lerp(v0, v1, ease(u) if mode == "ease" else u)
    return keys[-1][1]


def sample_sprite(keys: list, t: float) -> str | None:
    cur = None
    for k in keys:
        if t >= k[0]:
            cur = k[1]
    return cur


class Animator:
    def __init__(self, scene: dict, clips: dict, timings: dict, envelope: np.ndarray, env_fps: int):
        self.clips = clips
        self.env, self.env_fps = envelope, env_fps
        cues = {ln["id"]: ln for ln in timings["lines"]}
        self.tracks: dict[str, list[dict]] = {}
        for tr in scene["tracks"]:
            tr = dict(tr)
            if "cue" in tr:
                tr["start"] = cues[tr["cue"]]["start"] + tr.get("offset", 0)
            self.tracks.setdefault(tr["instance"], []).append(tr)
        self.speech = [(ln["start"], ln["end"]) for ln in timings["lines"]]

    def pose(self, inst: str, t: float) -> tuple[dict[str, float], dict[str, str]]:
        rot: dict[str, float] = {}
        spr: dict[str, str] = {}
        for tr in self.tracks.get(inst, []):
            clip_id = tr["clip"]
            if clip_id == "blink":
                if any(a <= t < a + 0.14 for a in tr["at"]):
                    spr["eyes"] = "eyes_closed"
                continue
            if clip_id == "talk":
                i = int(t * self.env_fps)
                lvl = self.env[i] if 0 <= i < len(self.env) else 0.0
                spr["mouth"] = "mouth_open" if lvl > 0.45 else "mouth_half" if lvl > 0.14 else "mouth_closed"
                continue
            start, dur = tr.get("start", 0), tr["duration"]
            if not (start <= t < start + dur):
                continue
            clip = self.clips[clip_id]
            u = (t - start) / dur
            p = tr.get("params", {})
            if clip.get("loop"):
                period = clip["period_s"]
                u = ((t - start) / period + p.get("phase", 0)) % 1.0
            blend = tr.get("blend_s", 0)
            w = 1.0
            if blend:
                w = min(1.0, (t - start) / blend, (start + dur - t) / blend)
                w = ease(max(0.0, w))
            intensity = p.get("intensity", 1.0)
            for joint, keys in clip.get("rot", {}).items():
                v = sample(keys, u) * intensity
                rot[joint] = lerp(rot.get(joint, 0.0), v, w) if not clip.get("additive") else rot.get(joint, 0.0) + v
            for slot, keys in clip.get("sprite", {}).items():
                s = sample_sprite(keys, u)
                if s and w > 0.5:
                    spr[slot] = s
        return rot, spr


# ---------------------------------------------------------------- geometry
def mat_t(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1]], dtype=np.float64)


def mat_r(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float64)


def mat_s(sx, sy):
    return np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1]], dtype=np.float64)


def world_mats(rig: Rig, rot: dict[str, float], root: np.ndarray) -> dict[str, np.ndarray]:
    mats: dict[str, np.ndarray] = {}

    def m(slot):
        if slot in mats:
            return mats[slot]
        parent = PROFILE[slot]
        px, py = rig.pivots[slot]
        local = mat_t(px, py) @ mat_r(rot.get(slot, 0.0)) @ mat_t(-px, -py)
        mats[slot] = (root if parent is None else m(parent)) @ local
        return mats[slot]

    for s in PROFILE:
        m(s)
    return mats


def draw_sprite(dst: Image.Image, spr: Image.Image, A: np.ndarray) -> None:
    """A maps sprite pixels -> dst pixels."""
    w, h = spr.size
    corners = A @ np.array([[0, w, w, 0], [0, 0, h, h], [1, 1, 1, 1]], dtype=np.float64)
    x0, y0 = math.floor(corners[0].min()), math.floor(corners[1].min())
    x1, y1 = math.ceil(corners[0].max()), math.ceil(corners[1].max())
    if x1 <= 0 or y1 <= 0 or x0 >= dst.width or y0 >= dst.height:
        return
    inv = np.linalg.inv(mat_t(-x0, -y0) @ A)
    piece = spr.transform((x1 - x0, y1 - y0), Image.AFFINE, tuple(inv[:2].flatten()), Image.BICUBIC)
    _paste_clipped(dst, piece, x0, y0)


def _paste_clipped(dst, piece, x0, y0):
    cx, cy = max(0, -x0), max(0, -y0)
    w, h = min(piece.width, dst.width - x0), min(piece.height, dst.height - y0)
    if w <= cx or h <= cy:
        return
    dst.alpha_composite(piece.crop((cx, cy, w, h)), (x0 + cx, y0 + cy))


# ---------------------------------------------------------------- audio helpers
def read_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path)) as w:
        sr, n, ch, sw = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    data = np.frombuffer(raw, dtype={2: np.int16, 4: np.int32}[sw]).astype(np.float32)
    data /= 32768.0 if sw == 2 else 2147483648.0
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    return data, sr


def envelope(sig: np.ndarray, sr: int, fps: int) -> np.ndarray:
    hop = sr // fps
    n = len(sig) // hop
    rms = np.sqrt(np.mean(sig[: n * hop].reshape(n, hop) ** 2, axis=1))
    return rms / (rms.max() + 1e-9)


def write_wav(path: Path, sig: np.ndarray, sr: int) -> None:
    s = (np.clip(sig, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(s.tobytes())


def mix_audio(narr: np.ndarray, sr: int, dur: float, impact_t: float | None) -> np.ndarray:
    n = int(dur * sr)
    out = np.zeros(n, np.float32)
    out[: min(n, len(narr))] += narr[:n]
    rng = np.random.default_rng(1773)
    # harbor ambience: low-passed noise with slow swell
    noise = rng.normal(0, 1, n).astype(np.float32)
    k = np.ones(400, np.float32) / 400
    amb = np.convolve(noise, k, mode="same")
    amb *= 0.5 + 0.5 * np.sin(np.linspace(0, 2 * np.pi * dur / 3.5, n))
    out += amb / (np.abs(amb).max() + 1e-9) * 0.05
    if impact_t is not None:  # splash: noise burst, fast attack, decaying
        i0 = int(impact_t * sr)
        L = int(0.9 * sr)
        burst = rng.normal(0, 1, L).astype(np.float32)
        burst = np.convolve(burst, np.ones(12, np.float32) / 12, mode="same")
        env = np.exp(-np.linspace(0, 6, L)) * np.minimum(1, np.linspace(0, 30, L))
        seg = burst * env * 0.5
        end = min(n, i0 + L)
        if i0 < n:
            out[i0:end] += seg[: end - i0]
    return out


# ---------------------------------------------------------------- scene
def cam_x(scene, t):
    k = scene["camera"]["keys"]
    u = (t - k[0]["t"]) / (k[-1]["t"] - k[0]["t"])
    u = ease(min(1, max(0, u)))
    return lerp(k[0]["x"], k[-1]["x"], u)


def font(size, bold=False):
    for name in (["DejaVuSerif-Bold.ttf", "georgiab.ttf"] if bold else ["DejaVuSerif.ttf", "georgia.ttf"]):
        for d in ("/usr/share/fonts/truetype/dejavu/", "C:/Windows/Fonts/", ""):
            try:
                return ImageFont.truetype(d + name, size)
            except OSError:
                continue
    return ImageFont.load_default(size)


def paper_banner(text: str, size: int, pad=(34, 18)) -> Image.Image:
    f = font(size, bold=True)
    l, t, r, b = f.getbbox(text)
    im = Image.new("RGBA", (r - l + 2 * pad[0], b - t + 2 * pad[1]), (238, 226, 198, 255))
    d = ImageDraw.Draw(im)
    d.text((pad[0] - l, pad[1] - t), text, font=f, fill=(62, 40, 28, 255))
    return paperize(im, edge_px=3)[0]


def caption_strip(text: str) -> Image.Image:
    f = font(40)
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and f.getlength(cur + " " + w) > 1500:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    lines.append(cur)
    lh = 52
    wmax = int(max(f.getlength(x) for x in lines))
    im = Image.new("RGBA", (wmax + 60, lh * len(lines) + 30), (250, 246, 236, 235))
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        d.text(((im.width - f.getlength(ln)) / 2, 15 + i * lh), ln, font=f, fill=(34, 26, 22, 255))
    return paperize(im, edge_px=2)[0]


def splash_particles(t_since: float, x: float, y: float, rng_seed=16) -> list[tuple]:
    rng = random.Random(rng_seed)
    out = []
    for i in range(16):
        ang = math.radians(rng.uniform(-160, -20))
        sp = rng.uniform(500, 1100)
        vx, vy = math.cos(ang) * sp, math.sin(ang) * sp
        px = x + vx * t_since
        py = y + vy * t_since + 0.5 * 2600 * t_since ** 2
        if py < y + 40:
            out.append((px, py, rng.uniform(14, 30), rng.random() < 0.5))
    return out


def render(scene_path: Path, work: Path, out_path: Path, special: Path | None) -> dict:
    t_start = time.perf_counter()
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    clips = json.loads((HERE / "clips.json").read_text(encoding="utf-8"))
    timings = json.loads((work / "audio" / "timings.json").read_text())
    fps, afps = scene["fps"], scene["anim_fps"]
    W, H = scene["resolution"]
    nframes = int(scene["duration_s"] * fps)
    narr, sr = read_wav(work / "audio" / "narration.wav")
    anim = Animator(scene, clips, timings, envelope(narr, sr, 60), 60)

    # background layers, paperized once
    bg_asset = scene["assets"][scene["background"]["asset"]]
    bg_dir = work / bg_asset["dir"]
    bg_meta = json.loads((bg_dir / "layers.json").read_text())
    layers = []
    for name in bg_meta["order"]:
        im = Image.open(bg_dir / f"{name}.png").convert("RGBA")
        im = im.resize((round(im.width * OUT_SCALE), round(im.height * OUT_SCALE)), Image.LANCZOS)
        if name == "sky":
            arr = np.asarray(im, dtype=np.float32)
            reps = (math.ceil(arr.shape[0] / TEX.shape[0]), math.ceil(arr.shape[1] / TEX.shape[1]))
            arr[..., :3] *= np.tile(TEX, reps)[: arr.shape[0], : arr.shape[1], None]
            im, pad = Image.fromarray(arr.clip(0, 255).astype(np.uint8)), 0
        else:
            im, pad = paperize(im, edge_px=3)
        layers.append((name, bg_meta["depth"][name], im, pad))

    rig_cache: dict = {}
    inst_rigs = {}
    for inst in scene["instances"]:
        a = scene["assets"][inst["asset"]]
        tint = inst.get("overrides", {}).get("tint")
        inst_rigs[inst["id"]] = load_rig(work / a["dir"], inst["scale"] * OUT_SCALE, tint, rig_cache)

    ground = scene["background"]["ground_y"]
    title_ov = scene["overlays"]["title"]
    banner = paper_banner(title_ov["text"], 44)
    caps = {ln["id"]: caption_strip(ln["caption"]) for ln in timings["lines"]}
    vignette = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vignette).ellipse([-W * 0.15, -H * 0.25, W * 1.15, H * 1.25], fill=255)
    vignette = vignette.filter(ImageFilter.GaussianBlur(120)).point(lambda v: 150 + int(v * 105 / 255))
    dark = Image.new("RGBA", (W, H), (14, 10, 18, 255))

    # prop flight (precomputed in stage units)
    prop_tr = next((tr for trs in anim.tracks.values() for tr in trs if "prop" in tr), None)
    prop_img = None
    if prop_tr:
        pa = scene["assets"][prop_tr["prop"]["asset"]]
        pim = Image.open(work / pa["dir"] / pa["file"]).convert("RGBA")
        ps = 0.42 * OUT_SCALE
        pim = pim.resize((round(pim.width * ps), round(pim.height * ps)), Image.LANCZOS)
        prop_img = paperize(pim, edge_px=2)[0]
    impact: dict = {}

    special_frames, sp_start = [], None
    if special:
        # hybrid: the EffectCraft shot replaces the picture from the impact on; captions, vignette and
        # sound stay ours. The impact time is deterministic, so it comes from the B-only render.
        prev = json.loads((work / "render_stats.json").read_text())
        sp_start = prev["impact_t"]
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(special), "-vf", f"scale={W}:{H},fps={fps}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        n = len(raw) // (W * H * 3)
        special_frames = [Image.frombuffer("RGB", (W, H), raw[i * W * H * 3:(i + 1) * W * H * 3]).convert("RGBA")
                          for i in range(n)]

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-threads", "2", str(work / "video_only.mp4")]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    char_cache: dict = {}
    hand_pos_cache: dict = {}
    per_frame = []

    for fi in range(nframes):
        t0f = time.perf_counter()
        t = fi / fps
        ta = math.floor(t * afps) / afps  # characters move "on twos" (15 fps): cut-out feel
        cx = cam_x(scene, t)
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        sp_i = int(round((t - sp_start) * fps)) if sp_start is not None and t >= sp_start else -1
        in_special = 0 <= sp_i < len(special_frames)
        if in_special:
            frame = special_frames[sp_i].copy()
        for name, depth, im, pad in ([] if in_special else layers):
            off = cx * depth * OUT_SCALE
            x = -off - pad
            y = -pad
            sx0, sy0 = int(round(-x)), int(round(-y))
            frame.alpha_composite(im.crop((sx0, sy0, sx0 + W, sy0 + H)))
            if name == "near":  # actors live on the wharf plane
                for inst in scene["instances"]:
                    rig = inst_rigs[inst["id"]]
                    key = (inst["id"], ta)
                    if key not in char_cache:
                        rot, spr = anim.pose(inst["id"], ta)
                        s = inst["scale"] * OUT_SCALE
                        fx = 1 if inst.get("facing", "right") == "right" else -1
                        root = mat_s(s * fx, s) @ mat_t(-rig.anchor[0], -rig.anchor[1])
                        mats = world_mats(rig, rot, root)
                        layer = Image.new("RGBA", (700, 760), (0, 0, 0, 0))
                        local = mat_t(350, 740)
                        for part in rig.parts:
                            if part.slot in SLOTS:
                                want = spr.get(part.slot, SLOTS[part.slot][0])
                                if part.name != want:
                                    continue
                            A = local @ mats[part.slot] @ mat_t(*part.origin) @ mat_s(1 / s, 1 / s)
                            draw_sprite(layer, part.sprite, A)
                        # whole-character cast shadow
                        sh = layer.getchannel("A").filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.35))
                        shadow = Image.new("RGBA", layer.size, (18, 12, 8, 0))
                        shadow.putalpha(sh)
                        comp = Image.new("RGBA", layer.size, (0, 0, 0, 0))
                        comp.alpha_composite(shadow, (6, 8))
                        comp.alpha_composite(layer)
                        hand = local @ mats["hand_r"] @ np.array([1040, 1190, 1])
                        char_cache[key] = comp
                        hand_pos_cache[key] = (hand[0] - 350, hand[1] - 740)
                    sx = inst["x"] * OUT_SCALE - cx * OUT_SCALE
                    sy = ground * OUT_SCALE
                    _paste_clipped(frame, char_cache[key], int(sx - 350), int(sy - 740))
                    # prop attached to the thrower's hand, then free flight
                    if prop_tr and inst["id"] == prop_tr["instance"]:
                        pr = prop_tr["prop"]
                        rel = prop_tr["start"] + prop_tr["duration"] * pr["release_at"]
                        hx, hy = hand_pos_cache[key]
                        if t < rel:
                            px, py, ang = sx + hx, sy + hy - 30, 0.0
                            impact["release"] = (sx + hx + cx * OUT_SCALE, sy + hy - 30)
                        else:
                            rx, ry = impact.get("release", (sx, sy))
                            dt = t - rel
                            vx, vy = pr["velocity"]
                            wx = rx + vx * OUT_SCALE * dt
                            wy = ry + (vy * dt + 0.5 * pr["gravity"] * dt * dt) * OUT_SCALE
                            water = pr["water_y"] * OUT_SCALE
                            if wy >= water and "t" not in impact:
                                impact.update(t=t, x=wx, y=water)
                            if "t" in impact:
                                ds = t - impact["t"]
                                wx, wy = impact["x"], water + 40 * ds
                            px, py, ang = wx - cx * OUT_SCALE, wy, pr["spin_dps"] * dt
                        if not ("t" in impact and t - impact["t"] > 0.5):
                            fade = 1.0 if "t" not in impact else max(0.0, 1 - (t - impact["t"]) / 0.5)
                            img = prop_img.rotate(-ang, expand=True, resample=Image.BICUBIC)
                            if fade < 1:
                                img.putalpha(img.getchannel("A").point(lambda v, f=fade: int(v * f)))
                            _paste_clipped(frame, img, int(px - img.width / 2), int(py - img.height / 2))
                        if "t" in impact:  # paper splash: droplets + rings
                            ds = t - impact["t"]
                            fx_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                            d = ImageDraw.Draw(fx_layer)
                            ix = impact["x"] - cx * OUT_SCALE
                            for k in range(3):
                                r = (ds - k * 0.18) * 260
                                if r > 0:
                                    a = int(max(0, 200 - r * 1.1))
                                    d.ellipse([ix - r, impact["y"] - r * 0.22, ix + r, impact["y"] + r * 0.22],
                                              outline=(226, 238, 246, a), width=6)
                            for (qx, qy, rr, light) in splash_particles(ds, impact["x"], impact["y"]):
                                qx -= cx * OUT_SCALE
                                col = (236, 244, 250, 255) if light else (150, 196, 224, 255)
                                d.ellipse([qx - rr - 3, qy - rr * 1.3 - 3, qx + rr + 3, qy + rr * 1.3 + 3],
                                          fill=(250, 248, 240, 255))
                                d.ellipse([qx - rr, qy - rr * 1.3, qx + rr, qy + rr * 1.3], fill=col)
                            frame.alpha_composite(fx_layer)
        # overlays
        if title_ov["in"] <= t < title_ov["out"]:
            u = min(1, (t - title_ov["in"]) / 0.4, (title_ov["out"] - t) / 0.4)
            y = int(lerp(-banner.height, 46, ease(max(0, u))))
            _paste_clipped(frame, banner, 60, y)
        cur = next((ln for ln in timings["lines"] if ln["start"] - 0.1 <= t < ln["end"] + 0.25), None)
        if cur and scene["overlays"].get("captions"):
            c = caps[cur["id"]]
            frame.alpha_composite(c, ((W - c.width) // 2, H - c.height - 40))
        z = scene["camera"].get("end_zoom")
        if z and t > z["from_t"] and not in_special:
            u = ease(min(1, (t - z["from_t"]) / (z["to_t"] - z["from_t"])))
            zoom = lerp(1, z["zoom"], u)
            fxp, fyp = z["focus"]
            cw, ch = W / zoom, H / zoom
            x0, y0 = (W - cw) * fxp, (H - ch) * fyp
            frame = frame.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
        frame = Image.composite(frame, dark, vignette)
        per_frame.append(time.perf_counter() - t0f)
        ff.stdin.write(frame.convert("RGB").tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg failed")
    t_frames = time.perf_counter() - t_start

    impact_t = impact.get("t") or sp_start
    mix = mix_audio(narr, sr, scene["duration_s"], impact_t)
    write_wav(work / "mix.wav", mix, sr)

    video_in = work / "video_only.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video_in), "-i", str(work / "mix.wav"),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-ac", "2", "-shortest", "-movflags", "+faststart", str(out_path)], check=True)
    total = time.perf_counter() - t_start
    stats = {"frames": nframes, "render_frames_s": round(t_frames, 2), "total_s": round(total, 2),
             "ms_per_frame_avg": round(1000 * sum(per_frame) / len(per_frame), 1),
             "char_poses_rendered": len(char_cache), "impact_t": round(impact_t, 3) if impact_t else None,
             "impact_stage": [round(impact["x"] / OUT_SCALE, 1), round(impact["y"] / OUT_SCALE, 1)] if "x" in impact else None,
             "special_used": bool(special),
             "rig_warnings": {k: r.warnings for k, r in inst_rigs.items()}}
    (work / ("render_stats_hybrid.json" if special else "render_stats.json")).write_text(json.dumps(stats, indent=1, ensure_ascii=False))
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("work")
    ap.add_argument("--out", default=None)
    ap.add_argument("--special", default=None)
    a = ap.parse_args()
    work = Path(a.work)
    out = Path(a.out) if a.out else work / "s0_B.mp4"
    print(json.dumps(render(Path(a.scene), work, out, Path(a.special) if a.special else None), indent=1,
                     ensure_ascii=False))
