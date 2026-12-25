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

## Đợt 3 — 25/12/2026 (~10:00–11:08 giờ VN), quy tắc mới 15–20 phút

| Tập | Tên | Thời lượng | Lời | Cảnh |
|---|---|---|---|---|
| EP-B06 | Pocahontas | 15:23 | 2109 | 18 (2 chân dung, 4 bản đồ) |
| EP-A04 | Chaco Canyon | 15:11 | 2135 | 17 (4 bản đồ) |

- Mức dùng Pro Dung báo: 45% hạn mức tuần sau 8 tập đệm (chưa rõ tuần bắt đầu khi nào, có thể gồm việc khác).
- Nâng cấp dùng lại được: cảnh `map` (ghim, tuyến đường, nhãn, máy quay lướt), cảnh `portrait` (khung oval + dòng nguồn: chân dung thật hay phỏng dựng), bản đồ toàn thế giới có sông, hồ, ranh giới bang, 3 bối cảnh mới, chi tiết nhân vật theo chân dung (cổ áo ren, mũ cao, râu nhọn, khuyên tai), 5 nhân vật Virginia 1600s.
- Thời gian: ~65 phút từ lúc Dung nhắn đến 2 video 15 phút (trong đó ~25 phút nâng cấp công cụ, chỉ tốn một lần). Render một tập 15 phút: 15–21 phút trên 4 nhân.
- Ước lượng ban đầu (giả thuyết): 4–5 tập 15 phút/tuần.
- **Đo lại (Dung, 12:30 giờ VN):** 46% sau đợt 3, tức đợt 3 (2 tập 15 phút + nâng cấp công cụ) chỉ tăng ~1 điểm. Ước lượng ban đầu quá thấp, hoặc % làm tròn/cập nhật chậm. Cần thêm 1–2 lần đọc (trước và sau mỗi đợt) mới kết luận được. Nếu đúng ~1 điểm/2 tập, hạn mức không phải nút thắt; nút thắt là thời gian render (~20 phút/tập) và thời gian Dung duyệt.

## Đợt 4 — 25/12/2026 (từ ~12:30 giờ VN): kéo dài tập đệm, sửa trên bản cũ

| Tập | Bản cũ | Bản mới | Thêm gì |
|---|---|---|---|
| EP-001 First Americans | 14:56 | ~16:10 | cảnh bản đồ 4 di chỉ sớm (Cooper's Ferry, Page-Ladson, Meadowcroft, Bluefish Caves), nói rõ cái nào còn tranh cãi |
| EP-A02 Cahokia | 7:20 | ~15:15 | 7 cảnh: vì sao ở đây (ba con sông), mạng lưới Mississippi, đồ vật (Birdman, đá chunkey, vỏ sò), Quảng trường Lớn và tường gỗ, trò chunkey, một ngày ở Cahokia (phỏng dựng), Woodhenge, con cháu ngày nay (Osage, Sugarloaf) |

- Chỉ đọc giọng cho câu mới (bộ nhớ giọng theo câu): EP-001 30 giây, Cahokia ~3 phút.
- **Lỗi tìm thấy và đã sửa:** từ đợt 3, bản đồ thế giới bị ép dẹt 2 lần theo chiều dọc (chiều cao bản đồ không được nhân đôi khi chiều ngang tăng gấp 3). Ảnh hưởng các cảnh bản đồ của Pocahontas và Chaco đã giao. Đã sửa, thêm test tỉ lệ; chỉ render lại các đoạn 20 giây có bản đồ của hai tập này (giọng, phụ đề, thời lượng giữ nguyên). Bản đồ đúng tỉ lệ cần ~7,8 GB RAM khi dựng, nên không chạy hai tập có bản đồ cùng lúc.
- Bản đồ của tập trước thời thuộc địa giờ chỉ vẽ sông, hồ (`"map_details": "water"`), không vẽ ranh giới bang hiện đại.

## Đợt 5 — 26/12/2026 (~00:30–01:05 giờ VN): EP-B01 Franklin 10:32 → 15:41

- 5 cảnh mới: chân dung (theo Duplessis 1778), xưởng phát minh (lò 1742, kính hai tròng, armonica 1761...), bản đồ 8 lần vượt Đại Tây Dương + Gulf Stream, Franklin ở Passy (mũ lông theo bản khắc 1777), bảng huyền thoại/ghi chép (gà tây, giờ mùa hè).
- 2 nhân vật mới CHR-00021 `franklin`, CHR-00022 `franklin-paris`; charkit thêm cổ áo lông và mũ lông.
- Render 21,5 phút (setup 6,4 phút vì bản đồ). Tổng ~35 phút từ lúc bắt đầu đến video.

## Đợt 6 — 26/12/2026 (~01:00–04:30 giờ VN): kéo dài nốt các tập đệm còn ngắn

| Tập | Bản cũ | Bản mới | Thêm gì |
|---|---|---|---|
| EP-B02 Washington | 7:17 | 15:02 | chân dung (theo Stuart 1796), bản đồ Virginia, nghề đo đạc, cầu nguyện ở Valley Forge và "so help me God", thư Nicola + Newburgh, di chúc 1799 |
| EP-B03 Bếp thuộc địa | 6:48 | 15:07 | dụng cụ lạ, bữa tối nhà khá giả, bốn mùa trong bếp, nhà xông khói (bối cảnh mới), bản đồ đường/mật mía, ngô, bếp khác nhau theo tầng lớp, sách công thức |
| EP-A03 Mesa Verde | 8:48 | 15:05 | bản đồ Four Corners, đồ vật, một ngày ở hốc đá (phỏng dựng), niên đại vòng cây, chân dung Nordenskiöld; 2 nhân vật theo ảnh 1890s |
| EP-B04 Tisquantum | 7:30 | 15:02 | bản đồ hành trình 1614–1619, hiệp ước 1621, chân dung Winslow (bức duy nhất vẽ từ người thật), bữa tiệc 1621, Wampanoag ngày nay |
| EP-B05 Bản đồ đặt tên châu Mỹ | 6:42 | 15:08 | bản đồ các chuyến đi (Columbus, Vespucci, Balboa), chân dung Vespucci (phỏng dựng theo tranh Ghirlandaio, nói rõ không chắc), nguồn của người vẽ bản đồ, trích Cosmographiae Introductio, 1507/1516/1538, Indies và America, Đảo Rùa và Abya Yala |

- Kiểm thêm hai nguồn Franklin (tờ 100 đô theo Duplessis; 8 lần vượt biển): cả hai khớp, không phải sửa lời.
- Nhân vật mới theo chân dung: CHR-00023 Washington 1796, CHR-00024 Nordenskiöld, CHR-00025 Richard Wetherill, CHR-00026 Winslow 1651, CHR-00027 Vespucci (phỏng dựng). charkit thêm cổ áo jabot, tóc "crop", tóc "page" kiểu Florence.
- Lỗi bắt được trước khi render: Nicola bị vẽ thành lính áo đỏ (sai, ông là sĩ quan Lục quân Lục địa), nhãn bản đồ đè nhau, cảnh tài liệu trống, chú thích nguồn chân dung quá dài.
- Thời gian: mỗi tập kéo dài ~25–35 phút viết + kiểm nguồn, lồng tiếng câu mới 3–5 phút, render ~23–24 phút (tập có bản đồ). Render phải chạy nối tiếp vì RAM.
- Sau đợt này, cả 13 tập đệm đều ≥ 15 phút.
