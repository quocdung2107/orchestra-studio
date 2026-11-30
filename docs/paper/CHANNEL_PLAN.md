# Kế hoạch kênh YouTube "American History Paper Stories" — sản xuất bằng gói Claude Pro

**Ngày:** 2026-11-30 · **Trạng thái:** Đề xuất, chờ Dung duyệt · Thay thứ tự lộ trình trong `PROPOSAL.md` §10.4 (xem §9)
Nhãn: **[KC]** đã kiểm chứng (có nguồn), **[SL]** suy luận, **[GĐ]** giả định/cần đo.

## 0. Tóm tắt

- **Mục tiêu mới (Dung, 2026-11-30):** có kênh YouTube sớm. Claude đảm nhận cả tạo hình nhân vật. Dung hỗ trợ: chọn chủ đề cùng Claude, duyệt, tải video lên.
- **Trả lời thẳng câu "1 tuần làm được bao nhiêu tập 12–15 phút với gói Pro":**
  - Anthropic **không công bố** số tin nhắn hay token của gói Pro. Chỉ biết có giới hạn theo phiên 5 giờ, giới hạn tuần, và chat với Claude Code **dùng chung** một hạn mức [KC, trang hỗ trợ chính thức 30/10/2026]. Vì vậy mọi con số dưới đây là **ước tính cần đo**.
  - Ước tính của mình [GĐ]: **tuần 1–2 dùng hết cho việc dựng công cụ**. Sau đó **1 tập/tuần** chắc chắn làm được. **2 tập/tuần** khi thư viện nhân vật và cảnh đã đủ dùng lại (khoảng sau tập 4–6). Trên 2 tập/tuần thì khó trong gói Pro, và cũng không nên vì rủi ro chính sách YouTube (§6).
  - Lý do làm được: phần nặng (vẽ khung hình, giọng đọc, render) chạy bằng **CPU, không tốn token**. Token chỉ tốn cho viết kịch bản, kiểm chứng sự kiện, phân cảnh, và tạo asset mới.
- **Kinh tế, nói thẳng:** YouTube trả tiền khi kênh vào được YPP. Theo nguồn thứ ba trích blog YouTube, người đăng ký mới **từ 01/02/2027** cần 1.000 subscriber và **8.000 giờ xem**/12 tháng. Kênh mới gần như chắc chắn chưa đạt trước mốc đó. Với RPM giáo dục khoảng 3–10 USD, để trả 20 USD/tháng cần khoảng 2.000–7.000 lượt xem/tháng **sau khi** đã được bật kiếm tiền. **Nhiều khả năng 6–12 tháng đầu kênh chưa tự trả được gói Pro** [SL]. Đề xuất coi giai đoạn đầu là đầu tư, đo chỉ số giữ chân người xem, rồi mới quyết mở rộng.
- **Mở rộng nhiều kênh:** thiết kế theo "Style Pack + Topic Pack" (§5). Nhưng **chỉ mở kênh thứ hai khi kênh đầu chứng minh được chỉ số giữ chân**. Lý do: YouTube coi nội dung sản xuất hàng loạt theo khuôn là "generic/repetitive", có thể bị bỏ kiếm tiền, thậm chí bị xử lý theo chính sách spam [KC, nguồn thứ ba trích YouTube Help].
- **Bảng màu:** rút từ ảnh mẫu Dung gửi (§4.3): nền ngọc/xanh biển, giấy kem, nhấn cam đất và mù tạt.

## 1. Sự thật đã kiểm chứng (2026-11-30)

| Chủ đề | Nội dung | Nguồn |
|---|---|---|
| Hạn mức Pro | Giới hạn phiên 5 giờ + giới hạn tuần. Chat và Claude Code dùng chung. Có thể mua thêm usage credit theo giá API. **Không công bố số lượng** | support.claude.com (chính thức, 30/10/2026) |
| Giá Pro | 20 USD/tháng (17 USD nếu trả năm) | ai-toolbox.co (bên thứ ba, chưa đối chiếu trang giá) |
| Model | Opus tốn hạn mức nhiều hơn Sonnet | ai-toolbox.co (bên thứ ba) |
| YPP hiện tại | 1.000 sub + 4.000 giờ/12 tháng (hoặc 10 triệu lượt Shorts/90 ngày). Bậc fan-funding: 500 sub + 3.000 giờ | longformstudio.app, trích YouTube Help 72851 |
| YPP từ 01/02/2027 | Người đăng ký **mới**: 8.000 giờ/365 ngày hoặc 20 triệu Shorts/90 ngày | longformstudio.app, trích YouTube Blog 10/08/2026. **Cần đọc bản gốc** |
| Chính sách nội dung | Từ 7/2025 "repetitious" đổi thành "inauthentic". Giữa 2026 chia lại thành: Generic/Repetitive, Reused, Unsatisfying/Off-putting, AI personas về chủ đề nhạy cảm. Dùng AI **không bị cấm**. Nội dung tự động sản xuất hàng loạt có thể bị xử lý theo chính sách **spam** | channelterminated.com, kompozy.io (bên thứ ba) |
| Khai báo AI | Chỉ bắt buộc với nội dung tổng hợp **trông như thật**. Hoạt hình cắt giấy, kịch bản có AI hỗ trợ, thumbnail: không bắt buộc. Tên nút trong Studio đang mâu thuẫn giữa các nguồn ("AI use" hay "altered or synthetic") | channelterminated.com, kompozy.io |
| RPM | Education & Science: trung vị 10,22 USD (P25–P75: 2,31–19,50), mẫu 300 kênh toàn cầu. History CPM 5–9 USD (không rõ nguồn) | air.io, dev.to |

## 2. Tốn token ở đâu

| Công việc | Tốn token? | Ghi chú |
|---|---|---|
| Viết hồ sơ lịch sử, dàn ý, lời kể ~2.000–2.300 từ (12–15 phút ở ~150 từ/phút) | **Có**, vừa | Output ~15–25 nghìn token mỗi tập |
| Kiểm chứng sự kiện, tìm nguồn | **Có**, vừa–nhiều | Tìm web tốn nhiều |
| Phân cảnh ~90–120 shot (YAML) | **Có**, vừa | Có scene template thì gọn hơn nhiều |
| Tạo nhân vật/nền/đạo cụ **mới** bằng code | **Có, nhiều nhất** | Chi phí một lần cho mỗi asset, dùng lại mãi |
| Sửa lỗi pipeline, chạy lệnh | Có (Claude Code) | Giảm dần khi pipeline ổn định |
| Vẽ khung hình, giọng Kokoro, FFmpeg, QA | **Không** (CPU) | 15 phút video ≈ 27.000 khung × 78 ms ≈ 35–45 phút trên VM cloud [GĐ theo số S0] |
| Cảnh EffectCraft | Không (máy Dung) | Mỗi cảnh ~5,5 giây render cho 1 giây video, RAM ~2,7 GB [KC S0] |

### 2.1 Ước tính theo "phiên 5 giờ" [GĐ, sẽ đo thật ở tập pilot]

| Giai đoạn | Số phiên 5h dùng nhiều | Ghi chú |
|---|---|---|
| **Dựng một lần (C0)**: bộ nhân vật SVG, 6 scene template, pipeline tập dài, style guide, intro/outro/thumbnail | 8–14 phiên, rải trong **1,5–3 tuần** (giới hạn tuần quyết định) | Là phần tốn nhất |
| **Mỗi tập**, giai đoạn đầu (nhiều asset mới) | 3–5 phiên | Tập 1–3 |
| **Mỗi tập**, khi thư viện đủ dùng lại | 1,5–2,5 phiên | Từ khoảng tập 5 |

Cách giảm token, theo thứ tự hiệu quả:
1. **Scene template** thay cho dựng từng shot bằng tay (§4.2). Một shot chỉ còn 3–6 dòng YAML.
2. **Bộ nhân vật tham số (character kit)**: một kit trang phục thời kỳ cho ra nhiều nhân vật bằng cách đổi tham số, không vẽ lại.
3. Dùng **Sonnet** cho code và chạy lệnh; chỉ dùng Opus khi viết hoặc soát kịch bản nếu chất lượng cần.
4. Mỗi bước là một tác vụ ngắn, đầu vào là file (không kéo cả lịch sử chat dài).
5. Qwen local (`qwen3:4b`) cho việc nhỏ lặp lại như đặt tag hay kiểm định dạng. Lợi ích thấp, chỉ làm sau.

**Đo thế nào:** ở tập pilot, ghi số phiên 5h và % hạn mức tuần đã dùng sau mỗi bước (Claude Code hiển thị mức dùng). Sau tập pilot, sửa bảng này bằng số thật.

**Phương án nếu thiếu hạn mức trong tháng dựng công cụ:** (a) kéo dài C0 thêm 1–2 tuần; (b) mua usage credit cho riêng tháng đó; (c) nâng gói 1 tháng rồi hạ lại. Mình khuyến nghị (a), vì không tốn thêm tiền khi kênh chưa có thu.

## 3. Định dạng một tập 12–15 phút

**"Storybook documentary" cắt giấy:** người kể giọng ấm, nhịp vừa, nhiều chuyển cảnh nhẹ. Mục tiêu giữ chân: giữ ≥ 40% người xem ở phút thứ 3 [GĐ, chỉ số tự đặt].

| Phần | Thời lượng | Nội dung |
|---|---|---|
| Hook | 0:00–0:30 | Câu hỏi/khoảnh khắc kịch tính nhất + hứa hẹn ("By the end, you'll know why…") |
| Intro thương hiệu | 0:30–0:38 | Logo cắt giấy 8 giây, cố định mọi tập |
| 4–6 chương | ~2–3 phút/chương | Mỗi chương một câu hỏi nhỏ, có tiêu đề chương (chapter trên YouTube) |
| Tóm tắt "3 điều cần nhớ" | ~45 s | Thẻ giấy |
| Outro | ~20 s | Gợi ý tập sau, end screen |

**Tỉ lệ loại cảnh** (để giảm việc làm asset mà vẫn đa dạng):

| Template | % thời lượng | Asset cần |
|---|---|---|
| `map` — bản đồ giấy, đường đi, mũi tên, nhãn | 20% | 1 bản đồ nền cho mỗi vùng, dùng lại nhiều tập |
| `portrait_card` — chân dung public domain (Library of Congress…) trong khung giấy, zoom chậm | 15% | Ảnh PD, cần kiểm license |
| `document` — trích văn bản/thư/báo cổ, highlight câu | 10% | Ảnh PD hoặc tự dựng |
| `timeline` — dải thời gian, mốc rơi xuống | 5% | Không |
| `dialogue` — 1–3 nhân vật nói, cử chỉ | 30% | Nhân vật + nền |
| `tableau` — cảnh đông người/sự kiện, parallax, hiệu ứng | 15% | Nền + nhiều instance; có thể dùng EffectCraft |
| `title_card` — chương, câu hỏi, con số | 5% | Không |

Ước tính mỗi tập [GĐ]: 90–120 shot, **2–4 nhân vật mới**, 3–5 nền mới (từ tập 5 trở đi giảm còn 0–2 mỗi loại), 1–3 cảnh EffectCraft.

## 4. Thiết kế hệ thống sản xuất

### 4.1 Luồng hằng tuần (1 tập)

| Ngày | Claude | Dung (≈ 1 giờ cả tuần) |
|---|---|---|
| 1 | B1–B3: brief, hồ sơ lịch sử, dàn ý chương | 10 phút: chọn/duyệt chủ đề, hook |
| 2 | B4–B5: lời kể EN + bản VI song song, bảng kiểm chứng có nguồn | 20 phút: đọc bản VI, sửa ý, duyệt |
| 3 | B6–B7: phân cảnh bằng template, danh sách asset thiếu | — |
| 4 | Tạo asset mới bằng character kit/SVG, nhập thư viện | 5 phút: duyệt nhân vật mới (ảnh xem trước) |
| 5 | Giọng Kokoro, render (cloud hoặc máy Dung), cảnh EffectCraft, QA tự động, thumbnail 2–3 phương án, mô tả + nguồn + chapter | — |
| 6 | Báo cáo tập (trang xem trước: video, kịch bản song ngữ, checklist QA) | 15 phút: xem, chọn thumbnail, **tải lên YouTube** |
| 7 | Đọc số liệu YouTube Studio Dung gửi (giữ chân, CTR), ghi bài học | 5 phút: chụp màn hình Analytics |

Dung cần đóng góp thật (chọn chủ đề, góc nhìn, duyệt) không chỉ vì chất lượng. Đây còn là **bằng chứng "human contribution"** mà chính sách YouTube nhìn vào [SL theo §1].

### 4.2 Thành phần phần mềm (dùng lại S0 và nền tảng cũ)

| Thành phần | Từ đâu | Việc cần làm |
|---|---|---|
| `episode.yaml` (kịch bản khóa + shot list theo template) | Mới, mở rộng `scene.json` S0 | Schema + kiểm tra hợp lệ |
| Scene template (7 loại §3) | Mới | Mỗi template là một hàm Python nhận tham số; **lõi B** |
| Renderer B tập dài | `spikes/s0/render_b.py` | Render **theo từng shot** (song song, render lại riêng shot sửa), bộ nhớ ổn định, ghép bằng FFmpeg |
| Character kit SVG | Mới | Trang phục/khuôn mặt/tóc/thân theo tham số → xuất PNG theo `ART_SPEC.md` → rig tự động như S0. Cần một bộ vẽ SVG→PNG (chọn khi làm: resvg hoặc tương đương, kiểm license + Windows) [GĐ] |
| Thư viện asset tối thiểu | P0 trong `PROPOSAL.md` | **Thu nhỏ**: ID, sha256, license, metadata lịch sử. Bỏ near-duplicate và UI ở giai đoạn này |
| EffectCraft adapter | `spikes/s0/ec_adapter.py` | Thành một template `fx_special`, chạy trên máy Dung |
| Giọng | `voice.py` (Kokoro) | Chọn 1 giọng kênh cố định; chuẩn hóa số/năm cho tiếng Anh; nghe thử 3 giọng |
| QA | Ý tưởng QA L10 (ffprobe, loudness, WER) | Loudnorm 2 lượt (sửa lỗi −16,4 LUFS), kiểm phụ đề, kiểm license mọi asset |
| Nhạc nền | YouTube Audio Library hoặc nhạc CC0 có giấy phép rõ | Lưu license vào thư viện |
| Thumbnail | Dùng compositor B | Template 1280×720: nhân vật + chữ lớn + bảng màu kênh |
| Trang duyệt tập | HTML tĩnh sinh ra mỗi tập | Video, kịch bản song ngữ, QA, nút tải file mô tả |
| UI Orchestra | Đã có | **Chưa đụng** giai đoạn này. Giao diện tiếng Việt hiện tại của Dung là trang duyệt tập + chat |

### 4.3 Bảng màu kênh (rút từ ảnh mẫu Dung gửi 2026-11-30)

Rút bằng k-means 10 cụm trên ảnh mẫu (thuyền buồm cắt giấy), cộng lấy mẫu riêng các màu nhấn bão hòa. Phong cách ảnh: giấy thủ công có sợi, mép xé, nền giấy màu nước xanh ngọc, sóng nhiều lớp, tiền cảnh lá cây.

| Vai trò | Hex | % ảnh | Dùng cho |
|---|---|---|---|
| Trời ngọc | `#9FCBCD` | 13% | Trời ban ngày, nền sáng |
| Ngọc chính | `#83AFB0` | 17% | Nền chủ đạo, khung |
| Ngọc xám | `#668786` | 10% | Lớp xa, núi, bóng |
| Biển sâu | `#3A555C` | 10% | Sóng giữa, nền tối của thẻ chữ sáng |
| Đêm/mực xanh | `#192D3D` / `#1D2830` | 8–11% | Sóng gần, cảnh đêm, chữ trên nền sáng |
| Giấy kem | `#F1EBDC` | 9% | Mây, buồm, thẻ, phụ đề |
| Giấy da | `#DAC19A` | 6% | Gỗ sáng, tài liệu, bản đồ |
| Cam đất | `#C26639` | 4% | **Nhấn chính**: buồm, lá, mũi tên bản đồ |
| Vàng mù tạt | `#D29A54` / `#CB945C` | 2–9% | Nhấn phụ, highlight, ánh đèn |
| Gỗ/nâu | `#A66434`, `#5B3727` | 9%, 5% | Gỗ, áo khoác, viền |

Tương phản chữ (WCAG): `#1D2830` trên `#F1EBDC` = 12,6:1; `#5B3727` trên `#F1EBDC` = 8,7:1; `#F1EBDC` trên `#3A555C` = 6,7:1. Đều đạt ≥ 4,5:1 [KC, tính toán].

Quy tắc dùng: nền lạnh (ngọc/xanh) chiếm ~60%, giấy kem/da ~25%, nhấn ấm (cam, mù tạt, nâu) ~15%. Màu cờ và quân phục lịch sử (đỏ Anh, xanh Lục quân) giữ đúng sử nhưng giảm bão hòa về cùng tông giấy. Chất liệu: giấy có sợi/vân nổi + mép xé không đều (thay cho mép cắt trắng gọn của S0).

### 4.4 Nâng chất lượng (theo thứ tự lợi ích/chi phí)

1. **Kịch bản và hook**: yếu tố số 1 quyết định giữ chân. Mỗi tập viết 3 hook để Dung chọn. Chương rõ ràng, mỗi 30–60 giây có một hình ảnh mới.
2. **Giọng đọc**: Kokoro đủ dùng cho pilot. Nếu số liệu cho thấy người xem bỏ sớm vì giọng, cân nhắc TTS trả phí (tốn tiền mỗi tập).
3. **Âm thanh**: nhạc nền theo chương, SFX giấy lật/cắt, loudness chuẩn.
4. **Character kit tốt hơn**: thêm biểu cảm mặt, tay cầm đồ, tư thế ngồi/đi.
5. **Cảnh điểm nhấn EffectCraft**: 1–3 cảnh mỗi tập ở cao trào.
6. **Độ chính xác lịch sử**: ghi nguồn trong mô tả video, sửa sai công khai bằng ghim bình luận. Tạo uy tín lâu dài.
7. **Thumbnail A/B**: dùng tính năng thử nghiệm thumbnail của YouTube nếu có trên kênh (chưa kiểm).

## 5. Mở rộng nhiều kênh cùng phong cách

```
Channel = Style Pack (dùng chung) + Topic Pack (riêng) + Brand (riêng) + Voice (riêng)
```

| Gói | Gồm | Ví dụ |
|---|---|---|
| **Style Pack "Paper Storybook"** | Bảng màu, chất liệu giấy, font, 7 scene template, chuyển cảnh, intro/outro khung, quy tắc thumbnail, character kit cơ sở (thân/mặt/tay) | Dùng cho mọi kênh |
| **Topic Pack** | Từ vựng thời kỳ, bộ trang phục, nền, bản đồ, nguồn tư liệu, quy tắc chính xác | `us_history`, `world_history`, `science_history`, `vn_history` |
| **Brand** | Tên kênh, logo, intro 8 s, câu chào, giọng điệu | Riêng mỗi kênh |
| **Voice** | Model + giọng + ngôn ngữ | Kokoro EN cho kênh tiếng Anh; **VieNeu đã có** cho kênh tiếng Việt |

Điều kiện mở kênh thứ hai [đề xuất]: kênh 1 có ≥ 10 tập, tỉ lệ giữ chân trung bình ổn định, và quy trình mỗi tập ≤ 2 phiên 5h. Khi mở, mỗi kênh phải có **nghiên cứu và góc nhìn riêng**, không chỉ thay chữ trong khuôn, để tránh bị xếp vào "generic/repetitive".

## 6. Rủi ro

| # | Rủi ro | Mức | Giảm thiểu |
|---|---|---|---|
| R1 | Gói Pro không đủ cho 1 tập/tuần ở giai đoạn đầu (không có số công bố) | Trung bình | Đo ở pilot; ưu tiên Sonnet; scene template; giãn lịch |
| R2 | Kênh mới khó đạt 8.000 giờ xem (luật 2027) | **Cao** | Tập dài 12–15 phút giúp cộng giờ nhanh hơn Shorts; thêm Shorts cắt từ tập dài để kéo người xem (render từ cùng shot, gần như không tốn token) |
| R3 | Bị coi là nội dung khuôn mẫu/hàng loạt | Trung bình | Dung tham gia chọn chủ đề/duyệt; mỗi tập nghiên cứu thật, nguồn rõ; không đăng dồn dập; mở nhiều kênh chậm |
| R4 | Hình vẽ bằng code trông "rẻ" | Trung bình | Character kit đầu tư kỹ ở C0; dùng ảnh public domain cho chân dung/tài liệu (đẹp, đúng sử, rẻ) |
| R5 | Sai sự kiện lịch sử | Trung bình | Bước B5 bắt buộc; nguồn trong mô tả |
| R6 | Render 15 phút lâu | Thấp | Render theo shot; cloud chạy được |
| R7 | License nhạc/ảnh | Trung bình | Chỉ dùng nguồn có giấy phép rõ; thư viện chặn asset `unknown` |
| R8 | Chọn "Made for Kids" làm giảm doanh thu và tắt bình luận | Trung bình | Đề xuất: khán giả "gia đình, 10+ và người lớn", **không** đánh dấu Made for Kids (quyết định của Dung, cần đọc chính sách COPPA hiện hành) |

## 7. Lộ trình mới (kênh trước, nền tảng sau)

| Pha | Thời gian | Kết quả | Tiêu chí xong |
|---|---|---|---|
| **C0 — Dựng xưởng** | 1,5–3 tuần | Style Pack v1, character kit v1 (≥ 6 nhân vật thời 1760–1780), 7 scene template, renderer tập dài theo shot, thư viện tối thiểu, Kokoro chuẩn số/năm, QA, thumbnail template, trang duyệt tập. Kênh: tên, logo, banner, intro | Render một tập thử 3 phút từ `episode.yaml`, không chỉnh tay |
| **C1 — Pilot** | 1 tuần | Tập 1 "The Boston Tea Party" 12–15 phút | Dung duyệt; đo token, giờ CPU, giờ của Dung |
| **C2 — Nhịp đều** | 4–8 tuần | 1 tập/tuần, cắt 2–3 Shorts mỗi tập | Đo giữ chân và CTR; chỉnh hook, nhịp, giọng |
| **C3 — Tăng nhịp** | sau ~6 tập | 2 tập/tuần nếu hạn mức cho phép | ≤ 2 phiên 5h/tập |
| **C4 — Kênh 2** | sau ≥ 10 tập | Topic Pack mới, cùng Style Pack | Điều kiện §5 |

Thư viện asset đầy đủ (near-duplicate, quan hệ, UI) và tích hợp agent Orchestra: làm **khi có nhu cầu thật** từ C2 trở đi.

## 8. Quyết định đã chốt (Dung, 2026-11-30)

K1, K3 (đối tượng), K4, K5, K6 theo khuyến nghị. K2: Dung gửi ảnh mẫu → bảng màu §4.3. K7: kênh chưa tạo, Dung tạo sau khi chọn tên.

| # | Quyết định |
|---|---|
| K1 | Lộ trình "kênh trước" C0→C4; thư viện P0 thu nhỏ nằm trong C0 |
| K3 | Khán giả "gia đình, 10+ và người lớn", **không** đánh dấu Made for Kids. Tên kênh: chờ Dung chọn từ §8.1 |
| K4 | 1 tập/tuần trong 4–8 tuần đầu + Shorts cắt từ tập |
| K5 | Sonnet mặc định, Opus chỉ cho kịch bản khi cần |
| K6 | Thiếu hạn mức → giãn lịch, không mua thêm |

### 8.1 Tên kênh đề xuất

Tiêu chí: tiếng Anh, ngắn, nói lên "giấy" + "lịch sử", có handle dễ đọc, và **mở rộng được thành thương hiệu nhiều kênh** (§5). Mình **chưa kiểm tra** tên/handle nào còn trống: Dung kiểm khi tạo kênh (ô handle trên YouTube báo ngay), và nên tìm thêm trên Google/YouTube xem có kênh trùng tên không.

| # | Tên | Handle gợi ý | Ưu | Nhược | Mở rộng |
|---|---|---|---|---|---|
| 1 | **Papercut Chronicles** | @PapercutChronicles | Rõ phong cách, "chronicles" hợp kể sử, dài hạn tốt | Hơi dài | Chung một kênh nhiều chủ đề, hoặc "Papercut Chronicles: Science" |
| 2 | **Paper Trail History** | @PaperTrailHistory | Chơi chữ "paper trail" (dấu vết giấy tờ), dễ nhớ | Cụm từ phổ biến, dễ trùng | "Paper Trail Science"… |
| 3 | **Cut-Paper America** | @CutPaperAmerica | Nói thẳng chủ đề kênh 1 | Gắn chặt nước Mỹ | Kênh anh em: Cut-Paper Rome, Cut-Paper Science |
| 4 | **The Folded Past** | @TheFoldedPast | Thơ, khác biệt | Ít rõ "lịch sử Mỹ" | Tốt cho mọi chủ đề lịch sử |
| 5 | **Storybook Republic** | @StorybookRepublic | Gợi phong cách sách tranh + nước Mỹ | Khó mở rộng ngoài Mỹ | Kém |

**Khuyến nghị: số 1 "Papercut Chronicles"**: tên thương hiệu đủ rộng cho Style Pack dùng chung. Kênh 1 ghi rõ chủ đề trong mô tả và banner ("American history in paper"). Phương án dự phòng nếu handle đã bị lấy: số 3.

## 9. Quan hệ với tài liệu trước

- Giữ: `ART_SPEC.md` (chuẩn mảnh + chấm pivot, nay do code tạo), `SCRIPT_WORKFLOW.md` (B1–B8), quyết định B làm lõi + EffectCraft cho cảnh đặc biệt (S0).
- Đổi: thứ tự P0→P4 trong `PROPOSAL.md` §10 nhường chỗ cho C0→C4. P0 thư viện **thu nhỏ** và nằm trong C0.
- Bỏ: Dung vẽ nhân vật (Q5 cũ). Claude tạo hình bằng character kit.

## Nguồn

- Claude Code với gói Pro/Max (chính thức): https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-or-max-plan
- https://explainx.ai/blog/claude-four-hour-five-hour-session-limit-weekly-cap-explained-november-2026
- https://www.ai-toolbox.co/claude-management-and-productivity/claude-usage-limits-2026
- https://longformstudio.app/articles/youtube-monetization-requirements
- https://kompozy.io/guides/youtube-ai-content-policy
- https://channelterminated.com/demonetized/inauthentic-content/
- https://air.io/en/air-data-findings/which-youtube-niche-makes-the-most-money-in-2026-ranked-by-real-rpm-and-cpm
- https://dev.to/youtubenisches/youtube-education-channel-earning-2026-real-income-data-2cf

Cần đọc bản gốc trước khi kiếm tiền: YouTube Help 72851 (YPP), 1311392 (chính sách kiếm tiền), 14328491 (khai báo AI), blog YouTube 10/08/2026 (luật 2027).
