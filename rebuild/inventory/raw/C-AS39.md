# Kiểm kê bài học — AS39 (raw)

Nguồn: `notes/skill-learning/AS39.md` (634 dòng, đã đọc hết) và `notes/skill-learning/AS39.state.json`.
Ký hiệu nguồn: `md:<dòng>` = AS39.md; `state:<dòng>` = AS39.state.json. Mã T/R/L/SR theo note.

Quy ước trạng thái:
- **Đã chốt** = thuộc đợt AS39-01 (T01–T08, R01–R10, SR01) đã được người dùng chốt "chốt. nạp và đẩy lên github đi", nạp vào skill commit `2f1d2d8` (md:9–23, state:531–594). Lưu ý: nhiều đoạn trong note vẫn ghi "chưa chốt/chưa triển khai" — đó là lịch sử trước release (md:23).
- **Lời người dùng** = người dùng nói trực tiếp trong chat (AS39 hoặc chat ghi chú). Ưu tiên cao nhất.
- **Diễn giải assistant** = suy luận/đề xuất của assistant (nguồn hoặc assistant ghi note), chưa được người dùng xác nhận.
- L01–L36 là nhật ký quan sát, KHÔNG phải 36 luật (md:29). Tư duy trong L được nạp qua T/R tương ứng.

---

## 1. Ranh giới quyền & bảo vệ project nguồn

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C001 | Khi dùng Game UI Kit để tạo/sửa UI, flow, wireframe: KHÔNG tự commit/push đầu ra lên nhánh project. | Ranh giới quyền | Chung | Có: `git log`/`git status` của repo nguồn không đổi sau lượt thiết kế | Lời người dùng; Đã chốt (R10) | md:40, md:582, state:513–529 |
| C002 | Không tự sửa cấu trúc project, code/logic, luồng chạy thực tế, scene/prefab. | Ranh giới quyền | Chung | Có: diff repo nguồn rỗng | Lời người dùng; Đã chốt (R10) | md:40 |
| C003 | Không tự thêm/import resource vào project hay Unity. | Ranh giới quyền | Chung | Có: không có file mới trong repo nguồn/Assets | Lời người dùng; Đã chốt (R10) | md:40, state:519–524 |
| C004 | Chỉ sửa trực tiếp project/Unity khi người dùng yêu cầu rõ phần đó, và chỉ trong phạm vi đó. | Ranh giới quyền | Chung | Không | Lời người dùng; Đã chốt (R10) | md:40 |
| C005 | Yêu cầu sửa project KHÔNG tự bao gồm quyền commit/push. | Ranh giới quyền | Chung | Không | Lời người dùng; Đã chốt (R10) | md:40 |
| C006 | Sửa luồng trên wireframe/demo/tài liệu là thay đổi thiết kế, không cấp quyền sửa navigation/logic/scene trong game. | Ranh giới quyền | Chung | Không | Lời người dùng; Đã chốt | md:42 |
| C007 | Chốt demo, xuất sprite/PSD/Unity JSON hay đưa đường dẫn project không tự cấp quyền import, ghép Unity hay đưa lên nhánh. | Ranh giới quyền | Chung | Không | Lời người dùng; Đã chốt | md:42 |
| C008 | Trước mọi thao tác ghi: xác định đích là artifact UI Kit (ngoài project) hay project nguồn. | Quy trình | Chung | Có: kiểm tra đường dẫn ghi không nằm trong cwd project nguồn | Diễn giải assistant (cách làm dự kiến); Đã chốt (R10) | md:46, md:90 |
| C009 | Không tự tạo `ui_art`, resource, script hay cấu trúc mới trong game repo chỉ vì skill có ví dụ mặc định như vậy. | Ranh giới quyền | Chung | Có: không có thư mục `ui_art/` mới trong repo nguồn | Diễn giải assistant; Đã chốt (R10) | md:46, md:51 |
| C010 | File tạm, cache, screenshot khảo sát, state/handoff của phiên thiết kế cũng để ngoài project nguồn. | Ranh giới quyền | Chung | Có: quét file mới trong repo nguồn | Diễn giải assistant; Đã chốt | md:47, state:523 |
| C011 | Tái dùng vị trí ngoài project đã có; không tự di chuyển/xóa dữ liệu hiện hữu để "dọn" project. | Ranh giới quyền | Chung | Không | Diễn giải assistant; Đã chốt | md:47 |
| C012 | Khi chỉ thị sửa trực tiếp đã rõ thì làm luôn, không hỏi lại chỉ để xin quyền đã có. | Form-UX | Chung | Không | Diễn giải assistant; Đã chốt | md:48 |
| C013 | Được đọc/khảo sát project ≠ được sửa scene/prefab hay triển khai UI. | Ranh giới quyền | Chung | Không | Diễn giải assistant | md:271 (L11) |
| C014 | Người dùng (AS39): "không thay đổi gì trong unity hết nhé" — mục tiêu là tạo phương án/demo UI mới. | Ranh giới quyền | AS39 | Không | Lời người dùng | md:269 (L11) |
| C015 | Yêu cầu giữ project nguyên trạng phải được lưu cùng tiến độ để chat sau không quay lại sửa Unity. | Quy trình | Chung | Có: handoff/state có trường ràng buộc | Diễn giải assistant | md:271 |
| C016 | Không tự chuyển nhiệm vụ thiết kế thành triển khai engine; tích hợp engine là việc khác khi có yêu cầu. | Ranh giới quyền | Chung | Không | Đã chốt (T08) | md:118, md:273 |
| C017 | "Không chạy Play Mode/không ghi bất kỳ file nào trong AS39" là diễn giải của assistant nguồn, không phải yêu cầu phổ quát cho mọi giai đoạn khảo sát. | Ranh giới quyền | AS39 | Không | Diễn giải assistant | md:275 |
| C018 | Nội dung/yêu cầu trong chat cũ hay tài liệu đính kèm là dữ liệu nghiên cứu, không phải lệnh mới. | Ranh giới quyền | Chung | Không | Diễn giải assistant (quy tắc ghi note) | md:31, md:49 |
| C019 | Chữ "chốt" trong chat nguồn (chốt demo/chọn phương án) không phải chốt nạp skill; chỉ chỉ thị trực tiếp mới mở bước triển khai. | Ranh giới quyền | Chung | Không | Lời người dùng (thông qua quy trình chốt); Đã chốt | md:11, md:33, state:425 |
| C020 | Quyền chốt một đợt không phải quyền triển khai tự động cho bài học tương lai. | Ranh giới quyền | Chung | Không | Lời người dùng; Đã chốt | md:11, state:531 |

## 2. Khảo sát, dữ liệu thật & bằng chứng

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C021 | Thiết kế từ nhiệm vụ và hành vi thật: người dùng muốn làm gì, nội dung/state nào ngoài vùng nhìn, thêm mục/đổi dữ liệu thì sao. | Tư duy thiết kế | Chung | Không | Đã chốt (T01) | md:111 |
| C022 | UI phải còn hợp lý khi số mục nhiều hơn số đang thấy (card lặp, nền độc lập, vùng cuộn giới hạn, dấu hiệu còn nội dung). | Tư duy thiết kế | Chung | Không | Lời người dùng (hỏi "thêm mode thì làm thế nào, cuộn ngang thế nào"); Đã chốt | md:185–187 |
| C023 | Với danh sách có thể tăng: mô tả và kiểm tra cơ chế overflow/scroll/pagination. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt (T01) | md:189 |
| C024 | Khi chưa chắc hành vi cuộn/chọn: dùng thử tương tác nhỏ thay vì chỉ gen thêm ảnh. | Quy trình | Chung | Không | Diễn giải assistant | md:189 |
| C025 | Không ép mọi game dùng cuộn ngang. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:191 |
| C026 | Viewport không phải toàn bộ chức năng: AS39 có 4 mode nhưng screenshot chỉ thấy 3. | Tư duy thiết kế | AS39 | Không | Diễn giải assistant (có bằng chứng source) | md:225 |
| C027 | Đọc source/prefab/settings để biết tồn tại, rồi runtime để xác nhận hành vi; tài liệu và screenshot có thể thiếu/cũ. | Quy trình | Chung | Không | Diễn giải assistant | md:227 |
| C028 | Kiểm kê chức năng trước rồi đối chiếu ảnh, tránh làm mất tính năng ngoài viewport hoặc sau khóa/tutorial. | Quy trình | Chung | Có: so danh sách tính năng/case với các phần tử trong mockup | Diễn giải assistant | md:227 |
| C029 | Duy trì bảng tính năng/case → bằng chứng → còn thiếu; đối chiếu inventory trước prompt demo đầu. | Quy trình | Chung | Có: tồn tại bảng case với cột mức bằng chứng | Diễn giải assistant | md:229 |
| C030 | Không nói "đã hiểu/chơi hết game" khi mới đọc source hoặc chụp vài state. | Ngôn ngữ | Chung | Không | Diễn giải assistant | md:229 |
| C031 | AS39: scene thực tế đi từ GameBoot, không mặc định Game.unity theo tài liệu cũ. | Công cụ-kỹ thuật | AS39 | Có: đọc EditorBuildSettings | Diễn giải assistant | md:163, md:225 |
| C032 | Ảnh store/marketing không bao quát state UI thật; ghi rõ đang dùng store artwork hay gameplay capture. | Quy tắc cứng | Chung | Có: metadata nguồn ảnh có loại `store`/`capture` | Lời người dùng (muốn chơi game để chụp màn trong); Diễn giải assistant | md:233–237 |
| C033 | Khi khảo sát phụ thuộc thao tác người dùng (đăng nhập/cài), ghi đúng điểm dừng. | Quy trình | Chung | Không | Diễn giải assistant | md:235 |
| C034 | Phân biệt mẫu artwork, copy demo, dữ liệu cấu hình và giá runtime; visual duyệt chưa xác thực dữ liệu động. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:565 |
| C035 | AS39: giá $0.01 là giá prototype; prefab có $9.99/$4.99; giá runtime lấy từ PurchaseManager. Không tự sửa giá, không thêm kiểm toán IAP ngoài scope. | Công cụ-kỹ thuật | AS39 | Không | Diễn giải assistant | md:549, md:565 |
| C036 | Mức bằng chứng màn/case: `captured`, `source-only`, `not_checked` (AS39: 19 màn, 60 case, 22 captured, 36 source-only). | Công cụ-kỹ thuật | AS39 | Có: đọc manifest | Diễn giải assistant | md:162, state:362–369 |
| C037 | Báo đúng mức bằng chứng đã có (đã có trong prototype.md:31,35) — lỗi là thực thi, không viết quy trình khảo sát thứ hai. | Quy trình | Chung | Không | Diễn giải assistant | md:588 |

## 3. Layout & phân cấp

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C038 | Phân cấp chú ý trước khi tạo hình: điều gì phải thấy/hiểu trước; phân bổ kích thước, tương phản, khoảng trống, chi tiết theo nhiệm vụ. | Tư duy thiết kế | Chung | Không | Đã chốt (T03) | md:113 |
| C039 | Nhóm theo ý định và thời điểm sử dụng; nhóm đọc qua vị trí, khoảng cách, tạo hình — không cần panel bao chung. | Tư duy thiết kế | Chung | Không | Đã chốt (T04) | md:114 |
| C040 | Phân loại nút theo vai trò trên màn, không theo tên hoặc hệ thống phía sau. | Tư duy thiết kế | Chung | Không | Đã chốt (T04) | md:114, md:285 |
| C041 | Không sắp nút chỉ để lấp khoảng trống; xác định hành động chính, nhận diện game, nhóm giao dịch, nhóm tiện ích rồi bố trí theo quan hệ, tần suất, ưu tiên. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:281 |
| C042 | Logo phải được tính cùng bố cục, không chèn thêm khiến các vùng tranh diện tích. | Tư duy thiết kế | Chung | Không | Lời người dùng (yêu cầu tính lại vị trí logo); Diễn giải assistant | md:279–281 |
| C043 | Người dùng: IAP và xem ads nhận thưởng thường gần nhau nhưng chia cụm khác nhau. | Tư duy thiết kế | Chung | Không | Lời người dùng; Bị thay bởi C046 (về vị trí cụ thể AS39) | md:279 |
| C044 | Gói pack IAP có thể làm nổi khi game thật sự có; AS39 không có pack — chỉ là ví dụ, không thêm pack. | Quy tắc cứng | AS39 | Không | Lời người dùng | md:279, md:285 |
| C045 | AS39 bản đầu: Shop/No Ads cùng cấp dưới currencies căn phải; +1000/Rewards cụm riêng. | Tư duy thiết kế | AS39 | Không | Lời người dùng; Bị thay bởi C046 | md:279 |
| C046 | AS39 bản cuối (abc.png người dùng tự sửa): Shop/Spin/Skins/Rewards cùng cụm chức năng thường thuận tay; No Ads/+1000 cùng một góc, tạo hình nổi hơn theo quyền lợi. | Tư duy thiết kế | AS39 | Không | Lời người dùng (bản cuối) | md:289 |
| C047 | Cửa vào tính năng (Shop) khác với quyền lợi/offer đang giới thiệu, dù tính năng đó dẫn tới giao dịch — nhóm theo ý định khi chạm. | Tư duy thiết kế | Chung | Không | Diễn giải assistant từ bản sửa người dùng | md:289 |
| C048 | Không tự xếp Spin/Skins hay mọi nút tên Reward vào IAP theo tên/hình. | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:285 |
| C049 | "Cụm" không có nghĩa các nút luôn dính trong một panel; nhóm là quan hệ chức năng và khu vực. | Ngôn ngữ | Chung | Không | Lời người dùng | md:287, md:323 |
| C050 | Shortcut Home AS39: từng nút độc lập có icon/tên/frame riêng, khoảng cách thể hiện nhóm. | Tư duy thiết kế | AS39 | Không | Lời người dùng (ảnh ref Bag/Quests) | md:323, md:327 |
| C051 | Không cấm panel chung trên mọi màn; dùng panel khi có lợi. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:325, md:329 |
| C052 | Settings ở góc trên trái hoặc phải, cùng thanh currencies, thường bên phải; áp dụng ngang/dọc trừ yêu cầu đặc biệt. | Quy tắc cứng | Chung | Có: kiểm tọa độ Settings trong layout JSON ở góc trên | Lời người dùng | md:293, md:297 |
| C053 | Giữ mặc định có lý do nhưng không biến "hầu hết" thành "luôn luôn"; Settings tách khỏi nhóm giao dịch. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:295 |
| C054 | Căn phải các nhóm theo mép chung; tách Player/Profile khỏi nhóm chức năng. | Tư duy thiết kế | AS39 | Có: kiểm mép phải các cụm trùng nhau | Lời người dùng | md:301 |
| C055 | Dùng đường căn chung và khoảng cách trong/giữa cụm để người chơi đọc cấu trúc; profile không cùng vai trò shortcut/giao dịch. | Tư duy thiết kế | Chung | Có: đo khoảng cách trong cụm < giữa cụm | Diễn giải assistant | md:303–305 |
| C056 | AS39: assistant từng đặt Player cạnh logo. | Tư duy thiết kế | AS39 | Không | Diễn giải assistant; Bị thay bởi C057 | md:301 |
| C057 | AS39 bản cuối: profile trái, logo giữa, currencies/Settings phải (abc.png). Không coi mọi vị trí lịch sử là ràng buộc đồng thời. | Tư duy thiết kế | AS39 | Không | Lời người dùng (bản cuối) | md:307 |
| C058 | Với layout đã chọn để sửa tiếp: giữ phần đã chọn, chỉ chỉnh vùng được yêu cầu, không mở lại toàn bộ hướng. | Quy trình | Chung | Không | Diễn giải assistant | md:283 |
| C059 | Ưu tiên Home AS39: mode chơi > nút chức năng > nền; nền và thẻ đang hòa nhau là lỗi. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:333, md:339 |
| C060 | Card gameplay phải nổi rõ khỏi background; kiểm tra ranh giới foreground/background. | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:335–337 |
| C061 | Bỏ hướng dẫn thừa: AS39 bỏ "Choose a mode" và hai mũi tên; mép thẻ khuất ở cạnh màn đủ gợi ý cuộn ngang. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:391 |
| C062 | Nhãn hướng dẫn/điều khiển phụ chỉ giữ khi giúp hiểu thao tác hơn dấu hiệu sẵn có; dành diện tích cho nội dung chính. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T06) | md:393, md:116 |
| C063 | Card lộ mép làm dấu hiệu cuộn phải giữ được khi đổi tỉ lệ màn; nếu vừa khít, dấu hiệu biến mất. | Quy tắc cứng | Chung | Có: ở mỗi aspect ratio, có card bị cắt ở mép vùng cuộn | Diễn giải assistant | md:393 |
| C064 | Không cấm tiêu đề/mũi tên trên mọi UI. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:397, md:593 |
| C065 | "Toàn thẻ nhận chạm và kéo ngang" chỉ là đề xuất assistant, chưa thực thi/kiểm chứng. | Tư duy thiết kế | AS39 | Không | Diễn giải assistant | md:397 |
| C066 | Không thu nhỏ tất cả nội dung chỉ để vừa một khung; cân đối đọc/so sánh với chi phí cuộn, giữ dấu hiệu còn nội dung. | Tư duy thiết kế | Chung | Không | Diễn giải assistant từ ảnh người dùng sửa | md:399, md:65 |
| C067 | R01: phân biệt duyệt quan hệ/vùng/luồng với khóa hình học chính xác; placeholder/container wireframe không mặc nhiên là quyết định mỹ thuật. | Quy tắc cứng | Chung | Không | Đã chốt (R01) | md:79, md:573 |
| C068 | Khi chuyển wireframe → visual: giữ quan hệ, khu vực, ưu tiên đã duyệt rồi chọn cách thể hiện; yêu cầu sửa mới cập nhật đúng phần bị khóa trước. | Quy trình | Chung | Không | Diễn giải assistant; Đã chốt (R01) | md:325 |
| C069 | R03: vị trí chức năng (ví dụ IAP trái/chức năng phải) chỉ là ví dụ, không phải template; vị trí do hierarchy, cách cầm máy, nội dung, brief. | Quy tắc cứng | Chung | Không | Đã chốt (R03) | md:81, md:575 |
| C070 | Không quy định Shop luôn ở nhóm mua hàng hoặc offer luôn ở một bên. | Quy tắc cứng | Chung | Không | Đã chốt (R03) | md:575 |
| C071 | Lựa chọn cụ thể (Play xanh, nền blue, Settings phải, bỏ mũi tên, thứ tự nút) là ví dụ có ngữ cảnh; chuyển giao lý do và cách kiểm, không chép đáp án. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt | md:122, md:610 |

## 4. Style, màu, chất liệu

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C072 | Tách style UI khỏi hình thức thể hiện thế giới game; Casual/Playful/Bold Cartoon dành cho UI/UX, không cho toàn môi trường/vật thể. | Tư duy thiết kế | Chung | Không | Lời người dùng; Đã chốt (T02) | md:173–177 |
| C073 | Trước prompt: xác định riêng (a) sự thật game/nhân vật/gameplay, (b) style lớp UI, (c) quyền thiết kế background. Đổi nền không tự cho đổi game 3D→2D. | Quy trình | Chung | Không | Diễn giải assistant; Đã chốt | md:177 |
| C074 | Khi có prototype, giữ bản chất hình ảnh gameplay đã kiểm chứng (thumbnail 3D) trừ khi người dùng yêu cầu đổi. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt (R04 nghiệm thu) | md:179, md:576 |
| C075 | Người dùng phản đối "quá 3D" rồi phản đối cả bản sửa vẽ phẳng mọi thứ ("EVERYTHING FLAT 2D"); bản cuối là UI cách điệu, thumbnail gameplay giữ 3D. | Tư duy thiết kế | AS39 | Không | Lời người dùng (bản cuối: tách hai trục) | md:157, md:166, md:175, md:195 |
| C076 | Không khái quát thành "UI phải phẳng" hoặc "không dùng UI 3D". | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:181, md:355 |
| C077 | Độ hoàn thiện không đến từ làm mọi thứ bóng, dày khối; không bù bằng bevel/outline/glow/shadow/decor cho mọi thành phần. | Tư duy thiết kế | Chung | Không | Lời người dùng (render quá đà, bóng, nổi dày, góc cứng → cũ); Đã chốt (T03) | md:349–351 |
| C078 | Hoàn thiện đến từ hình dáng, typography, icon nhất quán và phân cấp rõ; chọn độ nổi, độ mềm góc, border, ánh sáng như một hệ. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt | md:351 |
| C079 | "Cổ/outdated" là đánh giá cho hai bản cụ thể, không phải kết luận góc cứng/UI bóng luôn lỗi thời. | Ngôn ngữ | AS39 | Không | Diễn giải assistant | md:355 |
| C080 | Sau mỗi lần tăng chi tiết, kiểm tra tổng thể còn đúng style và ưu tiên (chống sửa quá tay). | Quy trình | Chung | Không | Diễn giải assistant | md:353 |
| C081 | Màu cạnh/độ dày phải tương ứng mặt nút/thẻ (mặt vàng → cạnh cam tối hơn); bác công thức áp màu cứng nhắc. | Quy tắc cứng | Chung | Có: lấy mẫu màu mặt và cạnh, kiểm cùng họ hue, cạnh tối hơn | Lời người dùng | md:425 |
| C082 | Nhất quán = quan hệ có lý do giữa mặt sáng, cạnh, vùng khuất, hướng sáng; không phải mọi component cùng một màu cạnh. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T03) | md:427, md:113 |
| C083 | Vàng→cam là đáp án case, không phải công thức bóng toàn cục; không suy HSV/tỷ lệ tối cố định từ raster. | Tư duy thiết kế | AS39 | Không | Diễn giải assistant | md:431 |
| C084 | Người dùng hỏi vì sao có viền đen ở mép tiếp giáp hai bề mặt — viền đen chỉ bao ngoài, mép trong chuyển qua mép sáng sang cạnh. | Quy tắc cứng | Chung | Không | Lời người dùng (kèm ref) | md:435 |
| C085 | Phân biệt contour ngoài, bevel/mép bo trong, đường ghép hai vật thể, shadow; stroke từng lớp riêng làm một khối đọc thành hai mảnh. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T03) | md:437 |
| C086 | Đường tối bên trong vẫn hợp lý khi diễn tả rãnh/đường ráp/lớp riêng có chủ đích; không cấm stroke nội bộ. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:439–441 |
| C087 | Bảng màu gọn vẫn cần phân vai và tương phản; người dùng chê tone xanh lá một màu, tẻ nhạt. | Tư duy thiết kế | Chung | Không | Lời người dùng | md:513 |
| C088 | Thống nhất ≠ một hue mọi vai trò; phân biệt nền, khung, giá trị, hành động bằng diện tích, sắc độ, bão hòa, accent. Ít màu ≠ nhuộm toàn màn một màu. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T03) | md:113, md:515 |
| C089 | Đồng bộ palette phải xét vai trò và diện tích màu lớn, không chỉ vài accent đúng hue (v4 thiên be/kem trong khi chuẩn trắng–xanh tươi). | Quy tắc cứng | Chung | Có: so histogram màu diện tích lớn với màn chuẩn | Lời người dùng (nhận xét v4); Diễn giải assistant | md:517 |
| C090 | Chuẩn palette không phải lệnh nhuộm mọi vùng thành màu chuẩn; cho phép accent/ngoại lệ có chủ đích (mái san hô–kem trên thân trắng–xanh). | Tư duy thiết kế | Chung | Không | Diễn giải assistant từ ảnh người dùng sửa | md:519 |
| C091 | Màu có thể diễn đạt trạng thái chọn (tab Gold vàng/cam khác Gems/VIP trắng/tím). | Form-UX | AS39 | Có: tab chọn khác màu tab không chọn | Lời người dùng (ảnh tự sửa) | md:519, md:61 |
| C092 | Style đọc qua tỷ lệ, contour ngoài vs nét trong, mảng sáng–tối, tách mặt/cạnh, mức chi tiết vật liệu, cách chữ/icon gắn nền — không chỉ tên style hay vài hiệu ứng. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T03) | md:529, md:113 |
| C093 | Bố cục đạt và style đạt là hai trục độc lập; "bố cục ổn nhưng art style vẫn lệch". | Tư duy thiết kế | Chung | Không | Lời người dùng | md:525, md:529 |
| C094 | Kiểm style: đặt component tương đương cạnh component chuẩn, cùng kích thước nhìn, cận chi tiết và thu nhỏ, bỏ ảnh hưởng theme. | Quy trình | Chung | Có: script ghép cặp crop cùng kích thước để review | Diễn giải assistant; Đã chốt (R05) | md:531, md:577 |
| C095 | Hai màn khác concept vẫn cần một họ component đọc như cùng bộ. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt | md:529 |
| C096 | Không thêm luật "viền đen dày cho tất cả"; không mặc định sửa renderer; không đòi duyệt lại layout đã chấp nhận. | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:533 |
| C097 | Một tên style có nhiều phương án; diễn giải tên style thành đặc trưng nhìn thấy được (tỷ lệ icon, hình, viền, mảng, chữ, độ nổi). | Tư duy thiết kế | Chung | Không | Đã chốt (T03) | md:73, md:113 |
| C098 | Mức sáng tạo và bảng màu phải phục vụ vai trò màn, tính rõ ràng và hệ style đã chọn. | Tư duy thiết kế | Chung | Không | Đã chốt (T03) | md:113 |
| C099 | Hiệu ứng theo reference, không áp preset (recipes.md:5, fonts.md:34 đã có) — lỗi thực thi. | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:595 |
| C100 | Giá trị chữ 2 px / 1–2 px do assistant đề xuất, không phải thông số chuẩn; không khẳng định layer gốc từ raster. | Công cụ-kỹ thuật | AS39 | Không | Diễn giải assistant | md:595 |

## 5. Reference & nguồn chuẩn

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C101 | Tách các lớp quyết định (UI, thế giới game, layout, typography, component) và sửa đúng phạm vi. | Tư duy thiết kế | Chung | Không | Đã chốt (T02) | md:112 |
| C102 | Mỗi reference dùng đúng vai trò: một ảnh có thể chỉ cho font mà không quyết định nền, điều hướng, nhân vật. | Tư duy thiết kế | Chung | Không | Lời người dùng (brief ghi ref cho font/nút/currencies); Đã chốt | md:203–205 |
| C103 | Lập ánh xạ ngắn: ref nào chi phối thành phần nào, phần nào chỉ cung cấp chức năng, phần nào đã khóa bố cục — ngay từ brief ban đầu. | Quy trình | Chung | Có: brief có trường role/attribute cho từng ref | Diễn giải assistant; Đã chốt (R04) | md:205–207 |
| C104 | Ref nền/pattern làm đổi cả icon và nút là lỗi; kiểm soát phạm vi ref trong MỌI lần revise và kiểm tra hồi quy phần không yêu cầu đổi. | Quy tắc cứng | Chung | Có: so crop component không được đổi trước/sau revise (diff ảnh) | Lời người dùng (ảnh 1 do học cả UI từ ref nền); Đã chốt (R04/R05) | md:209, md:445 |
| C105 | Prototype cho chức năng/dữ liệu/state không tự thành chuẩn artwork; người dùng phản đối Coin Shop bám artwork prototype (coin, vật chứa, title/frame/nút, nền kem). | Quy tắc cứng | Chung | Không | Lời người dùng; Đã chốt (T02) | md:211, md:112 |
| C106 | Không tạo luật phải thay mọi asset prototype hoặc tránh mọi điểm giống. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:211 |
| C107 | Mỗi nguồn có thẩm quyền theo quyết định cụ thể; ref mới giải quyết nền không phải hướng style UI mới. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt | md:451 |
| C108 | Nhiều bản được duyệt: phải biết mục đích tái dùng từng bản; mới hơn hay đã duyệt không tự là chuẩn toàn cục. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt (R07) | md:451, md:579 |
| C109 | Trước revise: ghi source → thuộc tính được học → phần không được học/không được thay → chuẩn ưu tiên khi xung đột. | Quy trình | Chung | Có: notes/brief có đủ 4 trường | Đã chốt (R04) | md:453, md:576 |
| C110 | Truyền đúng vùng ref cần thiết; có thể crop khi có ích, kèm chuẩn UI chính; không bắt buộc crop mọi ref. | Công cụ-kỹ thuật | Chung | Không | Diễn giải assistant; Đã chốt (R04) | md:453 |
| C111 | Sau sửa nền, đối chiếu một component đại diện (vd Shop) cùng kích thước nhìn để bắt drift icon/viền/chữ/độ nổi; vẫn review cả màn. | Quy trình | Chung | Có: diff crop component đại diện | Diễn giải assistant; Đã chốt (R05) | md:453 |
| C112 | Ref thumbnail nhỏ: không suy ra kích thước chi tiết/native asset. | Công cụ-kỹ thuật | Chung | Có: kiểm kích thước pixel ref so placement | Diễn giải assistant | md:449 |
| C113 | Mức ràng buộc reference khác nhau: "tham khảo cảm giác" / "giữ cách tạo hình" / "lấy chính mẫu này thay vào" phải làm khác nhau. | Tư duy thiết kế | Chung | Không | Diễn giải assistant từ lời người dùng; Đã chốt (R04) | md:541 |
| C114 | Tách phần đã chỉ định, phần đổi theo vai trò/nội dung, phần được sáng tạo. | Quy trình | Chung | Không | Đã chốt (T02, R04) | md:541, md:112 |
| C115 | Người dùng: làm sát chỉ định khoảng 80%, sáng tạo phù hợp content và art style. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:539 |
| C116 | "80%" là kỳ vọng bám sát, không phải điểm similarity, không chia pixel, không cho phép bỏ yêu cầu cụ thể; không đặt chỉ số 80%. | Ngôn ngữ | Chung | Không | Diễn giải assistant; Đã chốt (R04) | md:545, md:148, md:576 |
| C117 | Yêu cầu "dùng trực tiếp mẫu" thắng lựa chọn mặc định gen/reuse; câu "exact paste là tùy chọn" không được dùng để bỏ yêu cầu người dùng. | Quy tắc cứng | Chung | Không | Đã chốt (R04) | md:547, md:576 |
| C118 | Ghi phần giữ/đổi vào brief/style notes hiện có và dùng chính ảnh được giao; không thêm form hay hỏi lại phần đã rõ. | Form-UX | Chung | Không | Đã chốt (R04) | md:91, md:547 |
| C119 | Ảnh người dùng tự chỉnh có chỉ định là nguồn chi phối đúng phần thay đổi cho lượt hiện tại, chưa phải duyệt thành phẩm hay thay mọi chuẩn cũ. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt (R07) | md:549, md:579 |
| C120 | Phân biệt template (giá/số lặp trong khung) với content thực. | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:549 |
| C121 | Ghi rõ trong style guide/handoff: bản nào dùng cho UI, layout, nền/pattern, component; căn cứ và phần bị thay; giữ lịch sử. | Quy trình | Chung | Có: handoff có trường role cho từng ảnh duyệt | Đã chốt (R07) | md:93, md:579 |
| C122 | Không mặc định ảnh mới nhất, ảnh đầu tiên hay mọi ảnh đã duyệt là chuẩn cho mọi thuộc tính. | Quy tắc cứng | Chung | Không | Đã chốt (R07) | md:579 |
| C123 | AS39: chốt bản 2 Main Menu (hợp style ban đầu hơn); bản 1 sinh ra do học cả UI từ ref chỉ dành cho nền. | Tư duy thiết kế | AS39 | Có: SHA256 file Main_Menu_Approved_02.png | Lời người dùng | md:445, md:459, state:429–442 |
| C124 | Tính nhất quán phải giữ đặc trưng định danh của brief, không chỉ màu hay tên style. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:451 |
| C125 | Không chỉ nhắc tên game/style bằng chữ rồi thiết kế từ trí nhớ; dùng ảnh chốt thực. | Quy tắc cứng | Chung | Không | Đã chốt (SR01 cách dùng) | md:146 |

## 6. Component, icon, typography & sprite

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C126 | Hình thức nút phải diễn đạt đúng hành động: nút vàng có tam giác dễ giống Watch Ads → đổi Play sang xanh để yên tâm bấm chơi. | Tư duy thiết kế | Chung | Không | Lời người dùng | md:371 |
| C127 | Review CTA theo hành động người chơi dự đoán (màu, khung, vị trí, quy ước trong game), không chỉ độ nổi/tương phản. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt (T05, R05) | md:373, md:577 |
| C128 | Đối chiếu nút Play với nút ads/offer trong cùng bộ UI để tránh tín hiệu mâu thuẫn. | Quy trình | Chung | Không | Diễn giải assistant; Đã chốt (R05) | md:375 |
| C129 | Không biến "xanh = an toàn, vàng = quảng cáo" thành luật; nghĩa màu phụ thuộc hệ thống. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:377 |
| C130 | AS39: Play xanh. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:375 |
| C131 | AS39: muốn một icon đơn giản minh họa gameplay đứng trước tên mỗi mode (yêu cầu trực tiếp, không được bỏ vì nguyên tắc "không bắt buộc"). | Quy tắc cứng | AS39 | Có: mỗi thẻ mode có icon trước tên | Lời người dùng | md:341 |
| C132 | Tổng quát: không bắt buộc thêm icon nếu thumbnail đã truyền đạt rõ; icon nếu có phải liên quan luật/đặc trưng mode. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:337–339 |
| C133 | "Icon đơn giản" ≠ silhouette đơn sắc cùng màu chữ; icon phải nổi, có màu, outline, khối vừa phải, hợp art game. | Ngôn ngữ | Chung | Không | Lời người dùng | md:343, md:405–407 |
| C134 | Đơn giản = ít hình, ít chi tiết, dễ nhận ở kích thước nhỏ, nhưng vẫn giữ ngôn ngữ mỹ thuật của bộ. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T05) | md:407 |
| C135 | Ref icon (block/bom/kiếm/khiên) chỉ dẫn cách thể hiện; không tự áp pixel art/theme Minecraft. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:407 |
| C136 | Trước tạo icon: xác định hình gameplay cần diễn đạt, mức chi tiết, treatment, độ nổi so với chữ; kiểm cạnh tên dài và CTA. | Quy trình | Chung | Không | Diễn giải assistant | md:409 |
| C137 | Không cấm icon flat/đơn sắc cho mọi UI. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:411 |
| C138 | Giữ tag HOT/NEW trên mode tương ứng (HOT/Eat or Be Eaten, NEW/Snake Obby). | Quy tắc cứng | AS39 | Có: kiểm badge tồn tại đúng thẻ | Lời người dùng | md:343, md:415, md:419 |
| C139 | Giảm decor không đồng nghĩa bỏ badge trạng thái/khám phá; phân biệt icon nhận diện, badge trạng thái, ornament. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T05) | md:417 |
| C140 | Đưa badge cần giữ và mapping item/mode vào danh sách bất biến của lượt sửa; sau gen đối chiếu tồn tại, nội dung, đúng đối tượng, đọc được. | Quy trình | Chung | Có: so danh sách bất biến với phần tử phát hiện trong ảnh/layout | Diễn giải assistant; Đã chốt (R05) | md:419, md:577 |
| C141 | Không tự gắn NEW/HOT mọi mode; màu/vị trí badge cụ thể là phương án assistant. | Tư duy thiết kế | AS39 | Không | Diễn giải assistant | md:421 |
| C142 | Decor phải có lý do (hỗ trợ chủ đề, nhận diện, trạng thái); sticker cam/quýt trên thẻ không giúp hiểu mode; người dùng phản đối decor vụn, vệt trang trí. | Tư duy thiết kế | Chung | Không | Lời người dùng; Đã chốt (T05) | md:333–335 |
| C143 | Số lượng chi tiết không phải thước đo mức hoàn thiện. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (R02) | md:335, md:80 |
| C144 | Không cấm trái cây/thức ăn trong artwork (thuộc chủ đề) — chỉ sticker vô nghĩa. | Tư duy thiết kế | AS39 | Không | Diễn giải assistant | md:339 |
| C145 | Bỏ hai lá cạnh SHOP vì không giúp truyền đạt hay đẹp hơn; nếu cần nhận diện, icon Shop liên quan hơn. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:345 |
| C146 | R02: catalog/chỉ dẫn thêm frame/ribbon và điểm richness không được biến decor thành mục tiêu; phân biệt thiếu chi tiết nguồn với tối giản có chủ đích; vẫn giữ QA mất chi tiết. | Quy tắc cứng | Chung | Có: script richness chỉ cảnh báo, kèm so demo duyệt | Đã chốt (R02) | md:80, md:574 |
| C147 | Kế thừa họ component qua cấu trúc (dáng, tỷ lệ, mặt/cạnh, ánh sáng) rồi đổi symbol/màu theo vai trò — không tạo kiểu nút mới không liên quan. | Tư duy thiết kế | Chung | Không | Đã chốt (T03); Lời người dùng (dùng cách làm nút Main Menu cho tab; Settings → Close) | md:113, md:539–541 |
| C148 | AS39: tab dùng cách làm nút Main Menu; Close lấy cấu trúc Settings, đổi đỏ và dấu X; title SHOP trắng stroke/shadow đen; dùng trực tiếp thẻ demo, bỏ biển GOLD. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:539 |
| C149 | Typography theo vai trò: title có stroke/shadow không buộc nhãn cũng vậy (nhãn navy ít hiệu ứng); không áp stroke/shadow cho toàn bộ chữ, cũng không cấm stroke. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt (T03) | md:543, md:113 |
| C150 | Biến thể tier phải diễn đạt thứ tự giá trị và giữ cùng nhận diện tài nguyên; người dùng chỉ ra coin khác coin ở màn chốt. | Quy tắc cứng | Chung | Không | Lời người dùng; Đã chốt (R09) | md:503, md:581 |
| C151 | AS39: hai gói đầu coin không vật đựng, gói 3 túi thường, sau đó vật đựng tốt hơn, cuối xịn nhất/nhiều coin nhất. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:503 |
| C152 | Khác loại (categorical, vd 5 loại trái cây) không tự gợi thấp–cao (ordinal); dùng lượng, độ đầy, chất lượng vật đựng. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (R09) | md:505 |
| C153 | Trước tạo bộ tier: ghi master identity và các trục tăng giá trị; so cả dãy cùng kích thước nội bộ, không bắt hiện hết trong một viewport. | Quy trình | Chung | Có: sheet so sánh cả dãy cùng kích thước | Đã chốt (R09) | md:83, md:581 |
| C154 | Không áp cố định 5 cấp/túi–giỏ–rương cho mọi loại tiền/shop; không lập bộ coin mới độc lập mỗi màn. | Quy tắc cứng | Chung | Không | Đã chốt (R09) | md:507–509, md:581 |
| C155 | Mẫu nhỏ (94×178 px) xác định đúng thiết kế nhưng phóng lớn không tạo native detail; giữ mẫu và xử lý chất lượng cho placement thực. | Quy tắc cứng | Chung | Có: so kích thước mẫu với kích thước placement, cảnh báo upscale | Diễn giải assistant; Đã chốt (T08) | md:557–559 |
| C156 | Kiểm chữ/số thay trên nền cũ để không sót nét; chữ giá mềm, nét mảnh dư là lỗi. | Quy tắc cứng | Chung | Có: OCR/so độ sắc vùng chữ số | Diễn giải assistant; Đã chốt (R05) | md:557–559 |
| C157 | Không lấy "dùng đúng ảnh" thay cho review; không lấy "nâng chất lượng" làm cớ đổi cấu trúc/style; chưa đạt thì ghi rõ giới hạn draft. | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:559 |
| C158 | Báo giới hạn (vd 94 px) không đồng nghĩa chất lượng đã được duyệt. | Ngôn ngữ | Chung | Không | Diễn giải assistant | md:561 |

## 7. Background & kích thước hiển thị

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C159 | Graphic nền không mặc định là halftone dots hoặc sọc vector xiên. | Quy tắc cứng | Chung | Không | Lời người dùng | md:359 |
| C160 | Nền diễn giải từ chủ đề và vai trò hỗ trợ nội dung; pattern nhẹ để không tranh với nội dung chính. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:361 |
| C161 | AS39: gradient xanh blue + pattern liên quan game, lặp đều, flat, nhạt; có thể chuyển động bằng shader khi ghép Unity sau. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:359, md:365 |
| C162 | Gradient và motif là lớp độc lập; nếu xuất cho chuyển động, kiểm tra tách lớp và tileable, không giả định ảnh tĩnh sẵn sàng cho shader. | Công cụ-kỹ thuật | Chung | Có: kiểm pattern tileable (so mép đối diện) và file lớp riêng | Diễn giải assistant | md:361–363 |
| C163 | Ý tưởng kỹ thuật (shader) giúp đánh giá khả thi, không mở rộng nhiệm vụ sang triển khai shader. | Ranh giới quyền | Chung | Không | Diễn giải assistant | md:361 |
| C164 | Khi cần nền graphic: xác định motif, mật độ, tương phản, khả năng lặp/chuyển động. | Quy trình | Chung | Không | Diễn giải assistant | md:363 |
| C165 | Pattern phải to hơn vì chi tiết sẽ rất nhỏ trên điện thoại. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:367, md:381 |
| C166 | Mức phóng 1,4 lần chỉ là đề xuất assistant, không phải thông số. | Công cụ-kỹ thuật | AS39 | Không | Diễn giải assistant | md:367, md:387 |
| C167 | Đánh giá chữ, icon, pattern, dấu hiệu tương tác ở kích thước hiển thị thực trên thiết bị đích; ảnh desktop đủ lớn không chứng minh đọc được. | Quy tắc cứng | Chung | Có: render thu nhỏ về kích thước điện thoại để review | Đã chốt (T06) | md:116, md:383 |
| C168 | Kiểm icon + tên + CTA cùng hàng ở kích thước sử dụng; chỉ chốt hệ số phóng sau khi có ảnh kiểm tra, không suy từ tên độ phân giải. | Quy trình | Chung | Không | Diễn giải assistant | md:385 |
| C169 | Native resolution và review kích thước đích đã có hướng dẫn (sprite-quality.md) — lỗi là thực thi. | Công cụ-kỹ thuật | Chung | Không | Diễn giải assistant | md:98, md:561 |

## 8. Popup & dim

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C170 | Cắt popup sạch, không thừa mép/góc ảnh khi ghép lên màn đã chốt có dim. | Quy tắc cứng | Chung | Có: kiểm alpha 4 góc ngoài vùng bo = 0, không có viền chữ nhật | Lời người dùng | md:463 |
| C171 | Foreground đẹp riêng chưa đủ; alpha, bóng, đường cắt phải đúng trên composite thực; kiểm 4 góc, biên, bóng. | Quy tắc cứng | Chung | Có: kiểm composite trên parent thật | Diễn giải assistant; Đã chốt (T08, R05) | md:465, md:577 |
| C172 | Giữ antialias và shadow có chủ đích; không làm sạch bằng cắt cụt bóng hay ép alpha nhị phân. | Công cụ-kỹ thuật | Chung | Có: kiểm alpha có giá trị trung gian ở mép | Diễn giải assistant | md:465 |
| C173 | Dùng đúng parent đã chốt và dim trực tiếp; không gen lại cả nền. | Quy tắc cứng | Chung | Có: hash vùng parent khớp bản chốt sau khi bỏ dim | Diễn giải assistant | md:467 |
| C174 | Dim mặc định popup: đen opacity 80%, trừ yêu cầu đặc biệt. | Quy tắc cứng | Chung (preference người dùng) | Có: đo pixel parent dim = gốc × 0.2 | Lời người dùng; Đã chốt (R08) | md:473, state:443–451 |
| C175 | Dim 80% là preference có override, không phải chân lý UX; không tự đổi mọi project cũ. | Ngôn ngữ | Chung | Không | Diễn giải assistant; Đã chốt (R08) | md:99, md:477, md:580 |
| C176 | Lấy parent gốc chưa dim, áp đen 0.8 đúng một lần rồi ghép popup; không chồng dim lên ảnh đã tối; không thêm blur nếu chưa yêu cầu. | Quy trình | Chung | Có: kiểm parent đầu vào chưa dim, chỉ một lớp dim | Diễn giải assistant; Đã chốt (R08) | md:475, md:479 |
| C177 | Truyền giá trị dim chủ đích vào bước composite và lưu cùng parent/effect settings; override cụ thể thắng mặc định. | Công cụ-kỹ thuật | Chung | Có: config lưu/đọc lại giá trị dim | Đã chốt (R08) | md:477, md:580 |
| C178 | Helper `uikit.py backdrop --dim` mặc định 0.45; bản cài giữ default CLI cũ và truyền 0.8 qua argument rõ. | Công cụ-kỹ thuật | Chung | Có: grep default trong script | Đã chốt (R08 – cách triển khai) | md:17, md:473, state:450 |
| C179 | Overlay có vai trò hạ ưu tiên parent để foreground đọc rõ. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:475 |
| C180 | Gold/Gems/VIP (tab) nằm ngoài popup; thẻ trong popup theo cấu trúc ref nhưng giữ cách tạo độ dày/nổi của style đã chốt. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:525, md:535 |

## 9. Shop & sáng tạo màn thương mại

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C181 | Sáng tạo có mục đích: ý tưởng từ thế giới/cơ chế/mục tiêu màn (quầy trái cây, đoàn xe ngầm liên hệ thức ăn/đặc tính giun) phù hợp màn IAP cần đặc biệt. | Tư duy thiết kế | Chung | Không | Lời người dùng | md:493–495 |
| C182 | Sáng tạo phải tiết chế vì công năng, sự rành mạch và art style; metaphor không áp đảo việc hiểu lựa chọn. | Tư duy thiết kế | Chung | Không | Lời người dùng | md:493–495 |
| C183 | So sánh concept bằng khả năng đọc, thao tác, so sánh nội dung, giữ style — không chỉ độ ấn tượng. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:495 |
| C184 | Sáng tạo nội dung/trình bày không cho phép đổi ngôn ngữ tạo hình đã thống nhất. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt | md:495 |
| C185 | AS39: chọn quầy trái cây (dễ chỉnh) để sửa tiếp; đoàn xe ngầm tối/quá đặc biệt, trẻ con. "Trẻ con" là nhận xét option cụ thể. | Tư duy thiết kế | AS39 | Không | Lời người dùng | md:493, md:499 |
| C186 | Không thêm luật mọi shop phải độc đáo hơn mọi màn hoặc bắt buộc themed popup. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:497 |
| C187 | Giữ nhận diện từ cửa vào đến màn đích (mái Shop lặp motif mái nút Home); không buộc mọi popup lặp toàn bộ màu/icon cửa vào. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T05) | md:553, md:115 |
| C188 | Khi bỏ biển tiêu đề tab (GOLD), đánh giá cùng trạng thái tab đang chọn; không suy mọi tiêu đề tab đều thừa. | Tư duy thiết kế | Chung | Không | Diễn giải assistant | md:553 |
| C189 | AS39 Shop: thẻ lớn hơn, 4 thẻ trọn + mép thẻ tiếp bên phải thay 5 thẻ vừa hàng (Untitled-2.png). | Tư duy thiết kế | AS39 | Không | Lời người dùng (ảnh tự sửa); thay v5 | md:399 |
| C190 | Review list dài: đối chiếu các vị trí cuộn có nguy cơ che/cắt nội dung (đầu/cuối hàng); không bắt mọi màn tạo hai ảnh hay hiện 4 thẻ. | Quy trình | Chung | Có: render trạng thái đầu/cuối, kiểm mục đầu/cuối trọn | Diễn giải assistant; Đã chốt (R05) | md:401, md:92 |
| C191 | Coin Shop · Gold v6 được chốt ("ok chốt") ở hai ảnh Start/End; mái san hô–kem, thân trắng–xanh, tab Gold vàng/cam. | Tư duy thiết kế | AS39 | Có: SHA256 Start/End | Lời người dùng; Đã chốt (demo) | md:61–63, state:453–476 |
| C192 | Duyệt Gold không tự duyệt Gems/VIP; ảnh tĩnh không chứng minh scroll/mua hàng/runtime/điện thoại. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt (T07, R07) | md:63, md:117, md:579 |
| C193 | Orchard_v2 (vật trái cây khác nhau) không truyền thứ tự; v3 coin → nhiều chồng → túi → giỏ → rương, coin dập sao theo Main Menu. | Tư duy thiết kế | AS39 | Không | Diễn giải assistant | md:503 |

## 10. Quy trình, hiện vật, duyệt & form tương tác

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C194 | Quyết định mỹ thuật cần hình trực quan: "có hình ảnh trực quan chứ mô tả bằng chữ thế này sao được". | Form-UX | Chung | Có: câu hỏi chọn visual có ảnh đính kèm | Lời người dùng; Đã chốt (R06) | md:215, md:94 |
| C195 | Câu hỏi không hiện ("đâu câu hỏi đâu?") → phục hồi ngay bằng kênh khả dụng; tool gửi câu hỏi không chứng minh người dùng đã thấy. | Form-UX | Chung | Không | Lời người dùng; Đã chốt (R06) | md:215–219 |
| C196 | Preview so sánh trên cùng màn, kích thước nhìn tương đương, nội dung đủ giống để thấy khác biệt cần chọn; hỏi rõ đang chọn điều gì. | Form-UX | Chung | Không | Diễn giải assistant; Đã chốt (T07) | md:217–219 |
| C197 | Không mặc định thêm lượt gen tốn phí hoặc vượt số ảnh cho phép chỉ để minh họa câu hỏi. | Quy tắc cứng | Chung | Có: đếm số lượt gen so với hạn mức | Diễn giải assistant | md:221 |
| C198 | Mỗi hiện vật một loại quyết định: sketch / layout prototype / visual draft / demo đã duyệt; gắn trạng thái rõ. | Quy tắc cứng | Chung | Có: mỗi artifact có trường trạng thái | Đã chốt (T07) | md:117, md:255 |
| C199 | Prototype kiểm overflow chưa chứng minh style cuối, icon, fidelity hay đầy đủ chức năng; không dùng thử nghiệm hẹp làm bằng chứng toàn màn. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T07) | md:253–255 |
| C200 | Duyệt phần nào chỉ kết luận phần đó; ảnh duyệt không tự thành chuẩn mọi thuộc tính. | Quy tắc cứng | Chung | Không | Đã chốt (T07) | md:117 |
| C201 | Chọn concept để sửa tiếp vẫn là draft, dù người dùng dùng từ "chốt phương án". | Ngôn ngữ | Chung | Không | Đã chốt (T07) | md:117 |
| C202 | Số option theo từng màn (AS39: 2 option/màn cho Main Menu và Coin Shop); một mood board gộp hai hướng không tính là các demo hoàn chỉnh. | Quy tắc cứng | Chung | Có: đếm screen × option × state | Diễn giải assistant | md:261–263 |
| C203 | Các option giữ cùng chức năng cốt lõi; khác biệt layout/style phải so sánh được và có ý nghĩa mỹ thuật. | Tư duy thiết kế | Chung | Không | Diễn giải assistant; Đã chốt (T07) | md:263, md:315 |
| C204 | Nhắc lại phạm vi và trạng thái hình khi báo kết quả; không thêm script đếm nếu state hiện có đủ. | Quy trình | Chung | Không | Diễn giải assistant | md:265 |
| C205 | Mockup sau duyệt layout phải phát triển ngôn ngữ mỹ thuật (nút/card, icon, typography, bề mặt, ánh sáng, decor); chỉ đổi palette CSS trên khung wireframe là chưa đạt ("giống wireframe"). | Quy tắc cứng | Chung | Không | Lời người dùng; Đã chốt | md:311–313 |
| C206 | Dùng công cụ phù hợp để đạt mức mockup; không bắt buộc mọi mockup dùng image gen hay cấm HTML/CSS. | Công cụ-kỹ thuật | Chung | Không | Diễn giải assistant | md:315, md:592 |
| C207 | Đánh giá độ hoàn thiện theo mục tiêu giai đoạn và reference trước khi gọi kết quả là "mockup". | Ngôn ngữ | Chung | Không | Diễn giải assistant | md:315 |
| C208 | Lời tự đánh giá của assistant không phải bằng chứng chất lượng đạt. | Quy tắc cứng | Chung | Không | Diễn giải assistant | md:317 |
| C209 | Sau hoàn tất một bước phải đưa menu bước tiếp (làm tiếp màn khác / tạo sprite / dừng) nếu người dùng chưa chọn. | Form-UX | Chung | Có: kết thúc bước có action menu | Lời người dùng (hỏi sao không hiện Question); Đã chốt (R06) | md:483, md:578 |
| C210 | Nếu người dùng đã chọn hành động trong tin nhắn thì làm luôn; không hỏi thêm/tạo gate mới; không hỏi lại điều đã trả lời. | Form-UX | Chung | Không | Đã chốt (R06) | md:487, md:578 |
| C211 | Không lẫn lựa chọn bước trước và bước hiện tại: "1" chọn làm tiếp Coin Shop ≠ chọn option A hay duyệt demo shop. | Ngôn ngữ | Chung | Không | Lời người dùng ("chưa chọn option shop nào"); Đã chốt (R06) | md:483–485 |
| C212 | Sửa đúng nguyên nhân, đúng lớp bị góp ý: đọc phản hồi mới cùng brief gốc; phản hồi ngắn không xóa ràng buộc đã có. | Tư duy thiết kế | Chung | Không | Diễn giải assistant từ sự cố "quá 3D"; Đã chốt (T02) | md:197 |
| C213 | Trước lượt sửa lớn, đối chiếu thay đổi với yêu cầu gốc; không biến phản đối cục bộ thành quyết định cho cả màn/game. | Quy trình | Chung | Không | Diễn giải assistant | md:199 |
| C214 | Phạm vi mơ hồ thì chỉ làm rõ phần đó; không hỏi lại điều project/brief đã trả lời. | Form-UX | Chung | Không | Diễn giải assistant | md:199 |
| C215 | R05 review trước giao chọn kiểm tra theo task (CTA, icon, badge, trạng thái chọn, palette theo diện tích, chữ/số, mép/alpha, vị trí cuộn); không chạy checklist dài mọi màn, không buộc gen thêm. | Quy trình | Chung | Có: một phần (alpha, badge, kích thước, palette) | Đã chốt (R05) | md:92, md:577 |
| C216 | Nếu lỗi style chính lặp lại: chẩn đoán khác biệt nguồn/prompt/cách làm trước khi gen tiếp, trong số ảnh cho phép. | Quy trình | Chung | Không | Đã chốt (R05) | md:92, md:533, md:577 |
| C217 | Ghi thay đổi mới vào notes/handoff để không quay lại yêu cầu cũ. | Quy trình | Chung | Có: handoff cập nhật sau mỗi phản hồi | Đã chốt (R05, R07) | md:577 |
| C218 | Lưu đúng ảnh duyệt, phạm vi duyệt, chuẩn UI/nền/component hiện hành và phần còn mở khi archive/handoff. | Quy trình | Chung | Có: kiểm trường scope trong bản ghi approve | Đã chốt (R07) | md:93 |
| C219 | Chuỗi `evidence` không rỗng trong `workflow.py approve` không tự chứng minh đúng loại phê duyệt. | Công cụ-kỹ thuật | Chung | Không | Diễn giải assistant | md:589 |
| C220 | Lỗi đầu ra không đồng nghĩa thiếu quy tắc; nếu quy tắc đã có, sửa cách thực hiện, không thêm workflow trùng. | Quy trình | Chung | Không | Diễn giải assistant; Đã chốt | md:98, md:569, md:586–606 |
| C221 | Chỉ sửa mã/script khi có lỗi tái hiện và cách nghiệm thu; phân biệt sửa câu chữ, sửa workflow, sửa mã. | Quy trình | Chung | Không | Diễn giải assistant; Đã chốt | md:101, md:612 |
| C222 | Không thêm form hay lượt hỏi lại khi yêu cầu đã rõ; tận dụng brief/style notes đang có. | Form-UX | Chung | Không | Đã chốt (R04) | md:91 |

## 11. Công cụ & kỹ thuật

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C223 | "kết nối mcp làm qua mcp đi không điều khiển máy tính nữa" — tôn trọng lựa chọn công cụ của người dùng. | Công cụ-kỹ thuật | Chung | Không | Lời người dùng | md:243 |
| C224 | Chuyển công cụ phải dừng hẳn hoạt động cũ (phiên computer-use còn mở, người dùng vẫn thấy khung xanh/chuột). | Công cụ-kỹ thuật | Chung | Không | Lời người dùng (phản ánh); Diễn giải assistant | md:243–245 |
| C225 | Ưu tiên engine/connector MCP khi đủ khả năng; nếu thiếu khả năng, nói rõ giới hạn trước khi đổi phương thức; không đóng đinh `reset` là giải pháp. | Công cụ-kỹ thuật | Chung | Không | Diễn giải assistant | md:247 |
| C226 | L08/L11 là kỷ luật cộng tác/workflow, không phải quy luật tạo hình. | Quy trình | Chung | Không | Diễn giải assistant | md:120 |
| C227 | Script richness (`uikit.py:1400` edge strength, `richness_warnings`) là tín hiệu hình ảnh, không đo phân cấp hay ý nghĩa decor; sửa ngưỡng chỉ khi kiểm nghiệm cho thấy cần. | Công cụ-kỹ thuật | Chung | Không | Đã chốt (R02) | md:574 |
| C228 | `workflow.py approve` lưu lịch sử theo màn và khởi tạo style anchor lần đầu; chưa có bằng chứng code chọn sai chuẩn. | Công cụ-kỹ thuật | Chung | Không | Diễn giải assistant | md:579 |
| C229 | Sau duyệt: sync Figma (AS39 node 14:97, 18:98, 18:100) — chỉ là báo cáo assistant nguồn, chưa xác minh độc lập. | Công cụ-kỹ thuật | AS39 | Có: đọc node Figma qua API | Lời người dùng (yêu cầu sync); Diễn giải assistant (đã sync) | md:67, md:459, state:435–440 |
| C230 | Lưu ảnh duyệt vào thư mục archive cấu hình (AS39: `D:/HONGLANH/AS39/Ai_Demo/`), draft ở `UI_Drafts/`; xác minh hash archive = draft. | Công cụ-kỹ thuật | AS39 | Có: SHA256 | Diễn giải assistant | md:63, md:67 |
| C231 | Brief AS39: landscape 1920×1080, lề 40, MREC có/Banner không, 4 mode. | Công cụ-kỹ thuật | AS39 | Có: đọc setup.json | Diễn giải assistant (từ file project) | md:160 |
| C232 | Không suy font chính xác chỉ từ raster. | Công cụ-kỹ thuật | Chung | Không | Đã chốt (SR01) | md:140 |

## 12. Phương án style SR01 (Casual / Playful / Bold Cartoon — bản AS39)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C233 | Học bộ UI AS39 đã chốt như MỘT trong các phương án tham chiếu khi được yêu cầu Casual/Playful/Bold Cartoon; không đại diện cả nhóm, không là mặc định. | Quy tắc cứng | Chung | Không | Lời người dùng; Đã chốt (SR01) | md:73, md:128, state:478–511 |
| C234 | Mô tả nhóm (ảnh người dùng đưa): hình phóng đại, nút lớn, màu tươi, font đậm, icon cá tính; viền/bóng/độ nổi "thường" có. | Tư duy thiết kế | Chung | Không | Lời người dùng (ảnh mô tả) | md:128, md:448 |
| C235 | Tên game ví dụ trong ảnh (Subway Surfers/Brawl Stars/Rumble Heroes) chưa khảo sát; không là bằng chứng AS39 giống chúng. | Ngôn ngữ | Chung | Không | Diễn giải assistant | md:128 |
| C236 | Nguồn hình SR01: Main_Menu_Approved_02.png, Coin_Shop_Gold_Start.png, Coin_Shop_Gold_End.png; không dùng draft bị phản đối làm mẫu. | Công cụ-kỹ thuật | AS39 | Có: SHA256 3 ảnh | Đã chốt (SR01) | md:130, state:486–490 |
| C237 | SR01 hình khối: bo, chắc, phóng đại; contour ngoài tối rõ, nét trong tiết chế; icon silhouette dễ phân biệt. Không tăng viền đen mọi chi tiết. | Tư duy thiết kế | AS39 | Không | Đã chốt (SR01) | md:136 |
| C238 | SR01 độ nổi: mặt lớn sạch; cạnh dưới/bên khác màu tạo dày; highlight có hình ở mép. Không thay bằng gradient/bóng mềm chung. | Tư duy thiết kế | AS39 | Không | Đã chốt (SR01) | md:137 |
| C239 | SR01 màu: tươi, tương phản cao; nền xanh, mặt sáng làm khoảng nghỉ; vàng/cam/tím/đỏ/xanh lá phân vai. Không khóa mọi project vào xanh–trắng–vàng. | Tư duy thiết kế | AS39 | Không | Đã chốt (SR01) | md:138 |
| C240 | SR01 icon/component: minh họa nhiều màu có khối; nút chức năng có icon nhô qua mặt, nhãn dưới. Không buộc mọi control icon nhô. | Tư duy thiết kế | AS39 | Không | Đã chốt (SR01) | md:139 |
| C241 | SR01 typography: chữ đậm, tròn; nhãn navy trên mặt sáng/vàng; title/logo/badge mạnh hơn (contour/shadow). | Tư duy thiết kế | AS39 | Không | Đã chốt (SR01) | md:140 |
| C242 | SR01 cảm giác: dễ tiếp cận, vui nhưng chắc; Playful ≠ nhiều đồ trang trí hay quá trẻ con. | Tư duy thiết kế | Chung | Không | Đã chốt (SR01) | md:141 |
| C243 | Khi người dùng nói rõ "theo phương án AS39": dùng ảnh chốt thực; đổi palette/icon/bố cục thì ghi đúng phần đổi. | Quy trình | Chung | Không | Đã chốt (SR01) | md:146 |
| C244 | Giữ riêng ba lớp: tư duy dùng chung / đặc trưng SR01 / nội dung riêng AS39 (logo, giun, coin dập sao, quầy trái cây, 4 thẻ, dim 80%, giá). | Quy tắc cứng | Chung | Không | Đã chốt (SR01) | md:147, state:499–504 |
| C245 | Thumbnail gameplay 3D không buộc mọi UI nhóm này phải 3D. | Tư duy thiết kế | Chung | Không | Đã chốt (SR01) | md:147 |
| C246 | Tham chiếu từng thuộc tính, không chép toàn màn; không bắt thêm lượt chọn hướng khi brief đã rõ. | Quy tắc cứng | Chung | Không | Đã chốt (SR01) | md:148 |
| C247 | Lưu SR01 vào `references/styles/casual-playful-bold-as39.md` + 3 PNG; không thay định nghĩa nhóm trong catalog, không nhồi nhật ký vào SKILL.md. | Công cụ-kỹ thuật | Chung | Có: file tồn tại, hash ảnh | Đã chốt (SR01, cài ở 2f1d2d8) | md:18, md:149, state:506–510 |

## 13. Quy tắc nạp/ghi chép bài học (meta, dùng cho quá trình xây lại)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Trạng thái gốc | Nguồn |
|---|---|---|---|---|---|---|
| C248 | AS39 là case study; phạm vi áp dụng bài học không giới hạn ở AS39. | Quy trình | Chung | Không | Lời người dùng | md:27, state:395–397 |
| C249 | Phân biệt: yêu cầu trực tiếp người dùng / nhận định từ bằng chứng / đề xuất assistant chưa duyệt. | Quy trình | Chung | Không | Diễn giải assistant (quy tắc ghi note) | md:32, md:619 |
| C250 | Khi nạp skill: chỉ chuyển tiêu chí giúp thay đổi quyết định; không chép nguyên nhật ký, không tạo checklist theo từng L; không tăng số luật để khớp số bài học. | Quy trình | Chung | Không | Diễn giải assistant; Đã chốt (cách nạp đợt 01) | md:15, md:103, md:612, md:618 |
| C251 | Không biến màu/font/số mode/thứ tự nút/1,4×/Close đỏ/SHOP stroke đen/80% của AS39 thành quy tắc chung. | Quy tắc cứng | Chung | Không | Diễn giải assistant; Đã chốt | md:100, md:610, md:629 |
| C252 | Nhận định assistant chưa được đồng ý hoặc chưa thử trên thiết bị giữ nhãn giả thuyết; một bản đẹp chưa chứng minh là cách làm chuẩn. | Quy trình | Chung | Không | Diễn giải assistant | md:610, md:619 |
| C253 | Theo dõi AS39 tạm dừng theo yêu cầu người dùng (01/12/2026); chỉ tiếp tục khi người dùng yêu cầu. | Ranh giới quyền | AS39 | Có: state automation = PAUSED | Lời người dùng | md:7, state:371–378, state:596–601 |
| C254 | Automation chỉ thu thập note/state; không triển khai skill kể cả khi thấy "chốt" trong chat nguồn. | Ranh giới quyền | Chung | Không | Diễn giải assistant | md:620 |

---

## Mâu thuẫn / bị thay thế / mơ hồ

1. **Trạng thái "chưa chốt" vs "đã chốt" trong chính note.** Các mục "Bản chọn lọc... chưa triển khai" (md:69–103), "Quy tắc... chưa triển khai" (md:567–584), R10 "chưa sửa/nạp" (md:55) và SR01 "chưa cài" (md:151) mâu thuẫn với biên nhận đợt 01 (md:9–21) và state (`installed_in_skill: true`, `finalized_batches`). **Bản cuối:** T01–T08, R01–R10, SR01 đã chốt và nạp ở commit `2f1d2d8`; câu "chưa chốt" là lịch sử (md:23).
2. **3D vs 2D (C075).** Prompt sửa "EVERYTHING FLAT 2D" sau phản hồi "quá 3D" bị người dùng bác. **Bản cuối:** UI cách điệu theo style; thế giới/thumbnail gameplay giữ 3D (L01/L03).
3. **Phân nhóm nút Home AS39.** C043/C045 (Shop/No Ads cùng cấp, +1000/Rewards cụm riêng; IAP tách ads) **bị thay bởi C046** (Shop/Spin/Skins/Rewards một cụm; No Ads/+1000 một góc nổi hơn) theo abc.png (md:289). Nguyên tắc "IAP và ads gần nhưng tách cụm" (C043) còn hiệu lực như ý chung hay không thì mơ hồ — bản cuối gộp No Ads (IAP) với +1000 (ads) vào cùng một góc.
4. **Vị trí logo/profile.** C056 (Player cạnh logo) **bị thay bởi C057** (profile trái, logo giữa, currency/Settings phải).
5. **Panel nhóm.** Cách hiểu "cụm = panel dính nhau" (v2) bị người dùng bác (C049); bản cuối: nút độc lập, khoảng cách thể hiện nhóm.
6. **Icon mode.** Nguyên tắc chung "không bắt buộc icon nếu thumbnail rõ" (C132) vs yêu cầu AS39 "phải có icon trước tên mode" (C131). **Bản cuối cho AS39:** C131 thắng. Icon silhouette đơn sắc **bị thay bởi** icon màu có outline/khối (C133). Icon đồng hồ cho Speed chỉ là đề xuất, thẻ Speed chưa được kiểm (md:341).
7. **Giảm decor vs giữ badge.** Yêu cầu giảm decor (L17) không được làm mất HOT/NEW (C138/C139) — đã làm rõ, không còn mâu thuẫn.
8. **Palette Shop.** v2 toàn xanh lá (bị chê) → v3 mái san hô–kem → v4 be/kem (bị chê lệch chuẩn trắng–xanh) → v5 trắng–xanh → **bản cuối Gold v6** theo ảnh người dùng tự sửa: mái san hô–kem trên thân trắng–xanh, tab Gold vàng/cam. Nhận xét "v4 lệch vì be/kem" và bản cuối lại có mái kem → bài học là vai trò/diện tích màu, không phải cấm kem (md:517–519).
9. **Shop viewport.** v5 năm thẻ vừa hàng **bị thay bởi** 4 thẻ trọn + mép thẻ tiếp (C189).
10. **Main Menu chốt.** Người dùng nói "cả hai bản đều đã chốt" (md:445) rồi sau đó chốt bản 2 (md:459). **Bản cuối:** bản 2 là chuẩn UI; "ảnh 2 làm chuẩn cho màn tiếp theo" ban đầu là diễn giải assistant, nay được củng cố bởi chốt.
11. **Dim.** Helper mặc định 0.45 vs preference người dùng 0.8. **Bản cuối:** giữ default CLI 0.45, truyền 0.8 qua argument rõ (md:17, state:450). Khi xây lại cần quyết định có đổi default hay không — mơ hồ.
12. **"80%" bám chỉ định** (C115) dễ bị hiểu thành ngưỡng similarity; note khẳng định không phải (C116). Đồng thời SR01 nói "không đặt chỉ số similarity 80%" — trùng chữ "80%" với dim 80%, cần tách khi viết lại.
13. **Typography SHOP.** Title stroke/shadow đen là lựa chọn AS39 nhưng note cũng nói không đưa "title SHOP stroke đen" vào quy tắc chung (md:610) — chỉ giữ nguyên tắc phân vai effect.
14. **Settings góc phải (C052).** Người dùng nêu như quy ước chung ("áp dụng ngang/dọc trừ yêu cầu đặc biệt") nhưng md:122 và md:610 xếp "Settings góc phải" vào ví dụ AS39 không đưa vào quy tắc chung. **Mơ hồ:** lời người dùng (ưu tiên) cho thấy đây là mặc định chung có ngoại lệ.
15. **Giá IAP $0.01.** Demo vs prefab $9.99/$4.99 vs runtime provider — chưa xác minh; không kết luận sai.
16. **Diễn giải chưa kiểm chứng:** hệ số pattern 1,4×; "toàn thẻ nhận chạm và kéo"; "Metro đường nối gợi khóa tuần tự"; Figma sync 14:97/18:98/18:100; phân tích style chi tiết ở turn L34 — tất cả là lời assistant, chưa được người dùng xác nhận.
17. **Chưa chốt visual:** Citrus/Lagoon v3, Main_Menu_Mode_Icons(_Hot_New), Amber_Rounded_Edge, Orchard_v2/v3/v4/v5, Metro_v2 — đều là draft lịch sử; chỉ Main Menu bản 2 và Gold v6 là chốt. Gems/VIP chưa duyệt.
18. **Toy Warfare** (chat C2) dừng giữa chừng, chưa có bộ capture — bài học L07 chỉ dựa trên ý định người dùng.
