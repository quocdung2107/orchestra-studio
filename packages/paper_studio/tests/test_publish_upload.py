import json

from paperstudio.publish.upload import pick_video, plan, video_body


def test_pick_highest_version(tmp_path):
    for n in ("EP001_first_americans.mp4", "EP001_first_americans_v3.mp4", "EP001_first_americans_v4.mp4",
              "EPA02_cahokia_v2.mp4"):
        (tmp_path / n).write_bytes(b"x")
    assert pick_video(tmp_path, "EP001").name == "EP001_first_americans_v4.mp4"
    assert pick_video(tmp_path, "EPB09") is None


def test_body_is_private_and_localised():
    meta = {"title_en": "T", "title_vi": "TV", "tags": "a, b ,c"}
    b = video_body(meta, "d", "dv")
    assert b["status"]["privacyStatus"] == "private" and b["status"]["selfDeclaredMadeForKids"] is False
    assert b["snippet"]["tags"] == ["a", "b", "c"] and b["snippet"]["categoryId"] == "27"
    assert b["localizations"]["vi"] == {"title": "TV", "description": "dv"}


def test_plan_reports_missing(tmp_path):
    ep = tmp_path / "pack" / "EP001_first-americans"
    ep.mkdir(parents=True)
    (ep / "metadata.json").write_text(json.dumps({"title_en": "T", "title_vi": "V", "tags": "a",
                                                  "description_en": "d", "description_vi": "v"}))
    (ep / "subtitles.en.srt").write_text("1")
    vids = tmp_path / "v"
    vids.mkdir()
    (items,) = plan(tmp_path / "pack", vids, None)
    assert set(items["missing"]) == {"video", "thumb", "subtitles.vi.srt"}


def test_plan_skip(tmp_path):
    for code in ("EP001_a", "EPA02_b"):
        ep = tmp_path / code
        ep.mkdir()
        (ep / "metadata.json").write_text(json.dumps({"title_en": "T", "title_vi": "V", "tags": "a",
                                                      "description_en": "d", "description_vi": "v"}))
    assert [i["code"] for i in plan(tmp_path, tmp_path, None, {"EP001"})] == ["EPA02"]
