# Spike S0 — "10 giây giấy thật"

**Ngày:** 2026-11-29 · **Trạng thái:** Đã duyệt (Q2: làm S0 trước P0) · Thời lượng: 4–6 buổi phần mềm + thời gian vẽ của Dung.
**Mục đích:** trước khi chốt schema rig và engine, chứng minh bằng video thật rằng: (1) file vẽ theo `ART_SPEC.md` ráp thành nhân vật cử động được, (2) phong cách giấy đạt yêu cầu của Dung, (3) chọn được engine render, (4) giọng tiếng Anh nghe được.
**Code S0 là code thử:** nằm trong `spikes/s0/`, không merge vào `main`, không có cam kết bảo trì. Thứ đáng giữ sẽ được viết lại đúng chuẩn trong P0–P2.

## 1. Việc và người làm

| # | Việc | Ai | Phụ thuộc | Kết quả |
|---|---|---|---|---|
| S0-1 | Vẽ 1 nhân vật theo `ART_SPEC.md` + 1 nền 3 lớp (cảng Boston) | **Dung** | Trả lời A1–A3 | Thư mục `D:\PaperStudio\library\inbox\<nhân vật>\` |
| S0-2 | Compositor Python tối thiểu: đọc PNG + chấm pivot → rig JSON; animation vẫy tay + chớp mắt + nói (đổi miệng); parallax 3 lớp; vân giấy + bóng đổ; xuất MP4 qua FFmpeg | Claude | Không (dùng **nhân vật giả** vẽ bằng code trong lúc chờ S0-1) | MP4 10 s, số đo thời gian/RAM |
| S0-3 | Kokoro-82M trên máy Dung: cài, đọc 2–3 câu tiếng Anh, đo RAM/tốc độ, nghe thử 3 giọng | Claude (qua Remote Control) + Dung nghe | Không | WAV + bảng đo; xác nhận license model card |
| S0-4 | EffectCraft: dựng **cùng cảnh** bằng `effectcraft-cli` (script/MCP), render headless trên máy Dung | Claude (qua Remote Control) | S0-2 (để có rig JSON) | MP4 + ghi lỗi gặp phải trên Windows |
| S0-5 | Ráp nhân vật thật của Dung vào S0-2 (và S0-4), lồng giọng S0-3 | Claude | S0-1 | Video 10 s hoàn chỉnh |
| S0-6 | Báo cáo 1 trang: so sánh 2 engine, phong cách, thời gian vẽ thực tế của Dung; chốt TD-1 và profile `humanoid.34.v1`; chỉnh `ART_SPEC.md` | Claude, Dung duyệt | S0-5 | `docs/paper/S0_REPORT.md` |

S0-2 và S0-3 chạy song song với việc Dung vẽ.

## 2. Tiêu chí đạt

- Từ thư mục PNG đúng chuẩn → video, **không chỉnh tay** file JSON nào (trừ khi hệ thống đã báo pivot cần kiểm tra).
- Khớp xoay không hở khe; mắt/miệng đổi đúng chỗ.
- Render 10 s 1080p30 trên máy Dung ≤ 3 phút, RAM ≤ 1 GB (compositor). [GĐ, là mục tiêu, sẽ ghi số đo thật]
- Dung xem và nói "đúng phong cách" hoặc chỉ ra cần đổi gì.

## 3. Câu hỏi đang chờ
- A1–A3 trong `ART_SPEC.md` (phần mềm vẽ, góc nhìn, nhân vật đầu tiên).
- Để chạy S0-3/S0-4 trên máy Dung cần một phiên Remote Control trong thư mục `D:\PaperStudio\` (Dung sẽ tạo).

## 4. Sau S0
P0 (thư viện asset, 12 buổi, `PROPOSAL.md` §10) bắt đầu ngay sau khi Dung duyệt `S0_REPORT.md`. Song song, Dung có thể chạy lộ trình kịch bản B1–B3 (`SCRIPT_WORKFLOW.md`) cho tập pilot "The Boston Tea Party (1773)", vì bước đó không cần phần mềm.
