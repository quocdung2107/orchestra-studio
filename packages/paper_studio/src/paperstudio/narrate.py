"""Narration for an episode script: one clip per line, paced by the line's mood, plus a timeline.

The engine is pluggable: `kokoro` (Kokoro-82M via kokoro-onnx, Apache-2.0, CPU) is the default. Each
mood in the script sets speed and the pause after a line, which is where most of the "acting" comes
from with Kokoro (it has no emotion control). An engine with emotion control (e.g. Chatterbox, MIT)
can be added behind the same `synthesize(text, mood) -> (samples, sr)` interface.

  python -m paperstudio.narrate <script.json> <work_dir> --model kokoro-v1.0.onnx --voices voices-v1.0.bin

Writes <work>/voice/<line>.wav and <work>/timeline.json (scene and line times in seconds).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import ClassVar

import numpy as np

SR = 24000
SCENE_LEAD_S = 1.8  # music-only breath at the start of each scene
TITLE_HOLD_S = 3.0  # extra hold on the title card
CHAPTER_HOLD_S = 2.5  # time to read a chapter card before the voice starts
END_HOLD_S = 7.0  # end card


def trim(samples: np.ndarray, sr: int, thresh: float = 0.01, pad_s: float = 0.05) -> np.ndarray:
    loud = np.flatnonzero(np.abs(samples) > thresh)
    if not loud.size:
        return samples
    pad = int(pad_s * sr)
    return samples[max(0, loud[0] - pad): loud[-1] + pad]


class KokoroEngine:
    name = "kokoro-onnx (Kokoro-82M v1.0)"

    def __init__(self, model: str, voices: str, voice: str, lang: str):
        import onnxruntime as ort
        from kokoro_onnx import Kokoro

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = os.cpu_count() or 1  # some hosts default to one thread
        self.k = Kokoro.from_session(ort.InferenceSession(model, opts, providers=["CPUExecutionProvider"]), voices)
        self.voice, self.lang = voice, lang

    def synthesize(self, text: str, speed: float) -> tuple[np.ndarray, int]:
        samples, sr = self.k.create(text, voice=self.voice, speed=speed, lang=self.lang)
        return np.asarray(samples, dtype=np.float32), sr


class ChatterboxEngine:
    """Chatterbox (Resemble AI, MIT) on CPU: emotion via `exaggeration` / `cfg_weight` per mood.

    Measured 2026-12-23 on 4 CPU cores: ~5x slower than real time. Long inputs get cut short, so each
    sentence is a separate call. Output carries Resemble's inaudible Perth watermark.
    """

    name = "chatterbox (ResembleAI/chatterbox, 0.5B)"
    EXAG: ClassVar[dict[str, float]] = {"hushed": 0.35, "wonder": 0.7, "calm": 0.45, "warm": 0.6, "tense": 0.75, "grave": 0.4, "bright": 0.8}
    CFG: ClassVar[dict[str, float]] = {"hushed": 0.5, "wonder": 0.35, "calm": 0.5, "warm": 0.4, "tense": 0.3, "grave": 0.5, "bright": 0.3}

    def __init__(self, voice: str | None = None):
        import torch
        from chatterbox.tts import ChatterboxTTS

        self.torch = torch
        self.m = ChatterboxTTS.from_pretrained(device="cpu")
        self.voice = voice or "default"
        self.ref = voice if voice and Path(voice).exists() else None  # optional reference clip for the voice

    def synthesize(self, text: str, speed: float, mood: str = "calm") -> tuple[np.ndarray, int]:
        parts = [p for p in re.split(r"(?<=[.?!])\s+", text) if p]
        gap = np.zeros(int(0.28 * self.m.sr), np.float32)
        out = []
        for p in parts:
            w = self.m.generate(p, exaggeration=self.EXAG.get(mood, 0.5), cfg_weight=self.CFG.get(mood, 0.5),
                                audio_prompt_path=self.ref)
            out += [w.squeeze(0).numpy().astype(np.float32), gap]
        return np.concatenate(out[:-1]), self.m.sr


def build_timeline(script: dict, durations: dict[str, float]) -> dict:
    """Place every line on one clock. Pure function, so pacing rules are testable without a TTS engine."""
    moods = script["moods"]
    t = 0.0
    scenes = []
    for sc in script["scenes"]:
        start = t
        t += SCENE_LEAD_S + (TITLE_HOLD_S if sc["kind"] == "title" else 0.0) + (CHAPTER_HOLD_S if sc.get("chapter_en") else 0.0)
        lines = []
        for ln in sc["lines"]:
            d = durations[ln["id"]]
            lines.append({"id": ln["id"], "start": round(t, 3), "end": round(t + d, 3), "mood": ln["mood"],
                          "en": ln["en"], "vi": ln["vi"]})
            t += d + moods[ln["mood"]]["pause"]
        t += {"title": TITLE_HOLD_S, "closing": END_HOLD_S}.get(sc["kind"], 0.6)
        scenes.append({"id": sc["id"], "kind": sc["kind"], "start": round(start, 3), "end": round(t, 3), "lines": lines})
    return {"duration_s": round(t, 3), "scenes": scenes}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("work")
    ap.add_argument("--model", help="Kokoro .onnx (kokoro engine)")
    ap.add_argument("--voices", help="Kokoro voices .bin (kokoro engine)")
    ap.add_argument("--voice", default=None)
    ap.add_argument("--engine", choices=["kokoro", "chatterbox"], default=None)
    a = ap.parse_args()

    script = json.loads(Path(a.script).read_text(encoding="utf-8"))
    vcfg = script["voice"]
    out = Path(a.work) / "voice"
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(a.work) / "voice_cache"
    cache.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    engine = a.engine or vcfg.get("engine", "kokoro")
    if engine == "chatterbox":
        eng = ChatterboxEngine(a.voice)
    else:
        eng = KokoroEngine(a.model, a.voices, a.voice or vcfg["voice"], vcfg.get("lang", "en-us"))
    import soundfile as sf

    durations: dict[str, float] = {}
    for sc in script["scenes"]:
        for ln in sc["lines"]:
            speed = script["moods"][ln["mood"]]["speed"]
            key = hashlib.sha1(f"{eng.name}|{eng.voice}|{speed}|{ln['en']}".encode()).hexdigest()[:16]
            cached = cache / f"{key}.wav"
            if cached.exists():  # same text, voice and speed: reuse (edits re-synthesize only changed lines)
                samples, sr = sf.read(cached, dtype="float32")
            else:
                samples, sr = (eng.synthesize(ln["en"], speed, ln["mood"]) if isinstance(eng, ChatterboxEngine)
                               else eng.synthesize(ln["en"], speed))
                samples = trim(samples, sr)
                sf.write(cached, samples, sr)
            sf.write(out / f"{ln['id']}.wav", samples, sr)
            durations[ln["id"]] = len(samples) / sr
            print(ln["id"], f"{durations[ln['id']]:.2f}s", flush=True)
    tl = build_timeline(script, durations)
    tl.update({"engine": eng.name, "voice": eng.voice, "sample_rate": SR, "tts_wall_s": round(time.perf_counter() - t0, 1),
               "words": sum(len(ln["en"].split()) for sc in script["scenes"] for ln in sc["lines"])})
    (Path(a.work) / "timeline.json").write_text(json.dumps(tl, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"total {tl['duration_s'] / 60:.2f} min, tts {tl['tts_wall_s']}s, words {tl['words']}")


if __name__ == "__main__":
    main()
