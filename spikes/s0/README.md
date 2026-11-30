# Spike S0 — 10 giây giấy thật (code thử, không merge vào main)

Theo `docs/paper/S0_PLAN.md`. Dung chọn: **B (compositor Python) là lõi, EffectCraft cho cảnh đặc biệt.**

| File | Việc |
|---|---|
| `make_art.py` | Vẽ nhân vật/nền/đạo cụ giả bằng code, **đúng `ART_SPEC.md`** (layer PNG 2000×2000 + chấm đỏ pivot) |
| `scene.json` | Dữ liệu cảnh (nguồn sự thật): asset, instance + override, track animation theo câu thoại, camera, lời kể |
| `clips.json` | Thư viện animation cho profile `humanoid.34.v1` (idle, raise_fist, point, lift_throw) |
| `voice.py` | Lời kể tiếng Anh bằng Kokoro-82M, mỗi câu một đoạn + mốc thời gian |
| `render_b.py` | Lõi B: tự dựng rig từ chấm đỏ, chạy animation, giấy hóa, parallax, phụ đề, âm thanh → FFmpeg. `--special` ghép cảnh EffectCraft |
| `ec_adapter.py` | Adapter EffectCraft: sinh plate + `build.jsx` + script chạy cho cảnh "thùng trà rơi xuống nước" |
| `generated/` | Kết quả sinh từ cloud để chạy bước EffectCraft trên máy Dung |

```bash
python make_art.py WORK
python voice.py scene.json WORK --model kokoro-v1.0.onnx --voices voices-v1.0.bin   # venv có kokoro-onnx
python render_b.py scene.json WORK                     # -> WORK/s0_B.mp4
python ec_adapter.py scene.json WORK                   # -> WORK/ec_special/
# trên Windows: powershell -File WORK\ec_special\run_special.ps1  -> special.mp4
python render_b.py scene.json WORK --special WORK/ec_special/special.mp4 --out WORK/s0_hybrid.mp4
```
