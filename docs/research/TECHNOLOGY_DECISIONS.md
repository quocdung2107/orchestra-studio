# Quyết định công nghệ — American History Paper Stories

**Ngày:** 2026-11-29 · **Trạng thái:** Đề xuất, chờ Dung duyệt · Đi kèm `docs/paper/PROPOSAL.md`

Quy ước nhãn: **[KC]** đã kiểm chứng (nguồn hoặc đo), **[SL]** suy luận hợp lý, **[GĐ]** giả định / đề xuất cần kiểm chứng.

Máy mục tiêu (từ project memory, đo 2026-11-05/06): Windows 11, Ryzen 5 5600H, 7,4 GB RAM (thường chỉ trống 0,75–1,9 GB), RTX 3050 Laptop 4 GB VRAM, driver CUDA 12.7. Mỗi lúc chỉ chạy một model/engine nặng.

---

## TD-1. Engine hoạt hình và render

**Vấn đề.** Master prompt chốt "EffectCraft". Cần biết nó có thật, có giao diện điều khiển bằng script, chạy ổn trên Windows không, và có nên làm nền móng.

**Sự thật đã kiểm chứng về EffectCraft** [KC, đọc repo `github.com/storytold/effectcraft` và docs ngày 2026-11-29]:
- Có thật. Phần mềm motion graphics kiểu After Effects của nhóm ArtCraft, mã nguồn mở **MIT OR Apache-2.0**. Asset kèm theo (font, icon) có license riêng trong `ATTRIBUTION.md`.
- Có bản Windows (MSI, ZIP x64/ARM64), macOS, Linux, web.
- Có **CLI render headless** (`effectcraft-cli render --comp Main --out main.mp4`) và **MCP server chính thức** (`effectcraft-cli mcp`: `get_project`, `set_property`, `add_keyframe`, `run_script`, `render_frame`, `save_project`…). Có kênh điều khiển JSON qua TCP 127.0.0.1 (không thấy cơ chế xác thực).
- Dự án lưu `.ecproj` dạng JSON có version. **Đường dẫn media là tuyệt đối, chưa có relink** (ROADMAP G4).
- Có puppet pin (Position/Bend/Starch/Overlap), parenting, null, anchor point, expressions JS. **Không có xương (bones)** kiểu Spine/Moho.
- Trạng thái: **alpha**. Trang Releases chỉ có v0.1.0 (02/10/2026) và v0.1.1 (03/10/2026); các trang bên thứ ba ghi 0.9.2 / 0.17.0, mâu thuẫn. README: "Linux and Windows users have hit basic interaction bugs, which we're fixing first"; site: "isn't yet recommended for production client work". ROADMAP tự đánh giá mức dùng được thật 30–50%.
- Chưa có tuyên bố về quyền sở hữu video xuất ra (mặc định của phần mềm MIT/Apache là không đòi quyền với đầu ra, [SL]).

**Chưa kiểm chứng:** EffectCraft đã cài trên máy Dung chưa (thư mục được cấp chỉ có docs và outputs, không có `.ecproj`); RAM khi render headless; định dạng schema `.ecproj`.

| Phương án | Ưu | Nhược | Tài nguyên | Windows |
|---|---|---|---|---|
| **A. EffectCraft làm engine chính** | Nhiều hiệu ứng (306), camera 3D, ánh sáng, puppet pin; CLI + MCP hợp với agent | Alpha 2 tháng tuổi, Windows còn lỗi cơ bản; `.ecproj` có thể đổi theo phiên bản; đường dẫn tuyệt đối phá tính di chuyển thư viện | Chưa đo [GĐ] | Có, nhưng ít được test nhất |
| **B. Compositor Python tất định của mình** (Pillow/numpy → khung hình → pipe vào FFmpeg đã có) | Cắt giấy vốn là các mảnh cứng xoay quanh pivot, nên tự dựng được; tất định, test được trong CI; tận dụng renderer + QA L10; không phụ thuộc phiên bản bên ngoài | Phải tự viết transform, nội suy, bóng đổ, parallax; ít hiệu ứng; tốc độ render chậm hơn engine GPU | Thấp, ước 300–700 MB [GĐ] | Tốt (đã chạy FFmpeg trên máy Dung) |
| C. Blender (COA Tools / Grease Pencil, Python API) | Rất mạnh, ổn định, script đầy đủ | Nặng (RAM > 1–2 GB, [SL]), học lâu, quá sức cho 1 h/ngày | Cao | Tốt |
| D. Synfig (bones, file `.sif` XML, CLI render) | Có xương 2D, CLI render, ổn định lâu năm | GPL-3 (dùng như công cụ ngoài thì được), giao diện cũ, cộng đồng nhỏ | Trung bình | Có |
| E. OpenToonz | Mạnh cho vẽ tay | Gần như không có giao diện script cho pipeline | Trung bình | Có |
| F. Remotion (React → video) | Script hoàn toàn, nhiều ví dụ | Thêm Chromium + Node render; license công ty khi đội > 3 người (cá nhân miễn phí, [KC theo hiểu biết cũ, cần xem lại]) | Trung bình–cao | Có |

**Quyết định đề xuất.** Không lấy bất kỳ engine nào làm nguồn sự thật. Mô hình dữ liệu Rig / Animation / Scene là **JSON của chính mình**; engine chỉ là **adapter render** sau một interface `Renderer.render(scene_manifest) → video`.
- Adapter đầu tiên: **B (compositor Python)** — vì rẻ, tất định, chạy trên máy Dung và trong CI.
- Adapter thứ hai: **A (EffectCraft)** sau một spike đo đạc (xem S0 trong PROPOSAL §10): sinh `.ecproj` từ scene manifest trong thư mục làm việc tạm (copy/hardlink file vào đó, nên đường dẫn tuyệt đối không làm hỏng thư viện), rồi gọi `effectcraft-cli render`.

**Lý do.** Master prompt yêu cầu canonical asset, tái sử dụng, tái lập được. Nếu `.ecproj` là nơi lưu scene, mỗi bản EffectCraft mới có thể phá production cũ. Giữ dữ liệu của mình thì đổi engine không mất gì. Đây là **thay đổi so với master prompt** (master prompt coi EffectCraft là engine), cần Dung chốt (Q1).

---

## TD-2. Model AI local

**Sự thật [KC, ollama.com/library/qwen3.5:4b, 2026-11-29]:** `qwen3.5:4b` **có thật** trong thư viện Ollama. Tag mặc định: model ngôn ngữ 4,21B tham số Q4_K_M (~3,3 GB) **+ vision projector BF16 ~676 MB**, tổng ~4,0 GB; nhãn `vision`, `tools`, `thinking`; Apache-2.0. Không ghi context mặc định hay phiên bản Ollama tối thiểu.

So sánh với model đang dùng `qwen3:4b` (Q4_K_M, ~2,5 GB, đo ~27 tok/s trên máy Dung).

| | qwen3:4b (đang chạy) | qwen3.5:4b |
|---|---|---|
| Kích thước | ~2,5 GB | ~4,0 GB (kể cả vision) |
| Vừa 4 GB VRAM | Có | **Có thể không**, phải đẩy một phần sang CPU, chậm hơn [SL] |
| Đọc ảnh | Không | Có, hữu ích để **gợi ý** metadata khi nhập asset |
| Tool calling | Có | Có |

**Quyết định đề xuất.** P0 không dùng AI. Giữ `qwen3:4b` mặc định. Ở P1/P3 chạy benchmark `qwen3.5:4b` trên máy Dung (tok/s, VRAM, RAM, chất lượng trích xuất JSON). Runtime Ollama đã có, nên đổi model chỉ là cấu hình. Ghi chú: ngày 2026-11-06 Dung chọn **Claude viết kịch bản, model local là dự phòng**; master prompt lại ghi Ollama là chính. Đề xuất: Claude (cloud) cho kịch bản và lập kế hoạch dài, Qwen local cho việc nhỏ lặp lại (gắn tag, phân loại, kiểm tra JSON). Cần Dung xác nhận (Q4).

---

## TD-3. TTS tiếng Anh

VieNeu-TTS là tiếng Việt, không dùng được cho lời kể tiếng Anh.

| Phương án | License | Tài nguyên | Ghi chú |
|---|---|---|---|
| **Kokoro-82M** | Apache-2.0 (code + model) [KC theo localaimaster, cần đọc model card] | 92 MB (int8) – 325 MB (fp32); ~1,5 s cho 2 câu trên Ryzen 7 8745HS [KC theo ariya.io] | ~50 giọng, tối ưu cho tiếng Anh; có server tương thích OpenAI (Kokoro-FastAPI) nên khớp kiểu provider `vieneu` hiện có |
| Piper | Code **GPL-3.0** (bản mới OHF); license từng giọng khác nhau | 20–140 MB/giọng | Rất nhẹ, giọng kém tự nhiên hơn [SL] |
| Kitten TTS nano | Apache-2.0 | ~24 MB | Thử nghiệm, 8 giọng |
| Silero | CC BY-NC-SA | — | **Loại**: cấm thương mại |
| Cloud (ElevenLabs, Google…) | Theo điều khoản trả phí | 0 RAM | Chất lượng cao, tốn tiền; giữ làm phương án dự phòng |

**Quyết định đề xuất.** Kokoro-82M là TTS tiếng Anh chính, chạy CPU, thêm như một provider trong `media_gateway` (cùng license policy). Trước khi dùng cho video đăng: đọc model card + license của từng voice pack, nghe thử bằng bench L3 có sẵn. Thực hiện ở P4, không thuộc P0.

---

## TD-4. Lưu metadata: SQLite hay JSON

| Phương án | Ưu | Nhược |
|---|---|---|
| Chỉ JSON manifest (mỗi asset một file) | Dễ đọc, dễ diff, dễ chuyển máy | Không có transaction; khó đảm bảo ID duy nhất, không tái dùng ID; tìm kiếm phải quét hết |
| Chỉ SQLite | Transaction, ràng buộc unique, FTS5 | File nhị phân khó đọc tay; hỏng file là mất catalog |
| **SQLite là nguồn chuẩn + JSON manifest ghi kèm mỗi lần đổi** | Có cả hai: ràng buộc chặt và bản sao đọc được, dùng để khôi phục | Phải giữ hai bên khớp nhau (lệnh `verify`) |

**Quyết định đề xuất.** SQLite canonical (một file `catalog.db` trong thư mục thư viện). Mỗi lần ghi asset thì ghi lại `manifests/<asset_id>.json` (một chiều, DB → JSON). `verify` so DB ↔ manifest ↔ file. Lệnh `rebuild-from-manifests` để cứu hộ (P1). FTS5 đã chạy được trên máy Dung (module knowledge P2 dùng FTS5, đã test trên Windows) [KC gián tiếp].

**Windows:** Python `sqlite3` có sẵn, không cần cài server.

---

## TD-5. Lưu file nhị phân

| Phương án | Ưu | Nhược |
|---|---|---|
| Thư mục theo loại (`characters/sailor/…`) | Dễ duyệt bằng Explorer | Đường dẫn bị dùng như danh tính; đổi tên = gãy tham chiếu; dễ ghi đè |
| **Content-addressed (`objects/ab/cd/<sha256>.<ext>`)** | Trùng nội dung tự gộp; file bất biến, không ghi đè được; tách danh tính khỏi đường dẫn; code đã có ở `media/store.py` | Không duyệt bằng mắt được, phải có CLI/UI và thumbnail |

**Quyết định đề xuất.** CAS cho mọi file (gốc và production). Vai trò file (`original`, `production`, `part:head`, `preview`, `thumbnail`) nằm trong DB, không nằm trong tên thư mục. Có lệnh `export-view` (P1) tạo cây thư mục dễ đọc bằng hardlink khi Dung muốn duyệt bằng Explorer. Khác sơ đồ thư mục của master prompt, nhưng thỏa đủ yêu cầu của nó (không lẫn gốc/production, không trùng file, danh tính không phụ thuộc đường dẫn).

---

## TD-6. Thư viện nằm ở đâu

| Phương án | Ưu | Nhược |
|---|---|---|
| Module mới trong backend Orchestra, chung DB | Dùng lại ngay auth, UI, jobs, backup | Thư viện bị trói vào `data/` của app; khó mang sang máy khác; mọi test kéo theo FastAPI |
| **Package Python riêng trong monorepo (`packages/paper_library`), dữ liệu ở một thư mục thư viện ngoài repo** | Chạy được độc lập bằng CLI; thư mục thư viện mang đi được; Orchestra import package này ở P3 để agent gọi | Thêm một package, một DB thứ hai |
| Repo riêng | Tách hẳn | Hai repo, hai CI, quá nhiều cho một người |

**Quyết định đề xuất.** Package riêng trong monorepo. Thư mục thư viện mặc định `D:\PaperStudio\library` (cấu hình bằng `PAPERLIB_ROOT`). **Không** để file asset trong git (nặng, vấn đề license). Code mã nguồn ở repo, dữ liệu ở ổ D.

---

## TD-7. Tìm kiếm

Tìm tất định trước: tra ID → tên chuẩn → alias → lọc type/status/license/lịch sử/khả năng → FTS5 (bm25) trên tên, alias, tag, mô tả. Vector/embedding **không làm** cho tới khi có ca thật cho thấy FTS không đủ (ví dụ > 500 asset và tìm theo mô tả hình ảnh thất bại). Khi cần, dùng embedding local qua Ollama, không dùng cloud.

---

## TD-8. Phát hiện ảnh gần trùng

Không thêm `imagehash` (kéo numpy, scipy, PyWavelets). Tự viết dHash/aHash bằng Pillow (~30 dòng) và hash riêng cho **silhouette từ kênh alpha**, vì asset cắt giấy là PNG nền trong suốt: hash ảnh thường sẽ coi mọi nền trong suốt là giống nhau [SL]. Chi tiết: `DUPLICATE_DETECTION_RESEARCH.md`. Làm ở P1.

---

## TD-9. Schema và migration

- Pydantic v2 (đã dùng trong backend) cho schema record; xuất JSON Schema từ Pydantic cho manifest.
- Mỗi record có `schema_version`. Migration DB bằng file SQL đánh số + `PRAGMA user_version` (DB nhỏ, không cần Alembic cho package độc lập).
- Trường không biết khi migrate được giữ trong `extra` (`model_config = ConfigDict(extra="allow")` rồi chép sang `extra`), không bao giờ bị bỏ.
