# Chuẩn vẽ nhân vật và nền cắt giấy

**Ngày:** 2026-11-29 · **Trạng thái:** Bản 0, sẽ chỉnh sau spike S0 (theo quyết định Q5: Dung tự vẽ).
**Mục tiêu:** vẽ **một lần**, hệ thống tự ráp và cử động được, dùng lại ở nhiều cảnh. Mọi quy định dưới đây là để máy đọc được file của Dung mà không phải chỉnh tay.

Chưa biết Dung vẽ bằng phần mềm nào (Krita, Photoshop, Clip Studio, Procreate…) → **câu hỏi A1** ở cuối. Quy định viết sao cho phần mềm nào xuất được PNG theo layer cũng dùng được.

## 1. Góc nhìn và khung (profile rig `humanoid.34.v1` cho S0)

- **Góc 3/4 quay sang phải** (kiểu sách tranh cắt giấy phổ biến). Quay trái = lật ngang tự động; nếu trang phục **không đối xứng** (huy hiệu, kiếm đeo một bên) thì ghi chú để vẽ thêm bản quay trái sau.
- **Canvas mỗi nhân vật:** 2000 × 2000 px, nền trong suốt. Nhân vật đứng thẳng, **chân chạm đường y = 1900**, giữa nhân vật ở x = 1000. Chiều cao người lớn chuẩn ≈ 1600 px (để video 1080p vẫn nét khi phóng to).
- **Tư thế gốc (rest pose):** đứng thẳng, tay buông hơi rời thân (~10°), chân hơi mở. Mọi animation tính từ tư thế này.

## 2. Danh sách mảnh (mỗi mảnh một layer, đúng tên)

| Layer | Bắt buộc ở S0 | Ghi chú |
|---|---|---|
| `torso` | ✓ | Thân + hông |
| `head` | ✓ | Đầu **không có** miệng và mắt |
| `hat` / `hair_back` | | Mũ, tóc sau (nằm sau đầu) |
| `eyes_open`, `eyes_closed` | ✓ / ✓ | Cùng vị trí, để chớp mắt |
| `mouth_closed`, `mouth_half`, `mouth_open` | ✓ | Cùng vị trí, để nói |
| `upper_arm_l`, `forearm_l`, `hand_l` | ✓ | `_l` = tay **xa** người xem |
| `upper_arm_r`, `forearm_r`, `hand_r` | ✓ | `_r` = tay **gần** người xem |
| `hand_r_point`, `hand_r_fist` | | Bàn tay thay thế (cùng chỗ với `hand_r`) |
| `thigh_l`, `shin_l`, `foot_l` | ✓ | |
| `thigh_r`, `shin_r`, `foot_r` | ✓ | |
| `pivots` | ✓ | Xem §3 |

Thứ tự trước-sau (z) lấy theo **thứ tự layer trong file** (layer trên cùng = gần nhất). Tay/chân `_l` thường nằm dưới `torso`, `_r` nằm trên.

## 3. Khớp xoay (pivot) — quy tắc quan trọng nhất

1. **Vẽ chồng mép ở mỗi khớp:** đầu mảnh con phải **tròn** và lấn vào mảnh cha khoảng 40–80 px (ví dụ đầu trên của `forearm_r` là nửa hình tròn nằm dưới khuỷu của `upper_arm_r`). Khi xoay sẽ không hở khe.
2. **Đánh dấu pivot:** trên layer `pivots`, chấm **một chấm tròn đỏ thuần (#FF0000), đường kính ~12 px** ngay tâm mỗi khớp: cổ, vai ×2, khuỷu ×2, cổ tay ×2, hông ×2, gối ×2, cổ chân ×2. Không cần đặt tên chấm: hệ thống gán chấm cho khớp bằng cách tìm chấm nằm trong vùng chồng mép của hai mảnh tương ứng.
3. Nếu thiếu chấm, hệ thống thử lấy tâm vùng chồng mép giữa hai mảnh và **báo cho Dung kiểm tra**, không tự coi là đúng.

## 4. Xuất file

- Xuất **mỗi layer thành một PNG cùng kích thước canvas 2000×2000** (giữ nguyên vị trí, không cắt sát mép). Tên file = tên layer: `upper_arm_r.png`.
  - Photoshop: *File → Export → Layers to Files* (PNG-24, transparency).
  - Krita: *Tools → Scripts → Export Layers* (hoặc plugin tương đương) — sẽ kiểm tra lại khi biết Dung dùng gì.
- Giữ **file gốc nhiều layer** (`.psd` / `.kra`…) cùng thư mục: đây là **original**, PNG là **production**. Thư viện lưu cả hai.
- Một nhân vật = một thư mục: `D:\PaperStudio\library\inbox\colonial-sailor\` gồm file gốc + các PNG + (tùy chọn) `notes.txt` ghi nguồn tham khảo trang phục (lấy từ B2 trong `SCRIPT_WORKFLOW.md`).

## 5. Phong cách "giấy"

- Màu **phẳng**, 2–3 tông mỗi vùng, ít gradient. Viền: tùy Dung, nhưng **giữ thống nhất mọi nhân vật**.
- **Không** tự vẽ bóng đổ dưới mảnh và **không** phủ vân giấy lên từng mảnh: hệ thống thêm vân giấy, bóng đổ ngắn, mép cắt hơi trắng đồng loạt khi render, để mọi asset cùng một chất và chỉnh được về sau. (Nếu Dung muốn vân giấy vẽ tay riêng, nói trước để S0 thử cả hai.)
- Bảng màu mỗi nhân vật ghi lại (5–8 mã màu) để variant sau giữ đúng.

## 6. Nền (background) nhiều lớp

- Canvas **3840 × 2160** (gấp đôi 1080p, cho phép pan/zoom). Lớp riêng, đúng tên: `sky`, `far`, `mid`, `near`, `fg` (tiền cảnh, có thể đè lên nhân vật). Tối thiểu 3 lớp: `sky`, `mid`, `fg`.
- Lớp xa nên **rộng hơn** khung một chút (ví dụ `sky` 4400 px) để parallax không lộ mép.
- Vẽ **đường sàn** (nơi chân nhân vật đứng) trên layer `ground_line` bằng một nét đỏ #FF0000 mảnh: hệ thống đặt nhân vật lên đó.

## 7. Đạo cụ (prop)

- Canvas vừa vật, nền trong suốt. Nếu cầm được: chấm pivot đỏ ở **điểm cầm** trên layer `pivots` (sẽ gắn vào `hand_r`).

## 8. Danh sách kiểm tra trước khi giao file

- [ ] Đủ layer bắt buộc, đúng tên, canvas 2000×2000 (nhân vật) / 3840×2160 (nền).
- [ ] Mỗi khớp có chồng mép tròn và một chấm đỏ.
- [ ] Mắt/miệng thay thế nằm đúng cùng một chỗ.
- [ ] Không có pixel thừa mờ ngoài mảnh (xóa sạch nền).
- [ ] Có file gốc nhiều layer.

## 9. Câu hỏi cho Dung
- **A1.** Dung vẽ bằng phần mềm nào và trên thiết bị nào (bảng vẽ, iPad)?
- **A2.** Góc 3/4 quay phải có hợp phong cách Dung muốn không, hay Dung thích góc nghiêng hẳn (profile) / chính diện?
- **A3.** Nhân vật đầu tiên cho S0: đề xuất **một thủy thủ / người dân Boston 1773** (khớp tập pilot). Dung muốn nhân vật khác?
