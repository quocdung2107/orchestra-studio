"""YouTube upload pack for one finished episode: title, description with chapters and sources, tags,
Vietnamese localisation, and a checklist for YouTube Studio.

  python -m paperstudio.publish.youtube <episode_dir> <subtitles.en.srt> <out_dir> [--channel NAME]

Chapter times come from the final video's English subtitles: cue N is script line N, and a chapter card
starts SCENE_LEAD_S + CHAPTER_HOLD_S before its scene's first line (see paperstudio.narrate). The SRT can be
pulled from the MP4: ffmpeg -i ep.mp4 -map 0:s:0 en.srt (and -map 0:s:1 for Vietnamese).
"""

from __future__ import annotations

import argparse
import json
import re
from itertools import pairwise
from pathlib import Path

from ..narrate import CHAPTER_HOLD_S, SCENE_LEAD_S

LIMITS = {"title": 100, "description": 5000, "tags": 500}
CUE = re.compile(r"(\d\d):(\d\d):(\d\d),(\d{3}) -->")


def cue_starts(srt: str) -> list[float]:
    return [int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in CUE.findall(srt)]


def stamp(t: float) -> str:
    t = int(t)
    h, m, s = t // 3600, t // 60 % 60, t % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def chapters(script: dict, starts: list[float], lang: str = "en") -> list[tuple[float, str]]:
    lines = [ln for sc in script["scenes"] for ln in sc.get("lines", [])]
    if len(starts) != len(lines):
        raise SystemExit(f"subtitle cues ({len(starts)}) != script lines ({len(lines)}): wrong SRT or script version")
    out, i = [(0.0, "Intro" if lang == "en" else "Mở đầu")], 0
    for sc in script["scenes"]:
        n = len(sc.get("lines", []))
        name = sc.get(f"chapter_{lang}")
        if name and n:
            out.append((max(0.0, starts[i] - SCENE_LEAD_S - CHAPTER_HOLD_S), re.sub(r"^\d+\.\s*", "", name)))
        i += n
    for (a, _), (b, title) in pairwise(out):
        if b - a < 10:
            raise SystemExit(f"chapter '{title}' starts {b - a:.1f}s after the previous one; YouTube needs >= 10s")
    if len(out) < 3:
        raise SystemExit("YouTube needs at least 3 chapters")
    return out


TEXT = {
    "en": {"chapters": "CHAPTERS", "sources": "SOURCES", "lead": "Main source", "about": "ABOUT THIS VIDEO",
           "made": "Paper-cutout animation by {channel}. Narration is a synthetic (text-to-speech) voice. Music and "
                   "sound effects were made for the channel. Maps use Natural Earth data (public domain).",
           "fix": "Spotted a mistake? Tell us in the comments, with a source, and we'll pin the correction."},
    "vi": {"chapters": "CHƯƠNG", "sources": "NGUỒN", "lead": "Nguồn chính", "about": "VỀ VIDEO NÀY",
           "made": "Hoạt hình cắt giấy của {channel}. Lời dẫn là giọng đọc tổng hợp (text-to-speech). Nhạc và hiệu ứng "
                   "âm thanh làm riêng cho kênh. Bản đồ dùng dữ liệu Natural Earth (phạm vi công cộng).",
           "fix": "Thấy chỗ sai? Hãy bình luận kèm nguồn, chúng tôi sẽ ghim đính chính."},
}


def description(meta: dict, chaps: list[tuple[float, str]], channel: str, lang: str, note: str) -> str:
    t = TEXT[lang]
    hook = meta["hook"] if lang == "en" else meta["hook_vi"]
    parts = ["\n\n".join(hook), t["chapters"] + "\n" + "\n".join(f"{stamp(a)} {name}" for a, name in chaps)]
    src = meta["sources"]
    lines = [f"{t['lead']}: {src[0]['label']}: {src[0]['url']}"] + [f"{s['label']}: {s['url']}" for s in src[1:]]
    parts.append(t["sources"] + "\n" + "\n".join(lines))
    parts.append(t["about"] + "\n" + note + "\n" + t["made"].format(channel=channel) + "\n" + t["fix"])
    parts.append(" ".join(meta["hashtags"]))
    text = "\n\n".join(parts)
    if "<" in text or ">" in text:
        raise SystemExit("YouTube rejects < and > in descriptions")
    if len(text) > LIMITS["description"]:
        raise SystemExit(f"description is {len(text)} chars (> {LIMITS['description']})")
    return text


def build(episode: Path, srt_en: Path, out: Path, channel: str) -> dict:
    meta = json.loads((episode / "youtube.json").read_text(encoding="utf-8"))
    script = json.loads((episode / "script.json").read_text(encoding="utf-8"))
    starts = cue_starts(srt_en.read_text(encoding="utf-8"))
    ch_en, ch_vi = chapters(script, starts, "en"), chapters(script, starts, "vi")
    tags = ", ".join(meta["tags"])
    for key, val in (("title", meta["title"]), ("title", meta["title_vi"]), ("tags", tags)):
        if len(val) > LIMITS[key]:
            raise SystemExit(f"{key} too long: {len(val)} > {LIMITS[key]}")
    pack = {
        "title_en": meta["title"], "title_vi": meta["title_vi"], "tags": tags,
        "description_en": description(meta, ch_en, channel, "en", meta["note"]),
        "description_vi": description(meta, ch_vi, channel, "vi", meta.get("note_vi", meta["note"])),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "description_en.txt").write_text(pack["description_en"] + "\n", encoding="utf-8")
    (out / "description_vi.txt").write_text(pack["description_vi"] + "\n", encoding="utf-8")
    (out / "tags.txt").write_text(tags + "\n", encoding="utf-8")
    (out / "metadata.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
    return pack


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("srt_en")
    ap.add_argument("out")
    ap.add_argument("--channel", default="Papercut Chronicles")
    a = ap.parse_args()
    pack = build(Path(a.episode), Path(a.srt_en), Path(a.out), a.channel)
    print(a.out, len(pack["description_en"]), "chars")


if __name__ == "__main__":
    main()
