# ADR-0036 — Episode renderer: cảnh vẽ bằng code, âm thanh sinh bằng code, render song song theo đoạn

**Status:** Proposed (video thử T01, chờ Dung xem) · **Date:** 2026-12-23
**Liên quan:** ADR-0035, `docs/paper/CHANNEL_PLAN.md`, `docs/paper/TEST_EPISODE_T01.md`

## Context
Dung cần một video thử 15 phút hoàn chỉnh (hình, chuyển động, giọng, nhạc, hiệu ứng, chữ chạy) để định hướng. Máy cloud không có GPU, không vào được Hugging Face; máy Dung 7,4 GB RAM. Kênh cần chi phí gần như bằng 0 cho mỗi tập và không vướng bản quyền.

## Decision
- `paperstudio.episode`: mỗi `kind` cảnh trong `script.json` là một class; giấy được cắt một lần khi setup, mỗi khung hình chỉ dán sprite và vẽ hình đơn giản. Mọi thứ là hàm thuần của thời gian, nên render được từng đoạn độc lập.
- Render: process cha setup toàn bộ cảnh, fork N worker (copy-on-write), mỗi worker ghi một đoạn 20 s ra FFmpeg (libx264, 1 thread), cuối cùng nối bằng concat demuxer, không mã hoá lại.
- Âm thanh: nhạc nền, ambience và hiệu ứng tạo bằng numpy (không dùng sample ngoài), ducking dưới giọng đọc, chuẩn hoá −16 LUFS bằng FFmpeg `loudnorm`. Phụ đề EN + VI nhúng dạng soft subtitle và xuất `.srt`.
- Giọng đọc: engine cắm được (`narrate.py`), mặc định Kokoro-82M (Apache-2.0, CPU), có cache theo câu. Cảm xúc diễn đạt bằng tốc độ và ngắt nghỉ theo `mood` từng câu. Engine có điều khiển cảm xúc (Chatterbox, MIT) là bước kế tiếp khi có quyền tải weights.
- Không dùng Remotion (giấy phép công ty khi quy mô lớn), Motion Canvas, Manim trong lõi: cùng một ngôn ngữ (Python) với compositor và rig hiện có, và không cần trình duyệt headless. Có thể thêm làm adapter cho cảnh đặc biệt sau.

## Consequences
- Một tập 14,6 phút render được trên 4 lõi CPU trong khoảng 15 phút, chi phí máy gần như 0.
- Chất lượng hình phụ thuộc thư viện prop/scene vẽ bằng code; mỗi chủ đề mới cần thêm prop (đã có Ice Age pack).
- Nhạc sinh bằng code nghe "đúng nhịp, sạch" nhưng đơn giản; có thể thay bằng nhạc thư viện có giấy phép rõ khi kênh chạy thật.
