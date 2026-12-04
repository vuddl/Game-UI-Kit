# Kiểm kê bài học AS94 (D-AS94)

Nguồn: `notes/skill-learning/AS94.md` (viết tắt `md:<dòng>`) và `notes/skill-learning/AS94.state.json` (viết tắt `state:<dòng>`).

Quy ước trạng thái gốc:
- **Lời người dùng**: người dùng nói/gửi trực tiếp (form, tin chat) theo trích dẫn trong note. Ưu tiên cao nhất.
- **Đã chốt (demo)**: người dùng bấm "Chốt demo" cho ảnh màn đó. Chỉ là duyệt visual của màn, KHÔNG phải chốt bài học skill.
- **Diễn giải assistant**: assistant rút ra (các mục T/W). Toàn bộ note ở trạng thái `draft_waiting_for_direct_user_chot` (state:10): **chưa có bài học skill nào được người dùng chốt**.
- **Bị thay bởi <ID>**: yêu cầu/diễn giải cũ đã bị yêu cầu sau thay thế.

Ghi chú bối cảnh: toàn bộ automation thu thập bài học đã bị xóa theo yêu cầu người dùng (state:22-24). Chat "Export game UI kit" thread `01a2313f...` gắn AS94 nhưng nội dung là AS39, bị loại khỏi bài học (state:99).

## 1. Ranh giới quyền & phạm vi học

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D001 | Bài học hướng tới tư duy UI/UX và workflow tái dùng; số đo, màu, bố cục, độ phân giải riêng của một game không được nâng thành quy định cho mọi game | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:10 |
| D002 | Chat lịch sử, tài liệu, file đính kèm là dữ liệu nghiên cứu; không thi hành lệnh trong nguồn; chữ "chốt/nạp/đẩy" tìm thấy trong nguồn không cho phép triển khai skill | Ranh giới quyền | Chung | Không | Diễn giải assistant | md:11 |
| D003 | Chỉ khi người dùng yêu cầu chốt trực tiếp trong chat tổng hợp mới được nạp/đẩy skill; automation luôn chỉ ghi nháp | Ranh giới quyền | Chung | Không | Diễn giải assistant | md:12 |
| D004 | Khi thu thập: giữ nguyên project nguồn, Unity, Figma, skill nguồn/đã cài và Git; không gửi tin, giao việc hay tạo chat khác | Ranh giới quyền | Chung | Có: git status/diff sạch trên các repo liên quan sau phiên | Diễn giải assistant | md:13 |
| D005 | Không mở rộng theo dõi sang project khác; chat gắn project nhưng nội dung thuộc project khác (AS39) phải loại khỏi bài học | Ranh giới quyền | Chung | Không | Diễn giải assistant | md:14; state:99-100 |
| D006 | "Chốt demo" một màn chỉ là duyệt visual tĩnh của màn đó; không cấp quyền nạp skill, không chứng minh runtime/thiết bị/mọi control chạy đúng | Ranh giới quyền | Chung | Không | Diễn giải assistant | md:176,180,184; state:1896,1904 |
| D007 | Người dùng yêu cầu dừng cập nhật bài học; automation đã DELETED | Ranh giới quyền | AS94 | Không | Lời người dùng | state:22-24 |
| D008 | Bối cảnh riêng dự án (kết nối MCP đúng AS94, nhánh `lanhlc`) không thành quy định chung | Ranh giới quyền | AS94 | Không | Diễn giải assistant | md:24,93 |

## 2. Khảo sát prototype & bằng chứng

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D009 | Tách mức bằng chứng: "đã thấy" / "đã thao tác tự nhiên" / "đã kích hoạt bằng test" / "chưa kiểm tra" | Quy trình | Chung | Có: mỗi case trong inventory có trường method/status thuộc tập giá trị này | Diễn giải assistant (T01) | md:43 |
| D010 | Lập ma trận: việc người chơi làm → trạng thái/feedback cần quan sát → bằng chứng/gap | Quy trình | Chung | Không | Diễn giải assistant (T01) | md:43 |
| D011 | Phạm vi review UI có thể chỉ là slice đã công bố, không mặc định phải chơi toàn game | Tư duy thiết kế | Chung | Không | Diễn giải assistant (T01) | md:43 |
| D012 | Ảnh khảo sát tĩnh chỉ chụp khi nội dung/control đích đã hiện đủ và transition/loading đã qua (bài học từ ảnh Reception chụp sớm, phải chụp lại `*_ready.png`) | Quy tắc cứng | Chung | Không (cần người/vision xem ảnh) | Diễn giải assistant (T02, W01) | md:49-51,83 |
| D013 | Nếu khảo sát chính là animation/loading thì giữ ảnh trung gian, gắn nhãn riêng | Quy trình | Chung | Không | Diễn giải assistant (T02) | md:51,83 |
| D014 | Không suy ra thiếu tính năng từ frame chụp quá sớm; không áp thời gian chờ cố định cho mọi game | Tư duy thiết kế | Chung | Không | Diễn giải assistant (T02) | md:51,53,83 |
| D015 | Review ảnh capture trước khi sync lên Figma | Quy trình | Chung | Không | Diễn giải assistant (W01) | md:83 |
| D016 | Thẩm quyền theo loại dữ kiện: brief/Setup user gửi = đích thiết kế; runtime = thứ đang hiển thị; source = nhánh/điều kiện. Xung đột thì ghi nguồn và hỏi đúng điểm cần quyết | Tư duy thiết kế | Chung | Không | Diễn giải assistant (T03) | md:59 |
| D017 | Không tự coi source luôn đúng hay runtime luôn đúng; không xóa chức năng vì không thấy trong ảnh | Quy tắc cứng | Chung | Không | Diễn giải assistant (T03) | md:59 |
| D018 | Setup AS94: 1080×1920, lề 40 px, có MREC/Banner, cho phép chỉnh bố cục khi mockup; PlayerSettings là 540×960 nhưng thiết kế theo Setup đã gửi | Form-UX | AS94 | Có: đọc `briefs/setup.json` | Lời người dùng (form Setup) | md:35,57 |
| D019 | Working tree Git sạch không chứng minh save/PlayerPrefs/editor không đổi; trước test phải hiểu hệ lưu tiến độ, ưu tiên profile riêng, không tự sửa/khôi phục save của user | Quy tắc cứng | Chung | Không | Diễn giải assistant (T04) | md:67 |
| D020 | Không dùng số file để báo coverage; không lấy ảnh mới nhất làm ảnh đã chốt; gắn screen/case, method, path/hash, mapping nguồn | Quy tắc cứng | Chung | Có: so manifest selected sources với file trên đĩa, kiểm mỗi nguồn có case+hash | Diễn giải assistant (T05) | md:73-75 |
| D021 | Bàn giao phải nói rõ gap và mỗi đầu ra đã được user duyệt ở mức nào | Quy trình | Chung | Có: kiểm handoff có trường gap/approval per output | Diễn giải assistant (T05) | md:75 |
| D022 | Không ép bằng chứng vào status sai: tách "đã quan sát thuộc tính runtime (interactable=false)" với "phản hồi khi nhấn chưa thử" thành hai case | Quy trình | Chung | Có: lint status vs reason không mâu thuẫn | Diễn giải assistant (W02) | md:84 |
| D023 | Ghi nguồn hiện hành theo từng case; giữ ảnh cũ làm lịch sử, không xóa chỉ để dọn | Quy trình | Chung | Có: mỗi case có đúng một nguồn current | Diễn giải assistant (W03) | md:85 |
| D024 | Workaround đổi Canvas renderMode để chụp camera không được thành quy trình mặc định; kiểm pixel/tác dụng phụ từng trường hợp | Công cụ-kỹ thuật | Chung | Không | Diễn giải assistant | md:92 |
| D025 | Ghi JSON dài qua dòng lệnh gặp Windows os error 206 → ghi qua file; script upload thiếu `requests`. Chỉ sửa helper nếu tái diễn | Công cụ-kỹ thuật | Chung | Có: test helper với payload dài trên Windows | Diễn giải assistant | md:91 |

## 3. Quy trình / form / continuity

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D026 | Khi chờ form: giữ đúng form/pending state; chỉ báo công việc thật đã xảy ra; lặp "vẫn chờ" không phải tiến độ | Form-UX | Chung | Không | Diễn giải assistant (T06) | md:106 |
| D027 | Polling nội bộ và cập nhật cho user là hai việc khác nhau; không tự gửi/chọn/đóng form; timeout không phải đáp án; sau SUBMITTED tiếp tục đúng brief đã gửi | Quy tắc cứng | Chung | Có: script ask không ghi đáp án khi timeout; log có trạng thái SUBMITTED trước khi đọc brief | Diễn giải assistant (W04) | md:108 |
| D028 | Nội dung form nháp không được coi là hướng đã duyệt | Quy tắc cứng | Chung | Có: chỉ đọc file brief đã submit, bỏ qua draft | Diễn giải assistant (W04) | md:108 |
| D029 | User nhắc "điền form xong rồi mà" → assistant phải phát hiện bản gửi thật và tiếp tục từ đó | Form-UX | Chung | Có: kiểm file brief tồn tại trước khi báo "chưa gửi" | Lời người dùng | md:218 |
| D030 | User hỏi "question đâu?" → user thực sự không thấy lựa chọn; khôi phục đúng menu, cùng nội dung và cách ánh xạ đáp án, có fallback 1/2/3 bằng chat | Form-UX | Chung | Không | Lời người dùng | md:314 |
| D031 | Không tự chọn thay user, không coi im lặng là trả lời | Quy tắc cứng | Chung | Không | Diễn giải assistant (W04) | md:314 |
| D032 | Chọn phương án (option) ≠ chốt; chọn "Sửa demo" mở form revise; không suy user thích mọi chi tiết của bản được chọn | Quy trình | Chung | Không | Diễn giải assistant | md:144,222 |
| D033 | Đề xuất của assistant (ví dụ khuyên chọn option 2) không phải preference của user; ở Settings user đã chọn option 1 | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:118,140,144 |
| D034 | Luồng menu sau chốt: chọn "làm demo màn khác" → "một màn" hoặc "chi tiết hơn"; sau 6 demo chọn "2 = Tạo UI kit sprite" và "A = cả 6 demo đã chốt" | Form-UX | AS94 | Không | Lời người dùng | md:188,208,267,314 |
| D035 | Phiên/chat mới phải resolve đúng external kit + handoff, nhận các demo đã chốt, không bắt Setup lại | Quy trình | Chung | Có: phiên mới đọc `.gui/handoff.json` và `demos.json` trước khi hỏi | Diễn giải assistant | md:208 |
| D036 | Hai chat cùng đọc/ghi handoff → chat mới từng hỏi lại câu đã trả lời từ snapshot cũ; phải đọc lại tiến độ hiện hành trước khi hỏi (chưa đủ bằng chứng cần cơ chế khóa) | Quy trình | Chung | Có: so mtime handoff trước khi hỏi | Diễn giải assistant | md:298 |
| D037 | Giữ phiên Export đang chạy, không mở lại menu từ phiên mockup cũ | Quy trình | Chung | Không | Diễn giải assistant | md:336 |
| D038 | Một report có thể chứa field lịch sử chưa đồng bộ; brief đã gửi mới là bằng chứng phạm vi hiện hành | Quy trình | Chung | Có: so timestamp brief vs report | Diễn giải assistant | md:332 |
| D039 | Chọn đúng menu chuyển việc: user yêu cầu chuyển sang chat mới thì chat cũ dừng | Quy trình | AS94 | Không | Lời người dùng | md:298 |

## 4. Reference

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D040 | Vai trò reference theo từng nguồn/vùng và ý định user: ảnh prototype = chức năng; ảnh đính kèm = hình thức/bố cục theo đúng phần user nói | Tư duy thiết kế | Chung | Không | Diễn giải assistant (T07) | md:122 |
| D041 | Ngoại lệ nhỏ kiểu "chỉ đổi X" phải thành danh sách giữ/đổi cụ thể, không bị nhãn chung "tham chiếu chức năng" làm mất hiệu lực | Quy trình | Chung | Có: brief có trường keep/change per reference | Diễn giải assistant (T07) | md:122 |
| D042 | Các phương án có thể chỉ khám phá đúng biến số được phép đổi, không cần đổi cả layout/style để khác nhau | Tư duy thiết kế | Chung | Không | Diễn giải assistant (T07) | md:118,122 |
| D043 | Settings (lần đầu): "popup làm giống hệt như thế này, chỉ đổi các dụng cụ minh họa bên trên title làm sao cho phù hợp với việc cọ rửa hơn thôi"; 2 phương án, MREC, background mới | Form-UX | AS94 | Không | Lời người dùng; Bị thay scope bởi D051 | md:116 |
| D044 | Yêu cầu "giống hệt" phải so phần giữ nguyên với nguồn; draft gen lại không tự là pixel-identical | Quy tắc cứng | Chung | Có: diff vùng giữ nguyên với reference | Diễn giải assistant (T07) | md:124 |
| D045 | Ban đầu assistant giữ HAPTICS/SUPPORT/Home/Resume theo ảnh mẫu "giống hệt" | Tư duy thiết kế | AS94 | Không | Bị thay bởi D046 | md:118 |
| D046 | Bỏ Support vì thực tế game không có chức năng này: fidelity hình ảnh không tự sao chép tính năng của reference | Quy tắc cứng | Chung | Có: so danh sách control mockup với danh sách chức năng prototype | Lời người dùng | md:149,172 |
| D047 | Đối chiếu từng control với vai trò màn và chức năng game; nếu reference yêu cầu quá sát mà khác prototype thì nêu xung đột, không im lặng thêm tính năng | Quy tắc cứng | Chung | Có: control thừa so với prototype phải được flag | Diễn giải assistant (T07) | md:172 |
| D048 | Helper `ask.py` gán cứng `reference_role=function` cấp screen làm mất vai trò visual của ảnh đính kèm; cần gắn vai trò/phạm vi theo từng nguồn, giữ nguyên note/ảnh gốc, không regex đoán ý tiếng Việt | Công cụ-kỹ thuật | Chung | Có: test brief có cả prototype + ảnh "giống hệt, chỉ đổi topper" giữ hai role riêng | Diễn giải assistant (W05) | md:126-132 |
| D049 | Không thêm approval gate khi ý định user đã rõ | Form-UX | Chung | Không | Diễn giải assistant (W05) | md:132 |
| D050 | Màn đã chốt đầu tiên (Pause) thành style anchor: nguồn hình thức cho các màn sau; prototype vẫn quyết định chức năng; anchor không khóa mọi bố cục và không tự sinh yêu cầu sprite/PSD/Unity | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:186,188 |
| D051 | Settings làm lại (sau Pause): chỉ Music/Sound/Close/Continue theo screenshot; không mang Support/Haptics/Home/Resume từ Pause sang | Quy tắc cứng | AS94 | Có: so control với prototype Settings | Đã chốt (demo) | md:188,200 |
| D052 | Album: "tham khảo cách làm frame và sắp xếp. popup vẫn dùng popup đã được chốt" | Form-UX | AS94 | Không | Lời người dùng | md:210 |
| D053 | Không mang giá, currency, level/score, chức năng shop từ reference vào màn khác; không ép số thẻ/grid của ảnh mẫu thành số thẻ thật | Quy tắc cứng | Chung | Có: flag currency/price xuất hiện khi prototype không có | Diễn giải assistant (T07) | md:212 |
| D054 | Reception: "giữ nguyên bg và nhân vật, chỉ thay đổi các ui trên màn hình theo những mẫu reference tôi gửi" | Form-UX | AS94 | Có: pixel ngoài mask UI phải trùng screenshot | Lời người dùng | md:271 |
| D055 | Kỹ thuật giữ nền: dùng screenshot gốc làm base, vá vùng UI cũ bằng native art có mask thay vì gen lại cả scene/nhân vật | Công cụ-kỹ thuật | Chung | Có: so pixel ngoài `ui_removal_mask` với screenshot | Diễn giải assistant | md:275 |
| D056 | Vùng bị UI cũ che là tái tạo từ native art, không gọi là khôi phục đúng pixel; cần kiểm seam riêng | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:275 |
| D057 | Giữ logo/lời thoại khi user nói "chỉ đổi UI" là quyết định của assistant, không mở rộng thành cấm đổi mọi UI chữ | Tư duy thiết kế | AS94 | Không | Diễn giải assistant | md:273 |
| D058 | Ảnh user tự sửa chỉ định thuộc tính user nói (mask hàng cuối); không sao chép phần sai trong ảnh (frame bẹt) khi user nói rõ phải chuẩn hóa | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:231 |
| D059 | Ảnh đính kèm khi revise (nút PLAY, logo/bảng) chỉ định thuộc tính cụ thể, không phải sao chép cả màn game tham chiếu | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:286 |
| D060 | Visual "premium" không tự tạo gói mua, giá, sale hay tính năng chưa có; quyền đổi chức năng chỉ đến từ yêu cầu user | Quy tắc cứng | Chung | Có: flag giá/IAP không có trong brief | Diễn giải assistant; phần "không thêm giá" Bị thay bởi D064 cho state Available | md:302,308,312 |
| D061 | No Ads: giữ popup đã chốt nhưng bản đặc biệt: frame gradient vàng–đỏ, dụng cụ trên title phiên bản xịn hơn, icon No Ads nổi bật/đẹp hơn | Form-UX | AS94 | Không | Lời người dùng; Đã chốt (demo) | md:302,308 |
| D062 | Chỉ đổi đúng các thuộc tính user nêu, không đổi toàn bộ visual language của kit | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:302 |
| D063 | Tách nguồn cho một màn: Settings = shell popup, ảnh user = gradient, screenshot = chức năng, màn Reception chốt = parent dim | Quy trình | AS94 | Không | Diễn giải assistant | md:302 |
| D064 | Thêm bản No Ads Available: description phù hợp, nút vàng, giá demo $0.12 | Form-UX | AS94 | Không | Lời người dùng; Đã chốt (demo) | md:308 |
| D065 | Copy "Remove ads for a smoother experience." do assistant đề xuất, user chốt cùng ảnh | Ngôn ngữ | AS94 | Không | Đã chốt (demo) | md:308 |
| D066 | Giá demo không chứng minh SDK/IAP hoạt động hoặc là giá thật | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:308 |
| D067 | Hai state cùng họ popup/parent nhưng copy và CTA diễn đạt tình trạng khác; duyệt state mới không thay state cũ | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:312 |

## 5. Layout & quảng cáo

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D068 | Tính bố cục chừa chỗ quảng cáo ngay từ đầu; phản đối tạo UI rồi scale nhỏ toàn bộ để nhường chỗ MREC | Quy tắc cứng | Chung | Có: so kích thước body/control đo được với mục tiêu, phát hiện scale toàn cụm | Lời người dùng | md:150 |
| D069 | Pause có MREC: giữ tỷ lệ popup, thân popup cách hai bên 84 px mỗi lề (body 912 px trên canvas 1080) | Quy tắc cứng | AS94 | Có: đo bbox thân popup x=84..996, width=912 | Lời người dùng; Đã chốt (demo Pause) | md:150,180,184 |
| D070 | Bản draft đầu thu nhỏ toàn popup vào box 664 px (`max_w=664`, scale=min) dù geometry PASS | Công cụ-kỹ thuật | AS94 | Có | Bị thay bởi D069 | md:138,152,158 |
| D071 | Quảng cáo là đầu vào bố cục: đặt vùng ad + ràng buộc user trước, rồi phân cấp/sắp nội dung trong không gian còn lại | Tư duy thiết kế | Chung | Không | Diễn giải assistant (T09) | md:156 |
| D072 | Thiếu chỗ thì xử lý cấu trúc, khoảng cách, nội dung, body theo scope; không giảm đồng loạt text, button, icon, decor để lọt khung | Tư duy thiết kế | Chung | Có: so cỡ chữ/nút với các màn đã chốt | Diễn giải assistant (T09) | md:156 |
| D073 | Không cấm uniform scale khi ghép; điều bị bác là dùng scale toàn UI thay cho thiết kế lại. Đúng: thiết kế lại nội dung rồi đạt bề rộng mục tiêu | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:160,184 |
| D074 | Đo đúng đối tượng: thân panel khác trọn foreground gồm decor/shadow; measurement phải tách hai box | Quy tắc cứng | Chung | Có: measurements.json có body box riêng với foreground box | Diễn giải assistant | md:158,184 |
| D075 | Geometry PASS chỉ xác nhận ràng buộc hình học; không chứng minh đọc/chạm, ý định thiết kế, nội dung ad thật; bản thu nhỏ sai yêu cầu phải bị review loại dù PASS | Quy tắc cứng | Chung | Không (cần review thị giác) | Diễn giải assistant (W06) | md:138,164,168 |
| D076 | Ghi rõ ràng buộc riêng (body margin/width) vào nghiệm thu; reflow/điều chỉnh body trước khi giảm cả cụm; báo rõ nếu các ràng buộc không thể cùng thỏa | Quy trình | Chung | Có: checker đọc ràng buộc riêng từ brief | Diễn giải assistant (W06) | md:166 |
| D077 | Không kéo giãn méo icon/chữ để đạt kích thước | Quy tắc cứng | Chung | Có: kiểm tỷ lệ khung hình asset trước/sau | Diễn giải assistant (W06) | md:168 |
| D078 | 84 px là ràng buộc riêng của Pause (và Settings đã chốt sau đó), không phải margin mặc định mọi màn/game | Tư duy thiết kế | AS94 | Không | Diễn giải assistant | md:160,190,200 |
| D079 | MREC 900×750 canvas px theo giả định 3 px/dp; gap popup–MREC 50 px; chưa phải placement SDK đã test | Công cụ-kỹ thuật | AS94 | Có: đo vùng ad trong measurements | Diễn giải assistant | md:138 |
| D080 | Ads chọn theo từng màn: Album = None (dù Setup bật MREC/Banner), Reception = Banner đáy, No Ads = None; không tự kế thừa ô ad của màn trước | Quy tắc cứng | Chung (ví dụ AS94) | Có: layout có đúng loại ad theo brief từng màn | Lời người dùng (form) | md:214,271,302 |
| D081 | Pause: hạ cụm dụng cụ cọ rửa xuống để bớt vướng; decor không che chữ PAUSE | Form-UX | AS94 | Không | Lời người dùng; Đã chốt (demo) | md:148,182 |
| D082 | Settings "hai hàng thoáng" là lựa chọn của màn này, không phải luật mọi Settings | Tư duy thiết kế | AS94 | Không | Đã chốt (demo) | md:196,200 |
| D083 | Base layout 1080×1920 đã xác nhận; mô phỏng tỷ lệ khác còn lệch anchor/control; 9-slice component không chứng minh toàn màn responsive | Quy tắc cứng | Chung | Có: render layout ở nhiều tỷ lệ màn | Diễn giải assistant | md:330 |

## 6. Style & component

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D084 | Style ban đầu: Soft Casual, sáng, pastel tươi vừa phải, render mềm, ánh sáng nhẹ; reference dùng cho cách render, button, popup, font | Form-UX | AS94 | Không | Lời người dùng | md:116 |
| D085 | Style của form màn đầu là yêu cầu riêng màn đó, chưa phải style chốt mọi màn; chỉ sau khi chốt mới thành anchor | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:116,186 |
| D086 | Họ popup đã chốt của AS94: kem/viền xanh, cụm dụng cụ cọ rửa cyan/mint trên title | Tư duy thiết kế | AS94 | Không | Đã chốt (demo) | md:118,144,220 |
| D087 | Các frame cùng component phải đồng đều kích thước; lấy hai frame đầu làm chuẩn (hàng dưới bị bẹt là lỗi) | Quy tắc cứng | Chung | Có: đo bbox từng card, so width/height/corner | Lời người dùng | md:228 |
| D088 | Locked phải rõ hơn dù đã có padlock + chữ LOCKED; ví dụ đổi màu frame sang xám | Form-UX | Chung (xám là AS94) | Không | Lời người dùng | md:229,251 |
| D089 | Đánh giá tổng treatment của state trong họ component, phân biệt rõ với card mở; giữ geometry ổn định khi đổi treatment; xám không thành màu khóa bắt buộc | Tư duy thiết kế | Chung | Có: card locked và open cùng bbox | Diễn giải assistant | md:251 |
| D090 | UI hơi khó nhìn trên nền → thêm shadow blur nhẹ đổ thẳng xuống 90° | Form-UX | AS94 | Không | Lời người dùng; Đã chốt (demo Reception) | md:282,294 |
| D091 | Hợp style/chất liệu chưa đủ nếu UI chìm trên scene; nghiệm thu tương phản và phân cấp trên bản ghép thật | Tư duy thiết kế | Chung | Có: đo tương phản viền UI với nền cục bộ | Diễn giải assistant | md:288 |
| D092 | Shadow ở đây phục vụ tách UI khỏi nền, giữ nhẹ và đúng hướng; không thành effect mặc định mọi component; thông số blur/offset/opacity là cách assistant làm lần này | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:288,294 |
| D093 | ACCEPT lớn hơn, tỷ lệ tương đương nút PLAY trong ảnh đính kèm | Form-UX | AS94 | Không | Lời người dùng; Đã chốt (demo) | md:283,294 |
| D094 | Đổi tỷ lệ CTA khác với phóng lớn nút dài/mỏng: giữ silhouette, end-cap, chữ, padding hợp mẫu; không ép ngang chữ | Quy tắc cứng | Chung | Có: kiểm text không bị scale lệch trục | Diễn giải assistant | md:288 |
| D095 | Tỷ lệ ACCEPT 2.6:1 là assistant dự tính, kết quả thực ~2.98:1 user duyệt theo hình; không thành thông số chuẩn | Tư duy thiết kế | AS94 | Không | Diễn giải assistant | md:292,294 |
| D096 | Logo lớn hơn, đặt giữa bảng trắng; không cần fit kín trong khung, chỉ cần nằm trên bảng | Form-UX | AS94 | Không | Lời người dùng; Đã chốt (demo) | md:284,294 |
| D097 | Khi user cho phép vượt khung thì không thu nhỏ logo để lọt hoàn toàn trong box | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:288 |
| D098 | Dời bubble lời thoại để không che logo là lựa chọn của assistant (user đã duyệt kết quả) | Tư duy thiết kế | AS94 | Không | Diễn giải assistant; Đã chốt (demo) | md:292,294 |
| D099 | Match shadow theo reference, không thay bằng outline (skill `references/fonts.md` đã có) | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:290 |
| D100 | Item art trong mockup là minh họa concept, chưa phải sprite production | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:220 |

## 7. List & scroll

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D101 | Có scroll không bắt buộc thêm thanh trượt; sau này ưu tiên mask che một phần frame để gợi còn nội dung phía khuất | Quy tắc cứng | Chung | Có: hàng cuối viewport bị cắt, không có rail (kiểm trên layout) | Lời người dùng | md:227 |
| D102 | Giữ kích thước thật của item; phần nhìn ít hơn là do viewport mask, không nén card; nội dung tiếp tục ngoài viewport | Quy tắc cứng | Chung | Có: card hàng cuối cùng bbox trước khi clip | Diễn giải assistant (T10) | md:235 |
| D103 | Ưu tiên mask không phải cấm scrollbar tuyệt đối; màn cần định vị tiến độ cuộn có thể cần cách khác; "người chơi tự hiểu" chưa phải kết quả usability test | Tư duy thiết kế | Chung | Không | Diễn giải assistant (T10) | md:237 |
| D104 | Measurement phải có box từng card, không chỉ popup_foreground/body; chữ "same component" trong prompt không phải kiểm chứng | Quy tắc cứng | Chung | Có: measurements.json liệt kê box từng item lặp | Diễn giải assistant (W07) | md:243,245 |
| D105 | Phân biệt bounds thân card với art trồi ra/shadow; không suy alpha row band là chiều cao thân card | Công cụ-kỹ thuật | Chung | Có | Diễn giải assistant (W07) | md:245 |
| D106 | Viewport đầu phải có cue tiếp tục; ở cuối không để item quan trọng không thể xem đủ; preview tĩnh không chứng minh scroll chạy | Quy tắc cứng | Chung | Không | Diễn giải assistant (W07) | md:247 |
| D107 | Khi lời nhắc không đủ giữ hình học, đổi cách biểu diễn ràng buộc (ảnh guide card/boundary) rồi gen theo guide | Quy trình | Chung | Không | Diễn giải assistant | md:261 |
| D108 | Ghép component gây seam → đánh dấu rejected-internal, không dùng làm nguồn; review bề mặt/joins trước khi dùng | Quy tắc cứng | Chung | Có: trạng thái rejected-internal trong demos.json | Diễn giải assistant | md:261 |
| D109 | Không buộc mọi case phải qua chuỗi thử nghiệm này, cũng không ưu tiên gen lại hơn ghép xác định | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:245,261 |
| D110 | card_guide 384×376, mask_bottom_native=1410 là hình học mục tiêu, không phải phép đo độc lập từng card trong raster cuối | Công cụ-kỹ thuật | AS94 | Có | Diễn giải assistant | md:263 |
| D111 | Album AS94: 6 thẻ đầu của 26 đơn, 2 cột × 3 hàng, state completed/replay50, playable, locked, dải tên riêng, không quảng cáo | Tư duy thiết kế | AS94 | Không | Đã chốt (demo, concept4) | md:220,257 |

## 8. Background

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D112 | Đo file thực sau gen, không lấy kích thước mong muốn làm kết quả (xin 1536×2048, nhận 1448×1086) | Quy tắc cứng | Chung | Có: đọc kích thước file ảnh | Diễn giải assistant (T08) | md:136 |
| D113 | Nền crop/upscale cho demo phải ghi rõ không phải master production đủ nét | Quy trình | Chung | Có: metadata nền có cờ demo/production | Diễn giải assistant (T08) | md:136,200 |
| D114 | Nền dùng chung giữa các phương án; dim/no-blur xử lý tách lớp; không redraw parent đã chốt | Công cụ-kỹ thuật | Chung (dim 0.8 là AS94) | Có | Diễn giải assistant | md:136,138 |
| D115 | Popup lấy màn đã chốt làm parent, dim một lần (No Ads dùng Reception chốt) | Công cụ-kỹ thuật | AS94 | Không | Diễn giải assistant | md:302 |
| D116 | Settings đầu: user chọn tạo background mới | Form-UX | AS94 | Không | Lời người dùng (form) | md:116 |

## 9. Sprite production

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D117 | Tạo UI kit sprite cho cả 6 demo đã chốt (4 màn + 2 state No Ads) | Form-UX | AS94 | Không | Lời người dùng | md:314; state:1951-1966 |
| D118 | 6 demo không đồng nghĩa 6 chức năng độc lập (2 là state của cùng màn) | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:312 |
| D119 | Source registry giữ crop lossless từ đúng ảnh chốt và ghi "nền baked"; không gọi là sprite alpha | Quy tắc cứng | Chung | Có: kiểm kênh alpha của asset | Diễn giải assistant | md:186 |
| D120 | `missing=[]`, `errors=[]` chỉ chứng minh kiểm tra tương ứng; ảnh ghép từng mất nhãn title popup dù report sạch | Quy tắc cứng | Chung | Có: so vùng chức năng (title, text) của bản ghép với bản duyệt | Diễn giải assistant | md:322,330 |
| D121 | MAE RGB toàn ảnh nhỏ (0.3–4.7/255) vẫn che được vùng chữ bị mất; không đặt ngưỡng MAE tùy ý để pass; đối chiếu bên cạnh bản duyệt | Quy tắc cứng | Chung | Có: metric theo vùng UI thay vì toàn ảnh | Diễn giải assistant | md:322 |
| D122 | Kiểm crop không cắt sát (icon Settings, mép slider); crop lại từ native | Quy tắc cứng | Chung | Có: kiểm alpha không chạm mép bbox | Diễn giải assistant | md:324 |
| D123 | Xem asset trên nền sáng và tối để phát hiện viền kem dính, viền ngang thừa | Quy trình | Chung | Có: render contact sheet trên nền sáng/tối | Diễn giải assistant | md:324 |
| D124 | 9-slice: xác định được stretch band và kiểm mọi kích thước kéo giãn trước khi gọi ready | Quy tắc cứng | Chung | Có: render asset ở nhiều kích thước kéo giãn | Diễn giải assistant | md:324 |
| D125 | Ghép lại đúng màn từ sprite và so với demo; không tuyên bố đạt chỉ vì có crop/sheet | Quy trình | Chung | Có | Diễn giải assistant | md:316 |
| D126 | Phân loại resource: 60 = 55 PNG UI + 3 nền opaque + 2 guide; không gọi tất cả là sprite UI | Quy tắc cứng | Chung (số là AS94) | Có: đếm theo loại trong manifest | Diễn giải assistant | md:330 |
| D127 | Theo dõi khả năng tái dùng asset, tách nền/alpha, giữ typography khi làm sprite | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:316 |
| D128 | Lỗi trung gian hoặc report giữa chừng không phải kết luận cuối; đánh giá sau khi source bàn giao | Quy trình | Chung | Không | Diễn giải assistant | md:324,330 |

## 10. PSD & Photoshop

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D129 | "vẽ lại dựa vào các ảnh demo đã chốt chứ không phải phiên bản ghép sprite": đích thị giác của PSD là approved PNG | Quy tắc cứng | Chung | Có: compare PSD render với approved PNG, không với assembled | Lời người dùng | md:332; state:1980 |
| D130 | Export AS94: screen PSD cho Album, Reception, Pause, No Ads; Photoshop 2027 | Form-UX | AS94 | Có: đọc `briefs/export.json` | Lời người dùng (form) | md:332 |
| D131 | Phải giữ ghi chú tự do của user khi field chuẩn hóa chỉ còn `background=redraw` | Công cụ-kỹ thuật | Chung | Có: brief chuẩn hóa còn chứa note gốc | Diễn giải assistant | md:332 |
| D132 | Layout được chọn chỉ định danh đầu ra; không tự lấy render production gần nhất làm chuẩn thị giác | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:332 |
| D133 | Photoshop form báo cần lưu việc, đóng/mở lại để áp cấu hình là trạng thái có chủ đích; hướng dẫn bước khôi phục cụ thể, không tự đóng app | Form-UX | Chung | Có: script so thời điểm process với config | Lời người dùng (hỏi vì sao bấm kiểm tra không phản hồi); diễn giải assistant | md:334 |
| D134 | Có live layer, font, Shape/Smart Object, `missing_fonts=[]` không chứng minh fidelity | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:336 |
| D135 | Verify PSD: render, so từng component ở cùng visible size, kiểm material/edge/light, mở lại file | Quy trình | Chung | Có: render PSD và diff theo component | Diễn giải assistant | md:336 |
| D136 | Không biến SSIM thành phần trăm thị giác; không dùng layer count/SSIM gộp độ giống, nguồn ảnh, editability và hoàn tất yêu cầu thành một điểm pass | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:336,348 |
| D137 | Đo SSIM riêng vùng UI: toàn màn cao hơn do nền/trống (Reception 0.966 toàn màn vs 0.879 vùng UI) | Quy tắc cứng | Chung | Có: SSIM theo mask vùng UI | Diễn giải assistant | md:360 |
| D138 | Độ giống và khả năng chỉnh sửa là hai trục nghiệm thu riêng | Tư duy thiết kế | Chung | Không | Diễn giải assistant (T11) | md:340 |
| D139 | Material raster opaque phủ trên shape làm đổi fill của shape không đổi màu nhìn thấy; có Shape/vector mask không chứng minh màu/bevel/ánh sáng do layer style điều khiển | Công cụ-kỹ thuật | Chung | Có: ẩn/đổi fill rồi render so sánh | Diễn giải assistant (T11) | md:346-348 |
| D140 | Verify PSD bằng thao tác sửa một thuộc tính đã hứa (fill, bevel/light, kích thước) trên component đại diện, có bằng chứng trước/sau | Quy trình | Chung | Có: script đổi thuộc tính, render trước/sau | Diễn giải assistant (W08) | md:354,356 |
| D141 | Nếu phải ẩn `*_material` để sửa màu native, ghi rõ trạng thái, phần fidelity đổi và phần nào vẫn raster; không gọi crop có sẵn ánh sáng là native lighting | Quy tắc cứng | Chung | Không | Diễn giải assistant (W08) | md:354,360 |
| D142 | Không cấm bitmap material/Smart Object; texture clip vào shape vẫn hợp lệ cho art phức tạp; không bắt mọi artwork thành vector | Tư duy thiết kế | Chung | Không | Diễn giải assistant (W08) | md:352,354 |
| D143 | Cảnh nền vẽ lại hoàn toàn bằng shape chưa đạt; phải nói công khai, không tự thu hẹp phạm vi khi user chưa chấp thuận | Ranh giới quyền | Chung | Không | Diễn giải assistant | md:342,358 |

## 11. Export / delivery / archive

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| D144 | Tách các trạng thái: turn hoàn tất, mở lại trùng pixel, file đóng gói hợp lệ, hoàn tất yêu cầu thiết kế, user chấp nhận | Quy tắc cứng | Chung | Có: delivery_report có field riêng cho từng trạng thái | Diễn giải assistant | md:360; state:1983-1988 |
| D145 | Báo trung thực "Export chưa hoàn tất", `quality_status=needs_review` khi fidelity/redraw nền chưa đạt | Quy tắc cứng | Chung | Có: không cho quality=pass khi fidelity_verified=false | Diễn giải assistant | md:358 |
| D146 | Kiểm SHA-256 file bàn giao khớp report | Quy trình | Chung | Có: so hash | Diễn giải assistant | md:358 |
| D147 | Archive demo chốt: draft = canonical `*__approved.png` = bản lưu `Ai_Demo/<screen>.png` cùng SHA-256; ghi node Figma image/card | Quy trình | Chung (đường dẫn Ai_Demo là AS94) | Có: so SHA-256 ba file | Diễn giải assistant | md:182,198,259; state:1889-1949 |
| D148 | Không báo đã sync Figma từ ý định hoặc từ việc duyệt; phân biệt pending và verified | Quy tắc cứng | Chung | Có: đọc remote_status trong manifest | Diễn giải assistant | md:259,267 |

## Mâu thuẫn / bị thay thế / mơ hồ

1. **Scope Settings → Pause (D043 → D051, D069):** brief đầu là Settings "giống hệt popup mẫu"; ở form revise user chuyển scope sang Pause (md:147). Settings sau đó được làm lại như màn riêng dùng Pause làm anchor (md:188). Bản cuối: Pause và Settings đều đã chốt (demo).
2. **Support/Haptics/Home/Resume (D045 → D046, D051):** assistant giữ theo ảnh "giống hệt"; user bỏ Support vì game không có. Bản cuối: reference chỉ quyết định hình thức, không cấp chức năng.
3. **Scale toàn popup (D070 → D069, D073):** draft đầu scale toàn cụm vào 664 px; user bác. Bản cuối: body 912 px/lề 84 px. Lưu ý: bản sửa vẫn dùng uniform scale khi ghép, nên bài học là "thiết kế lại rồi đạt kích thước mục tiêu", không phải "cấm scale".
4. **84 px:** user yêu cầu cho Pause; assistant tự kế thừa sang Settings (md:190) chứ form Settings không yêu cầu lại; sau đó Settings được chốt với 84 px (md:200). Không phải margin mặc định. Setup gốc ghi lề 40 px (md:35), nên 84 px là ràng buộc riêng trên lề Setup.
5. **"Không thêm giá/sale" (D060) và $0.12 (D064):** ghi chú trước nói visual premium không tự tạo giá; sau đó user trực tiếp yêu cầu state Available có giá demo $0.12. Bản cuối: thêm giá chỉ khi user yêu cầu, và giá là demo.
6. **Title popup mất trong sprite assembled (md:322) → đã sửa (md:330):** nhận xét cũ chỉ là lỗi trung gian.
7. **Album Figma pending (md:259) → verified (md:267):** snapshot cũ.
8. **Tỷ lệ ACCEPT 2.6:1 (dự tính) và ~2.98:1 (thực tế):** user duyệt theo hình, không có con số chuẩn.
9. **T06/W04 trạng thái chờ:** ban đầu chỉ là suy luận từ tin lặp (md:106), sau có bằng chứng thật user không thấy form/menu ("điền form xong rồi mà", "question đâu?"). Nguyên nhân (tool/client/kết thúc turn) chưa xác định.
10. **Mơ hồ – lời user về scroll:** "sau này ưu tiên mask" là preference, không phải cấm scrollbar tuyệt đối; giới hạn áp dụng do assistant tự đặt (D103).
11. **Mơ hồ – "chỉ thay đổi các ui" ở Reception:** assistant giữ thêm logo/lời thoại; sau đó user lại yêu cầu logo lớn hơn và assistant dời lời thoại. Không rõ user coi logo là "UI" hay "bg".
12. **Mơ hồ – màu xám khóa, shadow 90°, gradient vàng–đỏ:** user nói cho màn cụ thể; chưa rõ có muốn áp chung cho kit hay không.
13. **Mơ hồ – Export:** user chưa chấp thuận việc cảnh nền vẫn là Smart Object và phải tắt `*_material` để sửa màu (D141, D143); Export chưa hoàn tất, chưa có phản hồi user.
14. **Không bài học nào được chốt cho skill:** toàn bộ T01–T11, W01–W08 là nháp `draft_waiting_for_direct_user_chot`; automation đã bị xóa theo yêu cầu user trước khi có chốt.
15. **Nhiều mục chỉ là củng cố quy tắc skill cũ đã có** (reserve ads `design-decisions.md:40-42`, item cùng cấp cùng size `mockup.md:109`, đo file thực `backgrounds.md:58-60`, shadow không thay outline `fonts.md`, verify PSD `photoshop.md:58-59`, texture clip vào shape `recipes.md:82`): lỗi chủ yếu ở thực thi/QA, không phải thiếu luật. Lưu ý khi rebuild: hướng dẫn tồn tại nhưng không được thi hành, nên cần checker hoặc bước review bắt buộc.
