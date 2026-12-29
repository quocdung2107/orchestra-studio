import pytest

from paperstudio.publish.youtube import chapters, cue_starts, stamp


def _script():
    return {"scenes": [
        {"id": "S01", "lines": [{"id": "L1"}, {"id": "L2"}]},
        {"id": "S02", "chapter_en": "1. Taken", "chapter_vi": "1. Bị bắt", "lines": [{"id": "L3"}]},
        {"id": "S03", "chapter_en": "2. Home", "chapter_vi": "2. Về nhà", "lines": [{"id": "L4"}]},
    ]}


def test_cues_and_stamp():
    srt = "1\n00:00:01,800 --> 00:00:05,000\nA\n\n2\n00:01:02,500 --> 00:01:04,000\nB\n"
    assert cue_starts(srt) == [1.8, 62.5]
    assert stamp(62.5) == "1:02" and stamp(3725) == "1:02:05"


def test_chapters_start_at_card_and_drop_numbers():
    ch = chapters(_script(), [1.8, 10.0, 34.3, 80.3])
    assert ch == [(0.0, "Intro"), (pytest.approx(30.0), "Taken"), (pytest.approx(76.0), "Home")]
    assert chapters(_script(), [1.8, 10.0, 34.3, 80.3], "vi")[1][1] == "Bị bắt"


def test_chapters_reject_mismatch_and_short():
    with pytest.raises(SystemExit):
        chapters(_script(), [1.0, 2.0])
    with pytest.raises(SystemExit):
        chapters(_script(), [1.8, 10.0, 14.3, 20.0])
