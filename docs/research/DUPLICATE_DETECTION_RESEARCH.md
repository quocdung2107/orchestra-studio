# Nghiên cứu phát hiện trùng lặp asset

**Ngày:** 2026-11-29 · Nhãn: [KC] đã kiểm chứng, [SL] suy luận, [GĐ] đề xuất.

Nguyên tắc: **phát hiện là cảnh báo, không phải phán quyết.** Không tự xóa, không tự gộp. Mọi phát hiện thành một bản ghi `duplicate_findings` có trạng thái `open → resolved` và quyết định được ghi lịch sử.

## 1. Năm mức và cách làm

| Mức | Dấu hiệu | Kỹ thuật | Độ tin | Pha |
|---|---|---|---|---|
| A. Trùng chính xác | Cùng byte | SHA-256 của file (đã có trong `media/store.py`) | Tuyệt đối | **P0** |
| B. Trùng kỹ thuật | Cùng kích thước, loại, thời lượng, cấu trúc lớp/rig | So bộ "chữ ký kỹ thuật" (`w×h`, mime, số mảnh, tên khớp, `duration_ms`) | Thấp, chỉ để gợi ý | P1 |
| C. Gần trùng về hình | Lưu lại khác nén, resize, đổi màu nhẹ | dHash 64-bit trên ảnh đã ghép lên nền xám cố định + dHash trên **mặt nạ alpha** (silhouette) + histogram màu chủ đạo; khoảng cách Hamming | Trung bình | P1 |
| D. Trùng ngữ nghĩa | Cùng nhân vật, khác tên file (`sailor.png`, `colonial_sailor_final.png`) | Chuẩn hóa tên (bỏ `final`, `new2`, `v3`, số, dấu), so với canonical name + alias; trùng metadata lịch sử + loại; (tùy chọn) Qwen vision mô tả ảnh rồi so | Thấp–trung bình | P1 (tên), P3 (AI) |
| E. Trùng animation | Cùng chuyển động, khác tên hoặc tốc độ | Chuẩn hóa thời gian về 0–1, lấy mẫu lại 32 điểm mỗi kênh, so khoảng cách trung bình trên các kênh cùng tên khớp | Trung bình | P2 |

### Vì sao không dùng pHash ảnh thường cho PNG cắt giấy [SL]
Asset cắt giấy có nền trong suốt. Nếu chuyển sang xám mà bỏ alpha, mọi vùng trong suốt thành cùng một màu và hai nhân vật khác nhau có thể cho hash gần nhau. Vì vậy hash cả **hình đã ghép nền cố định** lẫn **silhouette**. Hai asset chỉ bị cảnh báo khi cả hai khoảng cách đều nhỏ (ngưỡng ban đầu [GĐ]: ≤ 6/64 bit cho hình, ≤ 8/64 cho silhouette; hiệu chỉnh bằng bộ fixture ở P1).

## 2. Phân biệt kết quả

| Kết luận | Nghĩa | Hành động trong hệ thống |
|---|---|---|
| Exact duplicate | Cùng byte với file đã có | Không tạo asset mới; trả về asset hiện có; tùy chọn thêm alias / ghi nguồn thứ hai vào provenance |
| Revision | Cùng thiết kế, đã sửa/cải thiện | Version mới của **cùng ID** |
| Variant | Cùng danh tính, cố ý khác ngoại hình (áo khoác, ban đêm, ướt) | **ID mới** + quan hệ `variant_of` (scene cần chọn đúng bản) |
| Alternative design | Thiết kế khác cho cùng vai trò | ID mới + quan hệ `alternative_to` |
| Related | Phục vụ mục đích gần giống nhưng khác vật | ID mới + `related_to` (tùy chọn) |
| Rejected | Không nhập | Ghi lý do; file gốc vẫn ở `inbox` của Dung, không xóa |

Quy tắc chọn **revision vs variant**: nếu sau khi có bản mới, mọi production mới đều nên dùng bản mới thì là revision. Nếu cả hai bản đều còn được chọn tùy cảnh thì là variant.

## 3. Luồng P0 (chỉ mức A)

```
import file
  → tính sha256 (đọc theo khối 1 MB)
  → tra bảng files(sha256)
     ├─ có: dừng, in "Đã có: CHR-00042@1 'Colonial Sailor' (vai trò: original)".
     │      Không tạo record. Ghi finding (kind=exact, resolution=reuse) để có lịch sử.
     └─ không: ghi vào CAS (.part → rename), tạo asset + version 1 ở trạng thái IMPORTED
```
Trường hợp file trùng một **mảnh** của character khác: cũng báo, vì có thể là mảnh dùng chung.

## 4. Kiểm thử cần có
- Cùng file khác tên/khác thư mục → trùng (P0).
- Một byte khác → không trùng ở mức A (P0).
- PNG lưu lại bằng công cụ khác (metadata khác, pixel giống) → không trùng A, trùng C (P1).
- Hai nhân vật khác nhau cùng kích thước, cùng nền trong suốt → **không** bị báo C (P1).
- `sailor.png` vs `sailor_new2.png` → gợi ý D (P1).
- Clip `wave` và `wave_fast` (cùng đường cong, khác độ dài) → trùng E (P2).
