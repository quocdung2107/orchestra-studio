# Nghiên cứu pipeline hoạt hình cắt giấy (2D puppet)

**Ngày:** 2026-11-29 · Nhãn: [KC] đã kiểm chứng, [SL] suy luận, [GĐ] đề xuất.

## 1. Bản chất kỹ thuật của hoạt hình cắt giấy [SL]

Hoạt hình cắt giấy (cut-out) là các **mảnh cứng** (mỗi mảnh một PNG có alpha) nối với nhau ở **pivot**, chuyển động bằng **xoay/dịch/co giãn** theo cây cha-con, cộng với **đổi sprite** (miệng, mắt, bàn tay) cho biểu cảm. Không cần biến dạng lưới. Vì vậy:

- Dựng được bằng compositor 2D đơn giản (ma trận affine 2D cho từng mảnh, nhân dọc theo cây khớp).
- Phong cách "giấy" đến từ **chất liệu** (vân giấy, mép xé, bóng đổ ngắn, rung nhẹ "boiling" 2–4 khung) chứ không từ chuyển động mượt. Chuyển động hơi giật (12 fps cho nhân vật trên nền 24/30 fps) còn làm tăng cảm giác thủ công.

## 2. Các kỹ thuật và cách áp dụng

| Kỹ thuật | Cách làm đề xuất | Pha |
|---|---|---|
| Rig puppet 2D | `rig.json`: danh sách mảnh, `parent`, `pivot` (tọa độ pixel trong ảnh mảnh), `rest` (vị trí/góc so với cha), `z`, giới hạn góc | P1 |
| Profile rig (tương thích) | Rig khai báo `profile: "humanoid.side.v1"` = bộ khớp bắt buộc có tên cố định (`root, torso, head, arm_l_upper, arm_l_lower, hand_l, …, mouth`). Animation nhắm vào profile, không nhắm vào character | P1 |
| Clip tái sử dụng | `animation.json`: kênh theo khớp (`rot`, `pos`, `scale`, `sprite`), keyframe theo **thời gian chuẩn hóa 0–1** + độ dài mặc định, nội suy (`step`, `linear`, `ease_in_out`), loop (`none`, `loop`, `pingpong`), root motion (có/không) | P1–P2 |
| Retargeting | Cùng profile → dùng nguyên; khác tỉ lệ → kênh `pos` nhân theo tỉ lệ chiều cao; khác profile → **không** retarget tự động, phải có bảng ánh xạ khai báo | P2 |
| Motion blending | Cộng có trọng số các kênh xoay trong `blend_s` khi chuyển clip (crossfade tuyến tính) | P2 |
| Talk / lip-sync | Đổi sprite miệng theo biên độ âm thanh (3 trạng thái: đóng/hé/mở), lấy từ file TTS. Viseme theo âm vị để sau | P2/P4 |
| Nền nhiều lớp + parallax | Background = nhiều lớp có `depth`; camera dịch `x` thì lớp dịch `x × (1/depth)` | P2 |
| Camera | Pan, zoom, rung nhẹ; tham số keyframe như animation | P2 |
| Tương tác nhân vật | Khai báo điểm gắn (`attach_points`) ở rig: `hand_r.grip`; prop gắn vào điểm đó đi theo khớp | P2 |
| Timeline | Scene manifest → danh sách sự kiện theo thời gian (clip, camera, âm thanh). Production = nối scene, giống timeline JSON v1 đã có (ADR-0032) | P2–P4 |
| Render + composite | Compositor xuất khung RGBA → pipe raw vào FFmpeg (đã có lệnh tất định, QA ffprobe, phụ đề ASS, loudnorm) | P2 |

## 3. Ánh xạ sang EffectCraft (nếu chọn adapter này) [KC theo docs repo, chưa thử]

| Khái niệm của mình | EffectCraft |
|---|---|
| Mảnh rig | Layer footage + parenting + anchor point |
| Clip animation | Keyframe trên `transform/rotation`, `position` (qua `add_keyframe` hoặc `run_script`) |
| Đổi sprite miệng | Layer opacity bật/tắt hoặc time remap trên precomp |
| Parallax | Layer 3D + camera, hoặc dịch theo expression |
| Render | `effectcraft-cli render --comp Main --out x.mp4` |

Rủi ro: `.ecproj` dùng đường dẫn tuyệt đối, chưa có schema công khai, alpha. Vì vậy chỉ **sinh** `.ecproj` trong thư mục làm việc tạm, không lưu nó làm dữ liệu gốc.

## 4. Ước lượng hiệu năng compositor Python [GĐ, phải đo ở spike S0]

Một scene 1920×1080 với 1 nền 4 lớp + 2 nhân vật × 12 mảnh: khoảng 30 phép alpha-composite mỗi khung. Pillow trên một lõi có thể đạt 5–20 khung/giây [SL]; 60 giây × 30 fps = 1800 khung → 1,5–6 phút render. Chấp nhận được cho video ngắn render qua đêm. Tối ưu sau: render lớp tĩnh một lần, nhân vật 12 fps, numpy.

## 5. Kết luận

- Cắt giấy hợp với mô hình "mảnh cứng + pivot + sprite swap" do mình tự định nghĩa. Không cần bones hay mesh.
- Chuẩn hóa **profile rig** là điều kiện để "many reusable animations" thành thật; nếu mỗi nhân vật một kiểu khớp thì không tái dùng được.
- P0 không đụng tới animation. P1 định nghĩa schema rig/animation; P2 mới render.
