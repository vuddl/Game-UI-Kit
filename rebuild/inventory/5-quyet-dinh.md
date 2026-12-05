# Quyết định của người dùng (04/12/2026)

Trả lời form quyết định. Mã câu hỏi theo [0-tong-quan.md](0-tong-quan.md). "Chưa chốt" nghĩa là cần trao đổi thêm, chưa được áp dụng.

## Đã chốt

| Mã | Quyết định |
|---|---|
| K2 | Nghiệm thu PSD bằng cổng 2 tầng, đo theo từng component: dưới ngưỡng sàn thì chặn; từ sàn đến 0.95 thì bắt review ảnh. Kèm phép thử sửa thật (đổi fill/text, vùng hiển thị phải đổi). |
| K3 | Chỉ cấm sinh disabled mặc định. Trạng thái locked, unavailable hoặc xám có trong demo vẫn làm. |
| K4 | Form mockup không bắt buộc wireframe; cần ít nhất một trong: wireframe, màn prototype, mô tả màn. |
| K5 | Tách thành hai trường: `demo_options` (form hỏi) và `production_layouts` (mặc định 1). |
| K7 | `ui_kit_standard` là checklist tham chiếu; chỉ bắt buộc khi hồ sơ project bật. |
| K8 | Retry: 1 lần thử lại cùng cách, 1 lần đổi cách, rồi dừng và báo. Áp cho demo, nền và bản sửa. |
| K9 | Không dựng được bằng shape thì dùng Smart Object và báo rõ "chưa native". Bỏ vectorize mặc định và bỏ writer chữ pixel. |
| K10 | Google Sheet là nguồn gốc của danh sách thể loại/style/màn; sinh ra một file JSON duy nhất. |
| T1 | "Tham khảo/làm theo" = bám khoảng 80%. "Y như/giống hệt/dùng trực tiếp" = bám màu và thành phần, trừ chức năng game không có. |
| T2 | Settings ở góc trên (thường bên phải, cùng hàng currency) là mặc định chung, có ngoại lệ. |
| T3 | IAP và ads-nhận-thưởng tách khỏi cụm chức năng thường; trong cụm offer gộp hay tách tùy project. |
| T4 | Bỏ gợi ý cứng Offer Rail trái / Activity Rail phải; chỉ mô tả vùng. |
| T5 | Dim popup mặc định: lớp đen opacity 0.8, không blur. Đổi mặc định của script theo giá trị này. |
| T6 | Màn fullscreen con dùng nút Back góc trái trên thay X (mặc định mềm). |
| T7 | Danh sách cuộn ưu tiên mask thay scrollbar; ngoại lệ khi cần thấy tiến độ cuộn. |
| T8 | Shadow 90°, gradient vàng–đỏ, vàng–tím chỉ áp cho màn và project đã yêu cầu. |
| T9 | Màn có hai lựa chọn vẫn chỉ có một CTA chính nổi nhất. |
| T10 | Vùng chạm khoảng 7% cạnh ngắn: chỉ cảnh báo kèm review, không chặn. |
| S1 | 9-slice chỉ được dùng sau khi preview min/max được duyệt. |
| S3 | Ảnh gần trùng phải dùng chung một master; phát hiện bằng pHash ≤ 6/64. |
| S4 | Tách hai loại nền: nền UI kit (gradient, crop nhỏ) và nền cảnh (giữ trọn master). |
| S5 | Mỗi icon trong pattern nền mặc định cỡ khoảng 100–160 px trên nền 1920×1080 (tỷ lệ theo canvas). Có thể đổi theo project. |
| S6 | Photoshop: hỏi đồng ý một lần cho mỗi bản trước khi tắt cảnh báo script, không tự tắt. |
| Q1 | `$reset` không xóa folder demo ngoài hay section Figma; chỉ đánh dấu stale. |
| Q2 | Chỉ một cơ chế ghi câu hỏi chờ. Form dùng cho brief nhiều trường; Question dùng cho lựa chọn 2–4 phương án. |
| Q3 | Số ảnh ghi trong form coi như đã đồng ý. Phải hỏi khi vượt số đó, khi tạo asset ngoài form, hoặc khi hết quyền tự quyết. |
| Q4 | Lưu quyền tự quyết có thời hạn (`scope`, `expires_at`, bằng chứng) vào state. |
| Q5 | Tách file wireframe sang thư mục riêng, không ghi chung với layout mockup. |
| Q6 | Hai chat cùng ghi một kit: đọc lại state trước khi hỏi; chỉ thêm khóa nếu lỗi tái diễn. |
| Q7 | Chuyển dữ liệu gợi ý "mẫu đã dùng" vào workspace. |
| Q8 | Chỉ dọn file đính kèm trong thư mục của form vừa gửi. |

## Chốt sau khi giải thích thêm

| Mã | Quyết định |
|---|---|
| K1 | `$export` sở hữu sprite production. `$mockup` dừng ở demo đã chốt; mục "Tạo UI kit sprite" chuyển sang `$export` cho các màn đã chốt. Form export có thêm lựa chọn "chỉ sprite PNG". |
| S2 | Kích thước tối ưu. Component giãn được (ribbon, khung, thanh, nút dài): xuất bản gọn nhất, giữ nguyên hai đầu và góc, kích thước trong game do 9-slice. Component không giãn được (icon, item, art): bằng kích thước hiển thị lớn nhất, không phóng to. Cả hai loại: cắt sát, cạnh chia hết cho 4. Ví dụ: ribbon xanh do người dùng gửi ngày 04/12. |
| K6 | Một phiên tổng là nơi duy nhất ghi state, giao việc qua file (đầu vào, nguồn chuẩn, tiêu chí xong). Phiên con nhận việc bằng lệnh riêng và chỉ ghi kết quả vào thư mục của mình. Song song là tùy chọn; chạy tuần tự trong phiên tổng vẫn phải đúng. Thử khả năng của Codex Desktop trước khi thiết kế chi tiết. Giữ 6 lệnh làm cửa vào. |
| K6 — kết quả thử Codex (04/12) | Codex Desktop có subagent gốc: `spawn_agent`, `wait_agent`, `send_message`, `followup_task`, `list_agents`, `interrupt_agent`. Tối đa 4 agent tính cả chat chính, tức 3 subagent chạy cùng lúc. Subagent có tool tạo ảnh `image_gen__imagegen`, đọc/ghi file, chạy shell và thấy skill game-ui-kit. Đã kiểm chứng: một subagent gen được 1 ảnh, tổng 63 giây từ lúc tạo đến khi xong. Ảnh 2172×724; tool không có tham số chọn kích thước. Không có cảnh báo quota. Chưa thử 3 subagent gen cùng lúc. Ngoài ra có `create_thread`/`send_message_to_thread` để tạo chat riêng, nhưng chưa rõ chat đó có tool tạo ảnh không. |
| T11 | BlockWar = AS92 (AS92_Minecraft). Bakery = AS82 (AS82_Cake, kit `ui_art/bakery_shop`). |

## Ngưỡng cổng kiểm tra (chốt 04/12/2026)

Áp vào `params` của các ca trong `v2/tests/regression/cases/` khi viết cổng.

| Mã | Ngưỡng |
|---|---|
| N1 | Lề trong suốt chỉ được là phần đệm để cạnh chia hết cho 4: tối đa 3 px mỗi trục. Bóng/glow (alpha > 0) tính là nội dung. |
| N2 | Đốm rác: phần rời dưới 64 px có alpha tối đa ≤ 32 là lỗi. Nhãn chữ/lettering được miễn. |
| N3 | Trùng master: pHash ≤ 6/64, cộng luật tên (cùng chức năng có hậu tố theo màn xuất hiện ở nhiều màn). |
| N4 | Sprite lớn hơn chỗ đặt lớn nhất trên 1,5 lần là lỗi chặn (theo chiều không giãn được; chiều giãn được theo S2 phải là bản gọn nhất). Ví dụ: btn_mint AS94 1544×480 so với chỗ đặt 729×206. |
| N5 | Smart Object trong PSD bị phóng to so với nguồn: không tính là lỗi. |
| N6 | Độ giống theo component: dưới 0.80 thì chặn; từ 0.80 đến dưới 0.95 thì bắt review. |
| N7 | Shape bị ảnh material che từ 50% trở lên là lỗi. |
| N8 | Component cùng loại: layout lệch tối đa max(4 px, 2%); layer PSD lệch tối đa 5% (effect làm phình khung). |
| N9 | Bỏ cờ `quality_required`; kiểm tra chất lượng luôn chạy bắt buộc. |
| N10 | Dùng OCR tự động để bắt chữ bị nướng vào sprite. |
| N11 | Trạng thái chốt mâu thuẫn (có ảnh chốt nhưng ghi in_review): lỗi, chặn. |
| N12 | Layout khác setup không phải lỗi nếu khớp ảnh nguồn export và được ghi rõ trong brief. |
| N13 | Backdrop popup đạt khi ≥ 99% pixel nằm trong ±1 của parent × 0.2 và độ chi tiết giữ ≥ 0.9. |

## Quyết định đo và chặn (04/12/2026, sau hiệu chỉnh trên dữ liệu thật)

| Mã | Quyết định |
|---|---|
| M1 | Cách đo độ giống PSD so với demo: SSIM độ sáng sau căn chỉnh (±4% cạnh component, scale 0.95–1.05), trên ảnh làm mờ σ1.5 và hạ ½ độ phân giải, cộng ΔE00 trung bình. Chặn khi SSIM < 0.80 hoặc ΔE > 10; đưa người dùng xem khi SSIM < 0.95 hoặc ΔE > 5. Component chủ yếu là chữ kiểm bằng OCR thay vì SSIM. Lỗi cấu trúc và mép cắt luôn chặn. |
| M2 | Màn vẽ lại hẳn (ví dụ pixel-art AS98): brief khai chế độ "vẽ lại". Ở chế độ này chỉ chặn khi lệch rất nặng (SSIM độ sáng sau căn chỉnh < 0.45 hoặc ΔE00 > 25); còn lại đưa người dùng xem. Lỗi cấu trúc (cắt vuông, cắt không sạch, material đè, cắt cụt...) vẫn luôn chặn. |
| M3 | Runner tin cậy: bằng chứng QA (render Photoshop, thử sửa) do script của skill tạo ra; bản ghi "đã duyệt" chỉ được ghi lúc người dùng bấm chốt trong form; ngưỡng đã chốt bị khóa, params của agent chỉ được siết, không được nới. Làm ở bước dựng lệnh. |
| M4 | Cấm sinh mặc định cả `_pressed` lẫn `_disabled`; chỉ làm khi brief hoặc demo yêu cầu. |
| M5 | Dải đồng màu ở giữa component giãn được dài tối đa 32 px (thay ngưỡng 16 px agent tự đặt). |
| M6 | Mỗi PSD giao cần tối thiểu 1 lần thử đổi màu fill và 1 lần thử đổi chữ. |
| M7 | Các ngưỡng kỹ thuật còn lại (OCR, căn chỉnh, alpha, dung sai px…) giữ làm mặc định, ghi rõ "chưa chốt" để chỉnh sau khi chạy thật. |

| Phản hồi 04/12 | Lỗi cắt không sạch / cắt vuông / không dựng lại đối tượng (ví dụ coin và nút + của thanh tiền Reception AS94 bị cắt nguyên hình vuông) là lỗi CHẶN, không bao giờ chỉ đưa người dùng xem. Kết luận theo component phải gộp mọi phép kiểm. |

## Quyết định thiết kế `$export` (04/12/2026)

Theo mục 9 của `rebuild/design/01-core-and-export.md`. Người dùng chọn theo khuyến nghị ở cả 9 câu.

| Mã | Quyết định |
|---|---|
| Đ1 | Các lần duyệt chặn giao hàng (9-slice, component "đưa bạn xem", chốt PSD) làm trên trang duyệt trong trình duyệt, mỗi bước một trang có ảnh. Bảng hỏi trong chat chỉ dùng cho lựa chọn vận hành (làm tiếp/sửa/dừng). |
| Đ2 | Bản ghi "đã duyệt" được ký bằng khóa nằm ngoài kit. |
| Đ3 | PSD không có chữ hoặc không có shape tô màu thì miễn loại thử sửa tương ứng, ghi rõ trong báo cáo. |
| Đ4 | "Chỉ sprite PNG" không kèm ảnh ghép; muốn ảnh ghép thì chọn "Bộ UI kit". |
| Đ5 | Đồng ý tắt cảnh báo script Photoshop: một lần cho mỗi bản Photoshop. |
| Đ6 | Màn thử lại đủ số lần vẫn không đạt: giao các màn đạt, liệt kê phần chưa giao kèm lý do; không giao kèm bản chưa đạt. |
| Đ7 | Xuất dữ liệu Unity: tạm ẩn khỏi form, làm sau khi sprite và PSD ổn. |
| Đ8 | Phiên con song song mặc định tắt, cho tới khi thử xong 3 phiên con gen ảnh cùng lúc. |
| Đ9 | Ảnh mockup người dùng gửi qua form `$export` được coi là demo đã duyệt ngay khi bấm gửi. |

## Quyết định sau lượt chạy thật `$export2` (05/12/2026)

Nguồn: lượt chạy thật màn Pause AS94 trong Codex ngày 05/12/2026 (kit k_4493b60e, lượt exp_20261205_01).

| Mã | Quyết định |
|---|---|
| S5 | Vùng giữ chỗ quảng cáo vẽ trên demo (MREC, banner…) KHÔNG xuất thành sprite. Nguồn: trên trang duyệt 9-slice, người dùng chọn "Không dùng 9-slice" cho `panel_ad_placeholder` (ô trắng "MREC AD / 300 x 250 dp") và ghi nguyên văn: "riêng các demo về ads không cần phải xuất" (bản ghi duyệt ap_0011). Cách làm: plan khai vùng đó ở `placeholders` (`kind` thuộc danh sách đóng trong policy, hiện chỉ có `ad`); không gen, không master, không sprite, không vào gói giao; chữ bên trong không khai; cổng độ phủ coi là đã nhận; bản ghép để trống chỗ đó và không so vùng đó với demo; trang duyệt kế hoạch và báo cáo cuối ghi rõ "không xuất". Vùng giữ chỗ không được đè component thật. |
| S5 — ghi chú tới model | Ghi chú người dùng gõ khi từ chối trên trang duyệt (9-slice, sprite, kế hoạch) phải đi kèm action kế tiếp của `export next`, nguyên văn, kèm component; model làm theo ghi chú trước khi áp đề xuất tự động. Ở lượt chạy thật, ghi chú trên không tới được model nên sprite quảng cáo vẫn bị dựng cố định. |
| Chưa chốt | Các ngưỡng mới của S5 (tỷ lệ đè tối đa, tỷ lệ diện tích cảnh báo, mẫu chữ gợi ý, độ tin cậy OCR cho chuỗi chỉ gồm hình tròn/nét sổ) ghi `unconfirmed` trong policy. `aspect_snap_ratio` và `placement_tolerance` giữ nguyên, chờ người dùng chốt. |
