"""Bilingual review document (EN narration + VI editorial version, with timecodes) from script + timeline.

  python -m paperstudio.episode.scriptdoc <episode_dir> <work_dir> <out.md>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def mmss(s: float) -> str:
    return f"{int(s // 60):02d}:{int(s % 60):02d}"


def render_doc(script: dict, tl: dict) -> str:
    out = [f"# {script['title_en']} / {script['title_vi']}", "",
           f"_{script['subtitle_en']}_  ", f"_{script['subtitle_vi']}_", "",
           (f"Trạng thái: {script['status']}. Thời lượng: {mmss(tl['duration_s'])}, {tl.get('words', '?')} từ tiếng Anh, "
            f"giọng {tl.get('engine', '?')} / {tl.get('voice', '?')}."), "",
           "Cột *Cảm xúc* là chỉ dẫn diễn đọc cho từng câu (tốc độ và độ ngắt nghỉ).", ""]
    moods_vi = {"hushed": "thì thầm", "wonder": "ngạc nhiên", "calm": "điềm tĩnh", "warm": "ấm áp", "tense": "căng",
                "grave": "trầm", "bright": "sáng, mạnh"}
    for sc, st in zip(script["scenes"], tl["scenes"], strict=True):
        head = sc.get("chapter_en") or {"footprints": "Mở đầu", "title": "Tựa đề", "closing": "Kết"}.get(sc["kind"], sc["id"])
        vi = sc.get("chapter_vi") or ""
        out += [f"## {sc['id']} · {mmss(st['start'])}–{mmss(st['end'])} · {head}" + (f" / {vi}" if vi else ""), "",
                f"Cảnh: `{sc['kind']}` · Nhạc: `{sc.get('music', '-')}`", "",
                "| Mã | Thời điểm | Cảm xúc | English (lời đọc) | Tiếng Việt (bản biên tập) |", "|---|---|---|---|---|"]
        for ln in st["lines"]:
            out.append(f"| {ln['id']} | {mmss(ln['start'])} | {moods_vi.get(ln['mood'], ln['mood'])} | "
                       f"{ln['en'].replace('|', '/')} | {ln['vi'].replace('|', '/')} |")
        kin = sc.get("kinetic", [])
        if kin:
            out += ["", "Chữ trên màn hình: " + "; ".join(f"`{k['text']}` ({k['style']}, {k['line']})" for k in kin)]
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    ep, work, dst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    s = json.loads((ep / "script.json").read_text(encoding="utf-8"))
    t = json.loads((work / "timeline.json").read_text(encoding="utf-8"))
    dst.write_text(render_doc(s, t), encoding="utf-8")
    print("wrote", dst)
