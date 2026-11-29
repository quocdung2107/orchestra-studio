# American History Paper Stories — Kiểm tra, đề xuất kiến trúc và kế hoạch P0

**Ngày:** 2026-11-29 · **Trạng thái:** Dung đã chốt Q1–Q9 ngày 2026-11-29 (xem §11.3). Bước tiếp theo: spike S0 (`docs/paper/S0_PLAN.md`).
**Phạm vi:** đúng "First task" §21 của master prompt "Paper Animation Asset Library & Production System".
**Tài liệu nghiên cứu:** `docs/research/` (DAM, pipeline hoạt hình, trùng lặp, metadata lịch sử, quyết định công nghệ).
Nhãn: **[KC]** đã kiểm chứng, **[SL]** suy luận, **[GĐ]** giả định/đề xuất.

---

## 0. Tóm tắt một trang

- **Sản phẩm mới:** ứng dụng làm phim hoạt hình **cắt giấy** giáo dục **lịch sử Mỹ**, lời kể **tiếng Anh**, giao diện và công việc bằng **tiếng Việt**, đăng **YouTube**.
- **Giữ lại:** nền tảng Orchestra (agent, runtime Ollama/Claude, task graph, duyệt, backup) và pipeline media L1–L12 (CAS sha256, job bền, kiểm RAM, FFmpeg render + QA, phụ đề). Không viết lại.
- **Thêm mới:** một **thư viện asset** độc lập (package `paper_library`, CLI, SQLite + manifest JSON, file theo sha256) — đây là trọng tâm P0–P1.
- **Thách thức với master prompt:**
  1. EffectCraft **có thật** nhưng là **alpha 2 tháng tuổi**, Windows còn lỗi cơ bản. Đề xuất: không để nó làm nguồn dữ liệu; dữ liệu rig/scene là JSON của mình, EffectCraft chỉ là một adapter render, renderer đầu tiên là compositor Python.
  2. `qwen3.5:4b` **có thật** trên Ollama nhưng ~4,0 GB (có vision), có thể không vừa 4 GB VRAM. Giữ `qwen3:4b`, đo `qwen3.5:4b` sau. P0 không dùng AI.
  3. VieNeu chỉ nói tiếng Việt. Đề xuất **Kokoro-82M** (Apache-2.0, chạy CPU) cho lời kể tiếng Anh, ở P4.
  4. ID kiểu `CHR-COL-SAILOR-0001` **tự mâu thuẫn**: nhúng thời kỳ và tên vào ID, nhưng master prompt lại đòi ID không đổi khi mô tả đổi. Đề xuất ID `CHR-00042` + `handle` đổi được.
  5. **Rủi ro lớn nhất không phải phần mềm mà là nguồn asset**: ai vẽ / cắt mảnh / nghiên cứu lịch sử cho từng nhân vật. Master prompt không trả lời câu này.
  6. Thứ tự P0→P4 chỉ ra video thật ở P2–P4, tức nhiều tháng với 1 h/ngày. Đề xuất một **spike S0** (3–5 buổi) dựng 10 giây cắt giấy thật trước khi chốt schema rig.
- **P0 đề xuất:** 12 buổi × 1 h. Kết thúc khi: nhập một character, tìm thấy, nhập lại file đó thì nhận lại đúng asset cũ, backup/restore được.

---

## 1. Kiểm tra dự án hiện tại

### 1.1 Đã kiểm tra những gì
- Repo `quocdung2107/orchestra-studio`, nhánh `main` (commit `49cb091`, 2026-11-15).
- Thư mục trên máy Dung `D:\App\orchestra_studio_foundation`: chỉ có `docs/` (baseline cũ) và `outputs/` (2 video 15 s, QA JSON, 1 mẫu VieNeu). **Không có project EffectCraft, không có asset cắt giấy, không có script hoạt hình.**
- **Chưa kiểm tra được:** EffectCraft đã cài trên máy Dung chưa; có thư mục asset nào khác không (ngoài thư mục được cấp quyền). → Câu hỏi Q8.

### 1.2 Những gì đang chạy được [KC theo memory + L1_L12_STATUS]

| Khối | Trạng thái | Dùng lại cho hướng mới? |
|---|---|---|
| Platform P0–P5: company/agent/skill, runtime Mock/Ollama/Claude/OpenAI, task graph, tool gateway + approvals, knowledge FTS5, backup/restore, workers | Xong, đã nghiệm thu P0–P3; P4–P5 trên main | **Có** — lớp điều phối AI ở P3 (agent đọc kịch bản, gọi tool `asset.search`, Dung duyệt) |
| Media store CAS sha256 (`media/store.py`), kiểm MIME bằng magic bytes | Xong + test | **Có** — tách/chép logic sang thư viện |
| Job bền + resource scheduler + engine manager (bật/tắt engine, cổng RAM) | Xong + test, đã chạy trên máy Dung | **Có** — hàng đợi render P4, bật/tắt Kokoro |
| Media gateway + license policy (`commercial != true` bị chặn) | Xong | **Có** — thêm provider Kokoro; cùng triết lý license với thư viện |
| Timeline JSON v1 + FFmpeg render + QA 14 kiểm tra + phụ đề ASS + loudnorm | Xong, video thật qua QA | **Có** — compositor cắt giấy xuất khung vào bước FFmpeg này |
| TTS tiếng Việt VieNeu + chuẩn hóa văn bản tiếng Việt | Xong | **Không** cho lời kể; giữ cho xem trước nội bộ nếu Dung muốn |
| Video project (ảnh tĩnh + Ken Burns), UI "Sản xuất video" | Xong | Một phần — luồng UI tiếng Việt, "advance theo trạng thái" là khuôn mẫu cho production |
| Bảng `assets` hiện tại | Flat, gắn company, không có ID chuẩn/version/lifecycle/lịch sử | **Không** dùng làm registry; giữ cho file media sinh ra (voice, render) |

### 1.3 Quan hệ với các định hướng trước

| Định hướng | Ngày | Sau đề xuất này |
|---|---|---|
| Orchestra = AI Organization Control Center (baseline) | 2026-11-05 | **Giữ** làm nền tảng; không còn là "sản phẩm" mà là công cụ nội bộ của studio |
| AI Video Production Company (Facebook, tiếng Việt, CEO agent nghiên cứu → đăng → đo) | 2026-11-06 | **Thay thế phần nội dung và kênh**: YouTube, tiếng Anh, phim cắt giấy lịch sử. Pipeline L1–L12 được giữ làm xương sống media. Đăng Facebook, CEO agent, vòng học từ số liệu: **dừng** |
| AI Council (Meeting Room, manual relay, ADR-0034 Proposed) | 2026-11-10 | **Tạm gác** đến sau P3. ADR-0034 vẫn ở trạng thái Proposed trên nhánh riêng |

Ghi lại bằng `docs/adr/0035-paper-history-direction.md` (Proposed).

---

## 2. Kết quả nghiên cứu (tóm tắt)

Chi tiết và bảng so sánh ở `docs/research/`.

| Câu hỏi | Kết luận | Nhãn |
|---|---|---|
| EffectCraft có thật, điều khiển bằng script được không? | Có: MIT/Apache, CLI render headless, MCP chính thức, `.ecproj` JSON. Nhưng alpha (Releases v0.1.1, 03/10/2026), Windows "basic interaction bugs", đường dẫn media tuyệt đối, không có bones | KC (repo) |
| Qwen 3.5 4B trên Ollama? | Có `qwen3.5:4b`: Q4_K_M 3,3 GB + vision 676 MB ≈ 4,0 GB, tools/thinking/vision, Apache-2.0 | KC (ollama.com) |
| TTS tiếng Anh local vừa RAM? | Kokoro-82M (92–325 MB, Apache-2.0, có server kiểu OpenAI). Piper là GPL-3; Silero cấm thương mại | KC (nguồn thứ cấp), cần đọc model card |
| SQLite hay JSON? | SQLite canonical + manifest JSON ghi kèm | SL |
| Thư mục theo loại hay CAS? | CAS + vai trò file trong DB; tạo "view" thư mục bằng hardlink khi cần | SL |
| Vector search? | Chưa. FTS5 + lọc tất định | SL |
| Near-duplicate cho PNG trong suốt? | dHash trên hình ghép nền + dHash silhouette alpha, không dùng `imagehash` | SL, đo ở P1 |

---

## 3. Kiến trúc đề xuất

```
┌──────────────────────── Orchestra Studio (đã có) ─────────────────────────┐
│ UI tiếng Việt (React)  ·  Agents (Claude/Ollama)  ·  Approvals  ·  Jobs    │
│        │                         │ tool: asset.search/get (P3)             │
│        ▼                         ▼                                         │
│  Production Manager (P4) ── Scene Composer (P2) ── Renderer adapters (P2)  │
│        │                         │                    ├─ Python cutout     │
│        │                         │                    │   compositor → FFmpeg (L10)
│        │                         │                    └─ EffectCraft CLI (sau spike)
└────────┼─────────────────────────┼─────────────────────────────────────────┘
         ▼                         ▼
┌──────────────── packages/paper_library (MỚI, độc lập, có CLI) ─────────────┐
│ Registry (SQLite)  ·  Object store (CAS)  ·  Manifests (JSON)              │
│ Import + duplicate check  ·  Lifecycle/approval  ·  License  ·  History   │
│ Retrieval (ID→name→alias→filter→FTS5)  ·  Rig/Animation library (P1)      │
│ Backup/restore  ·  verify                                                  │
└────────────────────────────────────────────────────────────────────────────┘
         ▼
 D:\PaperStudio\library\   (dữ liệu, ngoài git, mang sang máy khác được)
```

**Ranh giới:**
- `paper_library` không import Orchestra. Orchestra import `paper_library` (một chiều).
- AI không bao giờ ghi trực tiếp vào thư viện. Agent chỉ có tool **đọc** (`search`, `get`, `check_compat`) và tool **đề xuất** (`propose_import`, `propose_scene`) đi qua approvals đã có.
- Scene và production là **dữ liệu tham chiếu** (ID@version + override), không chép file.

**5 khái niệm theo master prompt:**

| Khái niệm | Lưu ở đâu | Ví dụ |
|---|---|---|
| Asset | `assets` + `asset_versions` + `version_files` | `CHR-00042@3` |
| Rig | Là một phần của version CHARACTER/PROP (file `rig.json` + record `rigs`), có `profile` | `humanoid.34.v1` |
| Animation | Asset loại `ANIMATION`, nhắm vào một rig profile | `ANM-00007` "wave" |
| Scene | `scenes/<id>.json` trong production, tham chiếu asset@version | instance `sailor_a`, `sailor_b` cùng `CHR-00042@3` |
| Production | `productions/<slug>/production.json` + lockfile ghim version | `pilot-boston-1773` |

---

## 4. Cấu trúc lưu trữ đề xuất

```
D:\PaperStudio\                      ← PAPERLIB_ROOT trỏ vào library\
├── library\
│   ├── catalog.db                   ← SQLite canonical (WAL)
│   ├── objects\ab\cd\<sha256>.png   ← CAS, mọi file gốc + production, bất biến (read-only attr)
│   ├── manifests\CHR-00042.json     ← bản JSON đọc được, ghi lại mỗi lần asset đổi
│   ├── previews\<sha256>.webp       ← sinh ra được, xóa không mất gì
│   ├── inbox\                       ← Dung thả file vào đây trước khi import (không bao giờ bị xóa tự động)
│   ├── views\                       ← (P1) cây thư mục dễ đọc tạo bằng hardlink, có thể xóa
│   └── library.json                 ← id thư viện, schema_version, ngày tạo
├── productions\
│   └── pilot-boston-1773\
│       ├── production.json          ← metadata, danh sách scene, cài đặt render
│       ├── production.lock.json     ← asset_id@version + sha256 đã dùng (tái lập)
│       ├── script\  scenes\  audio\
│       └── renders\                 ← video xuất ra (không vào thư viện)
└── backups\                         ← nên trỏ sang ổ khác (E:) hoặc ổ ngoài
```

So với sơ đồ trong master prompt: gộp `originals/` + `assets/` vào `objects/` (CAS) và dùng **vai trò file** trong DB thay vì thư mục; bỏ `database/` riêng (DB nằm trong thư viện để chuyển máy chỉ cần chép một thư mục). Code (`tools/`, `tests/`, `docs/`) nằm trong repo, không nằm trong thư mục dữ liệu.

**Chuyển máy:** chép nguyên `D:\PaperStudio\` → đặt `PAPERLIB_ROOT` → `paperlib verify`. Mọi đường dẫn trong DB là tương đối với `library\`.

**Backup:** `paperlib backup --to <ổ ngoài>\PaperBackups` dùng `sqlite3.Connection.backup()` (an toàn khi DB đang mở) + chép object mới (tăng dần theo sha256, object đã có thì bỏ qua) + manifest. `paperlib restore <bản backup> --to <thư mục mới>` rồi `verify` kiểm hash từng object.

---

## 5. ID và quy ước đặt tên

### 5.1 Vì sao không dùng `CHR-COL-SAILOR-0001`
ID đó chứa **thời kỳ** (`COL`) và **tên** (`SAILOR`). Nếu sau này phát hiện nhân vật thuộc thời Cách mạng, hoặc đổi vai thành "dock worker", ID sẽ sai mà không được đổi (master prompt cấm đổi ID). ID "nói dối" nguy hiểm hơn ID không nói gì, vì AI và người sẽ tin nó.

### 5.2 Đề xuất

| Thành phần | Dạng | Đổi được? | Ví dụ |
|---|---|---|---|
| `asset_id` | `<TYPE>-<5 số>`, cấp bởi DB, không tái dùng kể cả khi asset bị xóa/lưu trữ | **Không** | `CHR-00042` |
| Tiền tố loại | `CHR` character, `BG` background, `PRP` prop, `ANM` animation, `FX` effect, `AUD` audio, `TPL` scene template, `MAT` material, `OTH` other | — | |
| `version` | Số nguyên tăng dần; tham chiếu đầy đủ `CHR-00042@3` | Thêm mới, không sửa | |
| `handle` | slug tiếng Anh duy nhất, để gõ CLI và cho AI đọc | Có (giữ lịch sử handle cũ làm alias) | `colonial-sailor` |
| `canonical_name` | Tên chuẩn tiếng Anh | Có | `Colonial Sailor` |
| `display_name_vi` | Tên hiển thị tiếng Việt trong UI | Có | `Thủy thủ thuộc địa` |
| `aliases` | Danh sách tên khác (Anh + Việt) | Có | `sailor`, `seaman`, `thủy thủ` |

Nếu Dung vẫn muốn ID đọc được bằng mắt, phương án dung hòa: `CHR-00042` là ID, còn `CHR-COL-SAILOR` chỉ là một alias đông cứng lúc tạo. (Q3)

### 5.3 Revision, variant, asset riêng
- **Revision** (version mới cùng ID): cùng thiết kế, sửa lỗi/cải thiện; production mới nên dùng bản mới.
- **Variant** (ID mới + `variant_of`): cùng danh tính nhân vật, ngoại hình cố ý khác (ban đêm, không áo khoác); cả hai còn được chọn.
- **Asset riêng** (ID mới): thiết kế khác hẳn.
- Version của rig/character làm **gãy tương thích** (đổi tên khớp, đổi pivot) phải khai báo `breaking: true` → mọi capability đã xác nhận của version cũ không tự chuyển sang.

### 5.4 Tên file
Tên file gốc chỉ được lưu làm thông tin (`original_filename`), không bao giờ là danh tính. File trong CAS tên theo sha256.

---

## 6. Metadata schema

Pydantic v2 là nguồn; JSON Schema xuất ra để validate manifest. Mỗi record có `schema_version`. Trường lạ khi migrate được chuyển vào `extra`, không bị bỏ.

### 6.1 Record chung (P0)

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `schema_version` | ✓ | `1` |
| `asset_id`, `asset_type`, `handle`, `canonical_name` | ✓ | |
| `display_name_vi`, `description`, `aliases[]`, `category`, `tags[]` | | `category` một cấp, `tags` tự do (từ vựng gợi ý) |
| `status` | ✓ | `DISCOVERED, IMPORTED, PROCESSING, NEEDS_REVIEW, APPROVED, REJECTED, DEPRECATED, ARCHIVED` |
| `visual_style` | | mặc định `paper_cutout_storybook` |
| `historical_context` | | Xem `HISTORICAL_ASSET_METADATA.md`; P0 lưu nhưng chưa lọc |
| `provenance` | ✓ | `origin` (`user_created|ai_generated|public_domain|cc|commercial|unknown`), `creator`, `source_ref`, `acquired_at`, `tool` (nếu AI: model + prompt), `notes` |
| `license` | ✓ | `name`, `url`, `attribution_text`, `commercial_use` (`yes|no|unknown`), `modification`, `redistribution`, `evidence` |
| `license_status` | ✓ | `cleared | restricted | unknown` — **độc lập** với `status` |
| `current_version` | ✓ | |
| `created_at`, `updated_at` | ✓ | UTC ISO-8601 |
| `extra` | | Không mất dữ liệu khi migrate |

Mỗi **version**: `version`, `created_at`, `change_note`, `breaking`, `files[]` (mỗi file: `role`, `sha256`, `mime`, `bytes`, `width`, `height`, `duration_ms`, `original_filename`), `approval` (`by`, `at`, `checks_passed[]`).

### 6.2 Phần mở rộng theo loại (định nghĩa ở P1, ghi ở đây để chốt hướng)

| Loại | Trường riêng chính |
|---|---|
| CHARACTER | `rig_ref` (profile + version), `parts[]` (role → file), `expressions[]`, `consistency` (chiều cao tương đối, tỉ lệ đầu/thân, bảng màu, đặc điểm nhận dạng, ảnh tham chiếu), `verified_capabilities[]` (animation@version đã kiểm, kèm bằng chứng) |
| BACKGROUND | `canvas {w,h}`, `layers[]` (`name`, `depth`, `z`, file role, `size`), `time_of_day`, `weather`, `lighting`, `scale_hint`, `camera_compat` (pan/zoom tối đa) |
| PROP | `relative_scale`, `orientation`, `variants[]`, `attach_points[]`, `interactions[]` (`hold`, `carry`, `fire`), `compatible_rigs[]` |
| ANIMATION | `target_profile`, `required_joints[]`, `duration_ms`, `fps_assumption`, `channels` (keyframe, interpolation), `loop`, `root_motion`, `params` (speed, repetitions, direction, intensity, blend_s) với khoảng hợp lệ |
| EFFECT | `kind` (smoke, dust, water), `blend_mode`, `loopable`, `duration_ms` |
| AUDIO | `kind` (music, sfx, voice), `duration_ms`, `loudness_lufs`, `loopable`; license đặc biệt chặt |
| SCENE_TEMPLATE | `slots[]` (vai trò cần điền: `speaker`, `listener`, `background`), `camera`, `duration_ms` |

**Capability phải có bằng chứng:** character chỉ "hỗ trợ wave" khi có bản ghi `verified_capabilities` = (character@ver, animation@ver, rig profile khớp, kiểm tra tự động pass, (tùy chọn) Dung xem preview). Tên animation tồn tại không có nghĩa là character hỗ trợ.

### 6.3 Bảng SQLite P0

`library_meta`, `id_counters(type, next)`, `assets`, `asset_versions`, `version_files`, `objects(sha256, bytes, mime, rel_path)`, `aliases(asset_id, alias_norm, alias)`, `tags`, `status_history`, `duplicate_findings`, `assets_fts` (FTS5). P1 thêm `relationships`, `rigs`, `capabilities`, `phashes`.

---

## 7. Chiến lược phát hiện trùng lặp

Tóm tắt (chi tiết `DUPLICATE_DETECTION_RESEARCH.md`):
- **P0:** SHA-256 khi import. Trùng → không tạo record mới, trả về asset cũ, ghi `duplicate_findings(kind=exact, resolution=reuse)`.
- **P1:** chữ ký kỹ thuật + dHash hình + dHash silhouette alpha + tên chuẩn hóa. Mọi kết quả là **finding để duyệt**, có 7 cách giải quyết (reuse, version mới, variant, alternative, related, reject, archive). Không xóa gốc.
- **P2:** so đường cong animation sau chuẩn hóa thời gian.

---

## 8. Quản trị asset lịch sử

- `historical_context` với từ vựng thời kỳ/vùng có kiểm soát + `accuracy` 5 mức + nguồn + đơn giản hóa đã biết.
- Scene khai báo `year`, `region`, `strictness`. Bộ lọc tất định loại asset không khớp và **giải thích lý do**.
- Facet nhạy cảm (đồng phục, cờ, vũ khí) không có dung sai năm.
- AI không có đường vượt bộ lọc; thiếu asset thì báo thiếu.
- Mỗi production có "historical brief" để nghiên cứu một lần dùng nhiều lần.
- Lifecycle: `APPROVED` cần cả duyệt hình lẫn kiểm lịch sử (nếu asset có dấu thời kỳ). `license_status` là cổng riêng: production đánh dấu `commercial` chỉ nhận `cleared`.

---

## 9. Chiến lược tìm kiếm và truy xuất

Thứ tự (P0 làm 1–4 và FTS; 5–6 ở P1; 7 khi cần; 8 ở P3):

1. ID chính xác (`CHR-00042`, `CHR-00042@2`).
2. `handle` / `canonical_name` chính xác (so sau chuẩn hóa: thường, bỏ dấu, `đ→d` — dùng lại hàm `fold` của knowledge).
3. Alias.
4. Lọc cứng: type, status (mặc định chỉ `APPROVED`), `license_status`, tag, category.
5. Lọc lịch sử (năm, vùng, strictness).
6. Lọc kỹ thuật (rig profile, capability đã xác nhận, kích thước).
7. FTS5 bm25 trên tên + alias + tag + mô tả (tùy chọn vector sau).
8. Độ tin thấp (điểm < ngưỡng, hoặc nhiều ứng viên sát nhau) → **cần người duyệt**.

Kết quả luôn có: `asset_id@version`, `canonical_name`, mô tả, đường preview, type, kết quả kiểm lịch sử, status, `license_status`, điểm, **lý do** (danh sách: "khớp alias 'sailor'", "1760–1780 chứa 1773", "đã xác nhận wave@2"), và danh sách **bị loại kèm lý do** (để Dung hiểu vì sao không thấy asset mình nghĩ tới).

Điểm xếp hạng tất định, giải thích được: exact name 100 > alias 80 > tag khớp 10/tag > bm25 chuẩn hóa ≤ 30; trừ điểm nếu `accuracy` thấp. Không dùng độ giống tên file.

Giao diện cho agent (P3): `asset.search(query: AssetQuery) → SearchResult`, với `AssetQuery` là JSON có cấu trúc (type, year, region, role, required_capabilities, …). LLM chỉ **dịch câu tiếng Anh/Việt thành AssetQuery**; truy vấn và xếp hạng là code.

---

## 10. Kế hoạch P0

### 10.0 Đề xuất trước P0: spike S0 "10 giây giấy thật" (3–5 buổi, tùy Dung)
Mục đích: kiểm chứng phong cách và engine **trước khi** chốt schema rig, vì đó là phần khó đổi về sau.
- S0-1: Một nhân vật 8–10 mảnh PNG (Dung tự cắt hoặc ảnh public domain), một nền 3 lớp.
- S0-2: Compositor Python tối thiểu: xoay tay vẫy + parallax + vân giấy → MP4 10 s qua FFmpeg. Đo thời gian, RAM.
- S0-3: Cùng cảnh đó trong EffectCraft (cài trên máy Dung, `effectcraft-cli render`). Đo, so chất lượng, ghi lỗi Windows gặp phải.
- S0-4: Kokoro đọc 2 câu tiếng Anh, nghe thử.
- Kết quả: báo cáo 1 trang + chốt TD-1 (engine) và profile rig `humanoid.34.v1`.

S0 là code thử, **không** merge vào main. Có thể chạy trước P0, hoặc xen kẽ sau P0-06. (Q2)

### 10.1 Phạm vi P0 (theo master prompt, đã thu gọn)
Có: tài liệu, package + CLI, thư viện init, schema chung, ID, import (một hoặc nhiều file cho một asset), SHA-256 trùng chính xác, tìm cơ bản, chuyển trạng thái + duyệt bằng CLI, backup/restore, `verify`.
**Không có:** UI (P1), rig/animation (P1), near-duplicate (P1), lọc lịch sử (P1, dù đã lưu trường), AI (P3), render (P2).

### 10.2 Các task (mỗi task ≈ 1 buổi 1 h, kết thúc chạy được + test pass)

| # | Task | Kết quả kiểm được |
|---|---|---|
| P0-01 | ADR-0035 (hướng mới) + ADR-0036 (thư viện: SQLite+CAS+manifest, ID) chuyển Accepted; tạo `packages/paper_library` (uv workspace, pytest, ruff, CI) | `uv run pytest` pass với 1 test rỗng trên Windows |
| P0-02 | `paperlib init`: tạo cấu trúc thư mục, `library.json`, `catalog.db`, migration 001, kiểm FTS5 có sẵn | Test: init 2 lần không phá dữ liệu |
| P0-03 | Schema Pydantic record chung + version + file; xuất JSON Schema | Test: thiếu trường bắt buộc bị từ chối; trường lạ vào `extra` |
| P0-04 | Cấp ID (`id_counters`, transaction `BEGIN IMMEDIATE`), không tái dùng | Test: 1000 ID không trùng; xóa asset rồi tạo lại không tái dùng số |
| P0-05 | Object store CAS (chép từ `media/store.py`: `.part` → rename, magic bytes, read-only) | Test: cùng nội dung lưu 1 lần; không ghi đè được |
| P0-06 | `paperlib import <file…> --type CHARACTER --name … --license-file …` → asset `IMPORTED`, manifest ghi ra | Test end-to-end với fixture PNG |
| P0-07 | Trùng chính xác: import lại / file trùng ở thư mục khác → trả về asset cũ, ghi finding, exit code riêng | Test: tổng số asset không tăng |
| P0-08 | Alias + `handle`; `paperlib show <id|handle|alias>` | Test tra cứu theo cả 3 |
| P0-09 | `paperlib search` (lọc type/status/license/tag + FTS5, có lý do + điểm) | Test xếp hạng tất định |
| P0-10 | `paperlib set-status`, `approve` (ghi `status_history`, `approved_by`), chặn `APPROVED` khi thiếu license | Test chuyển trạng thái không hợp lệ bị từ chối |
| P0-11 | `paperlib backup` / `restore` / `verify` | Test: backup → xóa → restore → verify sạch; hỏng 1 object thì verify báo |
| P0-12 | Chạy thật trên máy Dung (Remote Control): kịch bản nghiệm thu dưới đây; viết `docs/paper/P0_REPORT.md` | Log + kết quả |

### 10.3 Kịch bản nghiệm thu (đúng tiêu chí master prompt)
```powershell
paperlib init
paperlib import inbox\sailor.png --type CHARACTER --name "Colonial Sailor" --handle colonial-sailor --origin user_created --license cleared
#  → CHR-00001@1 IMPORTED
paperlib approve CHR-00001 --by dung
paperlib search "sailor" --type CHARACTER          # thấy CHR-00001, lý do "khớp tên"
copy inbox\sailor.png inbox\old\sailor_new2.png
paperlib import inbox\old\sailor_new2.png --type CHARACTER --name "Sailor"
#  → "Đã có: CHR-00001@1 Colonial Sailor". Không tạo asset mới.
paperlib list --type CHARACTER                      # vẫn 1 asset
paperlib backup --to F:\PaperBackups ; paperlib restore <bản> --to D:\PaperStudioRestoreTest ; paperlib verify
```

### 10.4 Lộ trình sau P0 (ước lượng thô, 1 h/ngày)

| Pha | Nội dung | Buổi ước tính [GĐ] |
|---|---|---|
| P1 | Schema theo loại, rig profile, animation registry, quan hệ, near-duplicate, preview, lọc lịch sử, **trang "Thư viện" trong UI tiếng Việt** | 15–20 |
| P2 | Compositor cắt giấy, scene manifest, parallax, camera, prop gắn tay, adapter EffectCraft (nếu S0 đạt) | 20–25 |
| P3 | Agent: script → AssetQuery → kế hoạch scene, báo thiếu asset, Dung duyệt | 10–15 |
| P4 | Kokoro TTS, phụ đề tiếng Anh, nhiều scene, render queue, lockfile, tập pilot | 15–20 |

Tổng khoảng 70–95 buổi, tức **3–5 tháng** nếu đều đặn — chưa tính thời gian làm asset.

---

## 11. Rủi ro và câu hỏi chưa giải quyết

### 11.1 Rủi ro

| # | Rủi ro | Mức | Giảm thiểu |
|---|---|---|---|
| R1 | **Nguồn asset**: mỗi nhân vật cần 15–25 mảnh + nghiên cứu trang phục. Một tập 3–5 phút cần ~5–10 nhân vật, 4–6 nền. **Đã chốt: Dung tự vẽ** (Q5), nên nút thắt chuyển sang **thời gian vẽ của Dung**, chia chung quỹ 1 h/ngày với phần mềm | **Cao** | Chuẩn vẽ cố định (`ART_SPEC.md`) để vẽ một lần dùng nhiều cảnh; pilot ≤ 3 nhân vật; dùng variant thay vì vẽ lại; đo thời gian vẽ nhân vật đầu tiên ở S0 rồi lập lại kế hoạch |
| R2 | Phạm vi quá lớn so với 1 h/ngày (master prompt là cả một studio) | **Cao** | P0 12 buổi; mỗi pha phải ra thứ dùng được; spike S0 để video thật xuất hiện sớm |
| R3 | EffectCraft alpha thay đổi định dạng / lỗi Windows | Trung bình | Dữ liệu của mình; EffectCraft chỉ là adapter tùy chọn |
| R4 | AI sinh ảnh nhân vật không nhất quán giữa các cảnh, khó tách mảnh, điều khoản license mơ hồ | Trung bình | Chỉ dùng AI để **phác** rồi Dung chỉnh; `provenance.origin = ai_generated` + ghi điều khoản nhà cung cấp |
| R5 | **YouTube**: chính sách kiếm tiền với nội dung lặp lại/sản xuất hàng loạt ("inauthentic content", cập nhật 7/2025) và yêu cầu khai báo nội dung tổng hợp; "Made for Kids" (COPPA) tắt bình luận và quảng cáo cá nhân hóa | Trung bình | **Chưa kiểm chứng lại lần này** — cần đọc chính sách hiện hành trước P4; chọn "family-friendly" nhưng không "made for kids" là một quyết định của Dung |
| R6 | Lời kể sai sự kiện lịch sử | Trung bình | Câu khẳng định gắn nguồn (P3); Dung duyệt kịch bản |
| R7 | RAM 7,4 GB: Qwen 3.5 (4 GB) + Kokoro + render không chạy đồng thời | Trung bình | Resource scheduler đã có; một engine mỗi lúc |
| R8 | Hai DB (Orchestra + thư viện) lệch nhau | Thấp | Orchestra chỉ lưu tham chiếu `asset_id@version`, thư viện là nguồn chuẩn |

### 11.2 Quyết định Dung cần chốt

| # | Câu hỏi | Khuyến nghị |
|---|---|---|
| Q1 | Dữ liệu rig/scene là JSON của mình, EffectCraft chỉ là adapter render (không phải nguồn dữ liệu)? | **Đồng ý** |
| Q2 | Làm spike S0 (3–5 buổi) trước P0, hay P0 trước? | **S0 trước** — kiểm chứng phong cách và engine sớm |
| Q3 | ID `CHR-00042` + handle, hay ID có nghĩa kiểu `CHR-COL-SAILOR-0001`? | **`CHR-00042`** (+ alias đông cứng nếu muốn đọc bằng mắt) |
| Q4 | AI: Claude viết kịch bản (như 2026-11-06), Qwen local cho việc nhỏ? | **Đồng ý**; đo `qwen3.5:4b` ở P1/P3 |
| Q5 | Asset đến từ đâu: Dung tự vẽ/cắt, ảnh public domain, AI phác, mua bộ asset? | Public domain + AI phác + Dung chỉnh; cần Dung xác nhận vì ảnh hưởng toàn bộ kế hoạch |
| Q6 | Chính thức dừng hướng Facebook/tiếng Việt và tạm gác AI Council (ADR-0035)? | **Đồng ý** |
| Q7 | P0 chỉ có CLI (UI thư viện ở P1) chấp nhận được không? | **Đồng ý** — CLI nhanh hơn để xác nhận mô hình dữ liệu |
| Q8 | EffectCraft đã cài chưa, có thư mục asset/project nào khác cần kiểm tra không? | Cho biết đường dẫn nếu có |
| Q9 | Thư mục dữ liệu `D:\PaperStudio\`; backup đi đâu? | Theo kiểm kê 2026-11-06, C/D/E là ba phân vùng của **cùng một NVMe**, nên backup sang E không chống được hỏng ổ. Khuyến nghị thêm ổ ngoài/USB hoặc thư mục đồng bộ cloud cá nhân cho bản backup |

### 11.3 Đã chốt (Dung, 2026-11-29)

| # | Quyết định |
|---|---|
| Q1 | Rig/scene là JSON của dự án; EffectCraft là adapter render |
| Q2 | Làm spike S0 trước P0 |
| Q3 | ID `CHR-00042` + `handle` đổi được |
| Q4 | **Claude viết kịch bản, Dung chỉnh sửa và hoàn thiện trước khi dựng.** Dung muốn một lộ trình kịch bản chi tiết để đi theo → `docs/paper/SCRIPT_WORKFLOW.md`. Qwen local cho việc nhỏ |
| Q5 | **Dung tự vẽ và tạo hình nhân vật** → chuẩn vẽ `docs/paper/ART_SPEC.md`; `provenance.origin = user_created` |
| Q6 | Dừng hướng Facebook/tiếng Việt, tạm gác AI Council; ADR-0035 Accepted |
| Q7 | P0 chỉ có CLI; UI thư viện ở P1 |
| Q8 | EffectCraft **đã cài và thử** trên máy Dung. Thư mục dữ liệu: `D:\PaperStudio\` (Dung tạo) |
| Q9 | Backup ra ổ ngoài hoặc thư mục đồng bộ cloud cá nhân (Dung chọn ổ cụ thể trước P0-11) |
