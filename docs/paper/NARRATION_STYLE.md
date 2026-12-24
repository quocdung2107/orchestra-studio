# Quy tắc nguồn và văn phong lời kể (áp dụng mọi tập)

**Hiệu lực:** 2026-12-24, theo quyết định của Dung. Bổ sung cho `SCRIPT_WORKFLOW.md` (B2 hồ sơ lịch sử, B4 lời kể, B5 kiểm chứng).

## 1. Nguồn (trước khi viết lời kể)

1. Mỗi mốc quan trọng (ngày, số, tên, quan hệ nhân quả) có **2–3 nguồn uy tín độc lập**. Độc lập = không chép của nhau (một bài báo thuật lại một bài nghiên cứu là cùng một nguồn).
2. Thứ tự ưu tiên: cơ quan nhà nước và bảo tàng (Library of Congress, National Archives, National Park Service, Smithsonian, USGS) → bài nghiên cứu có bình duyệt và trang của trường đại học → báo/tạp chí khoa học lớn (National Geographic, Scientific American, Reuters, AP). Wikipedia chỉ để dò, không dẫn.
3. Mỗi tập chọn **một nguồn trung lập** để ghi đầu danh sách nguồn trong mô tả video: nguồn ít bị tranh cãi nhất và thuật lại nhiều phía.
4. Mốc **đang tranh cãi**: kể cả hai phía trong lời kể, nói ai nói gì, năm nào ("a 2026 study argued… the original team says…"). Không chọn phe thay người xem.
5. Ghi bảng `FACT_CHECK.md` cạnh `script.json`: mốc, câu, nguồn (đánh dấu đã mở hay mới thấy qua tìm kiếm), kết luận. Chỉ đăng khi mọi mốc có ít nhất một nguồn đã mở.
6. Nguồn có thể thay đổi: luôn tìm bản mới nhất (ví dụ Monte Verde bị định tuổi lại tháng 3/2026).

## 2. Văn phong: nghe như người kể, không như máy viết

Giọng kênh: một người kể chuyện ấm, tò mò, nói với một người bạn thông minh 12–15 tuổi trở lên.

Nên:
- Câu ngắn và vừa xen nhau. Phần lớn câu dưới 20 từ; thỉnh thoảng một câu 3–5 từ để nhấn.
- Chi tiết cụ thể thay cho tính từ: con số, tên người, đồ vật, mùi, âm thanh.
- Dùng dạng nói: "let's", "it's", "here's the thing", "that's", khi tự nhiên.
- Một câu hỏi để mở chương là đủ; trả lời bằng sự việc, không bằng câu hỏi khác.
- Nói thẳng mức chắc chắn: "most researchers think", "we don't know", "the evidence points to".

Tránh (dấu hiệu văn máy):
- Từ sáo: delve, tapestry, testament, journey (khi không có chuyến đi thật), remarkable, astonishing, incredible, profound, pivotal, unravel, shed light, in the end, truly.
- Khuôn câu: "It's not just X, it's Y"; "X wasn't Y. It was Z." lặp nhiều lần; bộ ba tính từ; "a story that is still being written"; "and so a … was born"; "Let us…".
- Kết đoạn bằng câu triết lý chung chung, hay câu tóm lại điều vừa nói.
- Mở bằng "Imagine/Picture" quá một lần mỗi tập.
- Gạch ngang dài (—) trong lời đọc; dùng dấu chấm hoặc phẩy.

Bản tiếng Việt: dịch ý cho Dung duyệt, câu tự nhiên kiểu người Việt nói, không dịch từng chữ; giữ tên riêng tiếng Anh.

## 3. Kiểm trước khi khóa kịch bản
- Đọc to 5 câu ngẫu nhiên: câu nào khó đọc một hơi thì cắt.
- Tìm các từ ở danh sách "tránh" (lệnh `grep -iE`), sửa hết.
- Mỗi câu có hình hoặc chuyển động đi kèm (kiểm tra phủ hình).
