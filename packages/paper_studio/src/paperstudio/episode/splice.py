"""Swap the closing scene of a finished episode for a re-rendered one, without re-rendering the rest.

  python -m paperstudio.narrate episodes/<ep>/script.json <work> ...           # full timeline (voice cache)
  python -m paperstudio.episode.render episodes/<ep> <work> <work>/closing.mp4 --only <last scene> ...
  python -m paperstudio.episode.splice episodes/<ep> <work> <old.mp4> <new.mp4>

Checks that every line before the closing scene starts at the same time in the old video and the new timeline
(edits elsewhere need a full render), joins old[0:T] + closing clip, re-encodes once, and rebuilds both subtitle
tracks from the full timeline (the clip's own tracks hold every line, at negative offsets).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from ..publish.youtube import cue_starts
from .audio import _ts

TOL_S = 0.06


def full_srt(tl: dict, lang: str) -> str:  # same timing rule as audio.write_srt with start=0
    lines = [ln for sc in tl["scenes"] for ln in sc["lines"]]
    return "\n".join(f"{k}\n{_ts(ln['start'])} --> {_ts(ln['end'] + 0.2)}\n{ln[lang]}\n" for k, ln in enumerate(lines, 1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("work")
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--clip", default=None, help="default <work>/closing.mp4")
    a = ap.parse_args()
    work = Path(a.work)
    tl = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
    clip = Path(a.clip) if a.clip else work / "closing.mp4"
    t_cut = tl["scenes"][-1]["start"]
    before = [ln for sc in tl["scenes"][:-1] for ln in sc["lines"]]
    with tempfile.TemporaryDirectory() as d:
        old_srt = Path(d) / "old.srt"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.old, "-map", "0:s:0", str(old_srt)], check=True)
        old = cue_starts(old_srt.read_text(encoding="utf-8"))
        drift = max(abs(o - ln["start"]) for o, ln in zip(old, before, strict=False))
        if len(old) < len(before) or drift > TOL_S:
            raise SystemExit(f"timeline differs before the closing scene (drift {drift:.3f}s): render the whole episode")
        subs = []
        for lang in ("en", "vi"):
            p = Path(d) / f"{lang}.srt"
            p.write_text(full_srt(tl, lang), encoding="utf-8")
            subs.append(p)
        fc = (f"[0:v]trim=0:{t_cut:.4f},setpts=PTS-STARTPTS[v0];[1:v]setpts=PTS-STARTPTS[v1];"
              f"[0:a]atrim=0:{t_cut:.4f},asetpts=PTS-STARTPTS,afade=t=out:st={t_cut - 0.08:.4f}:d=0.08[a0];"
              "[1:a]asetpts=PTS-STARTPTS,afade=t=in:d=0.08[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.old, "-i", str(clip), "-i", str(subs[0]), "-i", str(subs[1]),
                        "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-map", "2:s", "-map", "3:s",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-c:s", "mov_text",
                        "-metadata:s:s:0", "language=eng", "-metadata:s:s:1", "language=vie", "-movflags", "+faststart",
                        a.new], check=True)
    print(f"cut at {t_cut:.3f}s (drift {drift:.3f}s) -> {a.new}")


if __name__ == "__main__":
    main()
