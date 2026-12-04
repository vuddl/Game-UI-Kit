# 1 — Chủ đề THIẾT KẾ (bảng gộp sạch)

Nguồn gộp: `raw/A-skill-commands.md`, `raw/B-references.md`, `raw/C-AS39.md`, `raw/D-AS94.md`, `raw/E-audit-evidence.md`; cột "Mã cũ" đối chiếu `raw/F-scripts.md`.
Phạm vi: mục tiêu màn & kiểu trình bày, danh sách màn, layout/phân cấp/nhóm, vùng chạm, quảng cáo, style/màu/chất liệu, tách UI khỏi thế giới game, reference & mức bám, background (art direction), popup/dim (thiết kế), shop, list/scroll/mask, typography, icon, trạng thái hiển thị, decor, chữ UI tiếng Anh, style đặt tên.
KHÔNG gồm: sprite/PSD/export/9-slice kỹ thuật/QA mã (Sản xuất); form/state/lệnh/quyền/Figma (Quy trình).

Thứ tự ưu tiên khi gộp: lời người dùng > đã chốt > diễn giải assistant > lời văn skill cũ. Yêu cầu sau thay yêu cầu trước (bản bị thay ghi ở mục 4 "Đã loại").

Quy ước cột:
- **Loại**: Tư duy (cần phán đoán, không có đáp án cố định) / Quy tắc cứng (phải làm, kiểm được đạt/không đạt).
- **Kiểm tra bằng**: `Mã:` cách kiểm bằng script/schema · `Review ảnh:` tiêu chí nhìn · `Người dùng:` chỉ người dùng xác nhận được.
- **Mã cũ**: `Đúng: file:dòng` (mã cũ đã làm đúng) · `Ngược: file:dòng` (mã cũ làm ngược) · `Không có` (kiểm được nhưng mã cũ không có) · `—` (không áp dụng cho mã). Viết tắt file theo F: `uikit` = `scripts/uikit.py`, `lg` = `layout_guides.py`, `ask` = `ask.py`.
- **Nguồn**: ID trong các bảng thô.

---

## 1. Quy tắc CHUNG

### 1.1 Mục tiêu màn & kiểu trình bày

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-001 | Trước khi vẽ một màn, xác định: mục tiêu hiện tại của người chơi, dữ liệu bắt buộc phải đọc, hành động kế tiếp, control phải luôn thấy, mức hiện cảnh (scene), mức nhấn cảm xúc. | Quy tắc cứng | Review ảnh: brief/notes màn có đủ 6 mục và ảnh thể hiện đúng | Không có | B118, C021 |
| TK-002 | Quyết định kiểu trình bày (popup / fullscreen / HUD / overlay trên gameplay dim) TRƯỚC layout bên trong, ghi một dòng lý do; chọn hình thức và bố cục theo vai trò màn (vd Shop có thể là fullscreen chứ không mặc định popup). | Quy tắc cứng | Review ảnh: notes màn có kiểu trình bày + lý do | — | B119, A396, E036 |
| TK-003 | Quyết định cách trình bày, cấu trúc dùng chung, thứ tự đọc và nội dung co giãn được TRƯỚC khi chọn asset hay thêm trang trí; chọn asset chỉ khi bố cục và phân cấp đã rõ. | Tư duy | Review ảnh | — | A071, B137, B143 |
| TK-004 | Hiểu game trước khi đề xuất: thể loại, hướng màn, tóm tắt gameplay, đối tượng người chơi; mô tả thể loại (catalog) + gameplay quyết định tone và layout. Vì: người dùng phê bình "có thực sự là bạn hiểu game không". | Quy tắc cứng | Mã: brief có tóm tắt genre/orientation/gameplay trước lần gen đầu | Không có | E007, A301, A419, B098 |
| TK-005 | Thiết kế theo nhiệm vụ và hành vi thật, tính cả tính thực tế triển khai: nội dung/state ngoài vùng nhìn, khi thêm mục hay đổi dữ liệu UI vẫn đúng (vd thẻ mode không gắn chết vào nền 3D, thêm mode mới vẫn làm được). | Tư duy | Review ảnh: hỏi "thêm 1 mục thì sao" | — | C021, C022, E024 |
| TK-006 | Screenshot/prototype xác lập CHỨC NĂNG, dữ liệu, state; KHÔNG khóa bố cục hay art style. Được cải thiện nhóm/phân cấp/vị trí miễn giữ chức năng; thay đổi gameplay/luật/tính năng phải tách ra thảo luận riêng. | Quy tắc cứng | Review ảnh: mọi chức năng trong inventory còn nhận ra được | — | A064, A296, A370, A383, A430, A599, A600, A602, B094, B121, B377, B378, B652, B654, B655 |
| TK-007 | Không bám sát UI trong screenshot/prototype; tự suy nghĩ và tạo mới theo các màn đã chốt. Prototype không phải nguồn style mặc định, nhưng cũng không có luật "phải thay mọi asset prototype / tránh mọi điểm giống". Vì: người dùng chê bản bám prototype "không có 1 tí sáng tạo nào". | Tư duy | Người dùng | — | E001, E002, C105, C106, B095 |
| TK-008 | Không thêm tính năng game không có, kể cả khi reference có (Support, giá, currency, level/score, chức năng shop, số thẻ/grid của ảnh mẫu); fidelity hình ảnh không sao chép tính năng. Reference đòi quá sát mà khác prototype thì nêu xung đột, không im lặng thêm. | Quy tắc cứng | Mã: so danh sách control trong layout/mockup với danh sách chức năng của prototype/brief, flag control thừa | Không có | D046, D047, D053, E028, B246 |
| TK-009 | Gói mua, giá, sale chỉ xuất hiện khi game thật có hoặc người dùng yêu cầu; visual "premium" không tự tạo offer. Giá trong demo là giá demo, không chứng minh IAP/SDK. | Quy tắc cứng | Mã: flag giá/IAP xuất hiện khi brief/prototype không có | Không có | D060, D064, D066, C044 |
| TK-010 | Phân biệt artwork mẫu, copy demo, dữ liệu cấu hình và giá runtime; phân biệt template (giá/số lặp trong khung) với content thật; visual được duyệt không xác thực dữ liệu động. | Tư duy | Review ảnh | — | C034, C120, B546 |
| TK-011 | Các màn cùng nhiệm vụ (kể cả khác mode) dùng chung một cấu trúc master + field/artwork thay được; cấu trúc chung phục vụ một tác vụ UX lặp lại dù minh họa và dữ liệu khác. | Tư duy | Review ảnh: các màn cùng nhiệm vụ có cùng vị trí/section | — | B124, B142 |
| TK-012 | Khoảnh khắc cảm xúc (thắng/thua, kết quả trận, champion, thưởng, level up) nhấn đúng mức xứng đáng bằng pose, typography, emblem, VFX, ghi chú animation; có thể bố cục trực tiếp trên gameplay dim thay vì popup. | Tư duy | Review ảnh | — | B133, B134, B135 |
| TK-013 | Bracket/giải đấu: chỉ rõ người chơi, vòng hiện tại, đối thủ, kết quả, hành động kế; nhấn mạnh tăng dần tới Final và Champion. | Tư duy | Review ảnh | — | B136 |
| TK-014 | Màn nhiều thông tin (Inventory, Character, Missions, Shop) ưu tiên điều hướng, đọc và so sánh; giữ phân cấp tab chính/phụ dễ đọc. | Tư duy | Review ảnh | — | B127, B128 |
| TK-015 | Settings/Profile dùng layout gọn khi nội dung cho phép; cách sắp hàng cụ thể là lựa chọn của từng màn, không phải luật cho mọi Settings. | Tư duy | Review ảnh | — | B131, D082 |
| TK-016 | HUD: playfield/nhân vật/map là phần chính, được thể hiện nhiều nhất; control trong tầm với; nhóm thông tin thường trực gọn; không che vùng trung tâm gameplay. | Quy tắc cứng | Review ảnh: vùng trung tâm trống, HUD ở rìa | Không có | B122, B444, E027 |
| TK-017 | HUD frame mảnh/trong mờ là một lựa chọn riêng, phải kiểm tương phản trên cảnh thật. | Quy tắc cứng | Mã: đo contrast chữ/icon HUD trên ảnh composite | Không có | B111 |
| TK-018 | Popup lồng nhau giữ đúng state màn/popup bên dưới và phạm vi dim dự định; không mang thông báo thành công, số dư đã đổi hay state của bước sau vào màn trước. | Quy tắc cứng | Review ảnh: parent đúng state trước khi mở popup | — | B785, B786 |
| TK-019 | Các state của cùng một màn (vd No Ads chưa mua / đã có) dùng cùng họ popup/parent nhưng copy và CTA diễn đạt khác; duyệt state mới không thay state cũ; nhiều demo không có nghĩa nhiều chức năng độc lập. | Tư duy | Review ảnh | — | D067, D118, E072 |
| TK-020 | Liệt kê state thật trước khi đếm số demo; gộp state tương thích vào một màn (vd owned + available + loading); state loại trừ nhau dùng so sánh tập trung; làm demo full riêng khi layout, overlay hay tương tác tổng thể đổi. | Tư duy | Review ảnh | — | B158, B159, B160, B161 |

### 1.2 Danh sách màn theo luồng game & mức tối thiểu mỗi màn

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-021 | Inventory màn phải suy luận đủ luồng game (loading, home, ingame, pause, thắng, thua, thưởng, settings, shop…), không chỉ liệt kê màn đang thấy. Vì: người dùng hỏi "game này k có màn thắng à? logic ấy". | Quy tắc cứng | Mã: checklist luồng chuẩn (win/lose/reward/pause/settings/shop) so với danh sách màn, thiếu thì hỏi/ghi lý do | Không có | E008 |
| TK-022 | Danh sách màn của project thật (inventory, brief, demo đã chốt) thay gợi ý chung; catalog chung chỉ là fallback. | Quy tắc cứng | Mã: lựa chọn màn lấy từ project trước catalog | — | A394, E086 |
| TK-023 | Catalog nhóm màn để gợi ý: Chính (Home, Loading, Ingame, Paused, Stage/Chapter, Tutorial); Kết quả (Victory/Defeat, Level Up, Receive Rewards, Congratulation); Tiến trình (Mission, Daily Login, Battle Pass, Ranking, Stats); Bộ sưu tập (Inventory, Equipment, Character List, Profile); Cửa hàng & ưu đãi (Shop, Spin, Pack IAP Popup, No Ads Popup); Xã hội (Clan, PvP, Chat); Hệ thống (Settings, Language, Rate Us). Mỗi màn có một câu mô tả chức năng. | Tư duy | — | — | B091, B092, B934 |
| TK-024 | Mỗi loại màn có mức tối thiểu gồm phần dùng chung (base) và phần riêng có ý nghĩa: Main menu (title/logo, lối vào settings/profile, hình gameplay/nav); Popup (title khi có thông tin, close, nội dung/minh họa; divider chỉ khi làm rõ nhóm); Shop (tab, card/art item, số lượng/giá, nút mua; badge/số dư chỉ khi áp dụng); Inventory (slot trống/đang chọn, khung rarity, tab, scrollbar hoặc cue cuộn, art item); HUD (avatar, counter, pause, nút hành động, quick slot); Settings (icon hàng khi hữu ích, slider, toggle, close); Results (sao, ribbon kết quả, slot thưởng). Chỉ gồm component có ý nghĩa theo chức năng/brief. | Tư duy | Review ảnh: so element bắt buộc theo loại màn | Không có | A343, A464, B529, B532, B533, B534, B535, B536, B537, B538 |
| TK-025 | Mẫu vùng gợi ý (không phải template): màn danh sách = Header/Resource → Tabs/Filter → Grid/List → Detail → Action bar; popup = Header → nội dung/minh họa → Action; lớp phủ/trạng thái đặc biệt là vùng riêng (Spin Result, Matchmaking Overlay, Modal Backdrop…); No Ads có giải thích ads thưởng còn hay không + Restore Purchases; Ranking có My Rank cố định dưới; Tutorial có Spotlight/Callout/Gesture Hint/Step Progress. | Tư duy | — | — | B935, B937, B938, B939, B940, B941 |
| TK-026 | Không màn nào chỉ là panel + một nút + chữ: mỗi màn có layout chức năng và phần riêng có ý nghĩa; không giới hạn màn sau theo những gì demo đầu có; không bỏ phần riêng để tiết kiệm. Màn đơn giản có chủ ý (popup chung) vẫn đúng nếu ghi lý do trong review. | Quy tắc cứng | Review ảnh: đếm element riêng có ý nghĩa; màn đơn giản phải có rationale | Ngược: uikit:1433-1438 (PLAIN_SCREEN đẩy đổi label thành icon theo điểm cạnh) | A444, A481, A482, A484, A495, A620, B531, B553 |

### 1.3 Layout & phân cấp

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-027 | Phân cấp chú ý trước khi tạo hình: xác định điều gì phải thấy/hiểu trước, rồi phân bổ kích thước, tương phản, diện tích màu, khoảng trống, chi tiết theo thứ tự đó. Vì: "bạn phải biết phân cấp độ ưu tiên trong thiết kế". | Quy tắc cứng | Review ảnh: nheo mắt nhìn, thứ tự nổi khớp thứ tự ưu tiên đã ghi | — | C038, B146, E015 |
| TK-028 | Mỗi màn có MỘT hành động chính rõ nhất (lớn nhất, accent mạnh nhất); các lựa chọn khác là hành động phụ có cấp thể hiện thấp hơn. | Quy tắc cứng | Mã: đếm `button_primary` mỗi màn ≤ 1; Review ảnh: CTA nổi nhất | Không có (uikit:918-970 chỉ kiểm kind hợp lệ) | B440, B451, B405, A345 |
| TK-029 | Nền không được hòa vào nội dung chính: card/thẻ chính phải nổi rõ khỏi background (ví dụ thứ tự Home: nội dung chơi chính > nút chức năng > nền). | Quy tắc cứng | Review ảnh: ranh giới foreground/background rõ | — | E015, C060, C059 |
| TK-030 | Wireframe dùng control thật, chữ thật tiếng Anh: tiền tệ = pill + icon coin/gem; hành động chính = `button_primary`; tính năng phụ = `icon_button` có caption ngắn; thanh đáy = bar chứa tab với đúng một `selected`; tiến độ = progress có fill; art = image; badge ngắn ("3", "HOT"); không viết chữ luồng như "> shop". | Quy tắc cứng | Mã: lint layout (kind, đúng một tab selected, label không chứa ">") | Đúng một phần: uikit:918-970 (kiểm kind hợp lệ; không kiểm số selected/chữ luồng) | A062, A344, A345, A346, A347, A349, B403, B406 |
| TK-031 | Phân cấp chữ wireframe: một title lớn, label nhỏ trên section, giá trị in đậm, dòng phụ là text; ít cỡ chữ, nhất quán. | Quy tắc cứng | Mã: đếm số cỡ chữ và số title mỗi màn | Không có | A348 |
| TK-032 | Vùng bố cục đặt tên theo hướng màn: dọc Top/Middle/Bottom; ngang Top/Left/Right/Bottom; vùng người dùng để trống thì tự quyết. | Quy tắc cứng | Mã: group ∈ tập cho phép | Không có | A340, A341, A258 |
| TK-033 | Các option của cùng màn phải khác nhau thật sự và có ý nghĩa mỹ thuật, giữ cùng chức năng cốt lõi; nói một dòng khác thế nào. Khi người dùng chỉ cho đổi một biến số, các option chỉ khám phá biến số đó. | Tư duy | Review ảnh: so option cạnh nhau | — | A316, C203, D042 |
| TK-034 | Làm nhiều màn → ít chi tiết, tập trung tính năng cốt lõi, dùng pattern chung cho nhất quán; làm 1 màn → pass riêng về layout và chi tiết trước khi hiện. | Tư duy | — | — | A327, A328 |
| TK-035 | Mockup sau duyệt layout phải phát triển ngôn ngữ mỹ thuật (nút/card, icon, typography, bề mặt, ánh sáng); chỉ đổi màu trên khung wireframe là chưa đạt; không biến mọi khung/nhóm wireframe thành panel thật. Đánh giá độ hoàn thiện theo mục tiêu giai đoạn trước khi gọi là "mockup". | Quy tắc cứng | Review ảnh: mockup không "giống wireframe" | — | C205, C206, C207, E069 |
| TK-036 | Wireframe/demo được duyệt chỉ khóa đúng phạm vi đã duyệt (quan hệ/vùng/luồng khác hình học chính xác); placeholder/container không mặc nhiên là quyết định mỹ thuật. Mockup target/concept đã duyệt là chuẩn bố cục, không diễn giải lại chỉ để hợp asset dùng chung. Style anchor không ép màn sau dùng layout của màn đầu. | Quy tắc cứng | Review ảnh: phần bị khóa giữ nguyên, phần không khóa được cải thiện | — | A077, A078, A418, A437, A601, B379, B380, B420, B658, B659, B660, B763, C067, C068, D050 |
| TK-037 | Khi sửa tiếp một layout đã chọn: giữ phần đã chọn, chỉ chỉnh vùng được yêu cầu, ưu tiên sửa cục bộ và giữ layer không liên quan; không mở lại toàn bộ hướng. | Quy tắc cứng | Mã: diff ảnh ngoài vùng sửa ≈ 0 | — | C058, A445, A629, B764 |
| TK-038 | Popup: bố trí nội dung thật trước rồi mới định kích thước; mở rộng bằng body giãn được theo ngang/dọc, giữ góc, viền, scale chi tiết; vị trí tab/header/close ổn định giữa các state của cùng popup. Thiết kế component theo hành vi resize ngay từ đầu (size gốc, trục được giãn, góc/viền bảo vệ); không có vùng giãn an toàn thì làm biến thể theo size. | Quy tắc cứng | Mã: so tọa độ header/close giữa các state | Không có | A070, B129, B130, B132, B793, B801 |
| TK-039 | Thiếu chỗ thì xử lý bằng cấu trúc, khoảng cách, nội dung, body; KHÔNG thu nhỏ đồng loạt chữ, nút, icon, decor để lọt khung. Scale đồng tỷ lệ khi ghép vẫn được, cái bị cấm là dùng scale toàn UI thay cho thiết kế lại. | Quy tắc cứng | Mã: so cỡ chữ/nút với màn đã chốt; phát hiện scale toàn cụm | Không có | D072, D073 |
| TK-040 | Đo đúng đối tượng: thân panel/card khác foreground có decor/shadow trồi ra; ràng buộc kích thước đo trên thân. | Quy tắc cứng | Mã: measurement có body box tách foreground box | Không có | D074, D105 |
| TK-041 | Không kéo méo icon, chữ, CTA để đạt kích thước; đổi tỷ lệ CTA phải giữ silhouette, end-cap, chữ, padding hợp mẫu. | Quy tắc cứng | Mã: tỷ lệ khung asset trước/sau; text không scale lệch trục | Ngược: uikit:993-994 (`mode: stretch` cho kéo méo) | D077, D094, B315 |

### 1.4 Nhóm chức năng

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-042 | Nhóm hành động theo ý định và thời điểm sử dụng; nhóm đọc qua vị trí, khoảng cách, căn lề, tạo hình — KHÔNG cần panel bao chung ("cụm" không có nghĩa các nút luôn dính trong một nền). Panel chung vẫn dùng khi có lợi. | Tư duy | Review ảnh: nhóm đọc được không cần nền chung | — | B144, C039, C049, C051, E016 |
| TK-043 | Phân loại nút theo vai trò trên màn và ý định khi chạm, không theo tên hay hệ thống phía sau: cửa vào tính năng (Shop) khác offer/quyền lợi đang giới thiệu dù đều dẫn tới giao dịch; lối vào Shop có thể thuộc nhóm navigation; không tự xếp Spin/Skins/Reward vào IAP theo tên/hình. | Quy tắc cứng | Review ảnh | — | C040, C047, C048, B145 |
| TK-044 | Không sắp nút chỉ để lấp khoảng trống: xác định hành động chính, nhận diện game (logo), nhóm giao dịch, nhóm tiện ích rồi bố trí theo quan hệ, tần suất, ưu tiên; logo phải được tính cùng bố cục, không chèn thêm làm các vùng tranh diện tích. | Tư duy | Review ảnh | — | C041, C042 |
| TK-045 | Vị trí cụ thể (IAP trái / chức năng phải, Shop luôn ở nhóm mua, offer luôn một bên) KHÔNG phải template; vị trí quyết định bởi phân cấp, cách cầm máy, nội dung, brief. Lựa chọn cụ thể của một project (Play xanh, nền blue, thứ tự nút…) là ví dụ có ngữ cảnh: chuyển giao lý do, không chép đáp án. | Quy tắc cứng | Review ảnh | Ngược: `references/form_suggestions.json:179,187` (gợi ý cứng Offer Rail trái / Activity Rail phải) — xem Q4 | B416, C069, C070, C071 |
| TK-046 | Offer/quyền lợi đặc biệt (No Ads, nhận thưởng +coin, pack IAP nếu có) được thể hiện nổi/đẹp hơn cụm chức năng thường; chức năng thường (shop, spin, skins, rewards) gom một cụm thuận tay, style đơn giản. IAP và xem-ads-nhận-thưởng tách hay gộp cụm: xem Q3. | Tư duy | Review ảnh | — | E020, E018, C043, C046 |
| TK-047 | Tách player/profile khỏi nhóm chức năng và nhóm giao dịch; các cụm căn theo đường căn chung; khoảng cách trong cụm nhỏ hơn giữa cụm. | Quy tắc cứng | Mã: đo khoảng cách trong cụm < giữa cụm; mép cụm thẳng hàng | Không có (lg:55-73 có `equal_spacing` nhưng không được gọi) | E019, C054, C055 |
| TK-048 | Settings mặc định ở góc trên (trái hoặc phải, thường phải), cùng hàng thanh currency, tách khỏi nhóm giao dịch; áp cho cả ngang/dọc trừ yêu cầu riêng. Giữ mặc định có lý do nhưng "hầu hết" không thành "luôn luôn". (Phạm vi chung hay riêng: xem Q2.) | Quy tắc cứng | Mã: tọa độ Settings nằm vùng góc trên | Không có | C052, C053, E017 |
| TK-049 | Nút chức năng trên Home hay gặp dạng icon + tên + frame bên dưới; khu vực profile và pack IAP có cách thể hiện riêng. Là gợi ý, không bắt buộc. | Tư duy | — | — | E021 |
| TK-050 | Đặt item liên quan gần nhau; căn theo lưới chung với vài khoảng cách nhất quán; item cùng cấp (cùng component) cùng kích thước — lấy frame chuẩn làm mốc. | Quy tắc cứng | Mã: `equal_spacing` + so bbox các instance cùng component | Đúng một phần: lg:55-73 (equal_spacing), nhưng không script nào gọi | B441, B442, D087, E032 |
| TK-051 | Chừa khoảng thở thay vì lấp đầy; màn đông thì chuyển hành động phụ vào menu; giữ negative space có chủ ý. | Tư duy | Review ảnh | — | B446, B434 |

### 1.5 Lưới, lề, kích thước canvas

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-052 | Canvas thiết kế theo kích thước/hướng của Setup (không mặc định ngang); lề dự án 36 hoặc 40 px; lưới 4 px — kích thước, padding, khoảng cách lặp là bội 4; xét thêm safe area thiết bị; decor bleed và ảnh backdrop được vượt guide nội dung. | Quy tắc cứng | Mã: kích thước ảnh = setup; `ui_boxes` bội 4 và nằm trong vùng UI sau lề | Đúng: lg:21-22, 55-73 (nhưng không nằm trong pipeline); Ngược: uikit:1249-1250, 2125, 3663 (mặc định 1920×1080) | A253, A299, B167, B168, B169, B170 |
| TK-053 | Ràng buộc riêng của màn (vd lề thân popup do người dùng yêu cầu) ghi vào tiêu chí nghiệm thu màn đó; không tự thành lề mặc định; báo rõ nếu các ràng buộc không thể cùng thỏa. | Quy tắc cứng | Mã: checker đọc ràng buộc riêng từ brief | Không có | D076, D078 |
| TK-054 | Layout chỉ được xác nhận ở kích thước gốc; tỷ lệ màn khác phải kiểm riêng (anchor/control có thể lệch); component 9-slice đúng không chứng minh cả màn responsive. | Quy tắc cứng | Mã: render layout ở nhiều tỷ lệ | Không có | D083, B155 |
| TK-055 | Layout guide là công cụ tự đánh giá; điều chỉnh theo genre và reference của người dùng. Hình học PASS chỉ xác nhận ràng buộc hình học, không chứng minh đọc/chạm/ý định; bản sai yêu cầu vẫn bị loại dù PASS. Đo composite thực trước khi đưa review. | Quy tắc cứng | Review ảnh sau khi có số đo | — | B439, B185, D075, A072 |

### 1.6 Vùng chạm, tầm tay, kích thước hiển thị

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-056 | Điện thoại: hành động thường xuyên trong tầm ngón cái (góc dưới / cụm "thuận tay"), status ở trên, menu ít dùng xa ngón cái. | Tư duy | Review ảnh | — | B443, E020 |
| TK-057 | Vùng chạm tối thiểu khoảng 7% cạnh ngắn màn hình, tránh sát mép và notch. | Quy tắc cứng | Mã: cảnh báo tap target nhỏ, item sát mép | Đúng: uikit:1084-1107 (cảnh báo) | B445, B453 |
| TK-058 | Đánh giá chữ, icon, pattern, dấu hiệu tương tác ở kích thước hiển thị thực trên thiết bị đích; ảnh desktop đủ lớn không chứng minh đọc được; kiểm icon + tên + CTA cùng hàng ở kích thước dùng. Vì: "trên điện thoại chi tiết sẽ rất nhỏ". | Quy tắc cứng | Mã: render thu nhỏ về kích thước điện thoại để review | Không có | C167, C168, B153, E051 |
| TK-059 | Chữ ngắn, dễ đọc. | Tư duy | Review ảnh | — | B447 |
| TK-060 | Ảnh tĩnh không chứng minh hành vi touch/scroll/mua/runtime; duyệt hình chỉ kết luận phần hình. | Tư duy | — | — | B157, B813, C192, C199, D006 |

### 1.7 Quảng cáo (MREC/Banner) trong bố cục

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-061 | Quảng cáo là đầu vào bố cục: đặt vùng ad + ràng buộc người dùng TRƯỚC, rồi phân cấp/sắp nội dung trong phần còn lại; KHÔNG thiết kế xong rồi scale nhỏ cả UI để nhường chỗ (giữ tỷ lệ popup). | Quy tắc cứng | Mã: scale popup giữa bản có/không MREC = 1; `ui_bounds` tính trước khi đặt UI | Không có (lg tính `ui_bounds` nhưng không được gọi) | B178, D068, D071, E026, A072 |
| TK-062 | Setup bật MREC và Banner độc lập; mỗi màn chọn trong loại đã bật hoặc None, không tự kế thừa ô ad của màn trước; màn chưa chọn thì hỏi khi thu brief; setup cũ thiếu field = không có ads; mockup kế thừa lựa chọn ads và cạnh Banner của wireframe. | Quy tắc cứng | Mã: validate loại ad mỗi màn ⊆ loại đã bật | Không có | B172, B173, B174, B175, B176, D080 |
| TK-063 | Vị trí mặc định: ngang → MREC trái, UI phải; dọc → MREC trên, UI dưới; Banner ở đáy, đặt trên khi PO chọn. | Quy tắc cứng | Mã: layout_guides kiểm vị trí ad | Đúng: lg:55-73 (nhưng không được gọi) | B179, B180 |
| TK-064 | Kích thước ad theo cấu hình ads của dự án quy đổi sang canvas, theo hướng dẫn ad network (AdMob fixed: MREC 300×250 dp, Banner 320×50 dp; adaptive Banner có thể cao khác); ghi giả định quy đổi. | Quy tắc cứng | Mã: tính quy đổi dp → px canvas | Không có (brief không ghi `mrec_size`/`banner_size`, F 6.3) | B182 |
| TK-065 | Vùng ad tách biệt, cách control đủ xa theo policy (chống bấm nhầm); có cả MREC và Banner thì dành chỗ cùng lúc và kiểm khoảng cách tới nút và vùng scroll; Banner trong HUD là một thành phần cùng hàng, không đè UI. | Quy tắc cứng | Mã: bbox ad không giao bbox control, khoảng cách ≥ ngưỡng | Đúng một phần: lg (nhưng không được gọi) | B183, B184, E027 |
| TK-066 | Banner trong demo/preview là placeholder trắng mảnh; placeholder ads thuộc bước kiểm layout, không phải sprite game. | Quy tắc cứng | Mã: placeholder ad không có trong manifest sprite | — | B181, B189, B190 |

### 1.8 Tách UI style khỏi thế giới game

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-067 | Style đã chọn (vd Casual/Playful) là style của lớp UI/UX, KHÔNG phải của toàn môi trường; 2D/3D của thế giới/nhân vật/thumbnail gameplay đọc từ project và giữ nguyên. Sửa "quá 3D" không có nghĩa vẽ phẳng 2D mọi thứ; không khái quát thành "UI phải phẳng" hay "không dùng UI 3D". | Quy tắc cứng | Review ảnh: thumbnail/nhân vật giữ cách thể hiện của game | — | C072, C074, C075, C076, C245, E006 |
| TK-068 | Trước prompt tách ba lớp: (a) sự thật game/nhân vật/gameplay, (b) style lớp UI, (c) quyền thiết kế background; đổi nền không cho phép đổi game 3D→2D; reference UI không tự đổi cách biểu diễn 2D/3D. | Quy tắc cứng | Review ảnh | — | C073, C101, A412, B758 |
| TK-069 | UI phải đọc được trên cảnh và thuộc cùng thế giới: cân nhắc thể loại, khán giả, mood, màu cảnh; hợp style/chất liệu chưa đủ nếu UI chìm trên scene. | Quy tắc cứng | Mã: đo tương phản viền UI với nền cục bộ | Không có | A419, D091 |
| TK-070 | Sửa đúng nguyên nhân, đúng lớp bị góp ý: đọc phản hồi mới cùng brief gốc; phản hồi ngắn/cục bộ không xóa ràng buộc đã có và không thành quyết định cho cả màn/game. | Tư duy | Người dùng | — | C212, C213 |

### 1.9 Style tổng thể, style đặt tên, họ component

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-071 | Một tên style có nhiều cách thể hiện; diễn giải tên style thành đặc trưng nhìn thấy được: tỷ lệ, silhouette, contour ngoài vs nét trong, mảng sáng–tối, tách mặt/cạnh, mức chi tiết vật liệu, độ nổi, cách chữ/icon gắn nền. Không đánh giá khớp style chỉ theo tên hay vài hiệu ứng. | Tư duy | Review ảnh | — | A073, B074, C092, C097, B925 |
| TK-072 | Catalog art style (15 mục: Pixel, Voxel/Blocky, 3D Soft Clean, Low-poly/Flat, Casual/Playful/Bold Cartoon, Outmeta Dark, Chunky Fantasy, Soft Casual, Hand-painted/Cozy, Robot/Tech, Minimalism, Rustic Casual, Anime, Modern Minimal, Fantasy) và 17 game type là điểm xuất phát mô tả; dùng mô tả tiếng Anh trong prompt/style guide. Pixel/Anime là phong cách hình ảnh, Technology là chủ đề — phủ lên mọi thể loại. Hybrid casual = hypercasual + nâng cấp/sưu tầm/nhiệm vụ. | Tư duy | — | — | B069, B071, B072, B073, B076, B077, B078, B079, B080, B081, B082, B083, B084, B085, B086, B087, B088, B089, B090, B932, B933 |
| TK-073 | Style đặt tên theo project (vd SR01 = bản AS39 của Casual/Playful/Bold Cartoon) là MỘT ví dụ đã duyệt, không phải định nghĩa nhóm hay mặc định; cân nhắc cùng các treatment khác khi brief hợp. Khi chọn thì dùng ảnh chốt thật, không thiết kế từ trí nhớ/tên; khi người dùng nói rõ "theo phương án X" thì dùng lại không cần vòng chọn style, ghi đúng phần đổi; tham chiếu từng thuộc tính, không chép toàn màn. | Quy tắc cứng | Review ảnh; Mã: brief ghi tên phương án + hash ảnh chốt | — | A074, B075, B100, B909, B910, B911, B923, C125, C233, C243, C246, E014 |
| TK-074 | Giữ riêng ba lớp: tư duy dùng chung / đặc trưng của style đặt tên / nội dung riêng project (logo, nhân vật, màu chính xác, số thẻ, số tier, giá, dim, thứ tự nút). Số đo, màu, font, bố cục của một game không thành quy định cho game khác. | Quy tắc cứng | Review: không có hằng số project trong quy tắc chung | Ngược: uikit:43, 295-297 (reward 160×160 cứng); nu:81-87, 132-139 (màu kem, `chef_hat`, `cart`) | A075, B926, C244, C251, D001, B258 |
| TK-075 | Hướng visual: đưa 2–3 hướng khác biệt rõ, đề xuất một và giải thích vì sao hợp gameplay; giải thích phụ thuộc kỹ thuật (vd blur); dùng mô tả catalog + game tham khảo làm hạt giống tìm màn thật (Game UI Database, Behance…), lưu provenance reference. | Tư duy | Người dùng | — | B099, B101, B102, B103, B104, B108 |
| TK-076 | Thiết kế visual nguyên bản, không sao chép reference. Kit/third-party không license rõ: chỉ khớp hướng art chung; kit của người dùng hoặc có license: khớp sát; muốn copy y kit đã mua thì license quyết định. | Quy tắc cứng | Người dùng | — | B107, A021, A022, A023 |
| TK-077 | Style guide đầu tiên gồm: palette, chất liệu, góc, viền, ánh sáng, icon, typography, ràng buộc resize. | Quy tắc cứng | Mã: style_guide có đủ các mục | Không có | A440 |
| TK-078 | Độ hoàn thiện KHÔNG đến từ làm mọi thứ bóng, dày khối, nhiều bevel/outline/glow/shadow/decor; đến từ hình dáng, typography, icon nhất quán và phân cấp rõ; chọn độ nổi, độ mềm góc, border, ánh sáng như một hệ. Render quá đà + mọi thứ nổi dày + góc cứng → trông cũ (đánh giá cho case cụ thể, không phải luật "góc cứng luôn lỗi thời"). | Tư duy | Người dùng; Review ảnh | — | C077, C078, C079, E048 |
| TK-079 | Sau mỗi lần tăng chi tiết, kiểm lại tổng thể còn đúng style và phân cấp (chống sửa quá tay). | Tư duy | Review ảnh | — | C080 |
| TK-080 | Bố cục đạt và style đạt là hai trục độc lập ("bố cục ổn nhưng art style vẫn lệch"); duyệt layout tách duyệt style. | Tư duy | Người dùng | — | C093, B813 |
| TK-081 | Các màn (kể cả khác concept) dùng một họ component đọc như cùng bộ: cùng surface treatment cho control cùng cấp; component mới kế thừa cấu trúc (dáng, tỷ lệ, mặt/cạnh, ánh sáng) của họ rồi chỉ đổi symbol/màu theo vai trò (vd Close lấy cấu trúc nút Settings); được tạo component mới hoặc treatment nhẹ hơn nhưng trong ngôn ngữ đã duyệt; dùng lại phần riêng sang màn khác chỉ khi cùng chức năng. | Quy tắc cứng | Review ảnh: đặt component mới cạnh component chuẩn | — | B140, B150, B151, B450, C095, C147, A497, E038 |
| TK-082 | Thiết kế màn mới dùng palette, material, lettering, ngôn ngữ icon và master của các màn đã duyệt; anchor đầu tiên chi phối ngôn ngữ hình ảnh, nguồn đã chốt chi phối nhận diện component lặp. Sáng tạo nội dung/trình bày không được đổi ngôn ngữ tạo hình đã thống nhất. | Quy tắc cứng | Review ảnh | — | B653, A443, A388, C184, E055 |
| TK-083 | Kiểm style: đặt component tương đương cạnh component chuẩn ở cùng kích thước nhìn, cận chi tiết và thu nhỏ, bỏ ảnh hưởng theme; so một component trước rồi mới xem toàn màn; so tỷ lệ, nét ngoài/trong, sáng face/edge, xử lý icon, lettering theo vai trò. | Quy tắc cứng | Mã: script ghép cặp crop cùng kích thước để review | Không có (uikit compare chỉ so màu, F 5.3) | C094, B924, B810, A447 |
| TK-084 | Khi style lệch nhiều lần: mô tả lại/phân tích style đã chốt (cách làm icon, nút, stroke/shadow chữ, dùng màu) trước khi sửa tiếp; chẩn đoán khác biệt nguồn/cách làm thay vì gen tiếp. | Tư duy | Người dùng | — | E012, E013, C216 |
| TK-085 | Mức sáng tạo, ẩn dụ và bảng màu phải phục vụ vai trò màn, sự rõ ràng, so sánh và hệ style đã chọn. | Tư duy | Review ảnh | — | C098, B148 |
| TK-086 | Có UI kit sẵn: dùng kit trước và tối đa, mỗi slot chọn element hợp vai trò nhất; chỉ tạo mới khi không có element hợp (không vì "vẽ khớp hơn"); ép element không hợp còn tệ hơn tạo mới; kit thiếu phần riêng của màn thì tạo, không lấp bằng panel/nút generic; art mới phải đứng cạnh kit thành một bộ; dùng lại layer có sẵn khi phù hợp. | Tư duy | Review ảnh | — | A421, A449, A454, A457, A458, A459, A464, A398 |
| TK-087 | Không có kit: mỗi reference ghi rõ là layout hay art style (mặc định art style); mô tả màu/theme/UI style + mô tả catalog đưa vào style guide và mọi prompt; câu trả lời style đã điền thì ghi đè reference, để trống thì lấy từ reference; nói một dòng lấy gì từ đâu. Mô tả style mong muốn luôn dùng cùng resource được cung cấp. | Quy tắc cứng | Mã: brief có trường nguồn style | — | A469, A470, A472, A473, A214 |

### 1.10 Màu & palette

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-088 | Palette phải phân vai (nền, khung, giá trị, hành động, trạng thái) bằng diện tích, sắc độ, bão hòa, accent; thống nhất ≠ một hue cho mọi vai trò; ít màu ≠ nhuộm cả màn một màu; tone không được đơn điệu/tẻ nhạt. | Tư duy | Review ảnh | — | B147, C087, C088, E054 |
| TK-089 | Đồng bộ palette giữa các màn xét vai trò và diện tích các mảng màu lớn, không chỉ vài accent đúng hue; giữ tone màn đã chốt cho màn sau; chuẩn palette không phải lệnh nhuộm mọi vùng — accent/ngoại lệ có chủ đích được phép. | Quy tắc cứng | Mã: so histogram màu diện tích lớn với màn chuẩn | Không có | C089, C090, E054, B811 |
| TK-090 | Dành accent mạnh nhất cho hành động chính. | Quy tắc cứng | Review ảnh | — | B451 |
| TK-091 | Theo trọng lượng thị giác của tone: control sáng/trong mờ và panel tối nặng là hai quyết định khác nhau; trộn lẫn trông sai dù mọi màu đều trong palette. | Tư duy | Review ảnh | — | B452 |
| TK-092 | Chọn nguồn palette (thế giới game, một reference, hay ghép) và quyết định surface treatment (đặc, trong mờ, outline) vì palette một mình không đủ; xét màu và surface của UI reference có hợp game không; ghi nguồn + lý do. | Tư duy | Mã: style_guide có mục nguồn palette | — | A420, A422, A423 |
| TK-093 | Màu lấy từ palette của kit, nhóm theo tone; nền layout và chữ chỉ dùng màu palette; đã có sprite thì chỉ đổi palette khi đổi tone có chủ ý. | Quy tắc cứng | Mã: hex trong layout ∈ palette | Không có | A427, A428, B449 |

### 1.11 Chất liệu, độ dày, viền, shadow (thẩm mỹ)

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-094 | Chiều sâu diễn tả bằng màu face/edge liên quan nhau, contour và ánh sáng có chủ ý: màu cạnh/độ dày là sắc tối hơn cùng họ với mặt (vd mặt vàng → cạnh cam tối), không dùng công thức màu cứng nhắc; nhất quán = quan hệ có lý do giữa mặt sáng, cạnh, vùng khuất, hướng sáng — không phải mọi component cùng một màu cạnh. | Quy tắc cứng | Mã: lấy mẫu hue mặt và cạnh, kiểm cùng họ hue, cạnh tối hơn | Không có | B150, C081, C082, C083, E052 |
| TK-095 | Contour tối chỉ bao ngoài khối; mép tiếp giáp hai bề mặt của cùng một khối chuyển bằng mép sáng/cạnh, không kẻ đen (stroke từng lớp làm một khối đọc thành hai mảnh). Phân biệt contour ngoài, bevel/mép bo trong, đường ghép hai vật, shadow; đường tối bên trong vẫn hợp lý khi là rãnh/đường ráp có chủ đích. | Quy tắc cứng | Review ảnh: không có viền đen ở mép trong | — | C084, C085, C086, E053 |
| TK-096 | Viền đen dày hay một text effect duy nhất KHÔNG phải quy tắc style phổ quát; không thêm luật "viền đen cho tất cả". | Quy tắc cứng | Review ảnh | — | B152, C096 |
| TK-097 | Shadow/glow/FX khớp reference về màu, hướng, offset, độ đậm, mềm, spread, độ dài fade ở scale hiển thị cuối; không áp preset "subtle"/default; chất lượng cao KHÔNG đồng nghĩa bóng yếu hơn hay mờ hơn; spread và blur là hai tham số khác; không thay shadow bằng outline. | Quy tắc cứng | Review ảnh: so effect cạnh demo cùng kích thước | Không có | A090, B227, B311, B853, B854, B855, B856, B857, B861, C099, D099, B448 |
| TK-098 | Shadow dùng để tách UI khỏi nền khi UI chìm trên scene: giữ nhẹ và đúng hướng, nghiệm thu tương phản và phân cấp trên bản ghép thật; không thành effect mặc định cho mọi component. | Tư duy | Mã: đo tương phản viền UI với nền cục bộ | Không có | D091, D092 |
| TK-099 | Giữ volume, độ sâu bevel, độ rộng rim, highlight có hình, phản chiếu của reference; không thay nút có chiều sâu bằng gradient phẳng chung hay highlight ellipse cứng; bản "sạch hơn" nhưng khác form/look đã duyệt không đạt; cạnh mượt hơn được chào đón nếu giữ đúng form. | Quy tắc cứng | Review ảnh: so cận component với nguồn | — | A088, B710, B525, B578, B830, B831, B872 |

### 1.12 Reference & mức bám mẫu

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-100 | Mỗi reference phải có vai trò ghi rõ ngay từ brief và trước mọi lần revise: học thuộc tính/vùng nào (style: palette/shape/material/typography/icon; layout: phân cấp/nhóm/tương tác; function: control phải có), phần KHÔNG được học/thay, mức ràng buộc (tham khảo cảm giác / giữ cách tạo hình / dùng chính mẫu), thay đổi cho phép, nguồn thắng khi xung đột. Một ảnh có thể chỉ quyết định font mà không quyết định nền, điều hướng, nhân vật. | Quy tắc cứng | Mã: schema brief bắt buộc role/keep/change/priority cho TỪNG nguồn; lint báo ref không vai trò | Ngược: ask:676, ask:336 (gán `reference_role: function` cho cả màn, mất vai trò visual) | A076, A411, A414, B105, B756, C102, C103, C109, C113, C114, D040, E003 |
| TK-101 | Reference layout có thể khác reference style (mượn chéo được). | Tư duy | — | — | B106 |
| TK-102 | Reference gửi để học nền/pattern chỉ học nền/pattern — không định nghĩa lại button, icon, lettering; ref mới giải quyết nền không phải hướng style UI mới. Sau mỗi revise kiểm hồi quy các component không được yêu cầu đổi (so crop một component đại diện cùng kích thước) và vẫn review cả màn. | Quy tắc cứng | Mã: diff crop component đại diện trước/sau revise | Không có | B757, C104, C107, C111, E003 |
| TK-103 | Mức bám mặc định khi người dùng bảo "tham khảo / làm theo một chỉ định": chọn lọc và làm giống khoảng 80%, phần còn lại sáng tạo cho hợp content có sẵn và art style đã chốt. "80%" là kỳ vọng bám sát, KHÔNG phải điểm similarity/pixel, không cho phép bỏ yêu cầu cụ thể, không đặt chỉ số đo 80%. (Quan hệ với "y như reference": Q1.) | Tư duy | Người dùng | — | E004, C115, C116, B743 |
| TK-104 | Khi người dùng nói "y như / giống hệt reference" hoặc "dùng trực tiếp mẫu/thẻ/popup này": làm giống màu và thành phần UI (trừ chức năng game không có, xem TK-008); so phần giữ nguyên với nguồn — draft gen lại không tự là giống hệt; yêu cầu dùng trực tiếp thắng lựa chọn mặc định gen/reuse; câu "dán chính xác là tùy chọn" không được dùng để bỏ yêu cầu người dùng. | Quy tắc cứng | Mã: diff vùng giữ nguyên với reference; hash asset người dùng có trong composition | Không có | E005, E010, D044, C117, B740, B741 |
| TK-105 | Ngoại lệ dạng "chỉ đổi X" phải thành danh sách giữ/đổi cụ thể; chỉ đổi đúng thuộc tính người dùng nêu, không đổi toàn bộ visual language của kit; nhãn chung "tham chiếu chức năng" không làm mất hiệu lực ngoại lệ. | Quy tắc cứng | Mã: brief có keep/change per reference | Ngược: ask:676 | D041, D062 |
| TK-106 | Ảnh người dùng tự sửa/đính kèm khi revise chỉ định đúng thuộc tính người dùng nói, là nguồn chi phối phần đó cho lượt hiện tại — chưa phải duyệt thành phẩm, không thay mọi chuẩn cũ, không sao chép phần sai (vd frame bẹt) hay cả màn game tham chiếu; phân tích các thay đổi để rút bài học. | Quy tắc cứng | Người dùng | — | C119, D058, D059, E011, B667 |
| TK-107 | Nguồn có thẩm quyền theo thuộc tính: màn full đã duyệt/anchor = ngôn ngữ visual, palette, material, mức chi tiết; close-up component gốc = identity, hình dạng, chi tiết đặc trưng; layout duyệt/draft hiện tại = vị trí, nội dung, thay đổi được yêu cầu; screenshot = chức năng; brief/Setup người dùng gửi = đích thiết kế; runtime = thứ đang hiển thị; source code = nhánh/điều kiện. Xung đột thì ghi nguồn và hỏi đúng điểm, không tự coi source hay runtime luôn đúng. | Tư duy | — | — | B542, B753, B754, B755, D016, D017 |
| TK-108 | Nhiều bản đã duyệt: ghi rõ bản nào dùng cho UI, layout, nền/pattern, component, căn cứ và phần bị thay; không mặc định ảnh mới nhất, ảnh đầu tiên hay mọi ảnh đã duyệt là chuẩn cho mọi thuộc tính; draft mới hơn không tự thành master; giữ lịch sử. | Quy tắc cứng | Mã: handoff có trường role cho từng ảnh duyệt | Không có | C108, C121, C122, B665, B666, B746, B759, A441 |
| TK-109 | Viết bất biến cụ thể và thay đổi cho phép thay vì "same style" (vd avatar giữ mặt, tóc, áo, tỷ lệ đầu; được đổi vị trí, kích thước hiển thị); chỉ dùng reference liên quan, nêu rõ xung đột; giữ đặc trưng định danh của brief, không chỉ màu hay tên style. | Tư duy | Review ảnh | — | B547, B760, B761, C124 |
| TK-110 | Reference nhỏ (thumbnail) có thể có thẩm quyền thiết kế nhưng không suy ra kích thước/chi tiết native; giải quyết hoặc báo giới hạn, không lặng lẽ redesign. | Quy tắc cứng | Mã: so kích thước pixel ref với placement | Không có | B742, C112, C155 |
| TK-111 | Reference icon (vd block/bom/kiếm) chỉ dẫn cách thể hiện; không tự áp theme/phong cách của game trong ref (pixel art, Minecraft). | Tư duy | Review ảnh | — | C135 |
| TK-112 | Ưu tiên sinh bố cục mạch lạc từ reference cố định + bất biến tường minh hơn là ép ghép các crop/component lệch nhau; dán sprite chính xác là tùy chọn trừ khi người dùng yêu cầu. | Tư duy | Review ảnh | — | B138, B762, B661, A451, A452 |

### 1.13 Background (art direction) & bố cục cảnh

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-113 | Mọi màn có background; không bao giờ dùng màu phẳng placeholder. | Quy tắc cứng | Mã: layout có background là ảnh | Không có | A566 |
| TK-114 | Home: cảnh game rõ có cảnh vật/đạo cụ hợp game, nền UI-kit, hoặc backdrop đồ họa trừu tượng; vùng sau control yên tĩnh hơn. HUD: ảnh cảnh gameplay theo art style đặt dưới HUD. | Tư duy | Review ảnh | — | A567, A568, B551 |
| TK-115 | Graphic nền không mặc định là halftone dots hay sọc vector xiên; nền diễn giải từ chủ đề và vai trò hỗ trợ nội dung; pattern nhẹ để không tranh nội dung chính; xác định motif, mật độ, tương phản, khả năng lặp/chuyển động. | Quy tắc cứng | Review ảnh | — | C159, C160, C164, E049 |
| TK-116 | Thiết kế nền tính khả năng triển khai: gradient và motif là lớp độc lập; nếu dự định chuyển động (shader) thì tách lớp và tileable; ý tưởng kỹ thuật chỉ để đánh giá khả thi, không mở rộng nhiệm vụ sang làm shader. | Quy tắc cứng | Mã: pattern tileable (so mép đối diện), lớp riêng | Không có | C162, C163, E050 |
| TK-117 | Pattern/chi tiết nền phải đủ lớn để đọc trên điện thoại thật. | Quy tắc cứng | Mã: kích thước motif tối thiểu theo px ở độ phân giải đích | Không có | E051 |
| TK-118 | Nền/nhân vật dùng lại phải đánh giá theo mockup: khớp theme hay identity nhân vật là chưa đủ; framing, pose, crop, che khuất không khớp thì làm biến thể; 1–2 nền chung là điểm khởi đầu, không phải trần; mỗi màn/composition đánh giá riêng. | Tư duy | Review ảnh | — | A549, A550, A551, B016, B047, B423, B424, B425 |
| TK-119 | Scene composition cho toàn ảnh (không chỉ từng asset), kể cả layout giữ nguyên: tránh khoảng trống vô lý, tiếp tuyến vụng, giao cắt tình cờ, che chi tiết trọng tâm, asset đẹp riêng nhưng tổng thể rời rạc; chọn biến thể nền và nhân vật hợp nhau; trình bày mỗi mockup ở trạng thái tốt nhất. | Tư duy | Review ảnh | — | A545, A553, A624, B419, B432, B433 |
| TK-120 | Nhân vật/prop: không để vết cắt thân trơ ra giữa cảnh; bust/half-body cần khung portrait, crop ở mép viewport, hoặc vật che thật (quầy/panel); layout lộ thêm thân thì dùng artwork đủ giải phẫu; prop cảnh cần điểm tựa, phối cảnh, scale, ánh sáng, bóng tiếp xúc; minh họa UI/portrait trong khung/vật phép bay có treatment riêng, không ép tiếp đất. | Quy tắc cứng | Review ảnh: checklist vết cắt / điểm tựa / chồng lấp hợp lý | — | A579, A580, A634, B017, B426, B427, B430, B431, B436, B550 |
| TK-121 | Không thêm UI/prop tùy tiện hay dời/phóng panel chính chỉ để che vết cắt nếu lệch demo; ưu tiên asset phù hợp, kéo dài thân, thứ tự layer đúng; đổi layout chỉ khi giữ ý đồ hoặc người dùng cho phép, báo thay đổi đáng kể. | Quy tắc cứng | Review ảnh | — | B428, B429 |
| TK-122 | Kiểm board UI trên nền: subject bị che, ảnh rối sau label, vị trí horizon, negative space hữu ích; giữ subject thiết yếu ngoài vùng cutout/UI che. | Quy tắc cứng | Review ảnh trên board có UI overlay | — | B053, B063 |

### 1.14 Popup & dim (thiết kế)

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-123 | Mặc định popup: surface đặc (opaque) dễ đọc trên nền dim, KHÔNG blur; popup trong mờ nhiều nội dung + blur chỉ khi hữu ích, khả thi và thiết kế đã duyệt yêu cầu. | Quy tắc cứng | Mã: tham số blur = 0 trừ khi brief ghi | Ngược: uikit:3549-3551 (mặc định `--blur 14`) | B109, B110, B781, A575 |
| TK-124 | Dim mặc định cho MỌI popup: lớp phủ đen opacity 80% (cách hiểu đề xuất: độ sáng parent còn 20%, xem Q5), không blur ngầm; yêu cầu riêng của popup/brief thắng. Đây là preference của người dùng, không trình bày như chân lý UX; không tự retrofit project cũ. Giá trị dim truyền rõ và lưu cùng thiết lập effect của parent. | Quy tắc cứng | Mã: pixel backdrop = pixel parent gốc × 0.2 (overlay #000 α=0.8) | Ngược: uikit:3549-3551 (mặc định `--dim 0.45`) | A578, B777, B778, B779, B927, C174, C175, C177, E080 |
| TK-125 | Backdrop popup = đúng màn parent đã duyệt ở trạng thái trước popup (giữ cảnh, nhân vật, HUD), dim trực tiếp; KHÔNG gen/dựng lại parent để thêm hay sửa popup; cần bớt chi tiết thì chỉ xóa đúng vùng bị ảnh hưởng; backdrop chỉ được khác nguồn ở dim/blur/xóa dự định. Popup mới là foreground riêng, parent chỉ làm reference vị trí/style. | Quy tắc cứng | Mã: hash parent gốc; diff backdrop với parent×dim có mask vùng xóa | Ngược: uikit:1110-1137 (dựng lại nền từ layout bằng render_mockup) | A093, A546, A569, A570, A571, B033, B382, B735, B780, B783, B805, C173, E079 |
| TK-126 | Không cộng dồn dim/blur: luôn bắt đầu từ parent chưa dim, áp hiệu ứng đúng một lần. | Quy tắc cứng | Mã: input backdrop là ảnh approved gốc, chỉ một lớp dim | Không có | A572, B555, B784, C176 |
| TK-127 | Overlay dim có vai trò hạ ưu tiên parent để foreground đọc rõ; blur/dim chỉ dùng cho parent sau popup hoặc panel overlay — màn độc lập giữ độ sáng/nét bình thường. | Tư duy | Review ảnh | — | C179, A577, B552 |
| TK-128 | Popup cắt sạch khi đặt lên nền dim: không thừa mép/góc chữ nhật; alpha, bóng, đường cắt đúng trên composite thật (kiểm 4 góc, biên, bóng); giữ antialias và shadow có chủ đích, không làm sạch bằng cắt cụt bóng hay alpha nhị phân. | Quy tắc cứng | Mã: alpha 4 góc ngoài vùng bo = 0; kiểm trên parent thật | Không có | C170, C171, C172, E081, B812 |

### 1.15 Shop & màn thương mại

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-129 | Màn doanh thu IAP (Shop) được phép và đáng làm sáng tạo, đặc biệt hơn các màn khác; ý tưởng bắt từ thế giới, cơ chế, thuộc tính gameplay. Không thành luật "mọi shop phải độc đáo/themed". | Tư duy | Người dùng | — | E029, C181, C186 |
| TK-130 | Sáng tạo phải tiết chế theo UX: công năng và hiển thị rõ ràng, tường minh; ẩn dụ không áp đảo việc hiểu lựa chọn; so concept bằng khả năng đọc, thao tác, so sánh, giữ style — không chỉ độ ấn tượng; theme quá tối/"quá đặc biệt" dễ thành "trẻ con". | Tư duy | Người dùng | — | C182, C183, E030 |
| TK-131 | Hàng mua được phải giữ art item, số lượng và giá rõ; dùng icon/art khi giúp nhận diện và so sánh. | Quy tắc cứng | Review ảnh: mỗi card có art + số lượng + giá đọc được | — | B539, B534 |
| TK-132 | Giữ nhận diện từ cửa vào đến màn đích (lặp motif của nút vào), nhưng không buộc popup lặp toàn bộ màu/icon cửa vào. | Tư duy | Review ảnh | — | C187 |
| TK-133 | Bỏ biển tiêu đề tab/title lặp chỉ sau khi đánh giá cùng trạng thái tab đang chọn; không suy mọi tiêu đề tab đều thừa. | Tư duy | Review ảnh | — | C188, E059 |
| TK-134 | Họ tài nguyên có thứ tự (tier tiền tệ): một identity chuẩn qua mọi màn (coin khớp màn đã chốt, không lập bộ coin mới mỗi màn); tier diễn đạt tăng giá trị bằng lượng, độ đầy, chất lượng vật đựng (vd chồng coin → nhiều hơn → túi → vật đựng xịn hơn → xịn nhất); loại khác nhau (categorical, vd 5 loại trái cây) không gợi thứ tự; số tier và vật đựng theo nội dung, không cố định 5 cấp. Ghi master identity + trục tăng giá trị trước khi tạo, so cả dãy cùng kích thước (không bắt hiện hết trong một viewport). | Quy tắc cứng | Mã: sheet so cả dãy cùng kích thước; Review ảnh: thứ tự đọc được | Không có | B891, B902, B903, B904, C150, C152, C153, C154, E031, E055 |

### 1.16 List, scroll, mask

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-135 | Danh sách có thể tăng phải mô tả và kiểm cơ chế overflow/scroll/pagination; UI còn hợp lý khi số mục nhiều hơn số đang thấy (card lặp, nền độc lập, vùng cuộn giới hạn, dấu hiệu còn nội dung). Không ép mọi game dùng cuộn ngang. | Quy tắc cứng | Review ảnh: notes có cơ chế overflow | — | C022, C023, C025, E024 |
| TK-136 | Có scroll không bắt buộc vẽ thanh trượt; ưu tiên mask che một phần frame để gợi còn nội dung. Không cấm scrollbar tuyệt đối: màn cần định vị tiến độ cuộn có thể cần cách khác. | Quy tắc cứng | Mã: hàng cuối viewport bị cắt bởi mask | Không có | D101, D103, E025 |
| TK-137 | Giữ kích thước thật của item: phần nhìn ít hơn là do viewport mask, KHÔNG bóp/nén card hàng bị clip để hiện đủ; card cùng component đồng đều kích thước; khi brief cố định card bằng nhau/gap/hàng bị che thì dựng rect chuẩn + mask xác định trước khi xin artwork. | Quy tắc cứng | Mã: bbox card hàng cuối = card chuẩn trước khi clip; measurement liệt kê box từng item | Không có | B352, B353, D102, D104, D087 |
| TK-138 | Cue cuộn (card lộ mép) phải còn ở mọi tỷ lệ màn — vừa khít thì cue biến mất; viewport đầu có cue tiếp tục; ở cuối không để item quan trọng không xem đủ; review vị trí cuộn đầu/cuối và các tỷ lệ khung liên quan. | Quy tắc cứng | Mã: render đầu/cuối ở mỗi aspect, kiểm có card bị cắt ở mép và item cuối trọn | Không có | C063, C190, D106, B155 |
| TK-139 | Không thu nhỏ cả collection cho vừa một viewport nếu hại việc đọc/so sánh; cân đối với chi phí cuộn và giữ dấu hiệu còn nội dung. | Tư duy | Review ảnh | — | B154, C066 |
| TK-140 | Bỏ hướng dẫn/nút thừa khi affordance còn lại đủ rõ (vd mép thẻ khuất đủ báo cuộn ngang → bỏ chữ "Choose a mode" và mũi tên); phần tử không có tác dụng thì bỏ; nhãn/điều khiển phụ chỉ giữ khi giúp hiểu thao tác hơn dấu hiệu sẵn có. Không cấm tiêu đề/mũi tên trên mọi UI (project có thể giữ nút trái/phải). | Tư duy | Review ảnh | — | B156, C062, C064, E022, E023 |
| TK-141 | Chưa chắc hành vi cuộn/chọn thì thử một tương tác nhỏ thay vì chỉ gen thêm ảnh; prototype kiểm overflow không chứng minh style cuối, icon hay đủ chức năng. | Tư duy | — | — | C024, C199 |

### 1.17 Typography & chọn font theo vai trò

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-142 | Chọn font theo vai trò (branding, title, button, nav, body, số) và độ giống demo: phân tích family/style, cấu tạo glyph, width, weight, x-height, case, độ tròn, terminal, slant, spacing; so ứng viên bằng từ/glyph mẫu cùng kích thước, ban đầu không FX; tìm font local/được cung cấp trước. Giữ typography đã duyệt cẩn thận như artwork. | Tư duy | Review ảnh: so chữ mẫu cạnh demo | — | A082, A083, A084, A612, B282, B292, B293 |
| TK-143 | Font người dùng bắt buộc thì tôn trọng; nếu chỉ đưa một bộ font thì đánh giá file nào hợp vai trò, không lấy file đầu; dùng font kit khi hợp, không vì có sẵn hay xếp đầu. | Quy tắc cứng | Mã: binding font trỏ đúng file được chọn | — | A611, A613, B291 |
| TK-144 | Không mặc định Lilita One; không lặp một font cho các vai trò không liên quan; category theo genre chỉ là gợi ý tìm kiếm, không phải bằng chứng khớp. | Quy tắc cứng | Mã: cảnh báo khi mọi vai trò cùng một font / font = Lilita One không có lý do | Không có (uikit:905-911 rơi về font hệ thống) | A615, B294, B295 |
| TK-145 | Bộ font gọn theo vai trò (thường 1–3 family/weight) nhưng không có trần cứng nếu hại fidelity. | Tư duy | — | — | B299, B888 |
| TK-146 | Font thay thế gần giống không phải là xác định được font gốc; không suy font chính xác từ raster; báo thay thế trung thực và kiểm trên màn render. | Quy tắc cứng | Mã: notes ghi trạng thái gốc/thay thế | — | A614, B241, B297, C232 |
| TK-147 | Effect chữ theo vai trò: title/logo/badge (display) có thể có outline/shadow/relief mạnh mà nhãn thường không cần; không áp stroke/shadow cho toàn bộ chữ, cũng không cấm stroke. Đọc reference để phân biệt cast/drop shadow, stroke, bevel, extrusion, gloss, glow — shadow không phải outline; không bật stroke như cách sửa độ đọc phổ quát; thiết kế được cung cấp giữ treatment đọc gốc. | Quy tắc cứng | Review ảnh | — | C149, B310, B312, B400, B448 |
| TK-148 | Lettering trang trí (title, biển, logo, emblem có relief, chữ cong/extrude) ưu tiên artwork tiếng Anh trung thành kèm FX, không giản lược thành live text chỉ vì có chữ; label, mô tả, giá trị động, copy localize dùng text editable khi target hỗ trợ đúng appearance. Chọn font và chọn giao lettering dạng ảnh là hai quyết định riêng; không render label trùng lên lettering. | Quy tắc cứng | Mã: item có element lettering không kèm text trùng | — | A085, A509, A608, A609, B283, B284, B285, B286 |
| TK-149 | Căn chữ vào mặt chính (face) đo được của button/title/panel, loại padding trong suốt, shadow/glow ngoài, extrusion, đỉnh trang trí, icon; title có emblem nhô trên thì dùng dải dưới cho label; caption nav dùng dải dưới icon. | Quy tắc cứng | Mã: bbox glyph nằm trong bbox face đo được | — | A086, A610, B317, B318, B409 |
| TK-150 | Chỉnh quang học sau khi đặt hình học (cân hoa/thường, ascender, descender, baseline, line spacing, độ dài dịch, trang trí gần); baseline cong của nguồn giữ trong dải chính, không uốn label thường chỉ vì ảnh có chữ cong. | Tư duy | Review ảnh | — | B324, B325 |
| TK-151 | Localize sang tiếng Anh giữ nghĩa, phân cấp, tính chất thị giác; chỉnh cỡ chữ, spacing, xuống dòng theo độ dài bản dịch; không kéo giãn glyph, không chọn font lệch chỉ để lấp hộp, không thêm chữ/tính năng không có. | Quy tắc cứng | Review ảnh | — | B314, B315 |
| TK-152 | Chữ/số thay trên nền cũ phải sạch, không sót nét cũ hay chất lượng không đều. | Quy tắc cứng | Mã: OCR + so độ sắc vùng chữ số | Không có | B316, B812, C156 |

### 1.18 Icon & ý nghĩa hình thức

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-153 | Hình thức nút (màu, khung, symbol, vị trí, quy ước trong game) phải diễn đạt đúng hành động; review CTA theo hành động người chơi dự đoán, không chỉ độ nổi; đối chiếu CTA chính với nút ads/offer cùng bộ để tránh tín hiệu mâu thuẫn (vd Play vàng + ô tam giác dễ nhầm Watch Ads). | Quy tắc cứng | Review ảnh: đặt CTA cạnh nút ads/offer cùng màn | — | C126, C127, C128, E056, B811 |
| TK-154 | Nghĩa màu phụ thuộc hệ thống của game; không biến "xanh = an toàn, vàng = quảng cáo" thành luật. | Tư duy | — | — | C129 |
| TK-155 | Icon "đơn giản" = ít hình, ít chi tiết, dễ nhận ở kích thước nhỏ nhưng vẫn giữ ngôn ngữ mỹ thuật của bộ (màu, outline, khối vừa phải, nổi so với chữ) — không phải silhouette đơn sắc cùng màu chữ; không cấm icon flat/đơn sắc cho mọi UI. | Tư duy | Review ảnh | — | C133, C134, C137, E057 |
| TK-156 | Thêm icon khi giúp nhận diện/so sánh; không bắt buộc nếu thumbnail đã rõ; icon nếu có phải liên quan luật/đặc trưng (vd mode); không thêm icon cho mọi hàng hay badge cho mọi item chỉ để đủ catalog. Trước khi tạo: xác định hình cần diễn đạt, mức chi tiết, treatment, độ nổi so với chữ, kiểm cạnh tên dài và CTA. | Tư duy | Review ảnh | — | C132, C136, B539, B540 |
| TK-157 | Icon nhất quán trọng lượng thị giác, outline, ánh sáng; biến thể chỉ khác hướng (lật/xoay) dùng một icon gốc; nghĩa hoặc state khác nhau thì art riêng (on/off, lock/unlock, Back có thiết kế khác Next). | Quy tắc cứng | Review ảnh | — | B581, A504, A505, B897, B898 |
| TK-158 | Phân biệt icon nhận diện, badge trạng thái và ornament (decor) — ba loại có vai trò khác nhau khi cắt giảm. | Tư duy | — | — | C139 |

### 1.19 Trạng thái hiển thị

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-159 | Kiểm độc lập ba trục: selection, availability, action priority; phân biệt selected/unselected (tab, slot), toggle on/off, available/unavailable, locked bằng màu, stroke, icon hoặc treatment; chọn màu và vị trí theo hệ visual, thiết bị và hành động thực tế, không bê nguyên ví dụ. Tab đang chọn có thể khác màu tab không chọn. | Quy tắc cứng | Review ảnh: mỗi state nhận ra được khi đứng riêng | — | B162, B163, B164, B166, C091 |
| TK-160 | Locked phải rõ (padlock + chữ là chưa đủ nếu treatment tổng thể giống card mở): đánh giá tổng treatment trong họ component; giữ geometry ổn định khi đổi treatment; xám là ví dụ, không phải màu khóa bắt buộc. | Quy tắc cứng | Mã: card locked và card mở cùng bbox; Review ảnh: phân biệt được | Không có | D088, D089, E033 |
| TK-161 | Không sinh state disabled mặc định cho mọi nút; dùng sprite nút thường cho phản hồi nhấn; chỉ tạo state riêng khi cần art khác (vd nút khóa có ổ khóa). Trạng thái locked/unavailable/available mà người dùng yêu cầu trong demo vẫn thể hiện (vd unavailable chỉ cần nút xám). (Xác nhận cách hiểu: Q6.) | Quy tắc cứng | Mã: không có `_disabled` tự sinh khi brief không yêu cầu | Ngược: uikit:817-818, 828-830 (`states` luôn sinh `_disabled`, cả `_pressed` cho element không phải nút) | E099, E034, A524, A525, B455, B579, B906, B907 |
| TK-162 | Thể hiện thiếu điều kiện gọn: thiếu tài nguyên hiện bằng số màu cảnh báo (vd đỏ) thay vì dòng chữ "NEED…"; bỏ nút/dòng thừa. | Tư duy | Review ảnh | — | E034 |
| TK-163 | Badge trạng thái/khám phá (NEW, HOT…) gắn đúng đối tượng phải giữ qua mọi lượt sửa — giảm decor không đồng nghĩa bỏ badge; đưa badge + mapping item vào danh sách bất biến của lượt sửa, sau gen đối chiếu tồn tại, nội dung, đúng đối tượng, đọc được. Không tự gắn NEW/HOT cho mọi mục. | Quy tắc cứng | Mã: so danh sách bất biến với phần tử phát hiện trong layout/ảnh | Không có | C139, C140, C141, E058, B811 |

### 1.20 Decor & mức chi tiết

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-164 | Decor phải có lý do (hỗ trợ chủ đề, nhận diện, trạng thái); bỏ trang trí không thêm identity, ý nghĩa hay giá trị thị giác; không phải lúc nào cũng cần chèn decor — nhất là decor vô tri (sticker quả, lá, vệt trang trí); thay bằng icon có liên quan khi cần nhận diện. Đồ vật thuộc chủ đề trong artwork vẫn được. | Quy tắc cứng | Người dùng; Review ảnh: mỗi decor trả lời được "để làm gì" | — | B149, C142, C144, C145, E047, E059 |
| TK-165 | Số lượng decor/chi tiết không phải thước đo hoàn thiện; catalog, điểm richness, frame/ribbon không biến decor thành mục tiêu; không thêm ribbon/icon/trang trí chỉ để đạt điểm; phân biệt thiếu chi tiết so với nguồn (phải sửa) với tối giản có chủ đích; metric không xác lập phân cấp, ý nghĩa, chất lượng. | Quy tắc cứng | Mã: richness chỉ cảnh báo và phải kèm so demo duyệt | Ngược: uikit:1352-1355 ("add the parts and decoration…"), 1433-1438 | A080, A619, A622, B530, B531, C143, C146, C227 |
| TK-166 | Playful ≠ nhiều đồ trang trí hay trình bày trẻ con; cân bằng cá tính với phân cấp rõ. | Tư duy | Người dùng | — | C242, B922 |

### 1.21 Chữ UI tiếng Anh & copy

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-167 | Mọi chữ hiển thị trên wireframe, concept, mockup, prototype là tiếng Anh; dịch chữ mang từ brief/reference/layout cũ; kiểm ảnh render trước khi hiện, kể cả sau sửa. Screenshot gốc là bằng chứng lịch sử, giữ nguyên chữ gốc. | Quy tắc cứng | Mã: text layout không có dấu tiếng Việt; OCR + language-detect ảnh gen | Không có | A015, A054, A055, A056, A057, A432, A607, B215, B651 |
| TK-168 | Tên màn/title/label trong inventory, form, Figma dùng tiếng Anh; mô tả, chú thích, giải thích gameplay viết tiếng Việt và nằm ngoài UI game. | Quy tắc cứng | Mã: regex tên màn ASCII | Không có | A052, A053, A058, B070, B648, B649, B650, E097 |
| TK-169 | Ưu tiên minh họa, icon, con số khi chúng truyền đạt được: tiền tệ = icon + số dư; tiến độ = bar + giá trị (fill đặt trên track, hơi nhỏ hơn track); item thể hiện bằng art, không bằng chữ/mô tả dài; bỏ caption trùng, câu giải thích người chơi tự suy ra; giữ chữ khi người chơi cần để nhận diện item hay hiểu hành động. | Tư duy | Review ảnh | — | A581, B411, B412, B413, B417, B454, B546 |
| TK-170 | Giữ label tiếng Anh ngắn trên nút hành động chính (Play, Building…) kể cả khi có icon; giữ tên ngắn cho navigation (Shop, Home, Ranking), offer (Starter Pack), feature (Daily, Spin, Missions). | Quy tắc cứng | Review ảnh | — | B414, B415 |
| TK-171 | Trước khi đưa concept/mockup: mỗi tính năng bắt buộc còn nhận ra được, mỗi label bắt buộc đọc được; tránh label trùng, chú thích kiểu wireframe, watermark. | Quy tắc cứng | Review ảnh: đối chiếu danh sách tính năng/label bắt buộc | — | B418, B553 |

### 1.22 Tiêu chí review thiết kế

| ID | Quy tắc | Loại | Kiểm tra bằng | Mã cũ | Nguồn |
|---|---|---|---|---|---|
| TK-172 | Review theo chức năng, state, khả năng đọc và nguồn chuẩn; script/metric PASS (hình học, glyph, richness, compare) không chứng minh phân cấp, ý nghĩa, composition hay style; lời tự đánh giá của assistant không phải bằng chứng. | Tư duy | Review ảnh | — | A079, A530, A533, A617, A632, B327, B437, B806, C208 |
| TK-173 | Review trước khi giao chọn tiêu chí theo task (nghĩa CTA, icon, badge, state selected, palette theo diện tích, chữ/số, mép/alpha popup, vị trí cuộn); không chạy checklist dài cho mọi màn, không buộc gen thêm. | Quy tắc cứng | Review ảnh | — | C215, B811 |
| TK-174 | Màn làm trước (màn đại diện) chọn theo độ phủ các quyết định/rủi ro thiết kế khác nhau (vd Shop IAP cho offer/giá; In-game cho HUD/tầm nhìn), không theo thứ tự danh sách. | Tư duy | Người dùng | — | A378, A380, B114 |

---

## 2. Hồ sơ project (lựa chọn RIÊNG — không thành mặc định chung)

### 2.1 AS39 (và style đặt tên SR01)

| Mục | Lựa chọn riêng | Nguồn |
|---|---|---|
| Setup | Ngang 1920×1080, lề 40, MREC có / Banner không, 4 mode (viewport chỉ thấy 3). | C231, C026 |
| Home – ưu tiên | Mode chơi > nút chức năng > nền; nền và thẻ hòa nhau là lỗi. | C059, E015 |
| Home – bố cục bản cuối (abc.png người dùng sửa) | Profile trái, logo giữa, currencies + Settings phải; Shop/Spin/Skins/Rewards một cụm thuận tay; No Ads/+1000 cùng một góc, tạo hình nổi hơn; các cụm căn phải theo mép chung. | C046, C054, C057, E020 |
| Home – shortcut | Mỗi nút độc lập có icon/tên/frame riêng, khoảng cách tạo nhóm (ref Bag/Quests). | C050, E021 |
| Home – mode | Bỏ "Choose a mode" + hai mũi tên (mép thẻ khuất báo cuộn ngang); icon gameplay đơn giản có màu/outline đứng trước tên mỗi mode (yêu cầu trực tiếp, thắng nguyên tắc "không bắt buộc icon"); HOT trên Eat or Be Eaten, NEW trên Snake Obby; Play màu xanh (vàng + tam giác dễ nhầm Watch Ads). | C061, C126, C130, C131, C133, C138, E022, E056, E057, E058 |
| Home – decor | Bỏ sticker cam/quýt trên thẻ, bỏ hai lá cạnh SHOP. | C142, C145 |
| Background | Gradient xanh blue + pattern liên quan game, lặp đều, flat, nhạt; dự định chạy shader khi ghép Unity; pattern phải to hơn bản draft. | C161, C165, E050 |
| IAP | Game không có pack IAP — không thêm; giá $0.01 là giá prototype (prefab $9.99/$4.99, runtime từ PurchaseManager), không tự sửa giá. | C035, C044 |
| Shop – concept | Chọn ý tưởng quầy trái cây (giun ăn trái cây); đoàn xe ngầm bị chê tối/quá đặc biệt/trẻ con. | C185, E029 |
| Shop – cấu trúc | Tab Gold/Gems/VIP đặt ngoài popup như ref; thẻ trong popup theo cấu trúc ref nhưng giữ độ dày/nổi của style đã chốt; tab dùng cách làm nút Main Menu; Close = cấu trúc nút Settings đổi đỏ + X; title SHOP chữ trắng stroke/shadow đen; dùng trực tiếp thẻ demo người dùng; bỏ biển GOLD; icon cạnh title thay decor. | C148, C180, E037, E038, E059 |
| Shop – viewport | 4 thẻ trọn + mép thẻ tiếp bên phải (thay 5 thẻ vừa hàng). | C189 |
| Shop – Gold v6 (đã chốt demo) | Mái san hô–kem trên thân trắng–xanh; tab Gold vàng/cam khác Gems/VIP trắng/tím; hai ảnh Start/End. Gems/VIP chưa duyệt. | C091, C191, C192, B915, B916, B928 |
| Tier coin | Hai gói đầu coin không vật đựng → gói 3 túi thường → vật đựng tốt hơn → cuối xịn nhất/nhiều coin nhất; coin dập sao theo Main Menu. | C151, C193, E031 |
| Main Menu chuẩn | Bản 2 (Main_Menu_Approved_02.png) là chuẩn UI; bản 1 sai vì học cả UI từ ref chỉ dành cho nền. | C123, C236 |
| SR01 – hình khối | Silhouette tròn, phóng đại, chắc; contour ngoài tối rõ, nét trong tiết chế (chuyển giao phân cấp nét, không phải viền đen mọi chi tiết). | B917, C237 |
| SR01 – độ nổi | Mặt lớn sạch; cạnh dưới/bên khác màu tạo dày; highlight có hình ở mép; không thay bằng gradient/bóng mềm chung. | B918, C238 |
| SR01 – màu | Tươi, tương phản cao; nền xanh, mặt sáng làm khoảng nghỉ; vàng/cam/tím/đỏ/xanh lá phân vai (chuyển giao diện tích/vai trò, hue đổi theo brief). | B919, C239 |
| SR01 – icon/component | Minh họa nhiều màu có khối; nút chức năng có icon nhô qua mặt, nhãn ở dải dưới (không buộc mọi control nhô). | B920, C240 |
| SR01 – typography | Chữ tròn đậm; nhãn navy trên mặt sáng/vàng; title/logo/badge contour/shadow mạnh hơn. | B921, C241 |
| SR01 – mood | Thân thiện, vui, khối mạnh, nhận diện nhanh; không cần thêm trang trí hay trẻ con. | B922, C242 |
| SR01 – nguồn & phạm vi | 3 ảnh chốt Main Menu v2 + Coin Shop Gold Start/End (có SHA-256); Main Menu chi phối ngôn ngữ component/palette/icon/typography, hình gameplay chỉ là ngữ cảnh; Coin Shop = bố cục khác cùng họ. Nội dung riêng AS39 (giun, logo, avatar, coin dập sao, quầy trái cây, bảng màu chính xác, 4 thẻ, 5 tier, giá, dim, thứ tự mode/nút) không phải bất biến của style. Mô tả nhóm từ ảnh người dùng (Subway Surfers/Brawl Stars) chưa khảo sát. | B912, B913, B914, B926, B929, B930, C234, C235, C236, C244 |
| Lời người dùng xuất phát ở AS39 nhưng là CHUNG | 80% bám chỉ định, dim 80%, Settings góc trên, nhóm theo ý định, decor có nghĩa (đã đưa vào mục 1). | C115, C174, C052, E123 |

### 2.2 AS94

| Mục | Lựa chọn riêng | Nguồn |
|---|---|---|
| Setup | Dọc 1080×1920, lề 40, có MREC + Banner, cho chỉnh bố cục khi mockup; PlayerSettings 540×960 bị bỏ qua, thiết kế theo Setup. | D018 |
| Style | Ban đầu Soft Casual, sáng, pastel tươi vừa phải, render mềm, ánh sáng nhẹ; ref cho cách render/button/popup/font. Họ popup đã chốt: kem, viền xanh, cụm dụng cụ cọ rửa cyan/mint trên title. Pause là style anchor. | D050, D084, D085, D086 |
| Pause (chốt) | Có MREC: thân popup 912 px, cách hai bên 84 px (canvas 1080), giữ tỷ lệ popup; hạ cụm dụng cụ cọ rửa xuống; decor không che chữ PAUSE. MREC 900×750 px canvas (giả định 3 px/dp), gap popup–MREC 50 px — chưa phải placement SDK đã test. | D069, D079, D081, E045 |
| Settings (chốt) | Chỉ Music/Sound/Close/Continue theo screenshot (không mang Support/Haptics/Home/Resume từ Pause); "hai hàng thoáng"; lề 84 px do assistant kế thừa từ Pause rồi được chốt. Lần đầu người dùng chọn tạo background mới. | D051, D078, D082, D116 |
| Album (chốt, concept4) | "Tham khảo cách làm frame và sắp xếp, popup vẫn dùng popup đã chốt"; 6 thẻ đầu của 26, 2 cột × 3 hàng; state completed/replay50, playable, locked; dải tên riêng; không quảng cáo; frame cùng kích thước theo hai frame đầu; locked đổi frame sang xám; mask che hàng cuối thay scrollbar. | D052, D080, D087, D088, D101, D111, E025, E032, E033 |
| Reception (chốt) | "Giữ nguyên bg và nhân vật, chỉ thay UI theo reference"; Banner đáy; shadow blur nhẹ đổ thẳng xuống 90° để UI nổi; ACCEPT lớn, tỷ lệ tương đương nút PLAY ảnh đính kèm; logo lớn hơn, đặt giữa bảng trắng, không cần vừa khít; bubble lời thoại dời để không che logo (assistant chọn, người dùng duyệt kết quả). | D054, D080, D090, D093, D096, D097, D098, E046 |
| No Ads (chốt, 2 state) | Giữ popup đã chốt nhưng bản đặc biệt: frame gradient vàng–đỏ, dụng cụ trên title bản xịn hơn, icon No Ads nổi bật; parent = Reception đã chốt dim; không ads. State Available: description phù hợp, nút vàng, giá demo $0.12, copy "Remove ads for a smoother experience." (assistant đề xuất, chốt cùng ảnh). | D061, D063, D064, D065, D080, D115, E072 |
| Ghi chú | Màu xám khóa, shadow 90°, gradient vàng–đỏ người dùng nói cho màn cụ thể — chưa rõ áp toàn kit (Q10). | D088, D090, D061 |

### 2.3 AS98

| Mục | Lựa chọn riêng | Nguồn |
|---|---|---|
| Shop | Người dùng yêu cầu "y như ảnh reference" (màu sắc, thành phần UI); Shop là fullscreen, không phải popup. | E005, E036 |
| HUD | Nhân vật và map là phần chính; banner ad cùng hàng HUD, không đè UI; frame nền trong suốt opacity 80% (bản cuối, thay 65%); tách currencies và cụm chức năng; nhãn dưới icon, Settings không nhãn; lề 2 bên 40 px; Map 2 bằng hình, Settings tách, đặt trên Guns; Guns/Map cùng cấu trúc, cùng độ dài; bỏ phần tử không tác dụng. | E023, E027, E041, E063 |
| Guns | Preview súng to, lược thông tin thừa; thêm chút nền pixel như ref (chỉ nền, không nhân vật/chữ); Back góc trên trái thay X; thiếu tài nguyên = số đỏ; unavailable chỉ nút xám; lock icon vuông cạnh tên; preview khác biệt rõ với slot, ảnh nằm trong mask của frame, không blur thay mask. | E033, E034, E035, E039, E044 |
| Level Complete | ×1 căn ngang theo tâm cụm bánh răng + ×2, mũi tên căn cùng. | E042 |
| Defeat | Bỏ nền dưới dòng Coin Earned; phần thưởng trong frame chứa; nút ×4 vàng (giống Continue cũ), Continue xanh blue. Bản "chính xác" 04/12 thay bản chốt 03/12. | E043 |
| No Ads | Làm theo ảnh mẫu ở dạng pixel; No Ads Offer gradient vàng–tím, bỏ vệt sáng góc. | E065, E066 |
| Icon | Đổi màu icon (Gun, Map + 3 icon) phải ra icon mới thật, không dùng lại y hệt. | E064 |
| Font | Tự chọn font pixel gần giống trong máy. | E111 |
| Luồng màn | Bài học "thiếu màn thắng" phát sinh ở AS98. | E008 |

### 2.4 AS89

| Mục | Lựa chọn riêng | Nguồn |
|---|---|---|
| Mode selection | Thẻ trượt ngang (carousel), vuốt + nút trái/phải, PLAY vào mode đang chọn, quay vòng Punch → Blade → Weapons; dim hai thẻ bên (khác AS39 bỏ mũi tên — lựa chọn riêng từng project). | E040 |
| Font | Dùng font người dùng cung cấp thay toàn bộ; title + chữ trên button Extra Bold, nội dung thường Bold (bản cuối). | E061 |
| Màu nền | Không đổi màu nền; dùng màu nền có sẵn trong game. | E062 |

### 2.5 BlockWar (chưa map mã AS — Q12)

| Mục | Lựa chọn riêng | Nguồn |
|---|---|---|
| Màn đại diện | Shop IAP để test offer hấp dẫn, item rõ, giá, nút mua; In-game để test tầm nhìn thế giới, HUD tương tác thường xuyên. | B115, B116 |
| HUD | Progression quanh avatar, giữ tên + level, cân nhắc thu gọn nav phụ nhưng vẫn truy cập rõ. | B123 |
| Entry mode | Duel/Chaos/Defense chung cấu trúc full-screen: title, stage, luật ngắn, rank/điểm, điều kiện vào, nút Enter Match; minh họa: Duel 2 fighter, Chaos 3 người + ghi số người bằng chữ, Defense nhấn bảo vệ Core. | B125, B126 |
| Style | Dùng Pixel/Voxel có chọn lọc (font bitmap, bậc thang, checker, tia lửa) kết hợp bề mặt nội dung mềm, đơn giản hơn. | B141 |
| Workshop state | Xanh lá = selected + Place hợp lệ; xanh dương = slot thay thế đã mở/Edit phụ; xám + khóa = slot khóa; Build xám = disabled; nút x2 thưởng vàng bên phải. | B165 |

### 2.6 Khác

| Project | Lựa chọn riêng | Nguồn |
|---|---|---|
| Bakery (reference tiệm bánh) | Bộ font Lobster Two / Baloo 2 / Nunito — chỉ là ví dụ cho reference này. | B300 |
| AS92 | Có các mode và 7 nhóm màn — không phải dự án nào cũng vậy. | B641 |

---

## 3. Cần người dùng quyết định

| # | Vấn đề | Phương án | Khuyến nghị (lý do) | Nguồn |
|---|---|---|---|---|
| Q1 | Mức bám reference: quy tắc "~80% + sáng tạo" (01/12, AS39) vs "y như ảnh reference" (02/12, AS98). | (a) 80% là mặc định khi người dùng nói "tham khảo/làm theo"; "y như/giống hệt/dùng trực tiếp" là chỉ định rõ → làm giống màu + thành phần (trừ chức năng không có). (b) Bỏ 80%, luôn bám sát. (c) Luôn hỏi mức bám. | (a) — khớp cả hai lời gốc, không mâu thuẫn; đã viết thành TK-103 + TK-104. Cần người dùng xác nhận các cụm từ kích hoạt "y như". | E004, E005, C115, C116, B743, D044 |
| Q2 | Settings góc trên (thường phải) là mặc định CHUNG hay riêng AS39? Người dùng nói "hầu hết… trừ yêu cầu đặc biệt"; note AS39 (md:122, 610) lại xếp vào ví dụ AS39. | (a) Mặc định chung có ngoại lệ. (b) Chỉ ví dụ AS39. | (a) — lời người dùng ưu tiên hơn phân loại của assistant; giữ chữ "hầu hết", không "luôn luôn" (TK-048). | C052, C053, C071, C251, E017 |
| Q3 | IAP và xem-ads-nhận-thưởng: tách cụm hay gộp? Lời 30/11 14:36 "gần nhau nhưng tách nhóm"; bản cuối AS39 (abc.png) gộp No Ads (IAP) và +1000 (ads) vào một góc. | (a) Nguyên tắc chung: nhóm "offer/quyền lợi" (IAP + rewarded) tách khỏi "chức năng thường"; trong nhóm offer gộp hay tách tùy project. (b) Luôn tách IAP với ads. (c) Luôn gộp. | (a) — bản cuối của người dùng (ưu tiên) gộp, còn lời trước là ví dụ; ý bền vững là offer khác chức năng thường (TK-046). | C043, C045, C046, E018, E020 |
| Q4 | `form_suggestions.json` gợi ý cứng Home: Offer Rail cột TRÁI / Activity Rail cột PHẢI, trái với mockup.md "không ngầm định IAP trái/feature phải" và R03 đã chốt. | (a) Sửa gợi ý thành mô tả vùng không gán cạnh ("Offer rail – một bên/ góc theo phân cấp"). (b) Giữ như gợi ý mềm có ghi chú. (c) Bỏ vùng này khỏi gợi ý. | (a) — R03 đã chốt (C069), gợi ý cứng dễ thành template ngầm. | B416, B936, C069, C070 |
| Q5 | Dim 0.8 nghĩa là gì; và mặc định helper. README "phủ đen 80%" vs `--dim 0.8` không rõ là độ mờ lớp đen hay độ sáng còn lại; helper mặc định `--dim 0.45 --blur 14`. | (a) Lớp đen #000 opacity 0.8 → parent còn 20% độ sáng; mặc định mới của helper = 0.8, blur 0. (b) Parent còn 80% độ sáng. | (a) — lời gốc "nền dim tối… 80% đen opacity"; C174 đo "gốc × 0.2"; đổi default để không phải nhớ truyền tham số (TK-123, TK-124). | A578, B777, C174, C178, E080; F uikit:3549-3551 |
| Q6 | "Không tạo trạng thái disabled" vs locked/unavailable xám vẫn có. | (a) Cấm sinh sprite/state disabled mặc định cho mọi nút; state có chủ đích mà người dùng yêu cầu trong demo (locked, unavailable, available) vẫn làm. (b) Cấm mọi trạng thái xám. | (a) — bằng chứng: người dùng tự yêu cầu frame locked xám (b[0]) và chấp nhận nút xám unavailable (m[221]) (TK-161). | E099, E034, E033, D088; F uikit:828-830 |
| Q7 | Blur popup: prompts.md "Use blur and dimming only on the parent behind a popup" nghe như có blur mặc định, trái với dim 0.8 không blur và popup opaque mặc định. | (a) Không blur mặc định; blur chỉ khi thiết kế duyệt yêu cầu. (b) Blur nhẹ mặc định. | (a) — khớp lời người dùng và reuse.md (TK-123). | B552, B109, B777, B781 |
| Q8 | Fullscreen dùng nút Back góc trên trái thay X ở góc — chung cho mọi fullscreen hay riêng AS98? | (a) Mặc định chung cho màn fullscreen con (popup vẫn dùng Close). (b) Riêng AS98. | (a) nhưng dưới dạng mặc định mềm — là quy ước phổ biến; cần người dùng xác nhận. | E035 |
| Q9 | Biểu hiện locked/thiếu tài nguyên: frame xám, lock icon vuông, số đỏ thay "NEED…" — nguyên tắc chung hay riêng AS94/AS98? | (a) Chung ở mức nguyên tắc (locked phải rõ; thiếu tài nguyên hiện gọn bằng tín hiệu màu), chi tiết (xám, vuông, đỏ) là ví dụ. (b) Chung cả chi tiết. | (a) — người dùng nói cho màn cụ thể; đã viết TK-160, TK-162. | D088, D089, E033, E034 |
| Q10 | Shadow blur 90° (Reception), gradient vàng–đỏ (No Ads AS94), vàng–tím (No Ads AS98) — áp toàn kit của project đó hay chỉ màn đó? | (a) Chỉ màn đó, muốn dùng rộng thì hỏi. (b) Áp cho cả kit project. | (a) — tránh lan quyết định cục bộ (TK-070). | D090, D092, D061, E066 |
| Q11 | "Sau này ưu tiên mask thay scrollbar" — mặc định chung cho mọi project? | (a) Mặc định chung, ngoại lệ khi màn cần định vị tiến độ cuộn. (b) Riêng AS94. | (a) — lời người dùng có chữ "sau này" (TK-136). | D101, D103, E025 |
| Q12 | "BlockWar" (nhiều quy tắc HUD/Workshop/entry) và "bakery reference" không map sang mã AS. | Người dùng cho biết mã project. | Cần để xếp hồ sơ project đúng chỗ. | B115, B125, B165, B300 |
| Q13 | Ba bản mô tả style/game type (Google Sheet ART STYLE, catalog.md, form_suggestions.json) lệch câu chữ — bản nào có thẩm quyền? | (a) Google Sheet là nguồn; catalog.md và form_suggestions sinh ra từ đó. (b) catalog.md là nguồn. | (a) — Sheet là gốc của team, tránh trôi nội dung. | A236, B069, B931, B932, B933 |
| Q14 | Vùng chạm "khoảng 7% cạnh ngắn" — ngưỡng cứng hay cảnh báo? | (a) Cảnh báo + review ảnh (như mã cũ). (b) Chặn. | (a) — người dùng chưa nêu; tài liệu dùng chữ "about". | B445, B453 |
| Q15 | Mỗi màn có MỘT hành động chính — với màn có hai lựa chọn ngang hàng (vd ×1/×2 thưởng, ×4 vs Continue) thì sao? | (a) Vẫn một CTA chính nổi nhất, lựa chọn còn lại là phụ (vd ×4 vàng chính, Continue blue phụ). (b) Cho phép hai CTA ngang cấp khi là lựa chọn kép. | (a) — khớp Defeat AS98 (×4 vàng nổi hơn) và mockup.md. | B440, E042, E043 |

---

## 4. Đã loại (bị thay, sai, lỗi thời, hoặc chỉ là số đo/giả thuyết)

| Nội dung bị loại | Lý do | Nguồn |
|---|---|---|
| Component dùng lại phải cắt-dán y hệt, không gen lại. | Bị thay: người dùng (30/11) nói cắt-dán rất xấu, vẫn gen lại nhưng không được nát; chỉ áp trong Mockup (Export vẫn ghép sprite chuẩn — thuộc Sản xuất). Đã giữ ý thiết kế ở TK-112. | E075 → E076, E077 |
| AS39 bản đầu: Shop/No Ads cùng cấp dưới currencies căn phải; +1000/Rewards cụm riêng; "IAP gần nhưng tách cụm ads" như vị trí cụ thể. | Bị thay bởi bản cuối abc.png (C046). Nguyên tắc chung còn mở ở Q3. | C043, C045, E018 |
| AS39: Player đặt cạnh logo. | Bị thay bởi profile trái, logo giữa, currency/Settings phải. | C056 → C057 |
| Cách hiểu "cụm = panel dính nhau". | Người dùng bác; nhóm là quan hệ chức năng và khu vực. | C049, E016 |
| Prompt sửa "EVERYTHING FLAT 2D" sau phản hồi "quá 3D". | Người dùng bác; bản cuối tách hai trục UI cách điệu / thế giới giữ 3D (TK-067). | C075 |
| Icon mode silhouette đơn sắc cùng màu chữ. | Bị thay bởi icon màu có outline/khối (TK-155). | C133, E057 |
| AS39 Shop palette v2 (toàn xanh lá), v4 (be/kem lệch chuẩn), v5 (5 thẻ vừa hàng). | Draft lịch sử, bị thay bởi Gold v6 và 4 thẻ + mép thẻ tiếp. | C087, C089, C189, C191 |
| AS39 Main Menu bản 1. | Sai vì học cả UI từ ref chỉ dành cho nền; bản 2 là chuẩn. | C123 |
| AS94 Settings "giống hệt popup mẫu, chỉ đổi dụng cụ trên title" (brief đầu). | Scope chuyển sang Pause; Settings làm lại riêng với anchor Pause. | D043 → D051 |
| AS94 giữ HAPTICS/SUPPORT/Home/Resume theo ảnh "giống hệt". | Bị thay: bỏ Support vì game không có (TK-008). | D045 → D046 |
| AS94 draft thu nhỏ toàn popup vào 664 px khi có MREC. | Người dùng bác; thay bằng thân 912 px/lề 84 px (TK-039, TK-061). | D070 → D069 |
| "Visual premium không thêm giá" dạng tuyệt đối. | Bị thay: người dùng yêu cầu state Available có giá demo $0.12 → giữ dạng "chỉ khi người dùng yêu cầu" (TK-009). | D060 → D064 |
| AS98 Level Complete "×1 căn giữa" (yêu cầu đầu). | Bị thay bởi căn theo tâm cụm bánh răng + ×2. | E042 |
| AS98 HUD opacity 65%. | Bị thay bởi 80%. | E063 |
| AS89 font: chỉ title Extra Bold, description Bold (câu đầu). | Bị thay: title + chữ button Extra Bold. | E061 |
| AS98 Defeat bản chốt 03/12. | Người dùng thay bằng "bản chính xác" 04/12. | E043 |
| Hệ số phóng pattern 1,4×. | Chỉ là đề xuất assistant, không phải thông số. | C166 |
| Giá trị stroke chữ 2 px / 1–2 px. | Assistant đề xuất, không suy được từ raster. | C100 |
| Tỷ lệ ACCEPT 2.6:1 (dự tính) / ~2.98:1 (thực tế). | Người dùng duyệt theo hình, không có con số chuẩn. | D095 |
| `card_guide` 384×376, `mask_bottom_native=1410`. | Hình học mục tiêu do assistant đặt cho một lần gen, không phải quy tắc. | D110 |
| "Toàn thẻ nhận chạm và kéo ngang". | Đề xuất assistant chưa thực thi/kiểm chứng. | C065 |
| Màu/vị trí badge NEW/HOT cụ thể ở AS39. | Phương án assistant; chỉ giữ nguyên tắc giữ badge (TK-163). | C141 |
| Giữ logo/lời thoại khi người dùng nói "chỉ đổi UI" (AS94). | Quyết định assistant, không mở rộng thành luật; mơ hồ logo là UI hay bg. | D057 |
| Câu prompts.md ngụ ý blur mặc định cho parent popup. | Trái lời người dùng (dim 0.8, không blur ngầm) — chờ Q7, đề xuất loại. | B552 (một phần) |
| Helper `backdrop --dim` mặc định 0.45 (giữ default CLI, truyền 0.8 qua tham số). | Là cách vá triển khai, không phải quy tắc thiết kế; đề xuất đổi default (Q5). | C178 |
| Gợi ý cứng Offer Rail trái / Activity Rail phải. | Trái R03 đã chốt — chờ Q4, đề xuất sửa. | B936 |

---

## 5. Độ phủ (ID thô đã đưa vào file này)

- **A** (143 ID): A015, A021–A023, A052–A058, A062, A064, A070–A080, A082–A086, A088, A090, A093, A214, A236, A253, A258, A296, A299, A301, A316, A327–A328, A340–A341, A343–A349, A370, A378, A380, A383, A388, A394, A396, A398, A411–A412, A414, A418–A423, A427–A428, A430, A432, A437, A440–A441, A443–A445, A447, A449, A451–A452, A454, A457–A459, A464, A469–A470, A472–A473, A481–A482, A484, A495, A497, A504–A505, A509, A524–A525, A530, A533, A545–A546, A549–A551, A553, A566–A572, A575, A577–A581, A599–A602, A607–A615, A617, A619–A620, A622, A624, A629, A632, A634
- **B** (324 ID): B016–B017, B033, B047, B053, B063, B069–B092, B094–B095, B098–B111, B114–B116, B118–B119, B121–B138, B140–B170, B172–B176, B178–B185, B189–B190, B215, B227, B241, B246, B258, B282–B286, B291–B295, B297, B299–B300, B310–B312, B314–B318, B324–B325, B327, B352–B353, B377–B380, B382, B400, B403, B405–B406, B409, B411–B420, B423–B434, B436–B437, B439–B455, B525, B529–B540, B542, B546–B547, B550–B553, B555, B578–B579, B581, B641, B648–B655, B658–B661, B665–B667, B710, B735, B740–B743, B746, B753–B764, B777–B781, B783–B786, B793, B801, B805–B806, B810–B813, B830–B831, B853–B857, B861, B872, B888, B891, B897–B898, B902–B904, B906–B907, B909–B941
- **C** (187 ID): C021–C026, C034–C035, C038–C109, C111–C117, C119–C156, C159–C168, C170–C193, C199, C203, C205–C208, C212–C213, C215–C216, C227, C231–C246, C251
- **D** (72 ID): D001, D006, D016–D018, D040–D047, D050–D054, D057–D099, D101–D106, D110–D111, D115–D116, D118
- **E** (77 ID): E001–E008, E010–E059, E061–E066, E069, E072, E075–E077, E079–E081, E086, E097, E099, E111, E123

Tổng: 803 ID thô. Số quy tắc chung: 174 (TK-001–TK-174). F-scripts chỉ dùng cho cột "Mã cũ", không có ID thô.
