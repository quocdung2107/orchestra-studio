# Câu dài có làm hỏng giọng đọc không?

**Ngày:** 2027-01-01 · Dung hỏi · **Kết luận:** không, ở độ dài hiện có. Bỏ trần cứng 20 từ.

Cách đo: Kokoro `af_heart` đọc 180 dòng (cả tập De Soto và 75 dòng có câu dài nhất của các tập khác), Whisper turbo nghe lại,
so từng chữ với kịch bản. Nhóm theo câu dài nhất trong dòng.

| Câu dài nhất | Số dòng | Số từ | Từ bị mất | Nhịp (âm vị/giây, đã chia tốc độ) | Đoạn dài nhất không nghỉ, trung vị |
|---|---|---|---|---|---|
| ≤ 15 từ | 51 | 948 | 0 | 18,6 | 2,5 s |
| 16–20 | 40 | 916 | 0 (*) | 18,7 | 2,8 s |
| 21–25 | 9 | 231 | 0 | 18,4 | 2,8 s |
| 26–30 | 66 | 2105 | 0 | 18,6 | 2,9 s |
| 31–36 | 14 | 524 | 0 | 18,6 | 3,1 s |

(*) Whisper bỏ câu "Thanks for watching..." ở De Soto L105. Nghe riêng đoạn cuối thì đủ chữ: lỗi của bộ nghe lại, không phải của giọng.

- Chỗ khác chữ là tên riêng, số và chính tả ("twelve"/"12", "Ringmann"/"Ringman"). Phép đo này không chấm được phát âm tên riêng.
- Engine nhận tối đa 510 âm vị mỗi lượt; dòng dài nhất trong 20 tập có 420.
- Chưa đo bằng tai người. Cảm giác hay/dở vẫn cần Dung nghe.

Quy tắc mới trong `produce.check` (chỉ cảnh báo, không chặn): quá 20 từ liền không có dấu nghỉ; câu trên 35 từ; hoặc hơn 20% số câu
trong tập dài trên 20 từ. Các ngưỡng này là lựa chọn biên tập, không phải giới hạn kỹ thuật.
