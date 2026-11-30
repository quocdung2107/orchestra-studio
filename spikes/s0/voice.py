"""S0: English narration with Kokoro-82M (Apache-2.0), one WAV per sentence + timings.

Run inside a venv that has kokoro-onnx + soundfile:
  python voice.py scene.json <work> --model kokoro-v1.0.onnx --voices voices-v1.0.bin
Writes <work>/audio/narration.wav (24 kHz mono) and <work>/audio/timings.json.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("work")
    ap.add_argument("--model", required=True)
    ap.add_argument("--voices", required=True)
    a = ap.parse_args()

    scene = json.loads(Path(a.scene).read_text(encoding="utf-8"))
    nar = scene["narration"]
    out = Path(a.work) / "audio"
    out.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    k = Kokoro(a.model, a.voices)
    sr = 24000
    pieces, timings = [], []
    cursor = nar["start_s"]
    pieces.append(np.zeros(int(cursor * sr), dtype=np.float32))
    for i, line in enumerate(nar["lines"]):
        samples, sr = k.create(line["say"], voice=nar["voice"], speed=nar.get("speed", 1.0), lang="en-us")
        samples = np.asarray(samples, dtype=np.float32)
        loud = np.flatnonzero(np.abs(samples) > 0.01)  # trim the model's own leading/trailing silence
        if loud.size:
            pad = int(0.06 * sr)
            samples = samples[max(0, loud[0] - pad): loud[-1] + pad]
        dur = len(samples) / sr
        timings.append({"id": line["id"], "start": round(cursor, 3), "end": round(cursor + dur, 3),
                        "caption": line["caption"]})
        pieces.append(samples)
        cursor += dur
        if i < len(nar["lines"]) - 1:
            gap = nar.get("gap_s", 0.25)
            pieces.append(np.zeros(int(gap * sr), dtype=np.float32))
            cursor += gap
    wav = np.concatenate(pieces)
    sf.write(out / "narration.wav", wav, sr)
    (out / "timings.json").write_text(json.dumps({
        "sample_rate": sr, "voice": nar["voice"], "duration_s": round(len(wav) / sr, 3),
        "lines": timings, "tts_wall_s": round(time.perf_counter() - t0, 2),
        "engine": "kokoro-onnx v1.0 (Kokoro-82M)"}, indent=1))
    print(json.dumps(timings, indent=1), f"total {len(wav) / sr:.2f}s")


if __name__ == "__main__":
    main()
