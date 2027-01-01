import copy
import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from paperstudio import paper
from paperstudio.produce import check, make, qa
from paperstudio.style import load

KNOWN = check.handles()
SCRIPT = json.loads((check.ROOT / "episodes" / "de-soto" / "script.json").read_text(encoding="utf-8"))


def _errors(script):
    return {i.code for i in check.check_script(script, KNOWN) if i.level == "error"}


@pytest.mark.parametrize("ep", sorted(p.parent for p in check.ROOT.glob("episodes/*/script.json")), ids=lambda p: p.name)
def test_every_episode_has_no_script_errors(ep):
    assert [i for i in check.check_episode(ep, KNOWN) if i.level == "error"] == []


@pytest.mark.parametrize(("code", "breaks"), [
    ("unknown-character", lambda s: s["scenes"][0]["cast"][0].update(char="nobody")),
    ("unknown-set", lambda s: s["scenes"][0].update(set="moon")),
    ("unknown-kind", lambda s: s["scenes"][0].update(kind="hologram")),
    ("unknown-mood", lambda s: s["scenes"][0]["lines"][0].update(mood="sleepy")),
    ("bad-line-ref", lambda s: s["scenes"][0]["kinetic"][0].update(line="L999")),
    ("empty-line", lambda s: s["scenes"][0]["lines"][0].update(vi=" ")),
    ("duplicate-id", lambda s: s["scenes"][1].update(id=s["scenes"][0]["id"])),
    ("blank-icon", lambda s: s["scenes"][0].update(inserts=[{"line": "L001", "kind": "icons", "items": [{"icon": "nosuchicon"}]}])),
])
def test_check_catches(code, breaks):
    s = copy.deepcopy(SCRIPT)
    breaks(s)
    assert code in _errors(s)


def _warnings(*texts):
    s = copy.deepcopy(SCRIPT)
    s["scenes"] = s["scenes"][:1]
    s["scenes"][0]["lines"] = [{"id": f"L{i:03d}", "mood": "calm", "en": t, "vi": "x"} for i, t in enumerate(texts, 1)]
    return {i.code for i in check.check_script(s, KNOWN) if i.level == "warning"}


def test_length_rules_follow_rhythm_not_a_fixed_cap():
    short = ["A short one."] * 9
    clause = "word " * 13
    assert _warnings(f"{clause.strip()}, {clause.strip()}.", *short) == set()  # 26 words with a pause: fine
    assert _warnings("word " * 24 + "end.", *short) == {"no-pause"}
    assert _warnings(f"{clause.strip()}, {clause.strip()}, {clause.strip()}.", *short) == {"long-sentence"}
    assert _warnings(f"{clause.strip()}, {clause.strip()}.", "Short.", "Short.") == {"heavy-rhythm"}


def test_unsourced_facts_are_warnings():
    facts = "| Claim | Status | Sources |\n|---|---|---|\n| Nine ships | Knowledge (Elvas) | — |\n| Born 1500 | OK | EoA |"
    assert [i.message for i in check.check_facts(facts)] == ["Nine ships"]


PROBE = {"format": {"duration": "60.2"}, "streams": [
    {"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p", "width": 1920, "height": 1080, "avg_frame_rate": "24/1"},
    {"codec_type": "audio", "codec_name": "aac", "channels": 2},
    {"codec_type": "subtitle", "tags": {"language": "eng"}}, {"codec_type": "subtitle", "tags": {"language": "vie"}}]}
LOG = "I: -30.0 LUFS\n  Integrated loudness:\n    I:         -16.2 LUFS\n  Sample peak:\n    Peak:       -1.6 dBFS\n"
TL = {"duration_s": 60.0, "scenes": [{"lines": [1, 2]}, {"lines": [3]}]}


def _failed(probe=PROBE, log=LOG, cues=None):
    return {c["id"] for c in qa.evaluate(probe, log, TL, cues or {"en": 3, "vi": 3}) if not c["ok"]}


def test_qa_passes_a_good_file_and_names_each_fault():
    assert _failed() == set()
    assert _failed(log=LOG.replace("-16.2", "-27.0")) == {"loudness"}
    assert _failed(log=LOG + "black_start:10.0 black_end:14.0 black_duration:4.0") == {"no-black"}
    assert _failed(log=LOG + "silence_end: 40.5 | silence_duration: 20.1") == {"no-silence"}
    assert _failed(cues={"en": 3, "vi": 2}) == {"subtitles"}
    assert _failed(probe={**PROBE, "format": {"duration": "41"}}) == {"duration"}


def test_queue_drops_built_episodes_and_takes_them_back_when_edited(tmp_path):
    ep = tmp_path / "episodes" / "demo"
    ep.mkdir(parents=True)
    (tmp_path / "reports").mkdir()
    (tmp_path / "episodes" / "queue.json").write_text('{"render": ["demo"], "delivered_versions": {"demo": 3}}')
    (ep / "script.json").write_text("{}")
    (ep / "youtube.json").write_text("{}")
    key = make.content_key(ep)
    assert make.pending(tmp_path) == ["demo"]
    assert make.next_version("demo", key, tmp_path) == 4
    report = {"status": "failed", "content_key": key, "version": 4}
    (tmp_path / "reports" / "demo.json").write_text(json.dumps(report))
    assert make.pending(tmp_path) == ["demo"]
    assert make.next_version("demo", key, tmp_path) == 4  # a retry keeps the number
    (tmp_path / "reports" / "demo.json").write_text(json.dumps({**report, "status": "ok"}))
    assert make.pending(tmp_path) == []
    (ep / "script.json").write_text('{"edited": true}')
    assert make.pending(tmp_path) == ["demo"]
    assert make.next_version("demo", make.content_key(ep), tmp_path) == 5


def test_step_is_skipped_only_when_inputs_and_outputs_match(tmp_path):
    b = object.__new__(make.Build)
    b.slug, b.work, b.stamps, b.steps = "demo", tmp_path, {}, []
    out, runs = tmp_path / "a.txt", []

    def run():
        runs.append(1)
        out.write_text("x")

    b.step("s", "k1", [out], run)
    b.step("s", "k1", [out], run)
    assert len(runs) == 1
    b.step("s", "k2", [out], run)
    out.unlink()
    b.step("s", "k2", [out], run)
    assert len(runs) == 3
    with pytest.raises(make.StepError):
        b.step("t", "k", [tmp_path / "never.txt"], lambda: None)


def test_pack_has_the_names_the_uploader_looks_for(tmp_path):
    from paperstudio.publish import upload

    b = object.__new__(make.Build)
    b.ep, b.video, b.chars, b.work, b.pack = tmp_path, tmp_path / "v.mp4", tmp_path, tmp_path / "w", tmp_path / "pack" / "EPA09_demo"
    b.work.mkdir()
    b.pack.mkdir(parents=True)
    for lang in ("en", "vi"):
        (b.work / f"subtitles.{lang}.srt").write_text("1")

    def module(step, *args):  # what the real modules write
        if step == "pack":
            (b.pack / "metadata.json").write_text(json.dumps({"title_en": "a", "title_vi": "b", "tags": "c", "description_en": "d", "description_vi": "e"}))
        else:
            (b.pack / "thumbnail_4k.jpg").write_bytes(b"0" * (upload.THUMB_MAX + 1))  # too big: the small one must be found
            (b.pack / "thumbnail_4k_1280.jpg").write_bytes(b"0")

    b.module = module
    b._pack(b.work / "subtitles.en.srt")
    (tmp_path / "EPA09_demo_v1.mp4").write_bytes(b"0")
    (item,) = upload.plan(tmp_path / "pack", tmp_path, None)
    assert item["missing"] == [] and item["thumb"].name == "thumbnail_1280.jpg"


def test_blocked_box_filter_gives_the_same_numbers():
    a = np.random.default_rng(3).random((130, 90)).astype(np.float32)
    for axis in (0, 1):
        assert np.array_equal(paper._box(a, 5, axis, block=32), paper._box_block(a, 5, axis))


def test_paperize_is_repeatable_and_keeps_size():
    im = Image.new("RGBA", (200, 120), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([20, 20, 180, 100], fill=(150, 60, 40, 255))
    (a, pad), (b, _) = paper.paperize(im, load(), seed=4), paper.paperize(im, load(), seed=4)
    assert a.size == (200 + 2 * pad, 120 + 2 * pad) and a.tobytes() == b.tobytes()
