"""Character lineup sheet: every kit character in its paper rest pose, with id and name.

  python -m paperstudio.lineup <characters_dir> <out.png>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import ImageDraw

from . import paper
from .charkit import paper_pose
from .preview import _font
from .style import load


def lineup(folders: list[Path], out: Path) -> None:
    style = load()
    cell_w, cell_h, scale = 620, 1060, 0.5
    w = cell_w * len(folders) + 60
    sheet = paper.sheet((w, cell_h + 170), style.color("teal"), style, seed=50)
    floor = paper.sheet((w, 200), style.color("parchment"), style, seed=51)
    sheet.alpha_composite(floor, (0, 960))
    f1, f2 = _font(style, "title", 34), _font(style, "body", 26)
    for i, folder in enumerate(folders):
        meta = json.loads((folder / "character.json").read_text(encoding="utf-8"))
        pose = paper_pose(folder, style, scale)
        bbox = pose.getbbox()
        pose = pose.crop(bbox)
        x = 30 + i * cell_w + (cell_w - pose.width) // 2
        sheet.alpha_composite(pose, (x, 975 - pose.height + 10))
        d = ImageDraw.Draw(sheet)
        tx = 30 + i * cell_w + 20
        d.text((tx, 1010), meta["id"], font=f1, fill=style.color("ink"))
        d.text((tx, 1055), meta["name"], font=f2, fill=style.color("ink"))
        d.text((tx, 1090), meta.get("period", ""), font=f2, fill=style.color("bark"))
    sheet.convert("RGB").save(out)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    folders = sorted(p.parent for p in root.glob("*/character.json"))
    folders.sort(key=lambda p: json.loads((p / "character.json").read_text())["id"])
    lineup(folders, Path(sys.argv[2]))
    print("wrote", sys.argv[2])
