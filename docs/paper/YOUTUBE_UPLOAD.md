# Tự động tải video lên YouTube (chế độ Riêng tư)

Script `paperstudio.publish.upload` tải từng tập lên kênh của Dung ở chế độ **Private**. Mỗi tập đi kèm tiêu đề, mô tả có chương và nguồn, tag, mục Education, đánh dấu không dành cho trẻ em, tiêu đề và mô tả tiếng Việt, ảnh bìa, phụ đề EN và VI. Script **không bao giờ** đặt video ở chế độ công khai. Dung xem trên YouTube rồi tự chuyển sang Công khai hoặc hẹn giờ trong Studio.

Claude không thấy mật khẩu. Dung đăng nhập Google một lần trên trình duyệt, khóa truy cập (`token.json`) chỉ nằm trên máy Dung.

## A. Tạo khóa Google (một lần, khoảng 10 phút)

1. Vào <https://console.cloud.google.com/>, đăng nhập **đúng tài khoản Google sở hữu kênh**. Tạo project mới, ví dụ `papercut-uploader`.
2. **APIs & Services → Library**, tìm **YouTube Data API v3**, bấm **Enable**.
3. **Google Auth Platform** (hoặc *OAuth consent screen* ở giao diện cũ) → **Get started**:
   - App name: `Papercut uploader`, email hỗ trợ: email của Dung.
   - Audience: **External**.
   - Ở mục **Audience → Test users**, thêm email Google của Dung.
   - Để trạng thái **Testing**, không cần gửi Google duyệt.
4. **Clients → Create client** (giao diện cũ: *Credentials → Create credentials → OAuth client ID*), loại **Desktop app**. Bấm **Download JSON**, đổi tên thành `client_secret.json` và để vào `D:\PaperStudio\keys\`.
   Không gửi file này cho ai, cũng không đưa vào git.

## B. Chuẩn bị file trên máy

```
D:\PaperStudio\youtube\     ← giải nén youtube_upload_pack.zip vào đây (10 thư mục EP...)
D:\PaperStudio\videos\      ← 10 file MP4 bản cuối (EP001_..._v4.mp4, EPB05_..._v4.mp4, còn lại _v3)
D:\PaperStudio\keys\client_secret.json
```

Thư mục video có thêm bản cũ cũng không sao, script tự chọn số `_vN` lớn nhất cho mỗi tập.

## C. Chạy (PowerShell)

```
cd C:\Users\quocd\orchestra-studio
git fetch origin claude/project-thread-whxck2
git checkout claude/project-thread-whxck2
cd packages\paper_studio

# 1) Kiểm tra trước, không đăng nhập, không tải gì
uv run --extra youtube python -m paperstudio.publish.upload D:\PaperStudio\youtube D:\PaperStudio\videos --skip EP001 --dry-run

# 2) Thử một tập (EP001 đã được Dung tự đăng ngày 30/12, nên thử bằng Cahokia)
uv run --extra youtube python -m paperstudio.publish.upload D:\PaperStudio\youtube D:\PaperStudio\videos --client-secret D:\PaperStudio\keys\client_secret.json --only EPA02

# 3) Phần còn lại, luôn bỏ qua EP001 để không tạo bản trùng
uv run --extra youtube python -m paperstudio.publish.upload D:\PaperStudio\youtube D:\PaperStudio\videos --client-secret D:\PaperStudio\keys\client_secret.json --skip EP001
```

Lần đầu, trình duyệt mở trang đăng nhập Google. Trang này sẽ báo *"Google hasn't verified this app"*. Đây là app của chính Dung, nên bấm **Continue** rồi cho phép quyền quản lý YouTube.

Mỗi tập in ra một đường link `https://studio.youtube.com/video/.../edit`. Mở link để xem, kiểm tra, rồi chọn **Visibility → Public** hoặc **Schedule**.

## Hạn mức và lỗi thường gặp

- Mỗi ngày Google cho 10.000 đơn vị. Mỗi tập tốn khoảng 850 (2 phụ đề × 400 + ảnh bìa 50), video tính riêng với giới hạn 100 lần tải mỗi ngày. Cả 10 tập vừa đủ trong một ngày. Nếu hết hạn mức, script dừng và lưu tiến độ vào `upload_state.json`. Ngày hôm sau chạy lại đúng lệnh cũ, script làm tiếp, không tải trùng.
- Mạng rớt giữa chừng: chạy lại lệnh cũ.
- Lỗi về ảnh bìa: kênh chưa xác minh số điện thoại (Studio → Settings → Channel → Feature eligibility).
- App ở trạng thái Testing thì Google bắt đăng nhập lại sau 7 ngày. Khi đó xóa `D:\PaperStudio\keys\token.json` và chạy lại.
- Mục "AI use" được đặt là **No** (`containsSyntheticMedia: false`), đúng như đề xuất trong `README_DANG_YOUTUBE.md`. Muốn đổi thì chỉnh trong Studio.

Nguồn: [videos.insert](https://developers.google.com/youtube/v3/docs/videos/insert), [hạn mức](https://developers.google.com/youtube/v3/determine_quota_cost).
