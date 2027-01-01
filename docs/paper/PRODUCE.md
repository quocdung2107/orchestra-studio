# Dựng tập bằng một lệnh

**Ngày:** 2027-01-01 · **Code:** `packages/paper_studio/src/paperstudio/produce/`

## Phân việc

| Khi nào | Việc | Ai |
|---|---|---|
| Dung đang làm | Nghiên cứu, viết kịch bản, vẽ bối cảnh, sửa code, xem ảnh tổng hợp | Dung + Claude |
| Dung nghỉ | Giọng đọc, render, QA, gói YouTube | Script trên cloud |
| Sau đó | Xem video, tải lên, hẹn giờ đăng | Dung |

## Lệnh (chạy trong `packages/paper_studio`)

```
uv run python -m paperstudio.produce.check                     # kiểm mọi kịch bản, vài giây
uv run --extra voice python -m paperstudio.produce.make <slug> --preview   # tới ảnh tổng hợp thì dừng
uv run --extra voice python -m paperstudio.produce.make <slug>             # làm trọn một tập
uv run --extra voice python -m paperstudio.produce.make --pending --max-minutes 150   # hàng đợi ban đêm
uv run python -m paperstudio.produce.make --list               # tập nào còn chờ
```

- **Hàng đợi:** `episodes/queue.json`, mục `render`, theo thứ tự ưu tiên. Một tập rời hàng đợi khi `reports/<slug>.json` ghi
  `ok` cho đúng nội dung hiện tại. Sửa `script.json` hoặc `youtube.json` thì tập tự quay lại hàng đợi với số phiên bản mới.
- **Chạy lại:** bước nào có đầu vào không đổi thì được bỏ qua. Render bị ngắt thì tiếp tục từ đoạn đang dở.
- **Chặn lỗi:** `check` dừng trước khi tốn giờ render (nhân vật, bối cảnh, biểu tượng không tồn tại, thiếu bản dịch...).
  `qa` đọc hết file video (kích thước, độ dài, âm lượng, màn đen, im lặng, phụ đề). Cả hai không đánh giá được hình đẹp hay xấu.
- **Không tự đăng:** không lệnh nào ở đây tải lên YouTube.

## Giới hạn đã biết

- Render dùng `fork`, nên chỉ chạy trên Linux. Chưa chạy trực tiếp được trên Windows.
- Dựng bản đồ lần đầu cần khoảng 3,3 GB RAM (trước đây khoảng 7,8 GB). Các tập sau dùng lại từ `PAPERSTUDIO_CACHE`.
