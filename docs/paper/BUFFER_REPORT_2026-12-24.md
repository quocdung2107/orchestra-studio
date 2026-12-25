# Báo cáo sản xuất tập đệm — 24/12/2026

## Kết quả

| Tập | Track | Tên | Thời lượng | Lời | Trạng thái |
|---|---|---|---|---|---|
| EP-001 | A1 | The First Americans | 14:56 | 2080 | Render xong, đã sửa theo nguồn 2026 (Monte Verde) |
| EP-B01 | B / Lives | Ben Franklin | 10:32 | 1422 | Render xong |
| EP-B02 | B / Myths | Washington myths | 7:17 | 1067 | Render xong |
| EP-B03 | B / Daily life | Colonial kitchen | 6:48 | 1018 | Render xong |
| EP-A02 | A2 | Cahokia | 7:20 | 1005 | Render xong |

Mỗi tập có `episodes/<slug>/script.json` (EN+VI) và `FACT_CHECK.md` (nguồn, mục "cần mở").
Sửa tập: chỉnh `script.json` → chạy lại TTS (cache theo câu, chỉ câu đổi mới tốn thời gian) → render.
Chỉ đổi nhạc/tiếng: `--reuse-video` (không render lại hình, ~4 phút). Render bị ngắt: chạy lại cùng lệnh, chunk đã xong được bỏ qua.

## Thời gian đo được (máy cloud 4 nhân, không GPU)

- Viết + kiểm nguồn + dựng cảnh một tập B: ~5–10 phút làm việc của Claude cho bản ~7–10 phút video. Tập A có bản đồ/nghiên cứu sâu hơn: 15–25 phút.
- TTS Kokoro: ~5 phút cho 1000 lời.
- Render khi máy rảnh: ~9–10 khung/giây (A2 7:20 render 9 phút trên 4 nhân) → tập 15 phút ≈ 18–20 phút. Khi chạy song song với TTS thì chậm 3–5 lần.
- Nút thắt là CPU render và độ sâu nghiên cứu, không phải số lượt viết.

## Phát hiện

1. Kịch bản có nguồn kiểm chứng ra ngắn hơn mục tiêu (B 7–10 phút so với 10–13; A2 7 phút so với 12–15). Muốn đủ dài cần thêm 1 vòng nghiên cứu (thêm cảnh, thêm góc nhìn nguồn) cho mỗi tập — tốn thêm token.
2. Nguyên tắc 2–3 nguồn có giá trị thật: Monte Verde được định tuổi lại năm 2026 (Surovell et al., Science), kịch bản cũ đã sai.
3. Lỗi camera cắt biểu đồ được chặn tự động: render dừng nếu QA khung an toàn thất bại.

## Hạn mức Pro

Claude không đọc được bộ đếm token trong phiên. Dung xem tại claude.ai → Settings → Usage, ghi % trước và sau một phiên làm tập.
Ước lượng (giả thuyết, cần Dung đối chiếu % thực): một phiên hôm nay làm được 5 kịch bản + 4–5 video. Nếu % dùng của phiên này < 50% hạn mức tuần thì 2 tập/tuần dư sức; mức thực tế quyết định có nên kéo dài tập (vòng nghiên cứu thêm) hay không.

## Điểm yếu thấy khi xem lại (sửa ở vòng sau)

- Cảnh Document nhiều chỗ trống khi trích dẫn ngắn (A2 "Cahokia, rediscovered"): cần thêm hình minh họa/bản đồ nhỏ.
- Cảnh Stage dùng lại cùng bối cảnh lâu; tập ngắn nên ít cảnh, nhịp hình chưa dày bằng EP-001.

## Đợt 2 — 25/12/2026 (06:56–07:46 giờ VN)

| Tập | Track | Tên | Thời lượng | Lời |
|---|---|---|---|---|
| EP-A03 | A3 | Mesa Verde | 8:48 | 1276 |
| EP-B04 | B / Lives | Tisquantum | 7:30 | 1056 |
| EP-B05 | B / Places & Maps | The Map That Named America | 6:42 | 942 |

- Tổng thời gian từ lúc Dung nhắn đến lúc có 3 video: ~50 phút. Trong đó nghiên cứu + viết + kiểm nguồn ~25 phút, render ~40 phút (chạy song song một phần).
- Tài sản mới dùng lại được: bối cảnh `cliff` (vách đá có nhà), bãi cát trước cảnh `harbor` (nhân vật không còn đứng trên mặt nước), 5 nhân vật (CHR-00011..15).
- Hai đợt cộng lại: 8 video, ~70 phút nội dung trong khoảng 3,5 giờ máy.
- Vẫn ngắn hơn mục tiêu (B 7 phút so với 10–13). Kế hoạch: thêm 1 cảnh "nguồn nói gì" + 1 cảnh bản đồ cho mỗi tập ở vòng sửa.
