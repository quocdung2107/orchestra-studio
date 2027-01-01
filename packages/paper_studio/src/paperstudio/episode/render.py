"""Render a whole episode: scenes in parallel chunks -> FFmpeg, then mux narration + score + effects.

  python -m paperstudio.episode.render <episode_dir> <work_dir> <out.mp4> --chars <dir> --geo <ne_50m_land.geojson>
         [--stills 3] [--only S05] [--workers 4] [--fps 24]

<work_dir> must hold timeline.json and voice/*.wav from `paperstudio.narrate`.
Scenes are cut once in the parent; workers are forked, so they share the cut paper (copy-on-write).
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import subprocess
import time
from pathlib import Path

from ..style import load
from . import kit
from .scenes import SCENES, Ctx
from .templates import TEMPLATES

_STATE: dict = {}


def needs_ice_age(script: dict) -> bool:
    """Only the First Americans scene kinds, or a map insert that asks for ice, use the Ice Age map layers."""
    return any(sc["kind"] in SCENES and sc["kind"] not in TEMPLATES for sc in script["scenes"]) or any(
        ins.get("ice") or ins.get("beringia") for sc in script["scenes"] for ins in sc.get("inserts", []))


def build(ep: Path, work: Path, chars: Path, geo: Path, only: set[str] | None = None):
    script = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    tl = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
    ctx = Ctx(load(), chars, geo, map_details=script.get("map_details", False), ice_age=needs_ice_age(script))
    scenes = []
    for sc, st in zip(script["scenes"], tl["scenes"], strict=True):
        if only and sc["id"] not in only:
            continue
        t0 = time.perf_counter()
        sc = dict(sc, subtitle_en=script.get("subtitle_en"))
        scenes.append({**SCENES, **TEMPLATES}[sc["kind"]](ctx, sc, st))
        print(f"setup {sc['id']} {sc['kind']}: {time.perf_counter() - t0:.1f}s", flush=True)
    return script, tl, scenes


def safe_frame_report(scenes, step: float = 0.1) -> list[str]:
    """Every sampled moment where the camera would crop a registered keep box (chart, gauge, board text)."""
    bad = []
    for s in scenes:
        n = int(s.dur / step)
        for k in range(n + 1):
            t = k * step
            v = s.camera.violations(t, s.track(t))
            if v:
                bad.append(f"{s.sc['id']} t={s.start + t:7.2f}s crops {v[0]}")
    return bad


def _chunk_frames(path: str) -> int:
    if not Path(path).exists():
        return -1
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True, check=False)
    try:
        return int(r.stdout.strip())
    except ValueError:
        return -1


def _render_chunk(args) -> tuple[str, int, float]:
    _idx, f0, f1, out, fps = args
    scenes = _STATE["scenes"]
    n = len(scenes)
    t_start = time.perf_counter()
    if _chunk_frames(out) == f1 - f0:  # resume: chunk already complete
        return out, f1 - f0, max(time.perf_counter() - t_start, 1e-3)
    proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                             f"{kit.W}x{kit.H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                             "-crf", "20", "-pix_fmt", "yuv420p", "-threads", "1", out], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        t = f / fps
        si = next(i for i, s in enumerate(scenes) if s.start <= t < s.end or i == n - 1)
        s = scenes[si]
        fr = s.frame(t - s.start, first=si == 0, last=si == n - 1)
        proc.stdin.write(fr.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    return out, f1 - f0, time.perf_counter() - t_start


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("work")
    ap.add_argument("out")
    ap.add_argument("--chars", required=True)
    ap.add_argument("--geo", required=True)
    ap.add_argument("--stills", type=int, default=0, help="only write N stills per scene to <work>/stills")
    ap.add_argument("--only", default=None, help="comma-separated scene ids")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--fps", type=int, default=kit.FPS)
    ap.add_argument("--reuse-video", action="store_true", help="skip frames if <work>/video_silent.mp4 exists (redo audio + mux)")
    ap.add_argument("--allow-crop", action="store_true", help="render even if safe-frame QA fails")
    ap.add_argument("--chunk-s", type=float, default=20.0)
    a = ap.parse_args()
    ep, work = Path(a.episode), Path(a.work)
    t_all = time.perf_counter()
    only = set(a.only.split(",")) if a.only else None
    script, tl, scenes = build(ep, work, Path(a.chars), Path(a.geo), only)
    from .kinetic import _wipe_sheet
    _wipe_sheet(scenes[0].style.id, 77, scenes[0].style)  # cut once before forking
    t_setup = time.perf_counter() - t_all
    bad = safe_frame_report(scenes)
    if bad:
        print("SAFE-FRAME QA FAILED:\n  " + "\n  ".join(bad[:20]), flush=True)
        if not a.allow_crop:
            raise SystemExit(2)
    else:
        print("safe-frame QA: ok", flush=True)
    if a.stills:
        sd = work / "stills"
        sd.mkdir(exist_ok=True)
        for s in scenes:
            for k in range(a.stills):
                t = s.dur * (k + 0.5) / a.stills
                s.frame(t, False, False).convert("RGB").save(sd / f"{s.sc['id']}_{k}.jpg", quality=85)
        print("stills in", sd)
        return
    start, end = scenes[0].start, scenes[-1].end
    f0, f1 = int(start * a.fps), int(end * a.fps)
    silent = work / "video_silent.mp4"
    t_render = 0.0
    if a.reuse_video and silent.exists():
        print("reusing", silent, flush=True)
    else:
        _STATE["scenes"] = scenes
        step = int(a.chunk_s * a.fps)
        chunks_dir = work / "chunks"
        chunks_dir.mkdir(exist_ok=True)
        jobs = [(i, f, min(f + step, f1), str(chunks_dir / f"c{i:04d}.mp4"), a.fps)
                for i, f in enumerate(range(f0, f1, step))]
        t_r = time.perf_counter()
        with mp.get_context("fork").Pool(a.workers) as pool:
            done = 0
            for out, n, dt in pool.imap(_render_chunk, jobs):
                done += n
                print(f"{Path(out).name}: {n} frames in {dt:.1f}s ({n / dt:.1f} fps) · {done}/{f1 - f0}", flush=True)
        t_render = time.perf_counter() - t_r
        lst = chunks_dir / "list.txt"
        lst.write_text("".join(f"file '{j[3]}'\n" for j in jobs))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                        str(silent)], check=True)
    from . import audio
    t_a = time.perf_counter()
    mix = audio.build_mix(script, tl, work, start, end)
    t_audio = time.perf_counter() - t_a
    subs = audio.write_srt(tl, work, start)
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-i", str(silent), "-i", str(mix)]
    for s in subs:
        cmd += ["-i", str(s)]
    cmd += ["-map", "0:v", "-map", "1:a"]
    for i in range(len(subs)):
        cmd += ["-map", f"{i + 2}:s"]
    cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-c:s", "mov_text",
            "-metadata:s:s:0", "language=eng", "-metadata:s:s:1", "language=vie", "-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True)
    stats = {"frames": f1 - f0, "fps": a.fps, "duration_s": round(end - start, 2), "workers": a.workers,
             "setup_s": round(t_setup, 1), "render_s": round(t_render, 1), "audio_s": round(t_audio, 1),
             "total_s": round(time.perf_counter() - t_all, 1)}
    (work / "render_stats.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
