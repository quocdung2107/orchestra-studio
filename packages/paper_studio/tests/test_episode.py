import json
from pathlib import Path

from PIL import Image

from paperstudio.episode import audio, kit, props
from paperstudio.episode.kinetic import Kinetic, wipe
from paperstudio.episode.mapview import project
from paperstudio.episode.scriptdoc import render_doc
from paperstudio.narrate import build_timeline
from paperstudio.style import load

EP = Path(__file__).resolve().parents[1] / "episodes" / "first-americans"


def _script():
    return json.loads((EP / "script.json").read_text(encoding="utf-8"))


def _fake_timeline(script):
    durs = {ln["id"]: 1.0 + len(ln["en"]) / 15 for sc in script["scenes"] for ln in sc["lines"]}
    return build_timeline(script, durs)


def test_script_is_bilingual_and_references_exist():
    s = _script()
    ids = set()
    for sc in s["scenes"]:
        for ln in sc["lines"]:
            assert ln["en"].strip() and ln["vi"].strip(), ln["id"]
            assert ln["mood"] in s["moods"]
            ids.add(ln["id"])
        for k in sc.get("kinetic", []) + sc.get("cards", []):
            assert k["line"] in {ln["id"] for ln in sc["lines"]}, (sc["id"], k)
    assert len(ids) == sum(len(sc["lines"]) for sc in s["scenes"])


def test_timeline_is_ordered_and_lines_do_not_overlap():
    s = _script()
    tl = _fake_timeline(s)
    prev_end = 0.0
    for st in tl["scenes"]:
        assert st["start"] >= prev_end - 1e-6
        for ln in st["lines"]:
            assert ln["start"] >= prev_end - 1e-6 and ln["end"] > ln["start"]
            prev_end = ln["end"]
        assert st["end"] >= prev_end
    assert tl["duration_s"] == tl["scenes"][-1]["end"]


def test_sound_events_are_inside_the_episode_and_srt_has_every_line(tmp_path):
    s = _script()
    tl = _fake_timeline(s)
    ev = audio.events(s, tl)
    assert ev and all(0 <= t <= tl["duration_s"] for t, _ in ev)
    assert {k for _, k in ev} <= {"stamp", "whoosh", "rustle", "pop", "tear", "chime"}
    en, vi = audio.write_srt(tl, tmp_path)
    n = sum(len(sc["lines"]) for sc in s["scenes"])
    assert en.read_text(encoding="utf-8").count(" --> ") == n
    assert "Beringia" in vi.read_text(encoding="utf-8")
    assert audio._ts(3725.5) == "01:02:05,500"


def test_score_and_effects_are_finite_and_quiet_enough():
    import numpy as np

    for mood in audio.MOODS:
        x = audio.score(mood, 3.0, 1)
        assert x.shape == (3 * audio.SR, 2) and np.isfinite(x).all() and np.abs(x).max() < 1.0
    rng = np.random.default_rng(0)
    for k in ("stamp", "whoosh", "rustle", "pop", "tear", "chime"):
        assert np.abs(audio.fx(k, rng)).max() <= 1.0


def test_kinetic_styles_and_wipe_draw_something():
    st = load()
    kin = Kinetic(st)
    base = Image.new("RGBA", (kit.W, kit.H), (0, 0, 0, 255))
    for style in ("label", "stamp", "title", "quote"):
        fr = base.copy()
        kin.draw(fr, style, "Beringia", 1.2)
        assert fr.getbbox() and fr.tobytes() != base.tobytes(), style
    fr = base.copy()
    kin.chapter(fr, "1. A World of Ice", 1.0)
    assert fr.tobytes() != base.tobytes()
    fr = base.copy()
    wipe(fr, st, 0.5, entering=True)
    assert fr.tobytes() != base.tobytes()


def test_quadruped_walks_without_errors():
    st = load()
    m = props.Quadruped("mammoth", st, 0.3, 1)
    fr = Image.new("RGBA", (400, 300), (0, 0, 0, 0))
    m.draw(fr, 50, 280, 0.37)
    assert fr.getbbox() is not None


def test_map_projection_is_pacific_centred():
    x_sib, _ = project(150, 60)
    x_ak, _ = project(-150, 60)
    x_ny, _ = project(-74, 40)
    assert x_sib < x_ak < x_ny  # Siberia, Alaska, New York left to right across the date line
    _, y_n = project(-100, 60)
    _, y_s = project(-100, -40)
    assert y_n < y_s


def test_review_doc_has_both_languages():
    s = _script()
    doc = render_doc(s, _fake_timeline(s))
    assert "| English (lời đọc) | Tiếng Việt (bản biên tập) |" in doc
    assert doc.count("\n| L") == sum(len(sc["lines"]) for sc in s["scenes"])
