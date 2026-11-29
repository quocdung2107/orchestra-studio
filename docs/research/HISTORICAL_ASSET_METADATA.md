# Metadata lịch sử cho asset

**Ngày:** 2026-11-29 · Nhãn: [KC] đã kiểm chứng, [SL] suy luận, [GĐ] đề xuất.

Mục tiêu: AI **không thể** chọn asset sai thời kỳ khi cảnh yêu cầu chính xác lịch sử. Ví dụ master prompt: lính Nội chiến (1861–1865) không được vào cảnh Cảng Boston 1773 dù cả hai cùng tag "American soldier".

## 1. Trường dữ liệu

```json
"historical_context": {
  "periods": ["us.colonial.late"],
  "start_year": 1760, "end_year": 1780,
  "year_precision": "approx",
  "regions": ["us.new_england", "us.massachusetts.boston"],
  "facets": {
    "clothing": "18c_working_class_maritime",
    "uniform": null, "architecture": null,
    "transport": null, "weapon_tool": null, "flag_symbol": null
  },
  "accuracy": "researched",
  "simplifications": ["Màu áo đơn giản hóa thành 2 tông", "Không có cúc áo"],
  "known_inaccuracies": [],
  "sources": [{"title": "...", "url": "...", "accessed": "2026-11-29", "note": "..."}],
  "reviewed_by": "dung", "reviewed_at": "2026-11-29"
}
```

- `periods`: từ vựng có kiểm soát, phân cấp bằng dấu chấm (gợi ý ban đầu, cần Dung/nguồn sử xác nhận [GĐ]):
  `us.colonial.early` (1607–1689), `us.colonial.late` (1690–1763), `us.revolution` (1763–1789), `us.early_republic` (1789–1815), `us.antebellum` (1815–1860), `us.civil_war` (1861–1865), `us.reconstruction` (1865–1877)… cùng `timeless` cho vật không mang dấu thời kỳ (thùng gỗ, đá, cây).
- `accuracy` (độ tin): `verified` (đối chiếu nguồn sơ cấp/bảo tàng), `researched` (có nguồn thứ cấp đáng tin), `plausible` (hợp lý, chưa có nguồn), `stylized` (cố ý cách điệu, chỉ dùng cho cảnh không đòi chính xác), `unknown`.
- `facets`: một asset có thể chính xác về quần áo nhưng không có vũ khí; mỗi facet có thể có khoảng năm riêng nếu cần (`facets.flag_symbol = {"id": "flag.us.13_star", "from": 1777}`).

## 2. Quy tắc tương thích (bộ lọc cứng ở bước 5 của retrieval)

Scene khai báo `historical_context = {year: 1773, region: "us.massachusetts.boston", strictness: "strict" | "lenient" | "off"}`.

| Quy tắc | strict | lenient |
|---|---|---|
| Khoảng năm của asset phải chứa năm của scene (asset `timeless` luôn qua) | Bắt buộc | Cho phép lệch ±15 năm, kèm cảnh báo |
| Facet nhạy cảm (`uniform`, `flag_symbol`, `weapon_tool`) phải khớp năm **không dung sai** | Bắt buộc | Bắt buộc |
| `accuracy ∈ {verified, researched}` | Bắt buộc | Cho phép `plausible`, `stylized` |
| `accuracy = unknown` | Loại | Chỉ khi Dung duyệt tay |
| Vùng phải giao nhau (cha-con trong cây vùng tính là giao) | Bắt buộc | Cảnh báo |

Kết quả loại phải có **lý do đọc được**: "Bị loại: CHR-00057 'Union Infantryman' 1861–1865 không chứa 1773". Ví dụ đúng thực tế [KC kiến thức sử phổ thông]: Lục quân Lục địa (Continental Army) thành lập 1775, nên đồng phục Continental không hợp lệ cho cảnh Tiệc trà Boston 1773; cờ 13 sao theo Flag Resolution 1777.

## 3. Ngăn AI vượt rào

- AI chỉ **đề xuất** yêu cầu (loại asset, năm, vùng, vai trò). Bộ lọc lịch sử là code tất định trong registry; AI không có tool nào bỏ qua được.
- Không có asset hợp lệ → báo "thiếu asset" kèm yêu cầu cụ thể, không hạ chuẩn ngầm.
- Hạ `strictness` của một scene là quyết định của Dung, có ghi lịch sử.

## 4. Ngoài asset: độ chính xác của lời kể (rủi ro thật, ngoài phạm vi P0)

Asset đúng thời kỳ chưa đủ: lời kể tiếng Anh do AI viết có thể sai sự kiện. Đề xuất cho P3: mỗi câu khẳng định sự kiện trong kịch bản gắn `source_ids`; câu không có nguồn bị đánh dấu cần Dung duyệt.

## 5. Cách tổ chức công việc nghiên cứu lịch sử

Metadata lịch sử tốn thời gian hơn vẽ. Đề xuất: mỗi **production** đi kèm một "historical brief" (năm, nơi, trang phục, kiến trúc, cờ, phương tiện + nguồn), và asset được nhập theo brief đó, nên nghiên cứu một lần dùng cho nhiều asset.
