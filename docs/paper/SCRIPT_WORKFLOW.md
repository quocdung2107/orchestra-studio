# Lộ trình kịch bản — từ ý tưởng đến kịch bản khóa

**Ngày:** 2026-11-29 · **Trạng thái:** Đề xuất (theo quyết định Q4 của Dung)
**Nguyên tắc:** Claude viết bản nháp, **Dung chỉnh sửa và duyệt ở từng cổng**, kịch bản được **khóa** rồi mới dựng phim. Lời kể tiếng Anh; Dung làm việc bằng tiếng Việt.

## 1. Tổng quan

```
B1 Ý tưởng & mục tiêu ──► B2 Hồ sơ lịch sử ──► B3 Dàn ý (beat sheet)
        G1                      G2                     G3
                                                        │
B6 Phân cảnh (shot list) ◄── B5 Kiểm chứng sự kiện ◄── B4 Lời kể song ngữ
        G6                      G5                     G4
        │
        ▼
B7 Danh sách asset cần có ──► B8 KHÓA KỊCH BẢN ──► (dựng phim)
        G7                      G8
```

- **Gx** là cổng duyệt: Dung đọc, sửa, rồi ghi "duyệt Gx". Chưa duyệt thì không sang bước sau.
- Mỗi bước sinh **một file** có số phiên bản trong `D:\PaperStudio\productions\<slug>\script\`. Không ghi đè: sửa lớn thì tạo `_v2`.
- Quay lại bước trước luôn được, nhưng các bước sau bước đó phải duyệt lại (bảng ảnh hưởng ở §4).

## 2. Từng bước

### B1 — Ý tưởng và mục tiêu học tập (`01_brief.md`)
- **Claude viết:** chủ đề, câu hỏi trung tâm của tập ("Why did colonists throw tea into Boston Harbor?"), khán giả (gia đình, trẻ ~8–14 tuổi xem cùng người lớn), độ dài mục tiêu, **3 điều người xem phải nhớ**, giọng kể, 2–3 cách mở đầu (hook) để Dung chọn.
- **Dung quyết:** chủ đề, độ dài, hook, những gì **không** đưa vào.
- **G1 đạt khi:** có 1 câu hỏi trung tâm, 3 mục tiêu, độ dài.

### B2 — Hồ sơ lịch sử (`02_historical_brief.md`)
- **Claude viết:** mốc thời gian, địa điểm, nhân vật thật/hư cấu, trang phục theo tầng lớp, kiến trúc, phương tiện, cờ/biểu tượng, **những hiểu lầm phổ biến cần tránh**, danh sách nguồn (ưu tiên nguồn sơ cấp, bảo tàng, Library of Congress, National Park Service, sách giáo khoa uy tín), mỗi nguồn có mã `S1, S2…`.
- **Dung quyết:** độ chặt lịch sử của tập (`strict` / `lenient`), nhân vật hư cấu nào được phép.
- **Đầu ra phụ:** đây chính là tài liệu tham khảo khi Dung **vẽ nhân vật**, và là nguồn cho `historical_context` của asset.
- **G2 đạt khi:** mỗi thông tin dùng để vẽ có ít nhất một nguồn.

### B3 — Dàn ý (`03_outline.md`)
- **Claude viết:** 5–8 beat theo khung: Hook (0–10 s) → Bối cảnh → Mâu thuẫn → Cao trào → Kết quả → Bài học/câu hỏi mở. Mỗi beat: mục đích, ý chính, thời lượng ước tính, hình ảnh chủ đạo.
- **Dung quyết:** thứ tự, cắt/gộp beat, nhịp.
- **G3 đạt khi:** tổng thời lượng các beat nằm trong ±10% độ dài mục tiêu.

### B4 — Lời kể song ngữ (`04_narration.md`)
- **Claude viết:** bảng hai cột cho từng câu: **EN (bản chính, sẽ được đọc)** | **VI (để Dung đọc hiểu, không đọc lên)**. Mỗi câu có mã `N01, N02…`, mã beat, và mã nguồn `[S3]` nếu là câu khẳng định sự kiện.
- **Quy tắc viết tiếng Anh:** độ dài theo nhịp, không ép trần: phần lớn câu dưới 20 từ, câu dài hơn vẫn tốt nếu có dấu phẩy để nghỉ hơi (tránh quá 20 từ liền không dấu, và câu trên 35 từ); từ vựng khoảng lớp 6–8, thì quá khứ đơn, tránh thành ngữ khó, không bạo lực chi tiết; chủ đề nhạy cảm (nô lệ, người bản địa, chiến tranh) nói thẳng, tôn trọng, không né tránh nhưng không giật gân (chuẩn biên tập do Dung chốt).
- **Thời lượng:** tính theo ~150 từ/phút (sẽ đo lại bằng giọng Kokoro thật ở S0).
- **Cách Dung chỉnh:**
  - Sửa trực tiếp cột EN nếu muốn; **hoặc**
  - Sửa/ghi chú ở cột VI (ví dụ "nhấn mạnh thuế trà hơn") và Claude viết lại câu EN tương ứng, trình bày **bản trước / bản sau** để Dung duyệt.
  - Câu nào Dung đã khóa tay thì đánh dấu `🔒`; Claude không được sửa câu đó trong các lượt sau.
- **G4 đạt khi:** Dung đọc toàn bộ cột EN (hoặc nghe bản TTS thử) và duyệt.

### B5 — Kiểm chứng sự kiện (`05_fact_check.md`)
- **Claude làm:** liệt kê **mọi câu khẳng định sự kiện** (năm, số liệu, ai làm gì, trích dẫn), mỗi câu: nguồn, mức tin (`verified`/`researched`/`uncertain`), ghi chú nếu các nguồn mâu thuẫn. Câu không có nguồn bị đánh dấu ⚠.
- **Dung quyết:** với mỗi ⚠: bỏ, viết lại mềm hơn ("Many historians believe…"), hoặc tìm thêm nguồn.
- **G5 đạt khi:** không còn ⚠ nào chưa xử lý. Trích dẫn nguyên văn phải có nguồn sơ cấp.

### B6 — Phân cảnh (`06_shot_list.md` + `06_shot_list.yaml`)
- **Claude viết:** chia lời kể thành scene. Mỗi scene:

```yaml
- scene: SC03
  beats: [B3]
  narration: [N07, N08, N09]
  duration_s: 14
  year: 1773
  place: "Griffin's Wharf, Boston"
  background: "boston harbor dock, night"        # mô tả, chưa phải ID
  characters:
    - role: "colonist disguised as Mohawk"   # vai, không phải tên file
      count: 3
      actions: [walk, lift_crate, throw]     # chỉ dùng từ trong từ điển hành động (§3)
    - role: "british sailor"
      count: 1
      actions: [idle, look_around]
  props: [tea chest, lantern]
  camera: "slow pan right, end close on tea chest splash"
  on_screen_text: "December 16, 1773"
  sfx: [water splash, crowd murmur]
  music: "tense, low"
  notes_for_artist: "Cải trang thô sơ, không phải trang phục bản địa chính xác (đúng sử)"
```

- **Dung quyết:** góc máy, số nhân vật, cảnh nào gộp để bớt việc vẽ.
- **G6 đạt khi:** mọi câu `N..` thuộc đúng một scene, mọi `actions` nằm trong từ điển.

### B7 — Danh sách asset cần có (`07_asset_needs.md`)
- **Claude tạo** từ B6 (khi có thư viện: tra tự động bằng `paperlib search`):

| Cần | Đã có trong thư viện | Hành động |
|---|---|---|
| Colonist (disguised), 3 bản | CHR-00003 "Colonist Man" 1760–1780 | Tạo **variant** cải trang (vẽ thêm đầu + áo khoác) |
| British sailor | — | **Vẽ mới** theo ART_SPEC |
| Tea chest | — | Vẽ mới (prop) |
| Animation `throw` | — | Cần tạo animation mới cho `humanoid.34.v1` |

- Đây chính là **danh sách việc vẽ của Dung**, sắp theo thứ tự cảnh xuất hiện nhiều nhất trước.
- **G7 đạt khi:** Dung chấp nhận danh sách (hoặc sửa B6 để giảm việc vẽ).

### B8 — Khóa kịch bản (`08_locked.md`)
- Gộp B4 + B6 thành một bản **khóa**, ghi ngày, phiên bản, mã băm nội dung.
- Mọi sửa sau khóa = **revision** mới có bảng ảnh hưởng (scene nào, asset nào, voice nào phải làm lại).
- Từ đây mới sang dựng: thu giọng (TTS), dựng scene, render.

## 3. Từ điển hành động (vocabulary)

Kịch bản chỉ được dùng những hành động có trong từ điển, để B6 ánh xạ được sang Animation Library sau này. Bản đầu (sẽ mở rộng khi thêm animation):

`idle, walk, run, stop, turn, wave, nod, shake_head, talk, point, sit, stand, look_around, lift, carry, throw, push, pull, raise_fist, cheer, read, write, salute, march, row`

Hành động ngoài từ điển → Claude ghi `NEW_ACTION:<tên>` và đưa vào B7 như một animation cần tạo.

## 4. Sửa bước trước thì phải duyệt lại gì

| Sửa ở | Duyệt lại |
|---|---|
| B1 | Tất cả |
| B2 | B4 (câu dính tới thông tin đã đổi), B5, B6 (trang phục/bối cảnh), B7 |
| B3 | B4–B7 |
| B4 | B5 (câu đã sửa), B6 (thời lượng), B8 |
| B6 | B7, B8 |

## 5. Làm ngay bây giờ hay chờ phần mềm?

| Giai đoạn | Cách chạy lộ trình |
|---|---|
| **Ngay bây giờ (song song S0/P0)** | Thủ công: Dung yêu cầu trong project chat ("viết B1 cho tập Boston Tea Party"), Claude tạo file vào `D:\PaperStudio\productions\pilot-boston-1773\script\`, Dung sửa bằng VS Code/Word, ghi "duyệt G1". Không cần code |
| P0–P1 | B7 tra thư viện bằng `paperlib search` |
| P3 | Lộ trình thành **production workflow trong Orchestra**: mỗi bước là một task của agent Scriptwriter (Claude), mỗi cổng là một Approval có sẵn; giao diện tiếng Việt hiển thị bảng song ngữ, nút "duyệt", khóa câu `🔒` |
| P4 | B8 khóa xong → sinh voice (Kokoro) theo từng `N..`, phụ đề EN từ đúng câu đã khóa |

## 6. Ước lượng thời gian của Dung cho một tập 3 phút [GĐ]

| Bước | Dung (đọc + sửa) |
|---|---|
| B1–B3 | 1 buổi |
| B4–B5 | 1–2 buổi |
| B6–B7 | 1 buổi |
| **Tổng kịch bản** | **3–4 buổi** (chưa kể vẽ) |

Đề xuất tập pilot: **"The Boston Tea Party (1773)"**, 2–3 phút. Lý do: một địa điểm chính, ít nhân vật, có sẵn ví dụ lịch sử trong master prompt (cảng Boston, thủy thủ), nhiều nguồn công khai.
