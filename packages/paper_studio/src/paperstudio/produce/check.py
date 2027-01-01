"""Check episode scripts before any voice or frame is made. Fast, no models, no network.

  python -m paperstudio.produce.check [slug ...]      (no slug = every episode)   [--strict] [--json]

Errors would break the render or the upload pack, so they stop `make`. Warnings are editorial rules from
docs/paper/SCRIPT_WORKFLOW.md for the writer to weigh. Exit code: 0 no errors, 1 errors (or warnings with --strict).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path

from ..episode.audio import ALIASES, MOODS
from ..episode.dressing import SETS
from ..episode.inserts import icon_image
from ..episode.scenes import SCENES
from ..episode.templates import TEMPLATES
from ..publish.thumblayouts import LAYOUTS
from ..publish.youtube import LIMITS
from ..style import load

ROOT = Path(__file__).resolve().parents[3]  # packages/paper_studio
KINDS = {**SCENES, **TEMPLATES}
PLAIN_SETS = {"town", "harbor", "field", "storm", "mounds", "cliff", "fort", "village", "greathouse", "shop", "study", "hall",
              "kitchen", "smokehouse"}  # templates.SetPainter's own sets; the dressed ones are in dressing.SETS
# Length is a matter of rhythm, not a cap. Kokoro read sentences of up to 36 words as cleanly and at the same pace as short
# ones (docs/paper/VOICE_LENGTH_TEST.md), so only flag what a listener would feel.
BREATH_WORDS = 20  # words in a row with no punctuation to pause on
SENTENCE_WORDS = 35  # past this a listener loses the thread, however well it is read
LONG_WORDS, LONG_SHARE = 20, 0.20  # an episode where more than a fifth of the sentences are long sounds heavy
LINE_REFS = ("kinetic", "cards", "inserts", "props")  # lists whose items point at a line with "line"
PAUSE = re.compile(r"[,.;:?!()]+(?:\s|$)|\s*[—–]\s*")
SENTENCE = re.compile(r"(?<=[.?!])[\"'”’]?\s+")


@dataclass(frozen=True)
class Issue:
    level: str  # error | warning
    code: str
    where: str
    message: str


def handles(root: Path = ROOT) -> set[str]:
    """Character handles that charkit will build (the folder name under --chars)."""
    return {json.loads(p.read_text(encoding="utf-8"))["handle"] for p in root.glob("characters/*/*.json")}


@cache
def icon_is_blank(name: str) -> bool:
    """An icon name nobody draws does not fail the render: the card just comes out empty."""
    try:
        return icon_image(name, load()).getbbox() is None
    except (KeyError, ValueError):
        return True


def _chars(node) -> list[str]:
    """Every character handle used anywhere in a scene."""
    if isinstance(node, dict):
        own = [node["char"]] if isinstance(node.get("char"), str) else []
        return own + [c for v in node.values() for c in _chars(v)]
    return [c for v in node for c in _chars(v)] if isinstance(node, list) else []


def check_script(s: dict, known: set[str]) -> list[Issue]:
    out: list[Issue] = []
    lengths: list[int] = []

    def add(level: str, code: str, where: str, message: str) -> None:
        out.append(Issue(level, code, where, message))

    for key in ("id", "title_en", "title_vi", "voice", "moods", "scenes"):
        if not s.get(key):
            add("error", "missing-field", "script", f"no '{key}'")
    scenes = s.get("scenes") or []
    for what, ids in (("scene", [sc["id"] for sc in scenes]), ("line", [ln["id"] for sc in scenes for ln in sc["lines"]])):
        for i, n in Counter(ids).items():
            if n > 1:
                add("error", "duplicate-id", i, f"{what} id used {n} times")
    for sc in scenes:
        sid = sc["id"]
        if sc["kind"] not in KINDS:
            add("error", "unknown-kind", sid, f"scene kind '{sc['kind']}'")
        music = sc.get("music")
        if music and ALIASES.get(music, music) not in MOODS:
            add("warning", "unknown-music", sid, f"music '{music}' falls back to 'reflect'")
        for c in sorted(set(_chars(sc)) - known):
            add("error", "unknown-character", sid, f"character '{c}' has no spec in characters/")
        if sc.get("set") and sc["set"] not in PLAIN_SETS | set(SETS):
            add("error", "unknown-set", sid, f"set '{sc['set']}'")
        for ins in sc.get("inserts", []):
            for item in ins.get("items", []):
                if icon_is_blank(item.get("icon", "")):
                    add("error", "blank-icon", sid, f"icon '{item.get('icon')}' draws nothing")
        if bool(sc.get("chapter_en")) != bool(sc.get("chapter_vi")):
            add("error", "chapter-language", sid, "chapter title exists in only one language")
        ids = {ln["id"] for ln in sc["lines"]}
        for key in LINE_REFS:
            for item in sc.get(key, []):
                if isinstance(item, dict) and item.get("line") and item["line"] not in ids:
                    add("error", "bad-line-ref", sid, f"{key} points at {item['line']}, which is not in this scene")
        for ln in sc["lines"]:
            for lang in ("en", "vi"):
                if not ln.get(lang, "").strip():
                    add("error", "empty-line", ln["id"], f"no {lang} text")
            if ln.get("mood") not in s.get("moods", {}):
                add("error", "unknown-mood", ln["id"], f"mood '{ln.get('mood')}'")
            for sent in SENTENCE.split(ln.get("en", "")):
                n = len(sent.split())
                lengths.append(n)
                if n > SENTENCE_WORDS:
                    add("warning", "long-sentence", ln["id"], f"{n} words: {sent[:70]}...")
            phrase = max(PAUSE.split(ln.get("en", "")), key=lambda p: len(p.split()))
            if len(phrase.split()) > BREATH_WORDS:
                add("warning", "no-pause", ln["id"], f"{len(phrase.split())} words without a pause, a comma may help: {phrase[:70]}...")
    share = sum(n > LONG_WORDS for n in lengths) / max(1, len(lengths))
    if share > LONG_SHARE:
        add("warning", "heavy-rhythm", "script", f"{share:.0%} of sentences are over {LONG_WORDS} words, mix in shorter ones")
    return out


def check_publish(meta: dict, known: set[str]) -> list[Issue]:
    out = []
    for key in ("title", "title_vi", "hook", "hook_vi", "sources", "note", "tags", "hashtags", "thumbnail"):
        if not meta.get(key):
            out.append(Issue("error", "missing-field", "youtube.json", f"no '{key}'"))
    for key, val in (("title", meta.get("title", "")), ("title", meta.get("title_vi", "")), ("tags", ", ".join(meta.get("tags", [])))):
        if len(val) > LIMITS[key]:
            out.append(Issue("error", "too-long", "youtube.json", f"{key} has {len(val)} characters, limit {LIMITS[key]}"))
    for src in meta.get("sources", []):
        if not src.get("url", "").startswith("https://") and not src.get("url", "").startswith("http://"):
            out.append(Issue("error", "bad-source", "youtube.json", f"source without a web address: {src.get('label')}"))
    th = meta.get("thumbnail") or {}
    if th.get("layout", "classic") != "classic" and th["layout"] not in LAYOUTS:
        out.append(Issue("error", "unknown-layout", "youtube.json", f"thumbnail layout '{th['layout']}'"))
    chars = th.get("char") or []
    for c in [chars] if isinstance(chars, str) else chars:
        if c and c not in known:
            out.append(Issue("error", "unknown-character", "youtube.json", f"thumbnail character '{c}'"))
    return out


def check_facts(text: str) -> list[Issue]:
    """Rows of the fact table that say the claim rests on general knowledge and name no source."""
    out = []
    for row in text.splitlines():
        cells = [c.strip() for c in row.strip().strip("|").split("|")] if row.strip().startswith("|") else []
        if len(cells) >= 3 and cells[1].lower().startswith("knowledge") and cells[-1] in ("", "-", "—"):
            out.append(Issue("warning", "no-source", "FACT_CHECK.md", cells[0][:110]))
    return out


def check_episode(ep: Path, known: set[str] | None = None) -> list[Issue]:
    known = handles() if known is None else known
    out: list[Issue] = []
    for name, fn in (("script.json", lambda t: check_script(json.loads(t), known)),
                     ("youtube.json", lambda t: check_publish(json.loads(t), known)), ("FACT_CHECK.md", check_facts)):
        p = ep / name
        if not p.exists():
            out.append(Issue("error", "missing-file", name, "file not found"))
            continue
        try:
            out += fn(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            out.append(Issue("error", "bad-json", name, str(e)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("slugs", nargs="*")
    ap.add_argument("--strict", action="store_true", help="warnings fail too")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    eps = [ROOT / "episodes" / s for s in a.slugs] or sorted(p.parent for p in ROOT.glob("episodes/*/script.json"))
    known = handles()
    result = {ep.name: check_episode(ep, known) for ep in eps}
    if a.json:
        print(json.dumps({k: [asdict(i) for i in v] for k, v in result.items()}, ensure_ascii=False, indent=1))
    else:
        for name, issues in result.items():
            n = Counter(i.level for i in issues)
            print(f"{'FAIL' if n['error'] else 'ok  '} {name}: {n['error']} errors, {n['warning']} warnings")
            for i in issues:
                if i.level == "error" or len(eps) == 1:
                    print(f"     {i.level} {i.code} [{i.where}] {i.message}")
    bad = [i for v in result.values() for i in v if i.level == "error" or a.strict]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
