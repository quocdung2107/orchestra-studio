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
