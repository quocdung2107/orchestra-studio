"""Style Pack: the look shared by every channel that uses it (palette, paper, edges, shadow, fonts)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PACKS_DIR = Path(__file__).resolve().parents[2] / "style_packs"


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"bad colour {h!r}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _lin(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = (_lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    """WCAG 2 contrast ratio."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@dataclass(frozen=True)
class StylePack:
    id: str
    version: int
    palette: dict[str, tuple[int, int, int]]
    roles: dict[str, Any]
    paper: dict[str, Any]
    edge: dict[str, Any]
    shadow: dict[str, Any]
    fonts: dict[str, str]
    raw: dict[str, Any]

    def color(self, name: str) -> tuple[int, int, int]:
        """Palette name, historical colour name, or a literal #hex."""
        if name.startswith("#"):
            return hex_rgb(name)
        if name in self.palette:
            return self.palette[name]
        hist = self.raw.get("historical_colors", {})
        if name in hist:
            return hex_rgb(hist[name])
        raise KeyError(f"colour {name!r} not in style pack {self.id}")

    def text_checks(self) -> list[tuple[str, str, float]]:
        """Contrast of the text roles on every paper/background colour they are meant for."""
        out = []
        light = self.roles["text_on_light"]
        for bg in self.roles["paper"]:
            out.append((light, bg, contrast(self.color(light), self.color(bg))))
        dark = self.roles["text_on_dark"]
        for bg in ("sea_deep", "night"):
            if bg in self.palette:
                out.append((dark, bg, contrast(self.color(dark), self.color(bg))))
        return out


def load(pack_id: str = "paper_storybook", packs_dir: Path = PACKS_DIR) -> StylePack:
    raw = json.loads((packs_dir / pack_id / "style.json").read_text(encoding="utf-8"))
    palette = {k: hex_rgb(v) for k, v in raw["palette"].items()}
    for role in ("background", "paper", "accent"):
        for name in raw["roles"][role]:
            if name not in palette:
                raise ValueError(f"role {role} uses unknown colour {name}")
    return StylePack(
        id=raw["id"], version=raw["version"], palette=palette, roles=raw["roles"],
        paper=raw["paper"], edge=raw["edge"], shadow=raw["shadow"], fonts=raw["fonts"], raw=raw,
    )
