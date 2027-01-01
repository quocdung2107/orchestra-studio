"""Check a finished episode file against its timeline: format, length, loudness, silence, black picture, subtitles.

  python -m paperstudio.produce.qa <video.mp4> <work_dir>      prints JSON; exit code 1 if a check fails

Same idea as the app's render QA (ADR-0032), with the numbers this pipeline really produces: 1920x1080, 24 fps,
-16 LUFS, two soft subtitle tracks. It proves the file is sound, not that the pictures are good: look at the
contact sheet for that.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from ..episode import kit

LUFS = (-18.0, -14.0)  # loudnorm aims at -16
PEAK_DB = -0.5
BLACK_S = 1.5
SILENCE_S = 12.0  # the score never stops, so this long means a broken mix


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)


def evaluate(probe: dict, log: str, timeline: dict, cues: dict[str, int], fps: int = kit.FPS) -> list[dict]:
    """Pure part: ffprobe JSON + ffmpeg filter log -> list of checks."""
    out: list[dict] = []

    def add(cid: str, ok: bool, detail: str) -> None:
        out.append({"id": cid, "ok": bool(ok), "detail": detail})

    by = {k: [s for s in probe.get("streams", []) if s.get("codec_type") == k] for k in ("video", "audio", "subtitle")}
    v, a = (by["video"] or [{}])[0], (by["audio"] or [{}])[0]
    dur, want = float(probe.get("format", {}).get("duration", 0)), timeline["duration_s"]
    num, _, den = v.get("avg_frame_rate", "0/1").partition("/")
    rate = float(num) / float(den or 1) if float(den or 1) else 0.0
    add("video", (v.get("codec_name"), v.get("pix_fmt")) == ("h264", "yuv420p"), f"{v.get('codec_name')} {v.get('pix_fmt')}")
    add("size", (v.get("width"), v.get("height")) == (kit.W, kit.H), f"{v.get('width')}x{v.get('height')}")
    add("fps", abs(rate - fps) < 0.05, f"{rate:.2f}, want {fps}")
    add("audio", a.get("codec_name") == "aac" and a.get("channels") == 2, f"{a.get('codec_name')} {a.get('channels')} channels")
    add("duration", abs(dur - want) <= 1.5, f"file {dur:.1f}s, timeline {want:.1f}s")
    m = re.findall(r"I:\s*(-?[\d.]+|-inf) LUFS", log)
    lufs = float(m[-1]) if m else float("-inf")
    add("loudness", LUFS[0] <= lufs <= LUFS[1], f"{lufs} LUFS, want {LUFS[0]} to {LUFS[1]}")
    m = re.findall(r"Peak:\s*(-?[\d.]+|-inf) dBFS", log)
    peak = float(m[-1]) if m else 0.0
    add("peak", peak <= PEAK_DB, f"{peak} dBFS")
    black = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)
    add("no-black", not black, ", ".join(f"{float(x):.1f}-{float(y):.1f}s" for x, y in black) or "none")
    silent = re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log)
    add("no-silence", not silent, ", ".join(f"{float(d):.0f}s before {float(e):.0f}s" for e, d in silent) or "none")
    lines = sum(len(sc["lines"]) for sc in timeline["scenes"])
    langs = [s.get("tags", {}).get("language") for s in by["subtitle"]]
    add("subtitles", langs == ["eng", "vie"] and all(n == lines for n in cues.values()),
        f"tracks {langs}, cues {cues}, script lines {lines}")
    return out


def run_qa(video: Path, work: Path) -> dict:
    timeline = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
    r = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(video)])
    if r.returncode:
        return {"passed": False, "checks": [{"id": "readable", "ok": False, "detail": r.stderr.strip()[:200]}]}
    graph = (f"[0:v]scale=320:-2,blackdetect=d={BLACK_S}:pix_th=0.06[v];"
             f"[0:a]ebur128=peak=sample,silencedetect=n=-55dB:d={SILENCE_S}[a]")
    f = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-f", "null", "-"])
    cues = {lang: (work / f"subtitles.{lang}.srt").read_text(encoding="utf-8").count(" --> ") for lang in ("en", "vi")}
    checks = evaluate(json.loads(r.stdout), f.stderr, timeline, cues)
    checks.append({"id": "decodes", "ok": f.returncode == 0, "detail": "whole file read" if f.returncode == 0 else f.stderr[-200:]})
    return {"passed": all(c["ok"] for c in checks), "checks": checks}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("video", type=Path)
    ap.add_argument("work", type=Path)
    a = ap.parse_args()
    res = run_qa(a.video, a.work)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
