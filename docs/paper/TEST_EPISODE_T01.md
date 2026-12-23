# Video thử T01 — "The First Americans" (Những người châu Mỹ đầu tiên)

**Ngày:** 2026-12-23 · **Mục đích:** bản test hoàn chỉnh để Dung xem và chỉnh hướng; chưa kiểm duyệt nội dung, không đăng.
**Kết quả:** loudness −16 LUFS, 125 MB.
**File:** `first_americans_test.mp4` (1920×1080, 24 fps, 14:37), phụ đề EN + VI (bật trong VLC / trình phát), bản kịch bản song ngữ `packages/paper_studio/episodes/first-americans/SCRIPT_EN_VI.md`.

## 1. Cách hiểu đề bài
"Những người đầu tiên di cư đến châu Mỹ" được hiểu là **cuộc di cư thời Băng hà qua Beringia** (khoảng 25.000–13.000 năm trước), không phải người Thanh giáo (Mayflower) hay Jamestown. Nếu Dung muốn chủ đề kia, cùng pipeline chỉ cần kịch bản mới và bộ prop thế kỷ 17.

## 2. Pipeline đã dựng

```
script.json (EN + VI, mood từng câu, chữ chạy, thẻ bằng chứng)
   │
   ├─ narrate.py ── Kokoro-82M (CPU) ── voice/L001..L099.wav + timeline.json (cache theo câu)
   │
   ├─ episode/scenes.py ── 12 cảnh, mỗi `kind` 1 class: cắt giấy 1 lần → mỗi khung chỉ dán sprite
   │      kit.py (giấy, easing, hạt), props.py (voi ma mút, bò rừng, ngựa, thuyền, lửa, lều, hiện vật),
   │      mapview.py (bản đồ Natural Earth + băng hà + Beringia + tuyến đường), kinetic.py (chữ chạy, wipe)
   │      motion.py + charkit.py (rig nhân vật có sẵn, thêm áo parka, mũ trùm lông, ủng da)
   │
   ├─ episode/render.py ── fork 4 worker, mỗi worker 1 đoạn 20 s → FFmpeg → concat (không mã hoá lại)
   │
   └─ episode/audio.py ── nhạc nền theo mood cảnh + gió/lửa/sóng + hiệu ứng (đóng dấu, lật giấy, xé giấy)
          ducking dưới giọng → loudnorm −16 LUFS → mux AAC + 2 track phụ đề
```

Lệnh chạy lại (cloud hoặc máy Dung):
```
uv run python -m paperstudio.charkit characters/beringia out/chars
python -m paperstudio.narrate episodes/first-americans/script.json work --model kokoro-v1.0.onnx --voices voices-v1.0.bin
uv run python -m paperstudio.episode.render episodes/first-americans work out.mp4 --chars out/chars --geo ne_50m_land.geojson
```
Sửa 1 câu thoại thì chỉ câu đó được đọc lại (cache). Xem nhanh 1 cảnh: `--only S05 --stills 3`.

## 3. Công cụ, mô hình và giấy phép (kiểm tra 2026-12-23)

| Thành phần | Dùng gì | Giấy phép | Ghi chú |
|---|---|---|---|
| Giọng đọc | Kokoro-82M v1.0 qua kokoro-onnx, giọng `af_heart` | Apache-2.0 | Chạy CPU. Không có điều khiển cảm xúc, nên cảm xúc làm bằng tốc độ + ngắt nghỉ theo 7 mood |
| Giọng có cảm xúc (đề xuất) | Chatterbox (Resemble AI): Turbo 350M, Nano 110M | MIT | Có `exaggeration`, tag `[laugh]`; weights trên Hugging Face (cloud hiện chặn); file có watermark Perth không nghe thấy |
| Hình & chuyển động | Compositor Python (Pillow/numpy) + rig cắt giấy của dự án | mã của dự án | Không cần GPU |
| Bản đồ | Natural Earth 1:50m land | Public domain | Băng hà, Beringia là nét vẽ tay đơn giản hoá |
| Font | Old Standard TT, Bebas Neue, Patrick Hand (OFL), Special Elite (Apache) | OFL / Apache-2.0 | Đã kèm file giấy phép trong `assets/fonts/` |
| Nhạc, hiệu ứng | Sinh bằng numpy | mã của dự án | Không có sample ngoài, không lo Content ID |
| Đã xem, chưa dùng | Remotion | Miễn phí cho cá nhân / công ty ≤3 người, trên đó phải mua | Cần Node + Chrome headless |
| Đã xem, chưa dùng | Motion Canvas (MIT), Manim CE (MIT) | MIT | Hợp cho cảnh đặc biệt (chữ, sơ đồ); thêm sau dạng adapter nếu cần |

Vì sao không "kéo repo animation" vào lõi: ba repo trên đều là engine riêng (TypeScript hoặc Python + Cairo), không dùng lại được rig và giấy cắt sẵn của dự án, và thêm một trình duyệt headless vào mỗi lần render. Phần "chuyển động" cần cho phong cách cắt giấy (đi bộ, nhún, parallax, rơi có nảy, chữ gõ, dấu đóng) đã có trong `motion.py` + `kinetic.py` và chạy trong cùng một process.

## 4. Số đo

| Bước | Thời gian (cloud, 4 lõi CPU, không GPU) |
|---|---|
| Đọc 99 câu (Kokoro) | 3 phút 35 giây (215 s; lần sau chỉ đọc câu đã sửa) |
| Cắt giấy 12 cảnh (setup) | 3 phút 11 giây |
| Render 21.051 khung hình | 10 phút 55 giây (trung bình 32 khung/giây trên 4 worker; cảnh bản đồ chậm nhất ~6 khung/giây/worker) |
| Âm thanh + mux | 1 phút 13 giây |
| **Tổng một lần render** | 15 phút 50 giây cho 14 phút 37 giây video (+3,6 phút TTS) |

**Token Claude:** công cụ trong phiên này không cho Claude đọc bộ đếm token, nên dưới đây là ước tính, Dung xem số thật ở claude.ai → Settings → Usage.
- Văn bản Claude viết ra (code ~110 KB, kịch bản song ngữ ~45 KB, tài liệu ~15 KB): khoảng 50–60 nghìn token đầu ra, cộng phần suy nghĩ.
- Đầu vào: phiên có khoảng 80 lượt gọi công cụ, mỗi lượt đọc lại ngữ cảnh 40–120 nghìn token (phần lớn được cache), tổng cỡ 5–7 triệu token đầu vào.
- Phần lớn chi phí này là **một lần** (dựng pipeline, prop, bản đồ). Một tập mới cùng phong cách chỉ cần kịch bản + chỉnh cảnh: ước tính 1/4 đến 1/3 lượng trên.

**Thời gian làm việc thực tế:** từ 17:49 đến 18:47 UTC (khoảng 1 giờ), gồm nghiên cứu, viết kịch bản, dựng code và render.

## 4b. Thử giọng Chatterbox (A/B, sau khi Dung mở Hugging Face)
- Mô hình `ResembleAI/chatterbox` (0,5B, MIT) chạy CPU, cảm xúc theo mood: `exaggeration` 0,35–0,8, `cfg_weight` 0,3–0,5.
- 14 câu (mở đầu, đoạn lửa trại, "Clovis sụp đổ"): 71 s audio mất ~5 phút → chậm ~5 lần thời gian thực. Cả tập 14,6 phút ước tính ~65–75 phút trên cloud 4 lõi; trên máy Dung (CPU) có thể lâu hơn.
- Câu dài bị cắt nếu đưa cả đoạn → `narrate.py` đọc từng câu rồi nối. Kiểm tra bằng Whisper: 14/14 câu đủ chữ; L005 đổi nhẹ ("this same" → "the same"), L034 có tiếng thừa ở đầu ("causes them"). Cần khâu kiểm tra ASR tự động nếu dùng Chatterbox.
- File so sánh: `voice-ab/A_kokoro.mp3`, `voice-ab/B_chatterbox.mp3` (cùng 14 câu, cùng thứ tự). Lệnh: `python -m paperstudio.narrate script.json work --engine chatterbox [--voice mau_giong.wav]`.
- Chatterbox gắn watermark Perth (không nghe thấy) vào mọi file.

## 5. Những gì còn yếu (Dung nên xem kỹ)
1. **Giọng đọc**: Kokoro rõ, tự nhiên nhưng cảm xúc phẳng. Muốn "có biểu cảm" thật cần Chatterbox; cloud cần được phép vào Hugging Face (hoặc chạy trên máy Dung).
2. **Hình**: nhân vật và động vật vẽ bằng code, đúng phong cách giấy nhưng còn đơn giản (ví dụ voi ma mút khá "khối"). Bản đồ băng hà là nét vẽ minh hoạ.
3. **Nhạc**: sinh bằng code, đúng tâm trạng từng cảnh nhưng mộc; kênh thật nên cân nhắc nhạc thư viện có giấy phép rõ.
4. **Nội dung**: các mốc chính (White Sands 21–23 nghìn năm, Monte Verde ~14.500 năm, chấp nhận 1997, Paisley Caves ~14.300, Folsom 1927, Clovis ~13.000, Mal'ta ~24.000, Anzick ~12.800 và cải táng 2014, hành lang không băng ~13.000) theo hiểu biết đến giữa 2026 của Claude; **chưa đối chiếu nguồn từng câu**. Trước khi đăng cần một vòng kiểm chứng (bước G-fact trong SCRIPT_WORKFLOW).
5. **Lời kể về người bản địa**: đã giữ giọng tôn trọng và chung chung, không mô tả bộ tộc cụ thể; nên có người đọc thử góc nhìn này trước khi đăng.

## 6. Bước tiếp theo đề xuất
1. Dung xem video + bản song ngữ, ghi chỉnh sửa theo mã câu (L001…L099) và mã cảnh (S01…S12).
2. Cho phép cloud vào Hugging Face để thử Chatterbox cho cùng kịch bản (so sánh A/B giọng).
3. Chốt tên kênh và đưa phong cách này thành Style Pack + Topic Pack "Ice Age" để tái dùng.

## 5. Bản v2 (2026-12-23): nâng cấp hình theo góp ý của Dung

- Camera ảo (`episode/camera.py`): mỗi câu thoại một khung hình. Kiểu chuyển theo cảm xúc: `snap` (bật nhanh, hơi vượt) cho câu ngạc nhiên/căng, `drift`/`creep` (trôi chậm) cho câu trầm/thì thầm. Cứ 3 câu thì có một khung rộng. Camera bám nhân vật và rung khi đóng dấu. Zoom tối đa ~1.42, có làm nét khi phóng.
- Thẻ minh hoạ (`episode/inserts.py`): 18 câu trước đây chưa có hình giờ có thẻ biểu tượng giấy (~35 biểu tượng) hoặc bản đồ nhỏ (Yana, Úc, White Sands, các điểm Clovis).
- Hình: nhân vật và thú to hơn; nền bớt loang, có viền tối; thêm hồ nước, bão tuyết, nhãn khối băng.
- Đo đạc: 21.051 khung hình, 14:37. Setup 187 s, render 1298 s, âm thanh 82 s, tổng 26,7 phút (bản 1 mất 15,8 phút). File nặng 318 MB (bản 1: 125 MB) do khung hình chuyển động nhiều.
