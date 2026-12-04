# E — Kiểm kê bằng chứng rà soát 27/11–04/12/2026

Nguồn đối chiếu:
- `notes/audits/bang-chung-2026-11-27-den-2026-12-04.json` (gọi tắt **JSON**): `messages[0..292]` (293 lời người dùng, 33 thread) và `submitted_revision_briefs[0..13]` (14 form sửa), `verification`.
- `notes/audits/ra-soat-loi-2026-11-27-den-2026-12-04.md` (gọi tắt **MD**), mã W/D/S/P/X/G.

Quy ước:
- Nguồn `m[i]` = `messages[i]` trong JSON; giờ đã đổi sang giờ Việt Nam (UTC+7). `b[i]` = `submitted_revision_briefs[i]` (giờ submitted đổi sang UTC+7; `null` = form chưa submit, nội dung note do assistant điền lại).
- Chỉ số brief: b0 album__concept_2 (AS94), b1 reception__concept_2 (AS94), b2 settings__concept_1 (AS94→Pause), b3 defeat_reward__concept_1 (AS98), b4 guns__concept_1, b5 guns r2 (null), b6 guns r3, b7 guns r4, b8 guns r5 (null), b9 level_complete__concept_2, b10 upgrades__hud_2, b11 hud r3, b12 hud r4, b13 hud r5 (đều AS98).
- Thread chính: 01a21189 Game_UI_Kit 27/11; 01a21bf7/01a21cbb/01a21d46 AS89; 01a21c03, 01a22a77, 01a22aac Game_UI_Kit; 01a22ad2 AS39; 01a22b55 ghi bài học AS39; 01a22fb2/01a23056/01a230df/01a23108 AS94; 01a230ae gen chậm; 01a23492 kiểm tra export; 01a234f2/01a23acf/01a23bcd AS98.
- "MỚI" = MD không có hoặc chỉ chạm rất xa; "MỚI (xx)" = MD có mã liên quan nhưng thiếu đúng ý này.

## 1. Hiểu game, nguồn tham chiếu và mức bám theo

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E001 | Không bám quá sát UI trong ảnh chụp màn hình của game; phải tự suy nghĩ và tạo mới theo các màn đã chốt trước đó. | Tư duy thiết kế | Chung | Không | MỚI | m[3] 27/11 13:01 |
| E002 | Đừng sao chép style UI có sẵn trong prototype Unity (coin, vật đựng coin, cách đổ bóng/làm bóng đầu title popup, frame, nút, nền kem dưới số lượng) — "không có 1 tí sáng tạo nào và cực kì nhàm chán". Prototype là nguồn chức năng/nội dung, không phải nguồn style mặc định. | Tư duy thiết kế | Chung (phát sinh AS39) | Không | MỚI (D07 chỉ nói lệch màu) | m[135] 30/11 18:01 mục 3 |
| E003 | Reference gửi để học background/pattern thì chỉ học background/pattern; không copy toàn bộ yếu tố (UI style) trong ref. Phải xác định ref dùng để học thuộc tính gì. | Tư duy thiết kế | Chung | Có: brief phải có trường vai trò cho từng ảnh ref; lint báo lỗi nếu ref không có vai trò | D06, W16 | m[130] 30/11 17:34 |
| E004 | Khi người dùng bảo tham khảo/làm theo một chỉ định chính xác: chọn lọc và làm giống yêu cầu khoảng **80%**, phần còn lại sáng tạo cho hợp content có sẵn và hợp art style đã chốt. | Tư duy thiết kế | Chung | Không | MỚI | m[139] 01/12 09:24 mục 6 |
| E005 | Ngoại lệ có chủ đích: khi người dùng nói "y như ảnh reference" thì làm màu sắc và thành phần UI giống reference (AS98 Shop). | Quy tắc cứng | AS98 (cách diễn đạt dùng chung) | Không | X01 | m[216] 02/12 11:24 |
| E006 | UI style (casual/playful) là style của UI/UX, không phải của toàn bộ môi trường game; world/vật thể 2D hay 3D phải đọc từ project và giữ đúng. Sửa "quá 3D" không có nghĩa là chuyển thành 2D phẳng hoàn toàn. | Tư duy thiết kế | Chung | Không | D01 | m[106] 30/11 14:20 |
| E007 | Phải hiểu game trước khi đề xuất (thể loại, ngang/dọc, tóm tắt gameplay) — người dùng hỏi trực tiếp và phê bình "có thực sự là bạn hiểu game không". | Quy trình | Chung | Có: bước setup phải xuất bản tóm tắt genre/orientation/gameplay trước khi gen | MỚI (W02 chỉ nói prefill) | m[12] 27/11 13:55; m[106] 30/11 14:20 |
| E008 | Màn được liệt kê phải đúng logic game: người dùng hỏi "game này k có màn thắng à? logic ấy" — inventory màn cần suy luận đủ luồng (thắng/thua/thưởng…), không chỉ liệt kê màn đang thấy. | Tư duy thiết kế | Chung (phát sinh AS98) | Có: checklist luồng chuẩn (win/lose/reward/pause/settings/shop) so với danh sách màn | MỚI | m[246] 02/12 19:05 |
| E009 | Khi lấy ảnh tham khảo từ một game trên store: người dùng chọn "chơi game và chụp các màn hình bên trong", không chỉ lấy bộ ảnh Google Play. | Quy trình | Chung | Không | MỚI | m[100], m[101] 30/11 14:00 |
| E010 | Người dùng gửi asset/component/thẻ demo của mình thì dùng trực tiếp ("dùng popup này nè", "lấy luôn thẻ tôi demo này vào thay thế"), không gen lại phiên bản khác. | Quy tắc cứng | Chung | Có: hash asset người dùng xuất hiện trong composition | MỚI (X12 chỉ cho PSD AS98) | m[29] 27/11 16:42; m[139] 01/12 09:24 mục 6 |
| E011 | Người dùng tự sửa nhanh demo và gửi lại: phải phân tích các thay đổi và rút bài học; khi được yêu cầu thì tự fill phần còn thiếu (vd set coin). | Quy trình | Chung | Không | MỚI | m[119] 30/11 16:36; m[140] 01/12 10:02 |
| E012 | Khi style lệch nhiều lần: mô tả lại/phân tích style đã chốt trước khi sửa tiếp. | Quy trình | Chung | Có: bước revise phải đọc lại style snapshot đã chốt | MỚI | m[138] 01/12 08:55 |
| E013 | Phân tích kỹ thuật ref khi được yêu cầu: cách làm icon, nút, stroke/shadow chữ, cách dùng màu. | Quy trình | Chung | Không | MỚI | m[126] 30/11 17:18 |
| E014 | Style AS39 đã chốt là **một** phương án tham chiếu khi người dùng yêu cầu casual/playful/bold cartoon, không đại diện cho cả style đó. | Tư duy thiết kế | Chung (nguồn AS39) | Không | D07, G07 | m[144] 01/12 10:14 |

## 2. Bố cục, phân nhóm và phân cấp ưu tiên

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E015 | Phải phân cấp ưu tiên thị giác: trên Main vùng cần tập trung nhất là mode chơi, sau đó đến nút chức năng; nền và mode không được hòa vào nhau. | Tư duy thiết kế | Chung | Không | D05 (thiếu thứ tự ưu tiên tường minh) | m[118] 30/11 15:09 |
| E016 | Nhóm theo công năng: IAP một nhóm, chức năng thường một nhóm; nhóm là phân khu vực rõ ràng, không phải lúc nào cũng dính chung một nền. | Tư duy thiết kế | Chung | Không | D03 | m[109] 14:27; m[118] 15:09, 30/11 |
| E017 | Settings (ngang hay dọc) hầu hết đặt góc trên cùng hàng với thanh currencies, **phần lớn bên phải**, trừ yêu cầu đặc biệt. | Tư duy thiết kế | Chung (mặc định mềm) | Có: kiểm tọa độ Settings nằm vùng top-corner | D04 | m[111] 30/11 14:31 |
| E018 | IAP và xem-ads-nhận-thưởng thường gần nhau nhưng tách nhóm: vd Shop + No Ads cùng cấp dưới cụm currencies căn phải; +1000/rewards đặt cùng nhau gần nhóm IAP; gói pack IAP (nếu có) đứng nổi bật để kích thích mua. | Tư duy thiết kế | Chung (ví dụ) | Không | D03 | m[112] 30/11 14:36 |
| E019 | Tách cụm player/profile khỏi nhóm chức năng. | Tư duy thiết kế | Chung | Không | D04 | m[113] 30/11 14:39 |
| E020 | Chức năng thường (shop, spin, skins, rewards) gom vào một cụm **thuận tay**, style đơn giản; cụm IAP/nhận thưởng (+1000 gold, no ads) gom một góc, thể hiện đặc biệt đẹp hơn. | Tư duy thiết kế | Chung | Không | D03 (thiếu ý thuận tay/khác cấp thể hiện) | m[119] 30/11 16:36 |
| E021 | Cách thể hiện nút chức năng trên Home/Main hay gặp: icon + tên + frame bên dưới; khu vực player/profile và pack IAP có cách thể hiện riêng (ảnh mẫu). | Tư duy thiết kế | Chung | Không | MỚI | m[118] 30/11 15:09 |
| E022 | Bỏ chữ/nút thừa khi affordance đã đủ: bỏ "Choose a mode" và 2 mũi tên vì thẻ khuất sau mép màn đã báo hiệu trượt ngang. | Tư duy thiết kế | Chung (AS39) | Không | MỚI (D09 chỉ nói cue che mép) | m[119] 30/11 16:36 |
| E023 | Phần tử không có tác dụng thì bỏ ("cái này để làm gì? không có tác dụng gì thì bỏ đi"). | Tư duy thiết kế | Chung | Không | D05 (gần) | b[10] 02/12 15:27 ảnh 1 |
| E024 | Thiết kế phải tính tính thực tế/mở rộng: thẻ mode không gắn chết vào nền 3D; thêm mode mới/cuộn ngang phải làm được. | Tư duy thiết kế | Chung | Không | D01, D09 | m[106] 30/11 14:20 |
| E025 | Có scroll không nhất thiết vẽ scrollbar; ưu tiên mask che một phần frame để người chơi hiểu còn nội dung. | Tư duy thiết kế | Chung | Không | D17 | b[0] 01/12 14:13 |
| E026 | Quảng cáo (MREC) phải tính trong bố cục từ đầu, giữ tỷ lệ popup; không thiết kế xong rồi scale nhỏ cả UI để nhường chỗ. | Quy tắc cứng | Chung (84px là AS94) | Có: so scale popup giữa bản có/không MREC = 1 | D15 | b[2] 01/12 11:53 mục 3 |
| E027 | HUD ingame: nhân vật và map là phần chính, thể hiện nhiều nhất; banner ad là một thành phần HUD, đứng cùng hàng, không đè lên UI. | Tư duy thiết kế | Chung (AS98) | Có: bbox banner không giao bbox control | X05 | m[229] 02/12 15:08; b[10] ảnh 2 |
| E028 | Không copy chức năng game không có (Support) từ reference; chốt hình thức không cấp quyền thêm chức năng. | Quy tắc cứng | Chung | Không | D16 | b[2] 01/12 11:53 mục 2 |
| E029 | Màn doanh thu IAP (Shop) được phép/đáng làm sáng tạo, đặc biệt hơn các màn khác; ý tưởng nên bắt từ thuộc tính gameplay (giun ăn trái cây → quầy trái cây; giun đào đất → đoàn xe dưới lòng đất). | Tư duy thiết kế | Chung (ví dụ AS39) | Không | MỚI (D10 chỉ nói "sáng tạo nhưng khó dùng") | m[136] 30/11 18:30 mục 1 |
| E030 | Sáng tạo phải tiết chế theo UX: công năng và hiển thị rõ ràng, tường minh; theme quá tối/"quá đặc biệt" làm UI "trẻ con". | Tư duy thiết kế | Chung | Không | D10 | m[136] mục 2 |
| E031 | Set tiền tệ phải phân cấp giá trị: cấp 1 chồng coin; cấp 2 nhiều hơn; cấp 3 có đồ đựng thường (túi); cấp 4 đồ đựng xịn hơn, nhiều coin hơn; cấp 5 xịn nhất, nhiều nhất. | Tư duy thiết kế | Chung | Không | D10 | m[136] mục 3 |
| E032 | Frame cùng component phải đồng đều kích thước (lấy frame vừa phải làm chuẩn). | Quy tắc cứng | Chung | Có: đo bbox các instance cùng component | D17 | b[0] 01/12 14:13 mục 2 |
| E033 | Locked phải thể hiện rõ (vd frame chuyển xám); lock icon cạnh tên; lock **vuông**, không tròn khó nhận diện. | Tư duy thiết kế | Chung (lock vuông: AS98) | Không | D17, X03 | b[0] mục 3; b[7] 02/12 14:25; m[225] 14:48 |
| E034 | Hiển thị thiếu tài nguyên bằng số đỏ thay vì dòng chữ "NEED…"; unavailable chỉ cần nút xám, bỏ nút/dòng thừa. | Tư duy thiết kế | Chung (nguồn AS98) | Không | X02 | m[221] 02/12 13:58; b[5] |
| E035 | Full screen dùng nút Back góc trên trái, không dùng X ở góc. | Tư duy thiết kế | AS98 (Guns); có thể là quy ước chung cho full screen | Có: full screen không có close_x | X04 | m[226] 02/12 14:49 |
| E036 | Shop có thể là full screen, không phải popup — phải xác định đúng loại màn. | Tư duy thiết kế | AS98 | Không | X01 | m[215] 02/12 11:23 |
| E037 | Shop: 3 tab Gold/Gem/VIP đặt ra ngoài như ref; tab bên trong theo kiểu ref nhưng giữ độ dày/nổi khối của style đã chốt. | Tư duy thiết kế | AS39 | Không | D11 | m[137] 01/12 08:51 |
| E038 | Tab/nút trong màn con tái dùng cách làm nút chức năng ngoài Main; Close = kiểu nút Settings với symbol X, màu đỏ. | Tư duy thiết kế | AS39 (nguyên tắc tái dùng: chung) | Không | D11 | m[139] mục 2, 4 |
| E039 | Preview khác biệt rõ với slot; ảnh nằm trong layer mask của frame, không blur thay mask; tab trạng thái/hình ảnh theo ref. | Tư duy thiết kế | AS98 | Không | X03 | b[6] 14:08; b[7] 14:25, 02/12 |
| E040 | Mode selection AS89: thẻ trượt ngang (carousel), vuốt + nút trái/phải, PLAY vào mode đang chọn, quay vòng Punch→Blade→Weapons; dim hai thẻ bên. | Tư duy thiết kế | AS89 | Không | MỚI | m[35] 17:41; m[65] 21:06; m[66] 21:09, 27/11; m[40] |
| E041 | HUD AS98: frame nền trong suốt giảm opacity; tách currencies và cụm chức năng; nhãn dưới icon, Settings không nhãn; lề 2 bên 40px; Map 2 bằng hình, tách Settings, đặt trên Guns. | Tư duy thiết kế | AS98 | Có: đo lề 40px | X06 | b[10] 02/12 15:27 |
| E042 | Level Complete: ×1 căn ngang theo tâm cụm bánh răng + ×2, mũi tên căn cùng (thay yêu cầu ban đầu "x1 căn giữa"). | Tư duy thiết kế | AS98 | Có: so tâm | X08 | b[9] 17:31; m[242] 17:32; m[243] 17:33, 02/12 |
| E043 | Defeat: bỏ nền dưới dòng Coin Earned; phần thưởng trong frame chứa; nút ×4 vàng (giống Continue cũ), Continue xanh blue. | Tư duy thiết kế | AS98 | Không | X09 | b[3] 03/12 10:06 |
| E044 | Guns: preview súng to, lược thông tin thừa; thêm chút nền pixel như ref (chỉ nền, không nhân vật/chữ). | Tư duy thiết kế | AS98 | Không | X02 (thiếu ý nền pixel) | b[4] 02/12 13:24; m[221] ảnh 3; b[5] |
| E045 | Pause AS94: cụm decor cọ rửa hạ thấp cho đỡ vướng; lề thân 84px mỗi bên. | Tư duy thiết kế | AS94 | Có: đo lề 84px | D15 | b[2] 01/12 11:53 mục 1, 3 |
| E046 | Reception AS94: shadow blur nhẹ đổ thẳng 90° cho UI nổi trên nền; ACCEPT to tương đương PLAY trong ảnh mẫu; logo to hơn, đặt giữa trên khung trắng (không cần vừa khít). | Tư duy thiết kế | AS94 | Không | D18 | b[1] 01/12 15:46 |

## 3. Style, màu, decor, icon và chữ

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E047 | Decor vô tri làm rối, vụn vặt, không tập trung; decor phải có nghĩa (icon liên quan gameplay từng mode thay cho quả quýt/quả trang trí). Không phải lúc nào cũng cần chèn decor. | Tư duy thiết kế | Chung | Không | D05 | m[118] 15:09; m[139] mục 1, 30/11–01/12 |
| E048 | Render quá đà, bóng bẩy, cái gì cũng nổi dày khối, cộng góc cứng → UI cổ, outdated. | Tư duy thiết kế | Chung | Không | D05 (thiếu ý góc cứng = outdated) | m[118] option 1 |
| E049 | Background graphic không mặc định là dots halftone hay sọc xiên. | Tư duy thiết kế | Chung | Không | D05 | m[118] |
| E050 | Nền Main gợi ý: gradient (xanh blue) + pattern theo chủ đề game, đều, flat, nhạt — thiết kế sẵn để khi ghép Unity pattern chạy shader chuyển động trên gradient. Thiết kế nền phải tính khả năng triển khai. | Tư duy thiết kế | Chung (màu xanh: AS39) | Không | MỚI | m[118] 30/11 15:09 |
| E051 | Pattern/chi tiết phải đủ lớn để đọc trên điện thoại thật. | Tư duy thiết kế | Chung | Có: kích thước phần tử pattern tối thiểu theo px ở độ phân giải đích | D09 | m[119] 30/11 16:36 |
| E052 | Màu độ dày (mặt bên) phải là sắc tối hơn của màu bề mặt (vàng → cam), không dùng một công thức màu cứng nhắc. | Tư duy thiết kế | Chung | Có: kiểm hue mặt bên gần hue mặt trên | D07 | m[128] 30/11 17:25 |
| E053 | Không có viền đen giữa hai bề mặt (mặt trên/mặt dày) — tham khảo cách làm ảnh mẫu. | Tư duy thiết kế | Chung | Không | D07 | m[129] 30/11 17:28 |
| E054 | Tone màu không được "1 màu"/tẻ nhạt; giữ tone màu của màn đã chốt (tươi, trắng-xanh), không trôi sang be/kem. | Tư duy thiết kế | Chung (palette cụ thể: AS39) | Không | D07 | m[136] mục 3; m[139] mục 3 |
| E055 | Coin/tài nguyên phải nhất quán với màn đã chốt. | Quy tắc cứng | Chung | Không | D07 | m[136] mục 3 |
| E056 | Nút Play: không làm vàng + ô vuông tam giác (giống Watch Ads); dùng nút xanh kiểu "an toàn" để bấm. Ý nghĩa nút phải không bị nhầm. | Tư duy thiết kế | Chung | Không | D08 | m[120] 30/11 16:41 |
| E057 | Icon mode đứng trước tên mode; không làm flat silhouette cùng màu chữ, phải nổi bật, hợp art style game. | Tư duy thiết kế | Chung | Không | D08 | m[120], m[121] 30/11 |
| E058 | Tag NEW/HOT phải giữ ở đúng mode tương ứng. | Quy tắc cứng | AS39 (nguyên tắc giữ trạng thái nội dung: chung) | Không | D08 | m[122] 30/11 16:46 |
| E059 | Title text: chữ trắng + stroke/shadow đen để nổi (hợp style đã chốt); dùng icon cạnh title thay decor vô nghĩa; bỏ title lặp (Gold trên đầu thẻ). | Tư duy thiết kế | AS39 | Không | D11 | m[139] mục 1, 5, 6 |
| E060 | Shop lệch art style: bị quá 2D phẳng, không ăn nhập màn đã chốt. | Tư duy thiết kế | AS39 | Không | D10 | m[136] mục 3 |
| E061 | Font AS89: dùng font người dùng cung cấp thay toàn bộ font; title và chữ trên button Extra Bold, nội dung thường Bold (bản cuối, thay câu đầu chỉ nói title/description). | Quy tắc cứng | AS89 | Có: kiểm font family/weight từng Text | X19 | m[28] 16:38; m[59] 20:05, 27/11 |
| E062 | Không đổi màu nền, lấy màu nền có sẵn trong game. | Quy tắc cứng | AS89 | Không | X19 | m[43] 27/11 18:11 |
| E063 | HUD opacity: 65% rồi 80% (bản cuối 80%); Guns/Map cùng cấu trúc, cùng độ dài. | Tư duy thiết kế | AS98 | Có: alpha nền HUD ≈ 0.8 | X07 | m[232] 15:38; b[11] 15:43, 02/12 |
| E064 | Khi yêu cầu đổi màu icon, phải gen lại icon mới (khác màu), không dùng y hệt bản cũ; áp cho Gun, Map và 3 icon khác. | Quy tắc cứng | AS98 | Có: hash icon khác bản trước | X07 | b[12] 15:49; b[13] 15:58, 02/12 |
| E065 | No Ads làm theo ảnh mẫu nhưng ở dạng pixel. | Tư duy thiết kế | AS98 | Không | X07 | m[236] 02/12 16:05 |
| E066 | No Ads Offer: gradient vàng–tím cho đặc biệt hơn; bỏ vệt sáng ở góc. | Tư duy thiết kế | AS98 | Không | X10 | m[253] 10:25; m[254] 12:04, 03/12 |

## 4. Quy trình mockup: phương án, duyệt, chốt, tái dùng

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E067 | Người dùng có thể bỏ bước đề xuất bố cục và gộp vào lúc làm demo mockup. | Quy trình | Chung | Có: workflow cho phép mockup không cần wireframe approved | W03 | m[0] 27/11 12:50 |
| E068 | Đề xuất bố cục phải có hình ảnh trực quan, không mô tả bằng chữ ("mô tả bằng chữ thế này sao được"). | Quy trình | Chung | Có: bước layout proposal phải xuất ảnh | MỚI | m[103] 30/11 14:08 |
| E069 | Mockup không được trông như wireframe; không khóa mọi khung/nhóm wireframe thành panel thật. | Tư duy thiết kế | Chung | Không | D02 | m[116] 14:43; m[118] 15:09, 30/11 |
| E070 | Người dùng có thể yêu cầu số phương án ("làm cho tôi 3 options"); chế độ "Làm 1 màn · Chi tiết hơn" là lựa chọn tiếp tục. | Form-UX | Chung | Có: số option sinh ra = số được yêu cầu | MỚI | m[36] 17:41; m[42] 18:08, 27/11 |
| E071 | Chọn option ≠ chốt: "option 1 chọn để sửa tiếp"; có thể chọn nhiều màn trong một tin ("weapon unlock option 1 / level complete option 2"). | Form-UX | Chung | Có: state phân biệt selected/approved | MỚI (W04 chỉ nói chờ trả lời) | m[220] 13:20; m[239] 17:21, 02/12; m[249] 03/12 |
| E072 | Từ demo đã chốt, tạo thêm biến thể trạng thái được yêu cầu (No Ads available: mô tả khác, nút vàng, giá demo $0.12). | Quy trình | Chung (nội dung AS94) | Không | MỚI | m[182] 01/12 16:28 |
| E073 | Cho phép xóa toàn bộ những gì đã chốt/định hình style để định hình lại từ đầu. | Quy trình | Chung | Có: lệnh reset style/approvals | MỚI | m[32] 27/11 17:00 |
| E074 | Cho phép mở lại form để sửa một trường đã trả lời (vd có UI kit hay không) và dừng dùng UI kit giữa chừng. | Form-UX | Chung | Có: form re-open giữ giá trị cũ | MỚI | m[22] 15:36; m[23] 15:37, 27/11 |
| E075 | (Bị thay thế) Component/element dùng lại phải cắt và dán y hệt, không gen lại để khỏi nát dần. | Quy trình | Chung | — | D12 | m[4] 27/11 13:08 |
| E076 | (Bản cuối) Cắt-dán làm rất xấu; vẫn gen lại hình nhưng không được nát/khác/chất lượng thấp; quy tắc mới thay quy tắc cắt-dán **chỉ trong Mockup**. | Quy trình | Chung | Có: so sánh chất lượng/SSIM vùng component với nguồn chuẩn | D12 | m[77] 10:30; m[78] 10:36, 30/11 |
| E077 | Ghép sprite chuẩn vẫn áp dụng cho Export; chỉ thay cách gen ảnh trong Mockup. | Quy tắc cứng | Chung | Có: export pipeline dùng sprite master | D12 | m[89]/m[92] 30/11 11:23–11:26 |
| E078 | Dùng kỹ thuật high input fidelity khi gen lại để giữ chi tiết (người dùng gửi tài liệu, hỏi áp dụng thế nào, rồi chốt). | Công cụ-kỹ thuật | Chung | Có: tham số input_fidelity=high trong lệnh gen | MỚI | m[79] mục 2 10:55; m[80] 11:00; m[83] 11:03, 30/11 |
| E079 | Popup trên nền dim: lấy trực tiếp ảnh nền đã chốt, dim tối, đặt popup mới lên — không gen lại cả nền; cần bớt chi tiết thì chỉ xóa. | Quy tắc cứng | Chung | Có: hash vùng nền (trước dim) khớp ảnh đã chốt | D13 | m[79] 30/11 10:55 mục 1 |
| E080 | Dim mặc định cho **mọi** popup sau này: 80% đen, trừ khi người dùng yêu cầu khác. | Quy tắc cứng | Chung | Có: đo alpha overlay = 0.8, màu #000 | D13 (MD ghi "đã note tại AS39", dễ hiểu nhầm là riêng AS39) | m[135] 30/11 18:01 mục 2 |
| E081 | Cắt popup đặt lên nền dim phải sạch, không thừa mép/góc ảnh. | Quy tắc cứng | Chung | Có: kiểm alpha viền popup cutout, không pixel nền thừa | MỚI | m[135] mục 1 |
| E082 | Từ các màn đã chốt tự tạo bộ UI kit sprite ngầm để áp cho demo mockup sau. | Quy trình | Chung | Có: kit nội bộ được cập nhật sau mỗi lần chốt | MỚI | m[3] 27/11 13:01 |
| E083 | 9-slice theo quy tắc Unity: giữ tỷ lệ 1, chỉ slice chiều dài/rộng nếu được; phóng to thì đúng tỷ lệ và slice nếu cần. | Quy tắc cứng | Chung | Có: scale x=y; kiểm border 9-slice | D14 | m[81], m[82] 30/11 11:02 |
| E084 | Chốt demo → lưu đúng ảnh và đồng bộ Figma ("chốt bản thứ 2, update lên figma"). | Quy trình | Chung | Có: hash ảnh trong thư mục chốt = ảnh hiển thị | G03 | m[132] 30/11 17:41 |

## 5. Form, câu hỏi, tiến độ, tốc độ và chuyển chat

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E085 | Giữ form hiện tại khi tổng hợp/sửa workflow. (MD ghi "sáu lệnh" — chữ "sáu lệnh" không có trong lời gốc.) | Form-UX | Chung | Không | W15 | m[1] 12:53; m[5] 13:10, 27/11 |
| E086 | Project có sẵn danh sách màn thì tự liệt kê thay vì cho chọn màn default. | Form-UX | Chung | Có: form chứa đúng ID màn trong project | W01 | m[2] 27/11 13:00 |
| E087 | Tick prototype có sẵn thì tự điền các thông tin liên quan. | Form-UX | Chung | Có: test prefill | W02 | m[20] 27/11 14:59 |
| E088 | Prototype + có UI kit: thiếu trường mô tả style mong muốn. | Form-UX | Chung | Có: test form có trường | W09 | m[85] 30/11 11:11 |
| E089 | Nhận RAR và kéo cả folder; hỗ trợ file font. | Form-UX | Chung | Có: test upload | W07, W08 | m[6] 13:11 27/11; m[84] 30/11 11:10 |
| E090 | Sau chốt phải hiện question hướng làm tiếp; người dùng phải hỏi "không hiện question…?", "đâu câu hỏi đâu?", "question đâu?". | Form-UX | Chung | Có: sau approve luôn có pending question | W04, W05 | m[102] 14:06; m[133] 17:50, 30/11; m[184] 01/12 16:36 |
| E091 | Khi question UI không hiện, người dùng trả lời bằng chữ trần ("1", "2", "A") — phải map được vào câu hỏi đang chờ. | Form-UX | Chung | Có: parser nhận chỉ số/nhãn option cho pending question | MỚI (W04 gần) | m[134] 30/11 17:51; m[185], m[186] 01/12 16:37–16:39 |
| E092 | Người dùng sửa câu trả lời ngay sau khi chọn ("Ngang 1920×1080" → "nhầm. dọc"); lời sau ghi đè. Setup mâu thuẫn (chọn ngang nhưng mô tả dọc) phải được hỏi lại. | Form-UX | Chung | Có: phát hiện xung đột orientation giữa field | MỚI | m[14] 14:02; m[15] 14:03, 27/11 |
| E093 | Gửi form rồi vẫn phải nhắc "điền form xong rồi mà"; chọn và bấm kiểm tra rồi vẫn báo không phản hồi. | Form-UX | Chung | Có: tín hiệu submit được nhận trong N giây | W06, P11 | m[164] 13:57; m[188] 16:59, 01/12 |
| E094 | Phàn nàn chậm lặp lại nhiều ngày ("lâu thế??", "nghĩ lâu thế", "lâu thế"), không chỉ 01/12. | Quy trình | Chung | Có: đo thời gian mỗi bước gen | W13 (MD chỉ ghi 01/12) | m[13] 27/11 14:00; m[76] 30/11 10:27; m[104] 30/11 14:11; m[170] 01/12 15:18 |
| E095 | Với tác vụ dài phải báo tiến độ/%, người dùng phải hỏi "sắp xong chưa?", "được bao nhiêu % rồi?". | Quy trình | Chung | Có: phát cập nhật tiến độ định kỳ | MỚI | m[67] 21:55; m[68] 21:56, 27/11 |
| E096 | Chat dài → gợi ý sang chat mới; chat mới cùng project giữ luồng thông suốt, không setup lại; chuyển sang "phiên chat mới nhất" khi đang làm bên đó. | Quy trình | Chung | Có: handoff state đọc được ở chat mới | W11, W12 | m[4] 27/11 13:08; m[178] 01/12 16:15 |
| E097 | Màn tên tiếng Anh, mô tả/trao đổi tiếng Việt. | Ngôn ngữ | Chung | Có: regex tên màn ASCII tiếng Anh | G01 | m[17] 14:28; m[21] 15:02, 27/11 |
| E098 | Section Figma theo nền làm việc sáng/tối của người dùng. ("đổi nền thành theme tối như này" ở AS89 cùng ngày có thể cùng ý — mơ hồ.) | Form-UX | Chung | Không | G02 | m[21] 27/11 15:02; m[16] 14:28 |

## 6. Sprite/Export PNG

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E099 | Không tạo trạng thái button disabled (đã dạy trước đó). Phân biệt: unavailable/locked do người dùng yêu cầu trong demo vẫn được thể hiện. | Quy tắc cứng | Chung | Có: grep manifest/tên file `disabled` | S11 | m[200] 02/12 09:30 |
| E100 | Giữ nguyên tắc shadow; sprite phải ở kích thước tối ưu. | Quy tắc cứng | Chung | Có: kích thước dùng thật, chia hết 4 | S01, S02 | m[196] 02/12 09:29 |
| E101 | Sprite popup tách/cắt thiếu thông minh, không render lại cho mượt, noise/nát. | Quy tắc cứng | Chung | Có một phần: đo noise/độ mượt vùng gradient | S03 | m[197] 02/12 09:29 |
| E102 | Không gộp text và UI vào cùng sprite; không xuất text trên demo thành ảnh ("xuất cả text trên demo ra làm cái gì????"). | Quy tắc cứng | Chung | Có: OCR sprite không có chữ thường | S05 | m[198] 09:30; m[205] 09:31, 02/12 |
| E103 | Trim và lọc sạch hình. | Quy tắc cứng | Chung | Có: bbox alpha, pixel rác | S04 | m[199] 02/12 09:30 |
| E104 | Phân biệt icon cần tách và frame làm component; tách layer thành phần, không cắt y như hiển thị. | Quy tắc cứng | Chung | Không (cần review) | S06, S08, S09 | m[201] 09:30; m[203] 09:31, 02/12 |
| E105 | Không cắt cụt theo scroll mask; tính toán lại hình đầy đủ. | Quy tắc cứng | Chung | Có: tên `_partial`/bbox chạm mép viewport | S07 | m[202] 02/12 09:31 |
| E106 | Phân biệt chung/riêng; icon giống nhau giữa các màn chỉ một asset. | Quy tắc cứng | Chung | Có một phần: hash/perceptual hash trùng | S10 | m[204] 02/12 09:31 |
| E107 | Ảnh vũ khí: đóng ZIP, rộng/cao chia hết cho 4. | Quy tắc cứng | AS98 (chia hết 4: chung với S02) | Có: w%4==0, h%4==0 | X14 | m[267], m[268] 03/12 17:23 |

## 7. PSD/Photoshop

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E108 | "Tôi không thể chỉnh được bất cứ 1 thứ gì" — PSD phải chỉnh được thật. | Quy tắc cứng | Chung | Có một phần: psd_tools đếm type/shape/effect bật, không material phủ | P01–P04 | m[193] 02/12 09:27 |
| E109 | File PSD đồng nghiệp làm bằng skill là mức tối thiểu ("ít nhất nó phải được như thế này"). | Quy tắc cứng | Chung | Có: so cấu trúc với file mẫu | P05 | m[207] 02/12 09:34 |
| E110 | Phải xuất file Photoshop cho demo khi yêu cầu. | Quy trình | Chung | Không | P12 | m[191] 01/12 18:14 |
| E111 | Chữ live text; tự chọn font pixel gần giống trong máy. | Quy tắc cứng / Công cụ-kỹ thuật | Live text: Chung; font pixel: AS98 | Có: type layer visible | X11, P03 | m[260] 03/12 14:33 |
| E112 | (Bản cuối) Nền popup/UI vẽ lại bằng shape + effect layer, căn đối xứng; nền cảnh dùng ảnh có sẵn, không dựng lại bằng shape. | Quy tắc cứng | Chung (nguyên tắc); AS98 (phạm vi) | Có: popup bg là shape layer; scene bg là pixel layer | X11 | m[261] 14:36; m[262] 14:40, 03/12 |
| E113 | Button có độ dày phía dưới vẽ lại theo đúng button mẫu; khác màu chỉ đổi màu. | Quy tắc cứng | Chung (mẫu: AS98) | Có: các button cùng cấu trúc layer | X12 | m[263] 14:55; m[264] 14:57, 03/12 |
| E114 | Xuất PSD màn khác bằng các thành phần đã tạo trong file người dùng đưa (đã sửa); thiếu mới tự tạo. | Quy trình | Chung | Có: layer có nguồn từ PSD người dùng | X12, X15 | m[265] 15:26; m[269] 17:32; m[274] 18:14, 03/12 |
| E115 | Guns PSD: lề trái/phải/top 40px, bottom 60px theo thước; đủ currencies như Pre-fight Upgrades; 2 tab như demo, rộng bằng nhau = tab thứ 2. | Quy tắc cứng | AS98 | Có: đo lề | X13 | m[266] 03/12 16:26 |
| E116 | Báo cáo/kiểm điểm export; liệt kê chi tiết các yêu cầu export sprite/PSD đã training; hỏi vì sao export sai gần như mọi lần. | Quy trình | Chung | Không | S13, P08, P09 | m[208] 09:37; m[209] 10:00; m[248] 19:07, 02/12 |

## 8. Công cụ, MCP, cài đặt skill

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E117 | Có MCP thì làm qua MCP, không điều khiển máy tính; thấy "xanh khung hình và chuột" là sai. Kiểm tra/kết nối MCP thường là bước đầu mỗi project. | Công cụ-kỹ thuật | Chung | Có: log không có computer-use khi MCP sẵn | W14 | m[96]–m[98] 30/11 12:21–12:25; m[212], m[213] 02/12 10:51–10:56; m[10], m[149], m[210], m[275] |
| E118 | Cập nhật skill từ GitHub và đồng bộ bản đã cài trong Codex với repo. | Công cụ-kỹ thuật | Chung | Có: diff repo vs bản cài | MỚI (MD chỉ ở mục 7 kiểm tra) | m[72] 10:02; m[73] 10:15; m[94] 11:31, 30/11 |
| E119 | Sau khi sửa skill phải kiểm thử xung đột giữa các thay đổi. | Quy trình | Chung | Có: test suite + kiểm tra mâu thuẫn quy tắc | MỚI | m[90]/m[93] 30/11 11:26 |
| E120 | Có lỗi khi dùng skill (kèm ảnh, không mô tả) — cần fix. | Công cụ-kỹ thuật | Chung | Không | MỚI (nội dung không rõ) | m[7] 27/11 13:12 |

## 9. Ranh giới quyền, nạp/đẩy, học bài

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Mã rà soát liên quan | Nguồn |
|---|---|---|---|---|---|---|
| E121 | Note/thảo luận ≠ sửa; chỉ khi người dùng "chốt" mới nạp và đẩy. | Ranh giới quyền | Chung | Có: không commit khi chưa có lệnh chốt | G04 | m[19] 27/11 14:58; m[75] 30/11 10:22; m[107] 14:22; m[152] 01/12 11:06 |
| E122 | Làm UI/wireframe bằng Game UI Kit không sửa Unity, không đẩy nhánh, không sửa cấu trúc/logic/luồng, không tự thêm resource; chỉ sửa khi có yêu cầu. | Ranh giới quyền | Chung | Có: git status project sạch sau phiên mockup | G05 | m[108] 30/11 14:24; m[146] 01/12 10:26 |
| E123 | Bài học là kinh nghiệm UI/UX chung, không riêng AS39; tự chọn lọc đâu là tư duy, đâu là quy tắc cần sửa; tự xác định chỗ cần fix workflow. | Ranh giới quyền | Chung | Không | G07 | m[123]–m[125] 30/11 17:10–17:13 |
| E124 | Theo dõi bài học mỗi 15 phút (không phải mỗi giờ); dừng khi được bảo, không tự bật lại. | Quy trình | Chung (automation học bài) | Không | G06 (MD không ghi nhịp 15 phút) | m[115] 30/11 14:42; m[152] 01/12; m[150] 01/12 10:41; m[247] 02/12 19:06 |
| E125 | Quyền tự quyết có thời hạn ("từ bây giờ đến 9h sáng mai… toàn quyền"), bị rút rõ ràng sau đó ("không còn quyền quyết định nữa, bh ghép phải hỏi tôi"). Quyền ủy thác phải có hạn và hết hạn thì hỏi lại. | Ranh giới quyền | Chung (nguồn AS98, unity-ui) | Có: lưu thời hạn ủy quyền | X16 | m[276] 19:06; m[278] 19:08; m[280] 19:09, 03/12; m[282] 04/12 09:43 |
| E126 | Thao tác Unity/git chỉ khi được giao riêng (AS89: gom prefab, Close → Single giữ reference, áp alignment Weapon Shop cho Blade/Glove Shop, UI Setting Window không Home/Resume, đẩy lanhlc rồi dev). | Ranh giới quyền | AS89 | Không | X20–X22 | m[45]–m[60] 27/11 18:19–20:47; m[71] 22:16 |
| E127 | Ghép Unity AS98: duyệt từng thay đổi (Simple + Preserve Aspect cho panel gradient, border đáy 14→15, demo giữ 1920×1080, safe area thu nhỏ đồng tỷ lệ, Guns giữ 3 cột scale cả vùng, frame_header.png); demo Defeat đúng được cấp lại thay bản cũ. | Ranh giới quyền | AS98 (skill unity-ui) | Không | X17, X18, X09 | m[286]–m[291] 04/12 10:00–11:09 |
| E128 | Cài skill phụ (unity-ui-animation) chỉ khi người dùng đồng ý. | Ranh giới quyền | Chung | Không | MỚI (thuộc unity-ui) | m[63] 27/11 20:55 |

## Lời gốc quan trọng

1. "không bám quá sát ui có trong ảnh chụp màn hình mà bạn phải tự suy nghĩ và tạo mới" — m[3] 27/11
2. "từ các màn hình được chốt trước đó tự tạo bộ ui kit sprite ngầm" — m[3] 27/11
3. "tôi muốn bạn vẫn gen lại hình đó nhưng làm sao để nó không bị nát" — m[77] 30/11
4. "lấy trực tiếp 1 ảnh nền đã được chốt trước đó làm dim tối xuống" — m[79] 30/11
5. "giữ tỉ lệ là 1 và chỉ slice dài hoặc rộng nếu được" — m[81] 30/11
6. "ghép sprite chuẩn vẫn được áp dụng cho lệnh export, chỉ sửa đổi việc gen ảnh ở trong lệnh mockup" — m[89] 30/11
7. "vấn đề là có hình ảnh trực quan chứ mô tả bằng chữ thế này sao được" — m[103] 30/11
8. "Bạn phải tính đến tính thực tế để có thể phù hợp làm ui và các tính năng của nó chứ" — m[106] 30/11
9. "tôi chọn làm style kiểu casual playful là tôi chọn cho style ui ux chứ không phải tất cả môi trường trong game" — m[106] 30/11
10. "nút settings hầu hết sẽ để ở góc trái hoặc góc phải màn hình phía trên top cùng thanh với thanh currencies" — m[111] 30/11
11. "cụm là lúc nào chúng cũng dính lại với nhau" (phủ định: không phải lúc nào cũng dính) — m[118] 30/11
12. "bạn phải biết phân cấp độ ưu tiên trong thiết kế" — m[118] 30/11
13. "graphic ở đây không phải lúc nào cũng là nền dots haftone hay là vector xiên sọc" — m[118] 30/11
14. "vì đây là game moblie thực tế các chi tiết trên điện thoại sẽ rất nhỏ" — m[119] 30/11
15. "bạn đang áp dụng công thức màu rất cứng nhắc đó" — m[128] 30/11
16. "bạn không phân định được việc ref tôi gửi là học hỏi về vấn đề gì" — m[130] 30/11
17. "nền dim tối mặc định ở tất cả các popup sau này bạn tạo sẽ là 80% đen opacity" — m[135] 30/11
18. "thực sự nó không có 1 tí sáng tạo nào và cực kì nhàm chán" — m[135] 30/11
19. "đôi khi ý tưởng sáng tạo nó nên tiết chế lại so với thực tế về ux và trải nghiệm dùng" — m[136] 30/11
20. "không phải lúc nào cũng cần chèn decor vào như thế - nhất là những decor vô tri" — m[139] 01/12
21. "làm được giống yêu cầu của tôi khoảng 80% và sáng tạo sao cho phù hợp với content đã có sẵn" — m[139] 01/12
22. "lưu ý những bài học này rút ra kinh nghiệm chung cho việc làm ui ux chứ không phải áp dụng chỉ riêng cho project AS39" — m[123] 30/11
23. "chỉ khi nào có yêu cầu sửa thì mới sửa thôi" — m[146] 01/12
24. "tạo 1 thiết kế màn ui đó trước xong có MREC thì scale nhỏ toàn bộ ui lại" (điều bị cấm) — b[2] 01/12
25. "ưu tiên việc thể hiện bằng mask khuất 1 phần các frame hiển thị" — b[0] 01/12
26. "thứ quan trọng nhất vẫn là nhân vật và map chơi được thể hiện nhiều nhất" — m[229] 02/12
27. "các đoạn hình ảnh bị cắt do tính năng scroll mask mà cũng cắt đứt hình y nguyên như thế" — m[202] 02/12
28. "có bao nhiêu màn cắt bấy nhiêu cái icon mà thực chất chúng giống nhau và cần dùng thành 1 cái thôi" — m[204] 02/12
29. "tôi không thể chỉnh được bất cứ 1 thứ gì là sao đây" — m[193] 02/12
30. "game này k có màn thắng à? logic ấy" — m[246] 02/12

## Mâu thuẫn / bị thay thế / mơ hồ

1. **Cắt-dán vs gen lại (thay thế):** m[4] 27/11 yêu cầu cắt-dán y hệt component dùng lại → m[77]/m[78] 30/11 bỏ cắt-dán, gen lại không nát; m[89] giới hạn phạm vi: chỉ Mockup, Export vẫn ghép sprite chuẩn. Ngoại lệ còn hiệu lực: popup trên nền dim lấy thẳng ảnh nền đã chốt (m[79]) — đây vẫn là tái dùng ảnh, không gen lại.
2. **"Y như reference" vs quy tắc 80%:** m[139] (01/12, AS39) đặt mặc định ~80% giống + sáng tạo; m[216] (02/12, AS98) yêu cầu "y như ảnh reference". Cách hiểu hợp lý: 80% là mặc định khi "tham khảo/làm theo", lời "y như" là chỉ định rõ. Cần người dùng xác nhận.
3. **Disabled vs unavailable/locked:** m[200] cấm trạng thái button disabled; nhưng b[0] yêu cầu frame locked chuyển xám, m[221] chấp nhận "nút xám" cho unavailable, m[182] yêu cầu biến thể No Ads available. Mơ hồ: cấm là cấm *sprite disabled sinh mặc định* hay cấm mọi trạng thái xám? Bằng chứng nghiêng về: không sinh mặc định; trạng thái có chủ đích trong demo vẫn làm.
4. **Font AS89:** m[28] (mockup) "bold cho description, extra bold cho title" → m[59] (Unity) thêm chữ trên button = Extra Bold. Bản cuối: title + chữ button Extra Bold, nội dung thường Bold.
5. **Nền PSD AS98:** m[261] "tất cả đều vẽ lại bằng shape" → m[262] "nền thì dùng nền có sẵn". Bản cuối: popup/UI = shape+effect; nền cảnh = ảnh có sẵn.
6. **Opacity HUD AS98:** 65% (m[232]) → 80% (b[11]). Bản cuối 80%.
7. **Level Complete ×1:** b[9] "căn giữa" → m[242]/m[243] căn theo tâm cụm bánh răng + ×2, mũi tên cũng vậy. Bản cuối là căn theo cụm.
8. **Orientation AS89:** trả lời form "Ngang 1920×1080" (m[14]) → "nhầm. dọc" (m[15]). Bản cuối: dọc.
9. **Quyền tự quyết AS98:** cấp đến 9h 04/12 (m[276]/m[278]/m[280]) → rút lúc 09:43 04/12 (m[282]). Bản cuối: phải hỏi.
10. **Demo Defeat:** bản chốt 03/12 (m[250]) bị người dùng thay bằng "bản chính xác" 04/12 (m[289]).
11. **Starter Pack:** yêu cầu (m[272]) rồi hủy ngay (m[273]) — không phải việc còn thiếu.
12. **Mode select AS89 vs AS39:** AS89 giữ nút trái/phải + vuốt (m[65]); AS39 bỏ mũi tên và chữ "Choose a mode" (m[119]). Không mâu thuẫn — lựa chọn riêng từng project; nguyên tắc chung là affordance đủ thì bớt control.
13. **Dim 80%:** MD D13 ghi "mặc định đã note tại AS39" — lời gốc m[135] nói "tất cả các popup sau này", tức là mặc định chung toàn skill, không riêng AS39.
14. **"Giữ form và sáu lệnh" (W15):** lời gốc chỉ nói "vẫn giữ form hiện tại" (m[1], m[5]); "sáu lệnh" là diễn giải của assistant, không có trong JSON.
15. **Cache đầy:** m[4] người dùng nêu lý do "tránh bị đầy cache"; MD W12 đúng khi không coi đó là nguyên nhân kỹ thuật đã chứng minh, nhưng yêu cầu gợi ý chuyển chat vẫn giữ.
16. **Mơ hồ không giải được từ JSON:** m[7] "gặp lỗi như này" (chỉ có ảnh); m[16] "đổi nền thành theme tối như này" (AS89, có thể là Figma/form hoặc nền UI); m[87] "đẩy lên nhánh đi" (không rõ nhánh nào); b[5] và b[8] có `submitted=null` và note bằng tiếng Anh/tóm tắt — là nội dung assistant điền, không phải lời gốc.
17. **Phạm vi skill:** các mục ghép Unity (m[61]–m[71], m[277]–m[291]) thuộc skill unity-ui, không phải game-ui-kit; chỉ giữ làm bằng chứng về ranh giới quyền và lựa chọn riêng project.
