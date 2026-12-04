# Kiểm kê kiến thức skill Game UI Kit (bản cũ) — tổng quan

Ngày 04/12/2026, nhánh `rebuild/skill-v2`. Đây là bước 1 của việc xây lại: rút toàn bộ quy tắc, tư duy và bài học từ bản cũ để giữ lại trước khi viết skill mới. Chưa có mã mới nào.

## Nguồn đã đọc

| File thô | Nguồn | Số mục |
|---|---|---|
| raw/A-skill-commands.md | `SKILL.md`, 6 lệnh, README, form JSON | 726 |
| raw/B-references.md | thư mục `references/` | 941 |
| raw/C-AS39.md | ghi chú bài học AS39 | 254 |
| raw/D-AS94.md | ghi chú bài học AS94 | 148 |
| raw/E-audit-evidence.md | lời gốc người dùng 27/11–04/12 và bản rà soát | 128 |
| raw/F-scripts.md | mã script: mã làm gì, chỗ làm ngược yêu cầu, giữ/viết lại/bỏ, schema dữ liệu | — |

## Bảng đã gộp (bỏ trùng, giữ bản yêu cầu cuối)

| File | Nội dung | Quy tắc chung |
|---|---|---|
| [1-thiet-ke.md](1-thiet-ke.md) | layout, phân cấp, style, reference, popup, shop, quảng cáo, font, trạng thái; hồ sơ từng project | 174 (+47 mục riêng project) |
| [2-san-xuat.md](2-san-xuat.md) | component, sprite, 9-slice, PSD, fidelity, export; mã cũ giữ/viết lại/bỏ | 150 |
| [3-quy-trinh.md](3-quy-trinh.md) | lệnh, form, câu hỏi chờ, state, chốt/duyệt, quyền, gen ảnh; sơ đồ luồng và 19 điểm gãy | 254 |
| [4-bo-sung.md](4-bo-sung.md) | 47 mục thô chưa được ba bảng trên trích dẫn | — |

Độ phủ: cả 2.197 mục thô đều được trích dẫn ở ít nhất một trong các file 1–4. Phép kiểm chỉ dò ID, không xác nhận từng ý đã được diễn đạt đúng.

## Kết luận chính

1. **Phần lớn lỗi không phải do thiếu quy tắc mà do quy tắc chỉ là lời văn.** Nhiều bài học AS94 chỉ lặp lại quy tắc đã có. Bản mới cần cổng kiểm tra bằng mã ở từng bước.
2. **Mã cũ làm ngược yêu cầu ở ít nhất 15 chỗ:**
   - sinh `_disabled`/`_pressed` mặc định;
   - backdrop dim 0.45 + blur 14 và dựng nền từ layout;
   - `verify_psd` không kiểm fidelity;
   - không script nào ghi `quality_required`;
   - gán `reference_role` cho cả màn;
   - cho phép `stretch`;
   - canvas mặc định ngang 1920×1080;
   - cảnh báo khuyến khích thêm decor;
   - vectorize mặc định;
   - chữ xuất thành pixel;
   - hằng số riêng project nằm trong mã chung…

   Chi tiết ở F và cột "Mã cũ" của các bảng gộp.
3. **Luồng giữa các lệnh gãy ở 19 điểm** (3-quy-trinh.md mục 2). Ví dụ: hai loại layout cùng ghi một file; duyệt wireframe không để lại bản ghi; key export lệch giữa hai script; cờ chất lượng do agent tự khai.
4. **Phần mã đáng giữ:** cắt sprite, 9-slice, text layer, wireframe HTML, background, archives, photoshop, thư viện sprite_quality, psd_recipe, workflow approve/sync/question, server form.

## Cần người dùng quyết định

Đã gộp trùng từ ba file. Mỗi điểm có phương án và nguồn đầy đủ trong file tương ứng.

### Ảnh hưởng kiến trúc (nên quyết trước)

| # | Vấn đề | Khuyến nghị |
|---|---|---|
| K1 | Sprite production thuộc `$mockup` hay `$export` | Một pipeline duy nhất do `$export` sở hữu; mục "Tạo UI kit sprite" sau khi chốt mockup gọi sang pipeline đó. `$export` không gen lại master đã duyệt. |
| K2 | PSD "khớp 95%" đo thế nào, có chặn không | Cổng hai tầng, đo theo vùng component trên render Photoshop. Dưới ngưỡng sàn thì chặn; từ sàn đến 0.95 bắt review ảnh. Thêm phép thử sửa thật (đổi fill/text, vùng hiển thị phải đổi). |
| K3 | Phạm vi cấm disabled | Chỉ cấm sinh disabled mặc định. Locked/unavailable/xám có trong demo vẫn làm. |
| K4 | Form mockup bắt buộc wireframe | Bỏ bắt buộc; cần ít nhất một trong: wireframe, màn prototype, mô tả màn. |
| K5 | Trường `options` mang hai nghĩa | Tách `demo_options` (form hỏi) và `production_layouts` (mặc định 1). |
| K6 | Giữ 6 lệnh hiện có? | Lời gốc chỉ nói giữ form; "sáu lệnh" là diễn giải. Khuyến nghị giữ 6 lệnh nhưng cần bạn xác nhận. |
| K7 | Base set `ui_kit_standard` (6 màu nút, 32 icon…) | Dùng làm checklist tham chiếu; chỉ bắt buộc khi hồ sơ project bật. |
| K8 | Thống nhất retry | 1 lần thử lại cùng cách, 1 lần đổi cách, rồi dừng và báo; áp cho demo, nền, bản sửa. |
| K9 | PSD khi không có recipe | Bỏ vectorize mặc định và writer chữ pixel. Không dựng được shape thì dùng Smart Object và báo rõ "chưa native". |
| K10 | Nguồn gốc danh sách thể loại/style/màn | Google Sheet là gốc, sinh ra một file JSON duy nhất. |

### Thiết kế

| # | Vấn đề | Khuyến nghị |
|---|---|---|
| T1 | "Tham khảo ~80%" và "y như reference" | 80% là mặc định khi nói "tham khảo/làm theo". "Y như/giống hệt/dùng trực tiếp" thì bám màu và thành phần, trừ chức năng game không có. |
| T2 | Settings góc trên (thường bên phải) | Mặc định chung, có ngoại lệ. |
| T3 | IAP và ads-nhận-thưởng | Tách khỏi cụm chức năng thường; trong cụm offer gộp hay tách tùy project. |
| T4 | Gợi ý cứng Offer Rail trái / Activity Rail phải | Sửa thành mô tả vùng, không gán cạnh. |
| T5 | Dim 0.8 | Lớp đen opacity 0.8, không blur; đổi mặc định script thành giá trị này. |
| T6 | Fullscreen dùng nút Back góc trái trên thay X | Mặc định mềm cho màn fullscreen con (hiện mới có ở AS98). |
| T7 | Mask thay scrollbar | Mặc định chung, ngoại lệ khi cần thấy tiến độ cuộn. |
| T8 | Shadow 90°, gradient vàng–đỏ/vàng–tím | Chỉ áp cho màn và project đó. |
| T9 | Hai lựa chọn ngang hàng (×1/×2) | Vẫn chỉ một CTA chính nổi nhất. |
| T10 | Vùng chạm ~7% cạnh ngắn | Chỉ cảnh báo kèm review, không chặn. |
| T11 | "BlockWar" và "Bakery" trong references | Cần mã AS tương ứng để xếp hồ sơ project. |

### Sản xuất và quy trình chi tiết (có thể quyết sau)

- **9-slice:** chỉ dùng khi đã được duyệt sau khi xem preview min/max.
- **"Kích thước tối ưu":** bằng vị trí đặt lớn nhất; phóng to trên 1.0× là lỗi.
- **Ảnh gần trùng phải dùng chung một master:** ngưỡng pHash ≤ 6/64.
- **Background:** tách nền UI kit khỏi nền cảnh. Kích thước motif pattern tối thiểu cần số từ bạn.
- **`WarnRunningScripts` của Photoshop:** hỏi đồng ý một lần cho mỗi bản, không tự tắt.
- **`$reset`:** không xóa folder ngoài và Figma, chỉ đánh dấu stale.
- **Câu hỏi chờ:** chỉ dùng một cơ chế. Form dùng cho brief nhiều trường; Question dùng cho lựa chọn 2–4 phương án.
- **Số ảnh gen:** số trong form coi như đã đồng ý. Phải chờ khi vượt số đã thống nhất, khi tạo asset ngoài form, hoặc khi hết quyền tự quyết.
- **Quyền tự quyết có thời hạn:** lưu `scope`/`expires_at` trong state.
- **File wireframe:** tách `wireframes/` khỏi `mockups/`.
- **Hai chat cùng ghi handoff:** đọc lại trước khi hỏi; chỉ thêm khóa nếu lỗi tái diễn.
- **Gợi ý "mẫu đã dùng" (sqlite trong `$CODEX_HOME`):** chuyển vào workspace hoặc bỏ.
- **`clean_inputs`:** chỉ xóa trong thư mục của form vừa gửi.
