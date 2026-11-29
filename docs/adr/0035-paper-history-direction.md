# ADR-0035 — Định hướng mới: phim cắt giấy lịch sử Mỹ, thư viện asset độc lập

**Status:** Accepted (Dung, 2026-11-29) · **Date:** 2026-11-29
**Liên quan:** `docs/paper/PROPOSAL.md`, `docs/research/TECHNOLOGY_DECISIONS.md`; thay thế một phần hướng "AI Video Production Company" (2026-11-06); tạm gác AI Council (ADR-0034, Proposed)

## Context
Dung đặt lại mục tiêu: ứng dụng tạo phim hoạt hình phong cách cắt giấy, giáo dục lịch sử Mỹ, lời kể tiếng Anh cho khán giả YouTube, còn giao diện và công việc bằng tiếng Việt. Master prompt "Paper Animation Asset Library & Production System" yêu cầu một thư viện asset tái sử dụng (one canonical asset — many animations — many scenes — many productions).

## Decision
- Orchestra Studio (P0–P5) và pipeline media L1–L12 được giữ làm nền tảng điều phối, job, render FFmpeg và QA.
- Nội dung/kênh đổi sang YouTube, tiếng Anh, phim cắt giấy lịch sử. Dừng đăng Facebook, CEO agent và vòng học từ số liệu của hướng 2026-11-06. AI Council tạm gác đến sau P3 của hướng mới.
- Thư viện asset là package độc lập `packages/paper_library` có CLI; dữ liệu ở thư mục ngoài git (`PAPERLIB_ROOT`, mặc định `D:\PaperStudio\library`). SQLite là nguồn chuẩn, manifest JSON ghi kèm, file lưu theo sha256 và bất biến.
- ID asset `<TYPE>-<5 số>` không mang nghĩa, không tái dùng; version là số nguyên; `handle`, tên, alias đổi được.
- Rig, animation, scene là JSON của dự án. Engine render là adapter: compositor Python → FFmpeg trước, EffectCraft sau khi spike đạt.
- AI không ghi trực tiếp vào thư viện; chỉ đọc và đề xuất qua approvals.

## Consequences
- Bảng `assets` hiện có chỉ còn dùng cho media sinh ra (voice, render), không làm registry.
- Thêm một DB thứ hai; Orchestra chỉ giữ tham chiếu `asset_id@version`.
- VieNeu không dùng cho lời kể; cần TTS tiếng Anh (đề xuất Kokoro-82M, P4).
