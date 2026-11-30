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
