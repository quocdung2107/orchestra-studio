# Nghiên cứu DAM (Digital Asset Management) cho studio nhỏ

**Ngày:** 2026-11-29 · Nhãn: [KC] đã kiểm chứng, [SL] suy luận, [GĐ] đề xuất.

Nguồn khái niệm: các hệ DAM/MAM phổ biến (ResourceSpace, Adobe AEM Assets, Shotgrid/Flow, Kitsu, ftrack) và chuẩn metadata Dublin Core / IPTC / XMP. Các khái niệm dưới đây là kiến thức chung của ngành [SL], không trích từ một tài liệu cụ thể nào trong lượt này.

## 1. Khái niệm nào cần, khái niệm nào là phức tạp thừa

| Khái niệm DAM | Dùng ở studio 1 người? | Mức | Cách làm gọn |
|---|---|---|---|
| ID duy nhất, bất biến | **Bắt buộc** | P0 | `CHR-00042`, cấp bởi DB, không tái dùng (bảng `id_counters`) |
| Metadata schema có validate | **Bắt buộc** | P0 | Pydantic, một record chung + phần mở rộng theo loại |
| Phân loại (category) + tag | Bắt buộc | P0 | Category 1 cấp + tag tự do có từ vựng gợi ý; không dựng cây category sâu |
| Version | **Bắt buộc** | P0 | Version nguyên tăng dần (`@1`, `@2`); version cũ không bao giờ bị xóa |
| Provenance (nguồn gốc) | **Bắt buộc** | P0 | Trường `provenance` + `license` riêng, bắt buộc khi nhập |
| License / attribution | **Bắt buộc** (YouTube kiếm tiền) | P0 | `license_status` độc lập với `status` duyệt hình |
| Dependency (asset dùng asset) | Cần | P1 | Bảng `relationships` (`part_of`, `uses_rig`, `variant_of`…) |
| Lifecycle (trạng thái) | Bắt buộc | P0 | 8 trạng thái theo master prompt, chuyển trạng thái có kiểm tra |
| Retirement / archive | Cần, đơn giản | P0 | `DEPRECATED` / `ARCHIVED` là trạng thái, không di chuyển file |
| Duplicate detection | **Bắt buộc** | P0 exact, P1 near | Xem `DUPLICATE_DETECTION_RESEARCH.md` |
| Search | Bắt buộc | P0 cơ bản | SQLite FTS5 + lọc |
| Relationship graph | Cần ở dạng bảng cạnh | P1 | Bảng cạnh có kiểu; không cần graph DB |
| Check-in/check-out, khóa file | **Thừa** | — | Một người dùng; file bất biến nên không có xung đột ghi |
| Workflow nhiều người duyệt, phân quyền | Thừa | — | Chỉ ghi `approved_by` (Dung hoặc agent) |
| Rendition tự động nhiều cỡ | Thừa | — | Chỉ 1 thumbnail + 1 preview |
| Metadata nhúng XMP vào file | Thừa | — | Metadata ở DB + manifest; không sửa file gốc |
| Tìm kiếm vector | Chưa cần | Sau P3, nếu có ca thật | Embedding local qua Ollama |
| Cloud sync, CDN | Thừa | — | Local-first; backup ra ổ khác |

## 2. Bài học từ pipeline phim hoạt hình (Shotgrid/Kitsu) [SL]

- Tách **asset** (thứ được làm một lần) khỏi **shot/scene** (nơi asset được dùng). Đúng với nguyên tắc "one canonical asset — many scenes".
- Scene chỉ giữ **tham chiếu + override**; không chép asset. Production **ghim version** (`CHR-00042@3`) để render lại sau này ra đúng kết quả cũ.
- "Published" version là bất biến; sửa = version mới.
- Mọi thay đổi trạng thái có nhật ký (ai, khi nào, kiểm tra nào đã qua).

## 3. Khác biệt riêng của thư viện cắt giấy lịch sử

- Một character không phải một file mà là **bộ mảnh** (đầu, thân, tay trái/phải, bàn tay, chân, miệng theo âm vị…) + **rig**. Danh tính gắn với bộ, không gắn với từng PNG. Mảnh là file trong version của character, không phải asset riêng (trừ khi mảnh được dùng chung giữa nhiều character, ví dụ bộ bàn tay chuẩn, khi đó là asset `MATERIAL`/`PROP` riêng và liên kết `uses_part`).
- Metadata lịch sử là bộ lọc cứng (xem `HISTORICAL_ASSET_METADATA.md`), không chỉ là tag.
- License quan trọng ngang chất lượng hình: video đăng YouTube có kiếm tiền, nên một asset "đẹp nhưng không rõ license" không được vào production thật.

## 4. Kết luận

Làm 7 thứ ở P0: ID, schema, version, lifecycle, provenance + license, exact duplicate, search cơ bản. Dời quan hệ, near-duplicate, preview sang P1. Bỏ hẳn những gì phục vụ nhiều người dùng.
