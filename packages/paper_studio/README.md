# paperstudio

Style Pack + handmade-paper look for the paper-cutout history channel (`docs/paper/CHANNEL_PLAN.md`, phase C0).

- `style_packs/<id>/style.json`: palette (from Dung's reference image), roles, paper texture, torn edge, shadow, fonts.
- `paperstudio.paper`: `paperize()` (fibrous embossed texture, torn edge, lighter fringe, drop shadow; seeded, deterministic), `sheet()` for backgrounds.
- `paperstudio.preview`: palette sheet + one 1920x1080 test frame.

```
uv run python -m paperstudio.preview out/
uv run pytest
uv run ruff check .
```

## Character kit (`paperstudio.charkit`)

One JSON spec per character in `characters/<topic>/` (build, skin, hair, headwear, face, outfit, legs; colours are Style Pack names).
The kit writes the ART_SPEC layout (layers on 2000x2000, red pivot dots at fixed joints, `layers.json`, `character.json`), so every
clip for profile `humanoid.34.v1` works on every kit character. Checked against the S0 rig builder: 0 warnings for all 6.

```
uv run python -m paperstudio.charkit characters/us_1770s out/chars
uv run python -m paperstudio.lineup out/chars out/lineup.png
```

## Episodes (`paperstudio.episode`)

One `episodes/<slug>/script.json` (EN narration + VI editorial copy, a mood per line, on-screen text, evidence cards) becomes a
finished video: `paperstudio.narrate` (Kokoro-82M, cached per line) -> `paperstudio.episode.render` (12 scene kinds, parallel
chunks, generated score and effects, EN/VI soft subtitles). See `docs/paper/TEST_EPISODE_T01.md` and ADR-0036.

```
python -m paperstudio.narrate episodes/first-americans/script.json work --model kokoro-v1.0.onnx --voices voices-v1.0.bin
uv run python -m paperstudio.charkit characters/beringia out/chars
uv run python -m paperstudio.episode.render episodes/first-americans work out.mp4 --chars out/chars --geo ne_50m_land.geojson
uv run python -m paperstudio.episode.render ... --only S05 --stills 3   # quick look at one scene
uv run python -m paperstudio.episode.scriptdoc episodes/first-americans work SCRIPT_EN_VI.md
```
Kokoro weights: kokoro-onnx GitHub release `model-files-v1.0`. Map: Natural Earth `ne_50m_land.geojson` (public domain).
