# Báo cáo spike S0 — 10 giây giấy thật

**Ngày:** 2026-11-30 · **Trạng thái:** Chờ Dung xem 2 video và duyệt · Code: `spikes/s0/` (không merge vào main)
Nhãn: **[KC]** đo/kiểm thật, **[SL]** suy luận, **[GĐ]** giả định.

Thay đổi so với `S0_PLAN.md` theo yêu cầu của Dung (2026-11-30): Claude vẽ nhân vật bằng code và viết câu chuyện đơn giản, chưa cần nghệ thuật phức tạp. Kiến trúc Dung chốt: **B (compositor Python) làm lõi, EffectCraft cho cảnh đặc biệt.**

## 1. Hai video

| Bản | File | Nội dung |
|---|---|---|
| **B — lõi Python** | `s0_B_python_core.mp4` | 10,0 s, 1920×1080, 30 fps, H.264 + AAC 48 kHz |
| **Lai — B + EffectCraft** | `s0_hybrid_python_plus_effectcraft.mp4` | Giống B đến lúc thùng trà chạm nước (8,07 s), sau đó là cận cảnh 1,93 s render bằng EffectCraft (Ripple, Wave Warp, Glow, motion blur, rung máy bằng expression). Phụ đề, vignette, âm thanh vẫn do B làm |

Câu chuyện (tiếng Anh, Kokoro-82M giọng `am_michael`): *"Boston Harbor, seventeen seventy-three. Colonists were angry about a tax on tea. So one night, they dumped three hundred forty-two chests of tea into the harbor."* Con số 342 là con số phổ biến, **chưa qua bước kiểm chứng B5**.

## 2. Số đo

| | Bản B (lõi) | Cảnh EffectCraft |
|---|---|---|
| Máy | VM cloud Linux 4 lõi [KC] | Máy Dung, EffectCraft 0.25.1 [KC] |
| Dựng/build | Rig tự dựng từ chấm đỏ: < 1 s | `build.jsx` → `.ecproj`: 0,8 s |
| Render | **35 s cho 10 s video** (78 ms/khung, 300 khung) | **10,7 s cho 1,93 s video** (58 khung) |
| Giây render / giây video | ~3,5 | ~5,5 |
| RAM đỉnh | chưa đo trên máy Dung; ước < 1 GB [GĐ] | **~2,66 GB** [KC] |
| Giọng đọc | Kokoro 9,6 s audio trong ~4 s, RAM ~0,7 GB (cloud) [KC] | — |
| Ghép bản lai | 36 s (render lại B + chèn khung EffectCraft) | — |

Hai cột đo trên **hai máy khác nhau**, nên tỉ lệ chỉ để tham khảo. Việc cần làm tiếp: chạy bản B trên máy Dung để có số cùng máy.

## 3. Công sửa của từng bản

| Muốn đổi | Bản B | Cảnh EffectCraft |
|---|---|---|
| Lời kể | Sửa `scene.json` → `voice.py` (4 s) → render (35 s). Hành động bám theo câu (`cue: N03`), **tự dời theo** khi câu dài/ngắn hơn | Không bị ảnh hưởng (cảnh không có lời) |
| Vị trí, cỡ, màu áo nhân vật | 1 dòng trong `instances` (override, file gốc không đổi) | Sửa adapter/plan → sinh lại `build.jsx` (< 1 s) → chạy trên máy Dung (~12 s) |
| Thời điểm hành động | 1 số (`offset`) | 1 số trong plan |
| Thêm động tác mới | Thêm một clip ~8–10 dòng vào `clips.json`, dùng được cho **mọi** nhân vật cùng profile | — |
| Hiệu ứng (gợn sóng, ánh sáng) | Phải tự viết code (bản B chỉ có giọt nước + vòng tròn đơn giản) | **Có sẵn 300+ hiệu ứng**; đổi 1 tham số trong `build.jsx` |
| Chỉnh tay bằng mắt | Không có giao diện | Mở `special.ecproj` trong EffectCraft để chỉnh, **nhưng** chỉnh tay sẽ mất khi sinh lại từ scene. Quy tắc: chỉnh trên GUI để tìm giá trị, rồi ghi số đó vào scene/adapter |
| Thay nhân vật thật của Dung | Thả thư mục PNG đúng `ART_SPEC.md`, không sửa code | Plate được cắt từ cùng asset, tự theo |

**Kết luận [SL]:** B rẻ để sửa và lặp, đúng vai lõi. EffectCraft đáng dùng cho vài giây "điểm nhấn" mỗi tập, nơi hiệu ứng có sẵn tiết kiệm nhiều công; giá phải trả là RAM ~2,7 GB và một bước chạy trên Windows.

## 4. Những gì S0 chứng minh được [KC]

- Từ PNG theo `ART_SPEC.md` → **rig tự động** (13 khớp từ chấm đỏ; chấm đỏ nằm trong nhiều mảnh vẫn chọn đúng nhờ quy tắc "gần pivot của cha nhất").
- **Một asset, nhiều instance**: 2 nhân vật trên màn hình là cùng `CHR-00001`, bản thứ hai đổi màu áo bằng override.
- **Animation tái sử dụng**: 4 clip (`idle`, `raise_fist`, `point`, `lift_throw`) nhắm vào profile `humanoid.34.v1`, không nhắm vào một nhân vật cụ thể.
- Hành động **neo vào câu thoại**, nhép miệng theo biên độ giọng, chớp mắt, nhân vật chuyển động 15 fps trên nền 30 fps (cảm giác cắt giấy).
- Đạo cụ gắn vào bàn tay theo khớp, rồi bay theo quỹ đạo vật lý khi thả.
- **Adapter EffectCraft** sinh cảnh từ dữ liệu của mình, chạy headless trên máy Dung bằng `effectcraft-cli script` + `render`. Tâm Ripple nhận tọa độ pixel, khớp đúng điểm rơi.

## 5. Vấn đề còn lại

| # | Vấn đề | Mức |
|---|---|---|
| I1 | Loudness ra −16,4 LUFS thay vì −14 (loudnorm một lượt trên clip ngắn). Dùng loudnorm hai lượt như pipeline L10 | Nhỏ |
| I2 | Glow trên lớp "far" làm sáng cả viền mái nhà, không chỉ cửa sổ. Cần tách cửa sổ ra lớp riêng hoặc tăng threshold | Nhỏ |
| I3 | Cận cảnh EffectCraft chưa có lớp tiền cảnh (đèn lồng nằm ngoài khung) | Nhỏ |
| I4 | Ripple còn nhẹ ở giây đầu (radius 7,5/45 tại 0,6 s) | Nhỏ |
| I5 | `build.jsx` lần đầu lỗi đường dẫn khi chạy bằng đường dẫn tương đối; đã sửa trong adapter. `run_special.ps1` giờ dừng khi build lỗi (lần đầu nó vẫn render ra video trống) | Đã sửa |
| I6 | Keyframe EffectCraft bị làm tròn về khung (0,35 s → 0,333 s); chest và ripple cùng làm tròn nên vẫn khớp | Ghi nhận |
| I7 | Nhân vật giả còn thô (tay xa bị thân che gần hết, không có biểu cảm mặt) | Chờ nhân vật thật của Dung |
| I8 | Chưa đo bản B trên máy Dung | Cần làm |

## 6. Đề xuất chốt (chờ Dung)

1. **TD-1 chốt:** B là lõi; EffectCraft là adapter cho "special shot", gọi qua `effectcraft-cli` (đã chạy được trên 0.25.1). Dữ liệu gốc luôn là scene JSON.
2. **Profile rig `humanoid.34.v1`** như `ART_SPEC.md` (13 khớp, slot đổi sprite cho mắt, miệng, bàn tay) dùng làm chuẩn cho P1.
3. Bước tiếp: Dung vẽ **một nhân vật thật** theo `ART_SPEC.md` để thay nhân vật giả (kiểm chứng quy trình vẽ → rig), đồng thời bắt đầu **P0 (thư viện asset)**.
