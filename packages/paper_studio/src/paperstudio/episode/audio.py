"""Sound for an episode, all generated in code (no samples, no licences to track):

  * score: per-scene mood -> chord pads + plucked arpeggios + (some moods) low drums or a flute motif;
  * ambience: wind, fire, sea, made by shaping noise in the frequency domain;
  * effects: stamp thumps, paper whooshes on wipes and chapter cards, rustles, pin pops, a paper tear;
  * mix: narration on top, music and ambience ducked under the voice, loudness-normalised by FFmpeg.

Also writes EN and VI subtitles (.srt) from the timeline.
"""

from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000
A2 = 110.0

# chord roots/notes in semitones above A2; 4 s per chord unless the mood says otherwise
ALIASES = {"warm": "open", "bright": "discovery", "calm": "reflect", "grave": "night", "tense": "tension"}
MOODS = {
    "mystery": {"chords": [[0, 12, 15, 19], [-4, 8, 12, 15], [-7, 5, 8, 12], [-5, 7, 11, 14]], "bar": 5.0, "pluck": 0.9,
                "bright": 0.6},
    "theme": {"chords": [[0, 12, 15, 19], [-4, 8, 12, 15], [3, 10, 15, 19], [-2, 10, 14, 17]], "bar": 3.5, "pluck": 0.45,
              "flute": True, "bright": 1.0},
    "cold": {"chords": [[-7, 5, 8, 12], [-11, 1, 5, 8], [-14, -2, 5, 10], [-5, 7, 11, 16]], "bar": 5.0, "pluck": 1.2,
             "bright": 0.5},
    "open": {"chords": [[3, 10, 15, 19], [-2, 10, 14, 17], [0, 12, 15, 19], [-4, 8, 12, 15]], "bar": 4.0, "pluck": 0.5,
             "bright": 1.0},
    "night": {"chords": [[0, 12, 15, 19], [-5, 7, 10, 14], [-4, 8, 12, 15], [3, 10, 15, 19]], "bar": 6.0, "pluck": 1.5,
              "bright": 0.5},
    "journey": {"chords": [[-5, 7, 10, 14], [-9, 3, 7, 10], [-2, 10, 14, 17], [-7, 5, 9, 12]], "bar": 3.0, "pluck": 0.375,
                "drum": 0.75, "bright": 0.9},
    "discovery": {"chords": [[5, 12, 17, 21], [0, 12, 16, 19], [2, 14, 17, 21], [-2, 10, 14, 17]], "bar": 3.5, "pluck": 0.4,
                  "bright": 1.0},
    "tension": {"chords": [[-7, 5, 8, 12], [-7, 4, 8, 11], [-7, 5, 8, 12], [-8, 4, 7, 11]], "bar": 3.0, "pluck": 0.25,
                "drum": 1.5, "bright": 0.7},
    "reflect": {"chords": [[-4, 8, 12, 15], [3, 10, 15, 19], [-7, 5, 8, 12], [-2, 10, 14, 17]], "bar": 5.0, "pluck": 0.8,
                "bright": 0.8},
}
AMBIENCE = {"footprints": "wind", "map": None, "title": "wind", "steppe": "wind", "camp": "fire", "routes": "sea",
            "dig": "wind", "closing": "wind"}


def hz(semi: float) -> float:
    return A2 * 2 ** (semi / 12)


def shaped_noise(n: int, rng, lo: float, hi: float, tilt: float = 0.0) -> np.ndarray:
    """White noise band-limited to [lo, hi] Hz with a 1/f^tilt slope, made in one FFT (fast, vectorised)."""
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    gain = ((f >= lo) & (f <= hi)).astype(np.float64)
    edge = 0.15
    gain = np.where((f > lo * (1 - edge)) & (f < lo), (f - lo * (1 - edge)) / (lo * edge + 1e-9), gain)
    gain = gain / np.maximum(f, 20) ** tilt
    out = np.fft.irfft(spec * gain, n)
    return (out / (np.abs(out).max() + 1e-9)).astype(np.float32)


def env_adsr(n: int, a: float, r: float) -> np.ndarray:
    e = np.ones(n, np.float32)
    na, nr = min(n, int(a * SR)), min(n, int(r * SR))
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


# ------------------------------------------------------------------ score
def score(mood: str, dur: float, seed: int) -> np.ndarray:
    m = MOODS[ALIASES.get(mood, mood)] if ALIASES.get(mood, mood) in MOODS else MOODS["reflect"]
    n = int(dur * SR)
    out = np.zeros((n, 2), np.float32)
    rng = np.random.default_rng(seed)
    bar = m["bar"]
    t_all = np.arange(n) / SR
    k = 0
    t0 = 0.0
    while t0 < dur:
        ch = m["chords"][k % len(m["chords"])]
        i0, i1 = int(t0 * SR), min(n, int((t0 + bar + 1.5) * SR))  # pads overlap into the next chord
        tt = t_all[i0:i1] - t0
        e = env_adsr(i1 - i0, 1.2, 1.5)
        for j, s in enumerate(ch):
            f = hz(s + 12)
            for det, pan in ((-0.004, 0.3), (0.0, 0.5), (0.004, 0.7)):
                w = np.sin(2 * np.pi * f * (1 + det) * tt) + 0.18 * m["bright"] * np.sin(4 * np.pi * f * (1 + det) * tt)
                amp = 0.05 / (1 + j * 0.3)
                out[i0:i1, 0] += (w * e * amp * (1 - pan)).astype(np.float32)
                out[i0:i1, 1] += (w * e * amp * pan).astype(np.float32)
        # plucked arpeggio on chord tones (decaying partials ~ a soft harp / kalimba)
        step = m["pluck"]
        tp = t0
        idx = 0
        while tp < t0 + bar and tp < dur:
            s = ch[(idx * 2 + (idx // 4)) % len(ch)] + 24 + (12 if rng.random() < 0.15 else 0)
            f = hz(s)
            p0 = int(tp * SR)
            p1 = min(n, p0 + int(2.0 * SR))
            tt2 = np.arange(p1 - p0) / SR
            w = (np.sin(2 * np.pi * f * tt2) + 0.35 * np.sin(4 * np.pi * f * tt2) + 0.12 * np.sin(6 * np.pi * f * tt2))
            w *= np.exp(-tt2 * 3.2) * 0.055
            pan = 0.3 + 0.4 * rng.random()
            out[p0:p1, 0] += (w * (1 - pan)).astype(np.float32)
            out[p0:p1, 1] += (w * pan).astype(np.float32)
            tp += step
            idx += 1
        if m.get("drum"):
            td = t0
            while td < t0 + bar and td < dur:
                p0 = int(td * SR)
                p1 = min(n, p0 + int(0.6 * SR))
                tt3 = np.arange(p1 - p0) / SR
                f = 70 * np.exp(-tt3 * 6) + 45
                w = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt3 * 7) * 0.22
                out[p0:p1] += w[:, None].astype(np.float32)
                td += m["drum"]
        if m.get("flute") and k % 2 == 0:
            motif = [ch[1] + 24, ch[2] + 24, ch[3] + 24, ch[2] + 24]
            for q, s in enumerate(motif):
                p0 = int((t0 + q * bar / 4) * SR)
                p1 = min(n, p0 + int(bar / 4 * SR * 1.1))
                if p0 >= n:
                    break
                tt4 = np.arange(p1 - p0) / SR
                f = hz(s) * (1 + 0.006 * np.sin(2 * np.pi * 5 * tt4))
                w = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_adsr(p1 - p0, 0.12, 0.3) * 0.05
                out[p0:p1] += w[:, None].astype(np.float32)
        t0 += bar
        k += 1
    return out


# ------------------------------------------------------------------ ambience + effects
def ambience(kind: str | None, dur: float, seed: int) -> np.ndarray:
    n = int(dur * SR)
    if not kind:
        return np.zeros((n, 2), np.float32)
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    if kind == "wind":
        a = shaped_noise(n, rng, 80, 1200, 0.9)
        b = shaped_noise(n, rng, 80, 1200, 0.9)
        lfo = 0.55 + 0.45 * np.sin(2 * np.pi * 0.07 * t + rng.random() * 6) * np.sin(2 * np.pi * 0.031 * t)
        return (np.stack([a, b], 1) * lfo[:, None] * 0.12).astype(np.float32)
    if kind == "sea":
        a = shaped_noise(n, rng, 100, 3000, 0.6)
        b = shaped_noise(n, rng, 100, 3000, 0.6)
        swell = (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t)) ** 2.5
        return (np.stack([a, b], 1) * (0.2 + 0.8 * swell)[:, None] * 0.16).astype(np.float32)
    if kind == "fire":
        base = shaped_noise(n, rng, 60, 600, 1.0) * 0.08
        cr = np.zeros(n, np.float32)
        hits = rng.integers(0, n, int(dur * 9))
        click = shaped_noise(int(0.02 * SR), rng, 1500, 9000) * np.exp(-np.arange(int(0.02 * SR)) / 150)
        for h in hits:
            e = min(n, h + click.size)
            cr[h:e] += click[: e - h] * rng.uniform(0.1, 0.5)
        return np.stack([base + cr * 0.6, base + cr * 0.4], 1).astype(np.float32)
    return np.zeros((n, 2), np.float32)


def fx(kind: str, rng) -> np.ndarray:
    if kind == "stamp":
        n = int(0.5 * SR)
        tt = np.arange(n) / SR
        f = 90 * np.exp(-tt * 9) + 40
        w = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9) * 0.55
        w[: int(0.012 * SR)] += shaped_noise(int(0.012 * SR), rng, 800, 6000) * 0.4
        return w.astype(np.float32)
    if kind == "whoosh":
        n = int(0.7 * SR)
        e = np.sin(np.linspace(0, np.pi, n)) ** 2
        return (shaped_noise(n, rng, 300, 4000, 0.5) * e * 0.22).astype(np.float32)
    if kind == "rustle":
        n = int(0.35 * SR)
        e = np.exp(-np.linspace(0, 6, n)) * (0.6 + 0.4 * np.sign(np.sin(np.linspace(0, 60, n))))
        return (shaped_noise(n, rng, 2000, 9000) * e * 0.12).astype(np.float32)
    if kind == "pop":
        n = int(0.18 * SR)
        tt = np.arange(n) / SR
        return (np.sin(2 * np.pi * 820 * tt * (1 - tt * 2)) * np.exp(-tt * 30) * 0.25).astype(np.float32)
    if kind == "tear":
        n = int(0.9 * SR)
        w = shaped_noise(n, rng, 1200, 8000) * 0.25
        gate = (np.sin(np.linspace(0, 140, n)) > 0.2) * np.linspace(1, 0.3, n)
        return (w * gate).astype(np.float32)
    if kind == "chime":
        n = int(2.5 * SR)
        tt = np.arange(n) / SR
        w = sum(np.sin(2 * np.pi * f * tt) / (i + 1) for i, f in enumerate((880, 1320, 1760)))
        return (w * np.exp(-tt * 2.2) * 0.08).astype(np.float32)
    raise ValueError(kind)


def events(script: dict, tl: dict) -> list[tuple[float, str]]:
    """Sound effects synced with the picture (same timing rules as scenes.Scene.frame)."""
    ev = []
    scenes = tl["scenes"]
    for i, (sc, st) in enumerate(zip(script["scenes"], scenes, strict=True)):
        by = {ln["id"]: ln["start"] for ln in st["lines"]}
        if sc.get("chapter_en"):
            ev.append((st["start"] + 0.5, "whoosh"))
        if i < len(scenes) - 1:
            ev.append((st["end"] - 0.45, "whoosh"))
        if sc["kind"] == "title":
            ev.append((st["start"] + 0.6, "chime"))
        for k in sc.get("kinetic", []):
            t = by[k["line"]] + 0.15
            ev.append((t + 0.3, "stamp") if k["style"] == "stamp" else (t, "rustle"))
        for c in sc.get("cards", []):
            ev.append((by[c["line"]], "pop"))
        if sc["kind"] == "evidence":
            ev.append((st["lines"][5]["start"], "tear"))
            ev.append((st["lines"][4]["start"] + 1.8, "stamp"))
    return sorted(ev)


# ------------------------------------------------------------------ mix
def _read_wav(p: Path) -> np.ndarray:
    with wave.open(str(p), "rb") as w:  # narration is 16-bit PCM
        sr, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        n = int(len(x) * SR / sr)
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    return x


def _smooth_env(x: np.ndarray, win_s: float) -> np.ndarray:
    k = int(win_s * SR)
    c = np.cumsum(np.concatenate([[0.0], np.abs(x).astype(np.float64)]))
    m = (c[k:] - c[:-k]) / k
    pad = np.full(k - 1, m[-1] if m.size else 0.0)
    return np.concatenate([m, pad]).astype(np.float32)


def build_mix(script: dict, tl: dict, work: Path, start: float, end: float) -> Path:
    n = int((end - start) * SR) + SR
    voice = np.zeros(n, np.float32)
    for st in tl["scenes"]:
        for ln in st["lines"]:
            x = _read_wav(work / "voice" / f"{ln['id']}.wav")
            i = int((ln["start"] - start) * SR)
            if 0 <= i < n:
                e = min(n, i + x.size)
                voice[i:e] += x[: e - i]
    music = np.zeros((n, 2), np.float32)
    amb = np.zeros((n, 2), np.float32)
    for k, (sc, st) in enumerate(zip(script["scenes"], tl["scenes"], strict=True)):
        if st["end"] <= start or st["start"] >= end:
            continue
        a = max(st["start"], start) - start
        dur = min(st["end"], end) - start - a + 1.5
        seg = score(sc.get("music", "reflect"), dur, 500 + k)
        seg_amb = ambience(AMBIENCE.get(sc["kind"]), dur, 900 + k)
        e = env_adsr(len(seg), 1.5, 1.5)[:, None]
        i0 = int(a * SR)
        i1 = min(n, i0 + len(seg))
        music[i0:i1] += (seg * e)[: i1 - i0]
        amb[i0:i1] += (seg_amb * e)[: i1 - i0]
    # duck music + ambience under the voice
    env = _smooth_env(voice, 0.35)
    talk = np.clip(env / 0.02, 0, 1)
    talk = _smooth_env(talk, 0.5)
    duck = (1.0 - 0.55 * talk)[:, None]
    rng = np.random.default_rng(7)
    sfx = np.zeros((n, 2), np.float32)
    for t, kind in events(script, tl):
        i = int((t - start) * SR)
        if 0 <= i < n:
            w = fx(kind, rng)
            e = min(n, i + w.size)
            sfx[i:e] += w[: e - i, None]
    mix = voice[:, None] * 1.0 + music * 0.9 * duck + amb * duck + sfx
    mix /= max(1.0, float(np.abs(mix).max()) / 0.95)
    raw = work / "mix_raw.wav"
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
    out = work / "mix.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", str(SR), str(out)], check=True)
    return out


def _ts(s: float) -> str:
    ms = round(s * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"


def write_srt(tl: dict, work: Path, start: float = 0.0) -> list[Path]:
    outs = []
    for lang in ("en", "vi"):
        rows = []
        k = 1
        for st in tl["scenes"]:
            for ln in st["lines"]:
                rows.append(f"{k}\n{_ts(ln['start'] - start)} --> {_ts(ln['end'] - start + 0.2)}\n{ln[lang]}\n")
                k += 1
        p = work / f"subtitles.{lang}.srt"
        p.write_text("\n".join(rows), encoding="utf-8")
        outs.append(p)
    return outs


if __name__ == "__main__":
    import sys

    ep, wk = Path(sys.argv[1]), Path(sys.argv[2])
    s = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    tl_ = json.loads((wk / "timeline.json").read_text(encoding="utf-8"))
    print(build_mix(s, tl_, wk, 0.0, tl_["duration_s"]))
