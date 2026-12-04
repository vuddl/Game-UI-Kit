# Kiểm kê A — SKILL chính, commands, README, forms

Nguồn đã đọc toàn bộ: `game-ui-kit/SKILL.md` (446 dòng), `commands/{setup,wireframe,mockup,export,reset,info}/SKILL.md`, `README.md` (128 dòng), `game-ui-kit/forms/{setup,wireframe,full,mockup,revise,export}.json`.
Các file `references/*.md` được SKILL.md trỏ tới KHÔNG thuộc phạm vi kiểm kê này; chỉ ghi lại rằng quy tắc trỏ sang đó.

Quy ước cột:
- Máy kiểm tra được?: "Có: <cách>" hoặc "Không".
- Phụ thuộc Codex?: Có nếu cần image_gen, `$CODEX_HOME`, `$lệnh` của Codex, Codex Desktop, request_user_input, skills folder của Codex.
- Nguồn: đường dẫn tương đối từ gốc repo `:dòng`.

## 1. Chung — Ranh giới quyền (bảo vệ project nguồn)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A001 | Làm UI/flow/wireframe KHÔNG cấp quyền sửa project game hay Unity | Ranh giới quyền | Chung | Có: git status/diff của project nguồn trước-sau phải rỗng | Không | game-ui-kit/SKILL.md:8 |
| A002 | Không đổi cấu trúc, code/logic, runtime navigation, scene, prefab của project nguồn trừ khi user yêu cầu rõ | Ranh giới quyền | Chung | Có: diff project nguồn theo loại file (.cs, .unity, .prefab) | Không | game-ui-kit/SKILL.md:8 |
| A003 | Không thêm/import resource vào project nguồn trừ khi user yêu cầu rõ | Ranh giới quyền | Chung | Có: liệt kê file mới (untracked) trong project nguồn | Không | game-ui-kit/SKILL.md:8 |
| A004 | Khi user yêu cầu sửa project, chỉ làm đúng phạm vi đó | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:8 |
| A005 | Không commit/push output thiết kế lên nhánh project nguồn nếu không có yêu cầu Git rõ ràng | Ranh giới quyền | Chung | Có: so sánh HEAD/remote của repo nguồn trước-sau | Không | game-ui-kit/SKILL.md:8 |
| A006 | Chốt demo không cấp quyền sửa project hay Git | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:8 |
| A007 | Xuất Unity JSON không cấp quyền ghép vào Unity / sửa project | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:8 |
| A008 | Export Unity JSON không đồng nghĩa ghép vào Unity | Ranh giới quyền | Chung | Không | Không | README.md:9 |
| A009 | Artifact thiết kế, capture, file tạm, state kit đặt ở workspace bên ngoài project nguồn | Ranh giới quyền | Chung | Có: kiểm path kit không nằm dưới project_path | Không | game-ui-kit/SKILL.md:8 |
| A010 | Chỉ đọc project nguồn làm bằng chứng, không thêm file vào đó | Ranh giới quyền | Chung | Có: không có file mới trong project nguồn | Không | game-ui-kit/SKILL.md:8 |
| A011 | Yêu cầu sửa project nguồn được phép KHÔNG ngầm cho phép import output khác hay dùng Git | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:30 |
| A012 | Yêu cầu sửa project không tự cấp quyền Git | Ranh giới quyền | Chung | Không | Không | README.md:9 |
| A013 | Chỉ thảo luận thì không tạo artwork hay thay đổi project | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:12 |
| A014 | Không bao giờ sửa file gốc của user | Ranh giới quyền | Chung | Có: hash file gốc trước-sau | Không | game-ui-kit/SKILL.md:47 |
| A015 | Screenshot đã chụp là bằng chứng lịch sử, giữ nguyên kể cả chữ gốc (không dịch sang tiếng Anh) | Ranh giới quyền | Chung | Có: hash file capture không đổi | Không | game-ui-kit/SKILL.md:20 |
| A016 | Kit cũ nằm trong project: chỉ đọc, không sửa; tiếp tục bằng bản làm việc bên ngoài | Ranh giới quyền | Chung | Có: hash kit legacy không đổi | Không | game-ui-kit/SKILL.md:90 |
| A017 | Kit cũ trong project được đọc để tiếp tục bằng bản làm việc bên ngoài, giữ nguyên bản gốc | Ranh giới quyền | Chung | Có: như trên | Không | README.md:116 |
| A018 | Skill không dựng màn trong engine, không làm prefab hay scene | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:3 |
| A019 | Mockup, PSD, JSON chưa phải màn hình dựng trong game engine | Ranh giới quyền | Chung | Không | Không | README.md:116 |
| A020 | Đường dẫn `ui_art/<kit>` trong ví dụ không phải thư mục tự tạo trong game repo | Ranh giới quyền | Chung | Có: kiểm không có `ui_art/` mới trong project nguồn | Không | README.md:116 |
| A021 | Khi dùng kit/third-party không có license rõ: chỉ khớp hướng art chung, không sao chép từng element | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:321 |
| A022 | Kit của user hoặc được license: khớp sát | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:321 |
| A023 | User muốn copy y hệt kit đã mua: nói rằng license quyết định | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:321 |

## 2. Chung — Công cụ tạo ảnh, script, môi trường

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A024 | Artwork UI mới chỉ tạo bằng tool built-in `image_gen` của skill `imagegen` | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/SKILL.md:10 |
| A025 | image_gen chạy trên tài khoản Codex đã đăng nhập | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/SKILL.md:10 |
| A026 | Cấm dùng CLI `image_gen.py` | Quy tắc cứng | Chung | Có: grep log lệnh/script tìm `image_gen.py` | Có | game-ui-kit/SKILL.md:10 |
| A027 | Cấm dùng `OPENAI_API_KEY` | Quy tắc cứng | Chung | Có: grep lệnh/env tìm OPENAI_API_KEY | Không | game-ui-kit/SKILL.md:10 |
| A028 | Cấm dùng dịch vụ trả phí | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:10 |
| A029 | Không cần API key | Công cụ-kỹ thuật | Chung | Không | Có | README.md:5 |
| A030 | Cần art mới mà tool built-in không có/bị giới hạn: báo user (không thay thế) | Quy trình | Chung | Không | Có | game-ui-kit/SKILL.md:10 |
| A031 | Dùng script cho cắt, đặt tên, 9-slice và kiểm tra | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/SKILL.md:10 |
| A032 | Không bao giờ sửa tay `manifest.json` | Quy tắc cứng | Chung | Có: manifest chỉ ghi qua script, so hash/chữ ký script | Không | game-ui-kit/SKILL.md:10 |
| A033 | Chạy script bằng `py -3` trên Windows, `python3` nơi khác | Công cụ-kỹ thuật | Chung | Có: wrapper chọn interpreter theo OS | Không | game-ui-kit/SKILL.md:24 |
| A034 | Script cần Pillow và numpy | Công cụ-kỹ thuật | Chung | Có: import check khi khởi động | Không | game-ui-kit/SKILL.md:24 |
| A035 | Cài thêm `rarfile` (lệnh pip trong README) | Công cụ-kỹ thuật | Chung | Có: import check | Không | README.md:22 |
| A036 | Copy mọi ảnh giữ lại từ `$CODEX_HOME/generated_images/` vào kit | Quy tắc cứng | Chung | Có: ảnh được tham chiếu trong kit không trỏ ra generated_images | Có | game-ui-kit/SKILL.md:47 |
| A037 | Cài/cập nhật bằng script update.py tải từ GitHub; xoá lệnh `$gui-...` cũ | Công cụ-kỹ thuật | Chung | Có: kiểm thư mục skills không còn gui-* | Có | README.md:13 |
| A038 | Sau cài phải mở phiên Codex mới | Công cụ-kỹ thuật | Chung | Không | Có | README.md:25 |
| A039 | Xuất PSD sửa được cần cài Photoshop trên máy | Công cụ-kỹ thuật | Chung | Có: photoshop.py liệt kê bản cài | Không | README.md:25 |
| A040 | Bảng chọn bấm được cần Codex Desktop; nơi khác hỏi bằng lựa chọn đánh số | Form-UX | Chung | Không | Có | README.md:25 |
| A041 | Skill không thể tự ngắt thời gian suy nghĩ của model hay bảo đảm thời gian hoàn thành | Công cụ-kỹ thuật | Chung | Không | Có | README.md:7 |
| A042 | Lệnh wrapper đọc SKILL.md của game-ui-kit trong thư mục skills Codex | Công cụ-kỹ thuật | Chung | Không | Có | commands/setup/SKILL.md:6 |
| A043 | game-ui-kit chưa cài: báo và dừng | Quy tắc cứng | Chung | Có: kiểm tồn tại SKILL.md | Có | commands/setup/SKILL.md:6 |
| A044 | High input fidelity chỉ áp dụng theo khả năng thực tế của tool, không hứa giống tuyệt đối | Công cụ-kỹ thuật | Chung | Không | Có | README.md:42 |
| A045 | Chỉ dùng control/tham số tool được hỗ trợ khi gen/edit | Công cụ-kỹ thuật | Chung | Có: validate tham số trước khi gọi | Có | game-ui-kit/SKILL.md:192 |
| A046 | Kiểm prompt/ảnh tham chiếu trước khi gen, xử lý ngay lỗi tham số (chi tiết ở mockup-execution.md) | Quy trình | Chung | Có: preflight validator | Có | README.md:7 |
| A047 | Card có kích thước/mask cố định dùng guide hoặc ghép có kiểm soát, tránh lặp cùng lỗi | Công cụ-kỹ thuật | Chung | Không | Không | README.md:7 |
| A048 | Các bước lưu/đồng bộ gộp theo kết quả hoàn chỉnh | Quy trình | Chung | Không | Không | README.md:7 |
| A049 | Tiến độ phân biệt thời gian chờ user, chờ tool và khoảng trống giữa lệnh | Quy trình | Chung | Có: log timestamp theo loại | Không | README.md:7 |

## 3. Chung — Ngôn ngữ

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A050 | Luôn trả lời user bằng tiếng Việt (kết quả, báo cáo, lựa chọn, lỗi) bất kể ngôn ngữ lệnh/script | Ngôn ngữ | Chung | Có: language-detect trên câu trả lời | Không | game-ui-kit/SKILL.md:14 |
| A051 | Giữ nguyên lệnh, đường dẫn file, tên element (không dịch) | Ngôn ngữ | Chung | Không | Không | game-ui-kit/SKILL.md:14 |
| A052 | Tên màn dùng tiếng Anh trong form, inventory và Figma | Ngôn ngữ | Chung | Có: regex ASCII/English cho trường screen | Không | game-ui-kit/SKILL.md:16 |
| A053 | Mô tả và chú thích xung quanh dùng tiếng Việt | Ngôn ngữ | Chung | Không | Không | game-ui-kit/SKILL.md:16 |
| A054 | Mọi chữ hiển thị trên wireframe, concept, mockup, prototype dùng tiếng Anh | Ngôn ngữ | Chung | Có: kiểm text trong layout JSON; OCR ảnh gen | Không | game-ui-kit/SKILL.md:18 |
| A055 | Dịch sang tiếng Anh chữ hiển thị mang từ brief, reference, layout cũ | Ngôn ngữ | Chung | Có: kiểm text layout không chứa dấu tiếng Việt | Không | game-ui-kit/SKILL.md:18 |
| A056 | Kiểm ảnh render có chữ tiếng Anh trước khi hiện, kể cả sau sửa | Quy tắc cứng | Chung | Có: OCR + language-detect trước khi show | Không | game-ui-kit/SKILL.md:18 |
| A057 | Codex trả lời tiếng Việt; nội dung hiển thị trên wireframe/concept/mockup/prototype tiếng Anh | Ngôn ngữ | Chung | Có: như trên | Không | README.md:38 |
| A058 | Tên màn tiếng Anh, mô tả tiếng Việt | Ngôn ngữ | Chung | Có: regex | Không | README.md:40 |
| A059 | `$info` trình bày bằng tiếng Việt | Ngôn ngữ | Chung | Có: language-detect | Không | commands/info/SKILL.md:6 |
| A060 | Báo cáo cuối `$export` liệt kê file và hạn chế bằng tiếng Việt | Ngôn ngữ | Chung | Có: language-detect | Không | game-ui-kit/SKILL.md:218 |
| A061 | Gợi ý lệnh tiếp theo viết tiếng Việt theo mẫu `$tên_lệnh: mô tả ngắn` | Ngôn ngữ | Chung | Có: regex mẫu bullet | Không | game-ui-kit/SKILL.md:94 |
| A062 | Wireframe dùng chữ thật tiếng Anh như "Play", "12,500", "Progress 3 / 8" | Ngôn ngữ | Chung | Có: kiểm text layout | Không | game-ui-kit/SKILL.md:176 |
| A063 | Tên element: chữ thường, số, gạch dưới, `/` cho folder | Quy tắc cứng | Chung | Có: regex `^[a-z0-9_/]+$` | Không | game-ui-kit/SKILL.md:350 |

## 4. Chung — Tư duy thiết kế cốt lõi

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A064 | Screenshot xác lập CHỨC NĂNG; nguồn đã chốt xác lập ngôn ngữ hình ảnh và nhận diện | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:12 |
| A065 | Truyền nguồn thật vào mỗi lần gen/edit, không xích chuỗi bản nháp đã suy giảm | Tư duy thiết kế | Chung | Có: kiểm input của lần gen là file nguồn đã chốt, không phải draft trước | Có | game-ui-kit/SKILL.md:12 |
| A066 | Không lấy bản gen sau làm nguồn duy nhất | Tư duy thiết kế | Chung | Có: như trên | Có | game-ui-kit/SKILL.md:246 |
| A067 | Scale mặc định của component là (1, 1, 1) | Quy tắc cứng | Chung | Có: kiểm scale trong layout/Unity JSON | Không | game-ui-kit/SKILL.md:12 |
| A068 | Phóng to/thu nhỏ phải đồng tỷ lệ | Quy tắc cứng | Chung | Có: scale x == y trong layout | Không | game-ui-kit/SKILL.md:12 |
| A069 | 9-slice chỉ trên trục được phép | Quy tắc cứng | Chung | Có: kiểm axis của nineslice so với khai báo | Không | game-ui-kit/SKILL.md:12 |
| A070 | Khi scale giữ góc/viền | Tư duy thiết kế | Chung | Không | Không | README.md:42 |
| A071 | Quyết định cách trình bày màn và cấu trúc dùng chung TRƯỚC khi chọn asset master | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:108 |
| A072 | Kiểm layout guide và vị trí quảng cáo trước khi hiện mỗi bản nháp | Quy tắc cứng | Chung | Có: kiểm vùng MREC/Banner/lề không bị UI đè trong layout | Không | game-ui-kit/SKILL.md:108 |
| A073 | Một tên style có nhiều cách thể hiện; không phải một định nghĩa duy nhất | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:108 |
| A074 | AS39/SR01 là một tham chiếu tùy chọn cho Casual/Playful/Bold Cartoon, không phải định nghĩa hay mặc định | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/SKILL.md:108 |
| A075 | Nội dung, màu, bố cục riêng của AS39 không thành quy tắc chung | Tư duy thiết kế | AS39 | Không | Không | README.md:120 |
| A076 | Khi dùng reference, ghi rõ học thuộc tính/vùng nào, giữ/đổi gì, mức tham khảo hay dùng trực tiếp, nguồn ưu tiên | Tư duy thiết kế | Chung | Có: schema brief bắt buộc các trường này | Không | README.md:118 |
| A077 | Duyệt wireframe chỉ khoá đúng phạm vi đã duyệt | Tư duy thiết kế | Chung | Không | Không | README.md:118 |
| A078 | Placeholder không tự thành artwork cuối | Tư duy thiết kế | Chung | Không | Không | README.md:118 |
| A079 | Review theo chức năng, state, khả năng đọc và nguồn chuẩn | Tư duy thiết kế | Chung | Không | Không | README.md:118 |
| A080 | Số lượng decor/chi tiết không tự chứng minh chất lượng | Tư duy thiết kế | Chung | Không | Không | README.md:118 |
| A081 | Sau duyệt, lưu rõ ảnh và phạm vi áp dụng để chat sau tiếp tục đúng | Quy trình | Chung | Có: approval record có image path + scope | Không | README.md:118 |
| A082 | Font, lettering FX, vị trí chữ theo references/fonts.md | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:22 |
| A083 | Chọn font theo vai trò và độ giống demo | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:22 |
| A084 | Giữ đúng từng hiệu ứng chữ thực tế | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:22 |
| A085 | Ưu tiên PNG artwork tiếng Anh cho tiêu đề/biển trang trí đặc biệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:22 |
| A086 | Căn glyph vào mặt chính, không theo toàn ảnh hay bóng/trang trí | Tư duy thiết kế | Chung | Có: đo bbox mặt chính vs bbox glyph (một phần) | Không | game-ui-kit/SKILL.md:22 |
| A087 | Sprite: theo references/sprite-quality.md (cạnh sạch, alpha chất liệu, fidelity hiệu ứng) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:26 |
| A088 | Tăng độ phân giải dùng được và độ mượt nhưng giữ thiết kế, khối, bevel, phản chiếu có hình | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:26 |
| A089 | Giữ contour antialias tốt; feather tối thiểu không phải cắt nhị phân | Quy tắc cứng | Chung | Có: kiểm alpha có giá trị trung gian ở biên | Không | game-ui-kit/SKILL.md:26 |
| A090 | Độ mạnh, mềm, lan của shadow/FX khớp demo, không dùng preset "subtle" chung | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:26 |
| A091 | Tách hiệu ứng nội bộ nhưng mặc định giao MỘT PNG đã ghép cho mỗi asset | Quy tắc cứng | Chung | Có: đếm file giao/asset | Không | game-ui-kit/SKILL.md:26 |
| A092 | So sánh ở cùng kích thước hiển thị và trên nhiều nền trước khi giao | Quy trình | Chung | Có: script tạo board nhiều nền (cần người xem) | Không | game-ui-kit/SKILL.md:26 |
| A093 | Giữ nguyên backdrop popup đã chốt bằng thao tác dim/blur trực tiếp | Quy tắc cứng | Chung | Có: so pixel parent gốc * dim == backdrop | Không | game-ui-kit/SKILL.md:10 |

## 5. Workspace / chọn kit / cấu trúc output

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A094 | Xác định đường dẫn kit ngoài (tuyệt đối) trước mọi thao tác ghi | Quy tắc cứng | Chung | Có: script từ chối path tương đối/nằm trong project | Không | game-ui-kit/SKILL.md:30 |
| A095 | `ui_art/<kit>` trong ví dụ là tương đối với workspace ngoài, không phải cwd của game | Quy tắc cứng | Chung | Có: resolve path | Không | game-ui-kit/SKILL.md:30 |
| A096 | Tái dùng kit ngoài đã cấu hình | Quy trình | Chung | Có: registry lookup | Không | game-ui-kit/SKILL.md:30 |
| A097 | Kit mới đặt ở `$CODEX_HOME/game-ui-kit/workspaces/<project>/ui_art/<kit>` | Công cụ-kỹ thuật | Chung | Có: kiểm path | Có | game-ui-kit/SKILL.md:30 |
| A098 | Mọi helper, form, capture, preview, cache, export, state ghi vào kit, không vào game repo | Quy tắc cứng | Chung | Có: kiểm mọi path ghi nằm dưới kit | Không | game-ui-kit/SKILL.md:30 |
| A099 | Cấu trúc kit: briefs/, inputs/, style/, sheets/, elements/, mockups/, preview/, demo/, export/, .gui/, manifest.json | Công cụ-kỹ thuật | Chung | Có: kiểm cây thư mục | Không | game-ui-kit/SKILL.md:32-45 |
| A100 | briefs/ chứa setup.json, wireframe/<screen>.json, mockup/<screen>.json, */full.json, export.json | Công cụ-kỹ thuật | Chung | Có: kiểm file | Không | game-ui-kit/SKILL.md:34 |
| A101 | inputs/ chứa file user đính kèm trong form | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:35 |
| A102 | style/ chứa style_anchor.png, style_guide.md, references/, concepts/ | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:36 |
| A103 | sheets/ chứa <sheet>.png và <sheet>.txt (tên element, thứ tự đọc) | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:37 |
| A104 | elements/<family>/<name>.png là sprite | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:38 |
| A105 | mockups/<screen>__v1.json là layout dữ liệu ẩn, không bao giờ hiện như kết quả | Quy tắc cứng | Chung | Có: kiểm kết quả trả về không liệt kê .json layout | Không | game-ui-kit/SKILL.md:39 |
| A106 | preview/ chứa wireframes/, mockups/, backgrounds/, contact_sheet.png, compare.png, flow.png | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:40 |
| A107 | demo/index.html là prototype bấm được | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:41 |
| A108 | export/ chứa delivery/ (file đã chọn), psd/, png/, unity/, backgrounds/, *_report.json | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:42 |
| A109 | .gui/ chứa state lệnh, do script quản lý | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:43 |
| A110 | File bàn giao đã chọn ở export/delivery/; file dựng và báo cáo nội bộ ở thư mục export khác | Công cụ-kỹ thuật | Chung | Có | Không | README.md:116 |
| A111 | Resolve kit/handoff đã đăng ký của project TRƯỚC khi dùng `.active` | Quy trình | Chung | Có: thứ tự gọi trong resolver | Không | game-ui-kit/SKILL.md:90 |
| A112 | `$setup` cho game mới tạo `ui_art/<game_slug>/`, tên theo folder project trừ khi user đặt tên game | Quy tắc cứng | Chung | Có: slug = tên folder | Không | game-ui-kit/SKILL.md:90 |
| A113 | Ghi tên kit vào `ui_art/.active` của workspace | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:90 |
| A114 | Game đã có: dùng lại kit ngoài | Quy trình | Chung | Có: registry | Không | game-ui-kit/SKILL.md:90 |
| A115 | Chỉ mở lại Setup cho thiết lập thiếu hoặc thay đổi | Quy trình | Chung | Có: diff setup.json vs yêu cầu | Không | game-ui-kit/SKILL.md:90 |
| A116 | `$export` có thể tạo session export ngoài mà không cần setup | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:90 |
| A117 | Thiếu `.active`: xem registry và briefs; chỉ hỏi kit nào khi nhiều kit khớp | Quy trình | Chung | Có: đếm kit khớp | Không | game-ui-kit/SKILL.md:90 |
| A118 | Không bắt chạy setup chỉ để chọn session export | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:90 |
| A119 | Mọi thứ nằm trong `ui_art/<tên_game>/` thuộc workspace thiết kế ngoài project | Công cụ-kỹ thuật | Chung | Có | Không | README.md:116 |

## 6. State / handoff / chuyển lệnh

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A120 | Đầu mỗi lệnh: resolve project/kit có sẵn qua `workflow.py resolve <project-path>` và handoff đã lưu | Quy trình | Chung | Có: state ghi bước resolve | Không | game-ui-kit/SKILL.md:62 |
| A121 | Không bắt Setup mới chỉ vì chat mới | Quy tắc cứng | Chung | Có: test resume trong phiên mới | Không | game-ui-kit/SKILL.md:62 |
| A122 | Chat mới dùng lại setup và kit đã đăng ký | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:150 |
| A123 | Chạy `state.py begin <lệnh>` và hành động theo output | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:62-66 |
| A124 | `NEEDS_SETUP` chỉ áp dụng `$wireframe` và `$mockup`: bảo user chạy `$setup` trước | Quy tắc cứng | Chung | Có: state.py trả mã | Có | game-ui-kit/SKILL.md:70 |
| A125 | `$export` miễn NEEDS_SETUP | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:70 |
| A126 | `START`: bắt đầu từ bước đầu | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:71 |
| A127 | `RESUME`: lệnh bị bỏ dở vì lệnh khác; nói cho user và tiếp từ `step` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:72 |
| A128 | `CONTINUE`: gõ lại lệnh đang chạy không đổi gì; tiếp từ `step` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:73 |
| A129 | Lệnh mới nhất thắng: bỏ lệnh cũ ngay, không hỏi, không wrap-up | Quy tắc cứng | Chung | Có: state.py chuyển current | Không | game-ui-kit/SKILL.md:75 |
| A130 | Công việc của lệnh cũ vẫn giữ trên đĩa | Quy tắc cứng | Chung | Có: không xoá file khi chuyển lệnh | Không | game-ui-kit/SKILL.md:75 |
| A131 | User đổi/huỷ rõ ràng: huỷ Question đang chờ bằng `workflow.py cancel-question --evidence` trước lệnh mới | Quy trình | Chung | Có: state có record cancel kèm evidence | Không | game-ui-kit/SKILL.md:77 |
| A132 | Giữ form/draft trình duyệt chưa xong; không đóng chỉ để thay câu hỏi scope chưa trả lời | Quy tắc cứng | Chung | Có: draft file còn tồn tại | Không | game-ui-kit/SKILL.md:77 |
| A133 | User yêu cầu thay form: lưu draft trước | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:77 |
| A134 | Prompt chưa trả lời không cho phép tự chuyển lệnh | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:77 |
| A135 | Ghi tiến độ sau mỗi bước bằng `state.py step "<việc vừa làm>"` | Quy trình | Chung | Có: state có step sau mỗi tool action | Không | game-ui-kit/SKILL.md:78 |
| A136 | Kết thúc lệnh chạy `state.py done` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:78 |
| A137 | `$info` chỉ xem, không tính là chuyển lệnh | Quy tắc cứng | Chung | Có | Không | README.md:48 |
| A138 | Gõ lệnh khác khi đang dở: bỏ cũ, sang mới, giữ phần đã làm | Quy tắc cứng | Chung | Có | Không | README.md:50 |
| A139 | Gõ lại đúng lệnh đang làm: không đổi gì, làm tiếp | Quy tắc cứng | Chung | Có | Không | README.md:51 |
| A140 | Quay lại lệnh đã bỏ dở: tiếp từ chỗ dở | Quy tắc cứng | Chung | Có | Không | README.md:52 |
| A141 | Chữ người dùng gõ sau `$lệnh` coi là ghi chú bổ sung cho lệnh đó | Quy trình | Chung | Không | Có | commands/setup/SKILL.md:6 |
| A142 | Resolve kit ngoài và ranh giới project TRƯỚC mọi lệnh ghi (mọi wrapper trừ info) | Quy tắc cứng | Chung | Có | Không | commands/mockup/SKILL.md:6 |
| A143 | Checkpoint ghi vai trò nguồn/invariant, thiết lập popup parent/hiệu ứng, việc dở, trạng thái remote để chat khác tiếp tục không cần setup/hỏi lại | Quy trình | Chung | Có: schema checkpoint | Không | game-ui-kit/SKILL.md:207 |
| A144 | Trên resume dùng lại approval và nguồn đã lưu | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:192 |
| A145 | Chat mới tiếp tục từ tiến độ đã lưu | Quy trình | Chung | Có | Không | README.md:42 |

## 7. $reset / $info / Gợi ý lệnh tiếp theo

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A146 | `$reset` chạy `state.py reset` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:79 |
| A147 | Reset xoá mọi file lệnh hiện tại tạo, kể cả form answer và attachment | Quy tắc cứng | Chung | Có: so manifest file tạo bởi lệnh | Không | game-ui-kit/SKILL.md:79 |
| A148 | Reset khôi phục file text mà lệnh đã sửa | Quy tắc cứng | Chung | Có: backup/restore | Không | game-ui-kit/SKILL.md:79 |
| A149 | Reset `$setup` xoá luôn setup, chặn `$wireframe`/`$mockup` tới khi chạy lại `$setup` | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:79 |
| A150 | Sau reset setup, `$export` vẫn dùng được | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:79 |
| A151 | Báo số lượng reset in ra, rồi chạy lại lệnh đó từ bước đầu | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:79 |
| A152 | Reset áp dụng cả cho `$export`, không cần setup | Quy tắc cứng | Chung | Có | Không | commands/reset/SKILL.md:3 |
| A153 | `$reset` khởi động lại lệnh hiện tại; dùng gợi ý của lệnh đó khi xong | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:104 |
| A154 | `$info` không chạy `state.py begin`, không đổi lệnh hiện tại, không reset | Quy tắc cứng | Chung | Có: state trước-sau giống nhau | Không | game-ui-kit/SKILL.md:81 |
| A155 | `$info` chạy `state.py summary` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:81 |
| A156 | `$info` bỏ phần rỗng, theo thứ tự cố định | Form-UX | Chung | Có: template | Không | game-ui-kit/SKILL.md:81 |
| A157 | Mục 1 Setup: tên kit, size, hướng (dọc/ngang), thể loại, gameplay | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:82 |
| A158 | Không có setup: báo vắng và vẫn hiện tiến độ/kết quả export độc lập; không chặn `$info` | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:82 |
| A159 | Mục 2 Đang làm: lệnh hiện tại + bước, hoặc không có; các lệnh dở | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:83 |
| A160 | Mục 3 Wireframe: chức năng, vùng đã điền, số option, prototype; màn từ form full; đường dẫn ảnh và prototype | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:84 |
| A161 | Mục 4 Mockup: nguồn, background, số option; draft/approved theo màn; style anchor; có yêu cầu sprite không; mockup ghép | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:85 |
| A162 | `$info` phải tách biệt chốt demo với sản xuất sprite | Quy tắc cứng | Chung | Có: hai trường riêng trong summary | Không | game-ui-kit/SKILL.md:85 |
| A163 | Mục 5 Export: ảnh nguồn + kích thước, format chọn, layout, Photoshop đã chọn, đường dẫn giao, cảnh báo còn lại | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:86 |
| A164 | Mục 6: số file đính kèm trong inputs/ | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:87 |
| A165 | Sau `$info` chỉ tiếp tục lệnh hiện tại khi user yêu cầu | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:88 |
| A166 | `$info` xem được session export không có setup | Quy tắc cứng | Chung | Có | Không | README.md:116 |
| A167 | Lệnh xong: thêm mục **Lệnh tiếp theo** dưới kết quả trong câu trả lời cuối | Quy tắc cứng | Chung | Có: regex câu trả lời cuối | Có | game-ui-kit/SKILL.md:94 |
| A168 | Mỗi gợi ý một bullet `$tên_lệnh: mô tả ngắn`, hữu ích nhất trước | Form-UX | Chung | Có: regex | Có | game-ui-kit/SKILL.md:94 |
| A169 | Gợi ý để user tự gọi; user đã chọn lệnh tiếp thì làm luôn | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:94 |
| A170 | Chỉ hiện gợi ý sau khi form/lựa chọn review bắt buộc đã xong | Quy tắc cứng | Chung | Có: không có pending question/form khi in gợi ý | Không | game-ui-kit/SKILL.md:94 |
| A171 | Sau `$setup`: gợi ý `$wireframe`, `$mockup`, `$export` (câu mẫu cố định) | Form-UX | Chung | Có | Có | game-ui-kit/SKILL.md:98 |
| A172 | Sau `$wireframe`: gợi ý `$mockup`, `$wireframe` màn còn lại | Form-UX | Chung | Có | Có | game-ui-kit/SKILL.md:99 |
| A173 | Sau `$mockup`: gợi ý `$mockup` thêm màn; `$export` khi có màn xuất được và user chưa vừa từ chối export | Form-UX | Chung | Có | Có | game-ui-kit/SKILL.md:100 |
| A174 | Sau `$export`: gợi ý `$info`; gợi ý `$setup` nếu chưa có setup và user muốn thiết kế mới | Form-UX | Chung | Có | Có | game-ui-kit/SKILL.md:101 |
| A175 | Sau `$info`: gợi ý tiếp lệnh dở hoặc theo giai đoạn gần nhất; không setup thì gợi ý `$setup` hoặc `$export` | Form-UX | Chung | Có | Có | game-ui-kit/SKILL.md:102 |
| A176 | Không gợi ý `$mockup` khi câu hỏi sửa wireframe còn chờ | Quy tắc cứng | Chung | Có | Có | game-ui-kit/SKILL.md:161 |

## 8. Form — cơ chế hỏi người dùng

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A177 | Mọi câu hỏi được liệt kê trong flow phải hỏi bằng form, không gõ trong chat | Quy tắc cứng | Chung | Có: phát hiện câu hỏi form xuất hiện trong chat (khó) | Không | game-ui-kit/SKILL.md:112 |
| A178 | Mở form bằng `ask.py <form> ui_art/<kit> --out briefs/<file>.json` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:115 |
| A179 | Form gồm setup, wireframe, full, mockup, revise, export trong `<skill>/forms/` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:118 |
| A180 | ask.py tự chạy server, mở trình duyệt, in `FORM_URL`, chờ Hoàn thành | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:118 |
| A181 | Khi submit in 1 dòng JSON `"status": "SUBMITTED"` và lưu vào `--out` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:118 |
| A182 | Form điền sẵn câu trả lời cũ từ `--out`; hỏi lại = cho user sửa | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:118 |
| A183 | Ở lại trong turn khi form đang mở; khi turn kết thúc không gì đánh thức được | Quy tắc cứng | Chung | Không | Có | game-ui-kit/SKILL.md:120 |
| A184 | Đưa `FORM_URL` trong một dòng tiến độ ngắn, không bao giờ là tin nhắn cuối | Quy tắc cứng | Chung | Không | Có | game-ui-kit/SKILL.md:122 |
| A185 | Không kết thúc turn bằng "điền form rồi tôi chờ" | Quy tắc cứng | Chung | Không | Có | game-ui-kit/SKILL.md:122 |
| A186 | Giữ lệnh chạy tới khi in `SUBMITTED`; nếu shell trả về khi còn chạy thì poll tiếp cùng session | Quy trình | Chung | Có | Có | game-ui-kit/SKILL.md:123 |
| A187 | Thoát với `WAITING` thì chạy `ask.py ui_art/<kit> --wait` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:123 |
| A188 | Dòng `still waiting for the form` chỉ là heartbeat | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:123 |
| A189 | Khi form chờ: lệnh kế tiếp phải là wait/poll, mỗi lần tối đa 30 giây | Quy tắc cứng | Chung | Có: timeout ≤ 30s trong tool call | Có | game-ui-kit/SKILL.md:124 |
| A190 | Không chèn sleep, đọc lại skill, hay làm thiết kế suy đoán giữa các lần poll | Quy tắc cứng | Chung | Có: kiểm chuỗi tool call | Có | game-ui-kit/SKILL.md:124 |
| A191 | Server báo hoàn thành trực tiếp; server cũ dùng fallback file-state | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:124 |
| A192 | `SUBMITTED_PENDING`: lấy câu trả lời bằng `--wait`, không mở form mới | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:124 |
| A193 | Thấy `SUBMITTED` thì làm bước tiếp ngay trong cùng turn | Quy tắc cứng | Chung | Không | Có | game-ui-kit/SKILL.md:125 |
| A194 | Trước khi mở form ghi step `waiting for form <form> --out <file>` | Quy trình | Chung | Có: state step | Không | game-ui-kit/SKILL.md:126 |
| A195 | Turn đã kết thúc: tin nhắn kế tiếp của user (bất kể nội dung) => chạy `ask.py --wait --timeout 0` trước | Quy trình | Chung | Có | Có | game-ui-kit/SKILL.md:127 |
| A196 | `WAITING` khi đó: đưa lại link và chờ tiếp | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:127 |
| A197 | Server giữ câu trả lời tới khi `--wait` lấy | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:127 |
| A198 | `TIMEOUT`: không có gì được lưu; hỏi user có mở lại form không | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:128 |
| A199 | Form không mở được: nói lý do rồi hỏi bằng danh sách đánh số trong chat (phương án cuối) | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:129 |
| A200 | Ô mô tả/ghi chú gộp thumbnail đính kèm, text và nút **+** trong cùng ô | Form-UX | Chung | Không | Không | game-ui-kit/SKILL.md:131 |
| A201 | Đính kèm qua picker, kéo thả, hoặc dán clipboard | Form-UX | Chung | Không | Không | game-ui-kit/SKILL.md:131 |
| A202 | Bấm thumbnail để xem ảnh hoặc sửa ghi chú đính kèm | Form-UX | Chung | Không | Không | game-ui-kit/SKILL.md:131 |
| A203 | Reference lưu ở `inputs/` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:131 |
| A204 | Vùng reference giải nén ZIP chỉ chứa artwork hỗ trợ | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:131 |
| A205 | Picker artwork (wireframe, mockup nguồn, UI kit, background) nhận PNG, JPG, WebP, PSD, ZIP | Form-UX | Chung | Có: whitelist đuôi file | Không | game-ui-kit/SKILL.md:131 |
| A206 | Mọi vùng artwork nhận thêm RAR và chọn folder/kéo thư mục, giữ nhóm thư mục con | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:133 |
| A207 | File không hỗ trợ được báo, không âm thầm coi là màn | Quy tắc cứng | Chung | Có: danh sách skipped | Không | game-ui-kit/SKILL.md:133 |
| A208 | RAR cần `rarfile` + unpacker (WinRAR/7-Zip/bsdtar); thiếu tool hoặc có mật khẩu thì báo rõ, giữ input form | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:133 |
| A209 | Gói RAR có mật khẩu: giải nén trên máy rồi kéo folder vào | Form-UX | Chung | Không | Không | README.md:46 |
| A210 | Draft/upload sống sót khi form bị ngắt; khác với SUBMITTED/approval | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:133 |
| A211 | Ô UI kit nhận cả `.ttf`/`.otf` trực tiếp hoặc trong folder/ZIP/RAR; đọc là font, không phải ảnh màn | Form-UX | Chung | Có: phân loại theo đuôi | Không | game-ui-kit/SKILL.md:135 |
| A212 | Font được cung cấp: so theo vai trò, copy file chọn vào `fonts/`, bind rõ ràng | Quy trình | Chung | Có: binding trỏ file tồn tại | Không | game-ui-kit/SKILL.md:135 |
| A213 | Luôn giữ ô **Mô tả style mong muốn** kể cả có prototype và UI kit | Form-UX | Chung | Có: kiểm form schema không có show_if cho style_note | Không | game-ui-kit/SKILL.md:135 |
| A214 | Dùng hướng mô tả style cùng với resource được cung cấp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:135 |
| A215 | Đọc attachment từ `answers` đã lưu, gồm reference trong option lồng và trường per-file | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:137 |
| A216 | Attachment liệt kê ở `files` hoặc `field_files.<field id>` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:137 |
| A217 | Xem ảnh đính kèm trước khi dùng; đọc file khác nếu liên quan | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:137 |
| A218 | File không được answer nào tham chiếu sẽ bị xoá | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:137 |
| A219 | File trùng nội dung chỉ lưu một lần; ZIP được giải nén | Công cụ-kỹ thuật | Chung | Có: hash dedupe | Không | README.md:106 |
| A220 | Form wireframe: `answers.function.files` có thể cung cấp toàn bộ mô tả màn | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:137 |
| A221 | Mỗi vùng: text ở `answers.areas.value`, reference ở `answers.areas.field_files.<region>` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:137 |
| A222 | Xem ảnh lớn trong overlay; đóng bằng nút, Escape hoặc nền; form giữ text, attachment, vị trí cuộn | Form-UX | Chung | Có: test UI tự động | Không | game-ui-kit/SKILL.md:139 |
| A223 | Câu hỏi ngắn xen giữa dùng tool Question tương tác (async nếu có), lựa chọn ngắn | Form-UX | Chung | Không | Có | game-ui-kit/SKILL.md:141 |
| A224 | Ghi câu hỏi chờ bằng `workflow.py question` trước khi mở | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:141 |
| A225 | Không kết thúc bước/turn làm đóng panel, không tự chọn/bỏ qua, không thay bằng form khi user đang trả lời | Quy tắc cứng | Chung | Không | Có | game-ui-kit/SKILL.md:141 |
| A226 | Tool trả về ngay, thời gian trôi, Skip, đóng panel KHÔNG phải câu trả lời | Quy tắc cứng | Chung | Có: chỉ chấp nhận answer có giá trị | Có | game-ui-kit/SKILL.md:141 |
| A227 | Ghi câu trả lời thật bằng `workflow.py answer`, rồi mở form tương ứng | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:141 |
| A228 | Tin nhắn hiện tại đã trả lời câu hỏi: làm luôn | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:141 |
| A229 | Dùng chờ có giới hạn cho reply async; client bắt yield thì giữ câu hỏi chờ và resume khi có reply | Quy trình | Chung | Có | Có | game-ui-kit/SKILL.md:141 |
| A230 | Không có tool tương tác: dùng lựa chọn đánh số trong chat | Form-UX | Chung | Không | Có | game-ui-kit/SKILL.md:141 |
| A231 | Chọn **Sửa demo**, **Sửa concept**, **Sửa chữa tiếp**: mở form `revise` trực tiếp cho draft/version hiện tại | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:143 |
| A232 | Form revise gom yêu cầu sửa, ảnh tham chiếu, ghi chú từng ảnh cùng lúc | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:143 |
| A233 | Ảnh đính kèm áp dụng làm reference cho đúng version nó gắn vào | Quy tắc cứng | Chung | Có: mapping file→version | Không | game-ui-kit/SKILL.md:143 |
| A234 | Form chạy localhost; câu hỏi hiện theo câu trước; câu bắt buộc chưa trả lời thì không gửi được | Form-UX | Chung | Có: validate required | Không | README.md:104 |
| A235 | Câu hỏi form nằm trong `forms/*.json`, sửa file để đổi câu hỏi | Công cụ-kỹ thuật | Chung | Có | Không | README.md:108 |
| A236 | Danh sách thể loại, art style, màn lấy từ sheet UI KIT FILTER lưu ở `references/catalog.md` | Công cụ-kỹ thuật | Chung | Có | Không | README.md:108 |
| A237 | Nút **Gợi ý mô tả** ở ô gameplay, mô tả style, bố cục màn khi có mẫu phù hợp; đọc `form_suggestions.json` | Form-UX | Chung | Có | Không | README.md:110 |
| A238 | Nhóm **Mẫu bạn đã dùng** đọc brief đã gửi trên máy, gợi ý theo thể loại/art style/màn/vùng; mẫu dùng nhiều bộ được ưu tiên | Form-UX | Chung | Có | Không | README.md:112 |
| A239 | Chỉ mục lịch sử chỉ lưu đường dẫn tới bộ UI; nội dung nằm trong brief từng bộ | Công cụ-kỹ thuật | Chung | Có | Không | README.md:112 |
| A240 | Dán ảnh bằng Ctrl+V vào ô mô tả/khu vực tải file; xem trước, ghi chú, xoá | Form-UX | Chung | Không | Không | README.md:58 |
| A241 | Question và form chờ đúng lúc user gửi; nháp form được lưu | Form-UX | Chung | Có | Không | README.md:46 |

## 9. Form — trường dữ liệu workflow cần (từ forms/*.json)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A242 | setup.input_mode (bắt buộc): idea / wireframe / prototype, mặc định idea | Form-UX | Chung | Có: schema | Không | game-ui-kit/forms/setup.json:7-17 |
| A243 | setup.project_path: hiện và bắt buộc khi prototype; dùng khảo sát và nhận diện dự án khi đổi chat, không phải folder ảnh | Form-UX | Chung | Có: schema | Không | game-ui-kit/forms/setup.json:19-21 |
| A244 | setup.figma_url: một link Figma có quyền sửa; bắt buộc khi prototype | Form-UX | Chung | Có: regex URL figma | Không | game-ui-kit/forms/setup.json:24-27 |
| A245 | Screenshot, luồng UI, demo chốt trong phiên, demo bản cuối sau Export xếp vào các section riêng trên cùng file Figma | Quy tắc cứng | Chung | Không | Không | game-ui-kit/forms/setup.json:25 |
| A246 | setup.approved_demo_folder: folder demo chốt trong phiên, bắt buộc khi prototype | Form-UX | Chung | Có | Không | game-ui-kit/forms/setup.json:30-32 |
| A247 | Khi chốt demo, tự lưu chính xác ảnh vừa duyệt vào approved_demo_folder và cập nhật section Figma | Quy trình | Chung | Có: hash ảnh trong folder == ảnh approved | Không | game-ui-kit/forms/setup.json:31 |
| A248 | setup.exported_demo_folder: folder demo bản cuối sau Export, khác folder chốt phiên; đọc cả thư mục con | Form-UX | Chung | Có: hai path khác nhau | Không | game-ui-kit/forms/setup.json:35-37 |
| A249 | setup.layout_workflow (prototype): during_mockup (mặc định) / before_mockup | Form-UX | Chung | Có | Không | game-ui-kit/forms/setup.json:40-46 |
| A250 | setup.orientation (bắt buộc): portrait 1080×1920 / landscape 1920×1080 / custom (width, height bắt buộc) | Form-UX | Chung | Có | Không | game-ui-kit/forms/setup.json:49-83 |
| A251 | setup.mrec_ads (bắt buộc): Có/Không | Form-UX | Chung | Có | Không | game-ui-kit/forms/setup.json:85-90 |
| A252 | setup.banner_ads (bắt buộc): Có/Không | Form-UX | Chung | Có | Không | game-ui-kit/forms/setup.json:92-97 |
| A253 | setup.ui_margin: 36 hoặc 40 px, mặc định 40 | Form-UX | Chung | Có | Không | game-ui-kit/forms/setup.json:99-104 |
| A254 | setup.game_type (bắt buộc): từ catalog:game_types, có Lựa chọn khác + mô tả tùy chọn | Form-UX | Chung | Có | Không | game-ui-kit/forms/setup.json:106-117 |
| A255 | setup.gameplay (bắt buộc, nhiều dòng) có gợi ý theo game_type | Form-UX | Chung | Có | Không | game-ui-kit/forms/setup.json:119-126 |
| A256 | wireframe.screen (bắt buộc): từ catalog:screens hoặc tên khác | Form-UX | Chung | Có | Không | game-ui-kit/forms/wireframe.json:7-13 |
| A257 | wireframe.function (bắt buộc): mô tả chung, có đính kèm, gợi ý theo màn | Form-UX | Chung | Có | Không | game-ui-kit/forms/wireframe.json:15-26 |
| A258 | wireframe.areas: vùng theo hướng (dọc Top/Middle/Bottom; ngang Top/Left/Right/Bottom), mỗi vùng có đính kèm; vùng trống Codex tự quyết | Form-UX | Chung | Có | Không | game-ui-kit/forms/wireframe.json:28-50 |
| A259 | wireframe.prototype (bắt buộc): Có/Không | Form-UX | Chung | Có | Không | game-ui-kit/forms/wireframe.json:52-61 |
| A260 | wireframe.options (bắt buộc): 1–5, mặc định 1 | Form-UX | Chung | Có: min/max | Không | game-ui-kit/forms/wireframe.json:63-71 |
| A261 | full.screens (bắt buộc, nhiều): từ màn của kit + catalog, mỗi màn có mô tả/đính kèm; thêm màn khác lặp lại | Form-UX | Chung | Có | Không | game-ui-kit/forms/full.json:7-15 |
| A262 | full.prototype và full.options (1–5) chỉ hiện khi lệnh là wireframe | Form-UX | Chung | Có: show_if context command | Không | game-ui-kit/forms/full.json:17-37 |
| A263 | full.common: yêu cầu chung cho mọi màn, có ảnh ref | Form-UX | Chung | Có | Không | game-ui-kit/forms/full.json:39-45 |
| A264 | mockup.wireframe (bắt buộc, files, cho phép link): điền sẵn từ kit:wireframes; mỗi file có Tên màn (để trống Codex đoán) và Mô tả màn | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:7-18 |
| A265 | mockup.prototype_screens (bắt buộc khi input_mode=prototype): chọn màn thực tế, có ghi chú/ảnh/thêm màn | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:20-29 |
| A266 | mockup.kit (bắt buộc): Có (bắt đính kèm UI kit: ảnh, PSD, TTF/OTF, ZIP/RAR, folder) / Không | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:31-40 |
| A267 | mockup.start (khi không kit): reference (bắt đính kèm) / describe | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:42-53 |
| A268 | mockup.colors, theme, ui_style: hiện khi start có; theme và ui_style bắt buộc chỉ khi describe | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:55-80 |
| A269 | mockup.style_note: luôn hiện, gợi ý theo ui_style | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:82-89 |
| A270 | mockup.background (bắt buộc): provided / extract_demo / from_kit (chỉ khi có kit) / generate, có mô tả thêm | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:91-103 |
| A271 | mockup.background_targets: kích thước/tỷ lệ cần hỗ trợ, tùy chọn; trống = màn chuẩn, điện thoại dài, tablet theo hướng setup | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:105-110 |
| A272 | mockup.options (bắt buộc): 1–5, mặc định 1, áp dụng cả màn đầu và màn tiếp | Form-UX | Chung | Có | Không | game-ui-kit/forms/mockup.json:112-120 |
| A273 | Hint mockup: chỉ tạo UI kit sprite khi user yêu cầu riêng | Ranh giới quyền | Chung | Không | Không | game-ui-kit/forms/mockup.json:115 |
| A274 | revise.versions (bắt buộc, nhiều): từ kit:previews; mỗi bản bắt buộc mô tả sửa, có ảnh minh họa + ghi chú từng ảnh | Form-UX | Chung | Có | Không | game-ui-kit/forms/revise.json:7-16 |
| A275 | revise.common: ý sửa chung + ảnh dùng chung, tùy chọn | Form-UX | Chung | Có | Không | game-ui-kit/forms/revise.json:18-26 |
| A276 | export.source (bắt buộc): provided / existing | Form-UX | Chung | Có | Không | game-ui-kit/forms/export.json:7-23 |
| A277 | export.screens (khi provided): PNG/JPG/WebP/PSD/ZIP, mỗi ảnh một phiên bản, cùng tên màn cho nhiều phiên bản được; kích thước đọc từ ảnh | Form-UX | Chung | Có | Không | game-ui-kit/forms/export.json:25-49 |
| A278 | export.layouts (khi existing): chọn màn và phiên bản từ kit:mockups | Form-UX | Chung | Có | Không | game-ui-kit/forms/export.json:51-62 |
| A279 | export.format (bắt buộc, nhiều): ui_kit, components_psd, screen_psd, unity, zip | Form-UX | Chung | Có | Không | game-ui-kit/forms/export.json:64-96 |
| A280 | zip phải chọn cùng ít nhất một loại file khác | Quy tắc cứng | Chung | Có: validate format | Không | game-ui-kit/forms/export.json:93 |
| A281 | export.photoshop (bắt buộc khi chọn PSD): từ host:photoshop hoặc đường dẫn Photoshop.exe | Form-UX | Chung | Có | Không | game-ui-kit/forms/export.json:98-115 |
| A282 | Form kiểm và tự cấu hình tắt cảnh báo chạy script cho bản Photoshop chọn; báo cần mở lại | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/forms/export.json:101 |
| A283 | export.background (bắt buộc khi PSD): image (Smart Object) / redraw (shape+effect); hỏi lại mỗi lần export PSD | Form-UX | Chung | Có | Không | game-ui-kit/forms/export.json:117-141 |
| A284 | Background ảnh giữ đủ phần đã mở rộng cho nhiều tỷ lệ màn hình | Quy tắc cứng | Chung | Có: kích thước master ≥ vùng phủ đa tỷ lệ | Không | game-ui-kit/forms/export.json:120 |
| A285 | export.background_targets (thực chất "Yêu cầu thêm"): kích thước màn, phần ảnh giữ, font, cách đặt tên/nhóm; trống thì phân loại theo nội dung game | Form-UX | Chung | Có | Không | game-ui-kit/forms/export.json:143-148 |

## 10. $setup

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A286 | `state.py begin setup`, tạo kit theo quy tắc chọn kit | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:147 |
| A287 | Mở form setup với `--out briefs/setup.json` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:148 |
| A288 | Setup thu input mode, hướng/size, thể loại, gameplay, MREC/Banner, lề thiết kế, 1 link Figma, 2 folder | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:148 |
| A289 | Chế độ prototype bắt buộc project path và các đích (Figma + 2 folder) | Quy tắc cứng | Chung | Có: schema | Không | game-ui-kit/SKILL.md:148 |
| A290 | Điền sẵn dữ kiện quan sát được và lựa chọn trước của user; giữ draft | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:148 |
| A291 | Prototype: Setup tự điền hướng/kích thước, thể loại từ khảo sát hoặc setup dự án, vẫn cho sửa | Form-UX | Chung | Có | Không | README.md:40 |
| A292 | Prototype: khảo sát/chơi và chụp đúng phạm vi yêu cầu | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:149 |
| A293 | Viết inventory màn/case thực tế | Quy trình | Chung | Có: file inventory tồn tại | Không | game-ui-kit/SKILL.md:149 |
| A294 | Ghi gameplay/luồng hiện tại lên file Figma đã cấu hình | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:149 |
| A295 | Case không truy cập được: ghi trung thực; không âm thầm sửa gameplay để chụp | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:149 |
| A296 | Nếu phạm vi bắt đầu ở mockup, cải thiện layout ở mockup, không ép làm wireframe | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:149 |
| A297 | `state.py done` sau khi đã submit cấu hình và có output khảo sát được yêu cầu | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:150 |
| A298 | Xác nhận kết quả thật và thêm gợi ý | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:150 |
| A299 | Wireframe và mockup gen dùng `size` của setup | Quy tắc cứng | Chung | Có: kích thước ảnh == setup size | Không | game-ui-kit/SKILL.md:152 |
| A300 | Export độc lập dùng kích thước/hướng thật của từng ảnh | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:152 |
| A301 | Mô tả thể loại trong catalog.md và gameplay quyết định tone và layout | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:152 |
| A302 | Thể loại tự nhập (Lựa chọn khác) dùng `game_type_description` thay catalog | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:152 |
| A303 | Setup bắt buộc cho `$wireframe`, `$mockup`; tùy chọn cho `$export` | Quy tắc cứng | Chung | Có | Có | game-ui-kit/SKILL.md:55 |
| A304 | Setup thu link Figma + 2 folder demo; tái dùng setup qua các chat | Quy trình | Chung | Có | Không | commands/setup/SKILL.md:3 |

## 11. $wireframe

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A305 | Wireframe dựng từ layout bằng trình duyệt headless: card bo góc, icon, thang chữ rõ, progress/tab bar thật, chữ thật | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:156 |
| A306 | Wireframe không dùng image generation và không có art | Quy tắc cứng | Chung | Có: không có lời gọi image_gen trong lệnh wireframe | Có | game-ui-kit/SKILL.md:156 |
| A307 | `uikit.py wireframe` dùng Edge hoặc Chrome | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:156 |
| A308 | Không có trình duyệt: in `WARNING NO_BROWSER`, vẽ box thường; phải báo user | Quy tắc cứng | Chung | Có: bắt warning | Không | game-ui-kit/SKILL.md:156 |
| A309 | Lần chạy mới: đưa ngay 2 lựa chọn scope trước khi mở form màn | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:158 |
| A310 | User đã nêu 1 màn hoặc nhiều màn: đi thẳng bước 1 hoặc bước 4 | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:158 |
| A311 | Nhiều màn chỉ cần `$setup`; không cần wireframe đầu, concept hay duyệt art style | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:158 |
| A312 | RESUME/CONTINUE: giữ scope và bước đang chờ | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:158 |
| A313 | 1 màn: mở form wireframe `--out briefs/wireframe/_new.json`, đổi tên thành `<screen>.json`, ghi đè bản cũ | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:159 |
| A314 | Viết `options` layout thành `mockups/<screen>__v1.json`, `__v2`... rồi chạy `uikit.py wireframe --screen` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:160 |
| A315 | Xem từng ảnh trong preview/wireframes/ rồi mới hiện | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:160 |
| A316 | Các option phải khác nhau thật sự; nói một dòng khác thế nào | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:160 |
| A317 | Sau khi hiện wireframe (1 màn, batch, và sau mỗi lần sửa) phải hỏi sửa tiếp | Quy tắc cứng | Chung | Có: state có question sau render | Không | game-ui-kit/SKILL.md:161 |
| A318 | Ghi step `waiting for wireframe revision choice` rồi mở câu hỏi "Bạn có muốn chỉnh sửa tiếp không?" đúng 2 lựa chọn Có/Không | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:161 |
| A319 | Dùng `request_user_input_async` khi có | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/SKILL.md:161 |
| A320 | Khi câu hỏi sửa chờ: không kết thúc lệnh, không gợi ý `$mockup` | Quy tắc cứng | Chung | Có | Có | game-ui-kit/SKILL.md:161 |
| A321 | Có → form revise; Không → hoàn tất bước 5 | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:162-163 |
| A322 | Revise: `--out briefs/revise.json --kind wireframes --screens <s1,s2>` liệt kê mọi màn vừa hiện | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:164 |
| A323 | Record revise có `versions` (layout, change, files) và `common` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:164 |
| A324 | Xem mọi ảnh đính kèm, chỉ sửa layout được tick, vẽ và hiện lại, rồi hỏi lại | Quy tắc cứng | Chung | Có: diff layout chỉ ở bản tick | Không | game-ui-kit/SKILL.md:164 |
| A325 | Câu hỏi scope "Bạn muốn làm tiếp theo cách nào?" đúng 2 lựa chọn, hỏi đầu lượt hoặc khi user muốn thêm màn | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:165 |
| A326 | Menu scope không thay thế câu hỏi sửa sau kết quả | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:165 |
| A327 | "Làm nhiều màn · Ít chi tiết hơn": batch, tập trung tính năng cốt lõi, dùng pattern chung cho nhất quán | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:166 |
| A328 | "Làm 1 màn · Chi tiết hơn": pass riêng về layout và chi tiết trước khi hiện | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:167 |
| A329 | Nhiều màn: mở form `full` `--out briefs/wireframe/full.json` khi lệnh hiện tại là wireframe | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:168 |
| A330 | Vẽ mọi màn chọn theo size/hướng setup, số option của batch, ghi chú/ảnh từng màn và yêu cầu chung | Quy tắc cứng | Chung | Có: số file option == options | Không | game-ui-kit/SKILL.md:168 |
| A331 | Batch không kế thừa số option của màn đơn trước, không yêu cầu wireframe có sẵn | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:168 |
| A332 | Batch: xem và hiện mọi ảnh rồi về câu hỏi sửa; không nhảy thẳng tới hoàn tất hay `$mockup` | Quy tắc cứng | Chung | Có | Có | game-ui-kit/SKILL.md:168 |
| A333 | Kết quả (sau khi user không sửa nữa): liệt kê mọi đường dẫn ảnh trong preview/wireframes/ | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:169 |
| A334 | Không hiện/giao layout JSON | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:169 |
| A335 | Batch dùng lựa chọn prototype của batch; màn đơn dùng lựa chọn của form màn | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:169 |
| A336 | Prototype = Có: chỉ lúc này thêm `goto` vào nút chuyển màn, chạy `uikit.py flow --wireframe --start <màn đầu>`, đưa đường dẫn demo/index.html | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:169 |
| A337 | Prototype gồm mọi màn đã chọn; dùng biến thể đã chọn hoặc option đầu; nói rõ demo dùng option nào | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:169 |
| A338 | Rồi `state.py done` và thêm gợi ý `$wireframe` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:169 |
| A339 | Layout viết theo references/mockup.md, ở size setup | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:173 |
| A340 | Vùng làm tên `group`: dọc Top/Middle/Bottom; ngang Top/Left/Right/Bottom | Quy tắc cứng | Chung | Có: group ∈ tập cho phép | Không | game-ui-kit/SKILL.md:173 |
| A341 | Vùng trống do model quyết định | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:173 |
| A342 | Element chưa tồn tại vẫn được dùng ở wireframe | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:173 |
| A343 | Theo mức tối thiểu từng màn trong references/prompts.md để màn thể hiện đúng mục đích | Tư duy thiết kế | Chung | Có: so danh sách element bắt buộc theo loại màn | Không | game-ui-kit/SKILL.md:173 |
| A344 | Mỗi item có `wf` (kind) và `icon` để vẽ như control thật | Quy tắc cứng | Chung | Có: schema layout | Không | game-ui-kit/SKILL.md:175 |
| A345 | Tiền tệ = `pill` + `coins`/`gem`; hành động chính = `button_primary`; tính năng phụ = `icon_button` có caption ngắn | Quy tắc cứng | Chung | Có: lint layout | Không | game-ui-kit/SKILL.md:175 |
| A346 | Thanh đáy = `bar` chứa `tab`, đúng một `selected`; tiến độ = `progress` có `fill`; art = `image` | Quy tắc cứng | Chung | Có: lint layout | Không | game-ui-kit/SKILL.md:175 |
| A347 | Viết chữ thật người chơi thấy; tên element chỉ dành cho layout nguồn | Quy tắc cứng | Chung | Có: text không trùng tên element | Không | game-ui-kit/SKILL.md:176 |
| A348 | Phân cấp: một `title` lớn, `label` nhỏ trên section, giá trị in đậm, dòng phụ `text`; ít cỡ chữ, nhất quán | Tư duy thiết kế | Chung | Có: đếm số cỡ chữ, số title | Không | game-ui-kit/SKILL.md:177 |
| A349 | Không viết chữ luồng trên màn (vd "> shop", "gem > shop") | Quy tắc cứng | Chung | Có: regex ">" trong label | Không | game-ui-kit/SKILL.md:178 |
| A350 | `goto` chỉ thêm ở bước 5 khi form nói có prototype | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:178 |
| A351 | Liên kết chỉ hiện ở demo/index.html và preview/flow.png, không trên wireframe | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:178 |
| A352 | Ô chức năng gợi ý mô tả chung ngắn theo màn để user duyệt; chi tiết vùng điền bên dưới | Form-UX | Chung | Có | Không | README.md:57 |
| A353 | Sau khi user chọn Không mới gợi ý `$mockup` | Quy tắc cứng | Chung | Có | Có | README.md:63 |
| A354 | Wireframe dựng HTML rồi chụp bằng Edge/Chrome chạy ngầm | Công cụ-kỹ thuật | Chung | Có | Không | README.md:65 |

## 12. $mockup — demo, chốt, register

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A355 | Đọc references/mockup-execution.md cho preflight, khôi phục lỗi, lỗi hình học lặp, kiểm tiến độ có giới hạn | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:182 |
| A356 | Áp dụng cho demo đầu, màn sau và bản sửa; giữ số ảnh, approval và ranh giới production | Quy tắc cứng | Chung | Có: đếm ảnh gen ≤ options | Có | game-ui-kit/SKILL.md:182 |
| A357 | Giữ số option demo đã lưu và giới hạn ảnh/approval | Quy tắc cứng | Chung | Có | Có | commands/mockup/SKILL.md:8 |
| A358 | **Chốt demo/Chốt concept** duyệt đúng ảnh hiện tại | Quy tắc cứng | Chung | Có: hash ảnh approved == ảnh đang hiện | Không | game-ui-kit/SKILL.md:184 |
| A359 | Chốt tự động khởi động archive/Figma sync đã cấu hình và chuẩn bị reference nội bộ | Quy trình | Chung | Có: state có job sync sau approve | Không | game-ui-kit/SKILL.md:184 |
| A360 | Lưu nguồn full-res và close-up hữu ích dần dần, không cần yêu cầu sprite hay review từng component | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:184 |
| A361 | Dùng chúng làm ảnh input thật cho lần gen/edit sau | Tư duy thiết kế | Chung | Có | Có | game-ui-kit/SKILL.md:184 |
| A362 | Chốt demo KHÔNG yêu cầu giao PSD/Unity/ZIP hay bộ kit production đầy đủ | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:184 |
| A363 | Chọn draft, submit form, hay style reference KHÔNG phải chốt demo | Quy tắc cứng | Chung | Có: approve chỉ qua workflow.py approve | Không | game-ui-kit/SKILL.md:184 |
| A364 | Mở form mockup `--out briefs/mockup/_new.json` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:186 |
| A365 | Một số demo mỗi màn (`options` 1–5) dùng cho cả demo style đầu và màn sau; không hỏi số concept riêng | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:186 |
| A366 | Mỗi wireframe upload hoặc link là một màn trong `screens` có label, note, file hoặc url | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:186 |
| A367 | Wireframe có sẵn trong kit được điền sẵn; có thể chỉ gửi link hoặc kết hợp upload | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:186 |
| A368 | Prototype mode: form liệt kê màn thực tế trong `prototype_screens`; screenshot là tham chiếu chức năng tùy chọn | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:187 |
| A369 | Prototype mode: user chọn scope, không phải gửi wireframe riêng | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:187 |
| A370 | Cải thiện layout trong mockup khi chọn đường đó | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:187 |
| A371 | Giữ mọi màn đã chọn trong hàng đợi; bắt đầu bằng màn đại diện khi style chưa duyệt | Quy trình | Chung | Có: queue trong state | Không | game-ui-kit/SKILL.md:187 |
| A372 | Link wireframe: mở bằng connector/trình duyệt và xem frame đúng | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:188 |
| A373 | Dùng mô tả và ảnh trong `field_files.note` dưới `answers.wireframe.value` để định vị frame | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:188 |
| A374 | Không mở được link: báo user, tiếp tục bằng mô tả/reference nếu đủ; nếu vẫn cần thì xin link truy cập được hoặc ảnh | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:188 |
| A375 | Màn không tên: tự đặt từ frame/mô tả/ảnh và nói đã đặt tên gì | Quy trình | Chung | Có: brief có screen sau xử lý | Không | game-ui-kit/SKILL.md:189 |
| A376 | Nhiều version cùng màn: dùng bản user xác nhận rõ; chỉ hỏi khi vẫn mơ hồ | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:190 |
| A377 | Đổi tên brief thành `briefs/mockup/<màn đầu>.json` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:191 |
| A378 | Bắt đầu bằng màn đại diện cho hướng đã chọn, ưu tiên các thách thức thiết kế khác nhau trong hàng đợi | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:191 |
| A379 | Trước demo đầu: review hướng visual theo design-decisions.md | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:192 |
| A380 | Chọn màn đại diện bao các quyết định thiết kế khác nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:192 |
| A381 | Truyền nguồn màn/component đã chốt kèm vai trò và invariant rõ ràng vào lời gọi gen/edit | Quy tắc cứng | Chung | Có: log tham số gen có roles/invariants | Có | game-ui-kit/SKILL.md:192 |
| A382 | Kiểm fidelity sau gen | Quy trình | Chung | Không | Có | game-ui-kit/SKILL.md:192 |
| A383 | Screenshot prototype mô tả chức năng; cải thiện bố cục trừ khi wireframe đã duyệt khoá nó | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:192 |
| A384 | Duyệt demo, lập anchor, archive/sync/reference trong cùng task | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:192 |
| A385 | `concept_count` đã bỏ, chỉ là dữ liệu lịch sử, không phải số đếm khác | Quy tắc cứng | Chung | Có: schema bỏ qua concept_count | Không | game-ui-kit/SKILL.md:192 |
| A386 | Sau mỗi lần chốt demo: menu **Làm tiếp demo màn khác** / **Tạo UI kit sprite** / **Dừng tại demo** | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:193 |
| A387 | Tin nhắn đã chọn thì làm luôn | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:193 |
| A388 | Làm tiếp: giữ style màn đầu làm anchor | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:194 |
| A389 | Tạo UI kit sprite: chuẩn bị kit production, dùng lại master nội bộ đã có | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:195 |
| A390 | Dừng tại demo: hiện demo đã chốt + draft còn lại, lưu, `state.py done`; giữ approval để resume | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:196 |
| A391 | Dừng tại demo: không bắt đầu production, không tự vào export | Ranh giới quyền | Chung | Có | Không | game-ui-kit/SKILL.md:196 |
| A392 | Thêm màn: giữ lựa chọn 1/nhiều màn và chờ trả lời | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:197 |
| A393 | Thêm màn: dùng brief trong hàng đợi, nếu không mở form `full` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:197 |
| A394 | Checkbox màn trong full phải liệt kê màn/brief/demo thực tế của project và trạng thái; catalog chung chỉ là fallback | Quy tắc cứng | Chung | Có: options_from kit trước catalog | Không | game-ui-kit/SKILL.md:197 |
| A395 | Kế thừa style, background, `options` không hỏi lại | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:197 |
| A396 | Chọn hình thức và bố cục theo vai trò màn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:197 |
| A397 | Gen demo nhất quán từ reference đã chốt cố định, giữ nhận diện/chi tiết và tỷ lệ an toàn cho Unity | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/SKILL.md:197 |
| A398 | Dùng layer có sẵn trực tiếp khi phù hợp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:197 |
| A399 | Review từng demo riêng; duyệt màn này không duyệt màn khác, không thay anchor đầu | Quy tắc cứng | Chung | Có: approval per screen | Không | game-ui-kit/SKILL.md:197 |
| A400 | Pattern chung không chia sẻ approval | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:338 |
| A401 | Lưu `briefs/mockup/demos.json` có style_anchor đầu, draft/approval từng màn, `internal_sprites` và `sprite_production` riêng | Công cụ-kỹ thuật | Chung | Có: schema | Không | game-ui-kit/SKILL.md:207 |
| A402 | Dùng `workflow.py approve` cho approval thật: snapshot chính xác, ảnh canonical, brief tương thích, copy folder, sync remote chờ | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:207 |
| A403 | Registry component/nguồn nội bộ: `style/reusable_components.json`; hàng đợi kiểm không bắt dán crop vào demo sau | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:207 |
| A404 | Bản sửa giữ version đã chốt trước và nguồn; draft mới chưa duyệt tới khi chốt rõ | Quy tắc cứng | Chung | Có: versioning bất biến | Không | game-ui-kit/SKILL.md:207 |
| A405 | Thiếu yêu cầu production ngoài không chặn chuẩn bị reference nội bộ | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:207 |
| A406 | Demo thiết kế và kết quả ghép sprite được lưu riêng để đối chiếu | Quy tắc cứng | Chung | Có | Không | README.md:71 |
| A407 | Chốt demo chưa bắt đầu tạo sprite | Ranh giới quyền | Chung | Có | Không | README.md:70 |
| A408 | $mockup: dùng màn thật, reference đã chốt, backdrop popup dim, tỷ lệ/9-slice sẵn cho Unity; dùng $export cho giao file | Quy trình | Chung | Không | Có | commands/mockup/SKILL.md:3 |

## 13. Style anchor / Screen demos / Brief

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A409 | Mọi thứ lấy từ form và chỉ dẫn rõ trong chat; không hỏi lại điều form đã trả lời | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:290 |
| A410 | Xem reference local trước | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:290 |
| A411 | Ghi cho mỗi nguồn: thuộc tính/vùng liên quan, điều không mượn, là cảm hứng/xử lý cần giữ/component dùng y nguyên, nguồn nào thắng khi xung đột | Tư duy thiết kế | Chung | Có: schema source record | Không | game-ui-kit/SKILL.md:290 |
| A412 | Tách UI, ngoại hình gameplay/world, layout, background khi thẩm quyền khác nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:290 |
| A413 | Dùng brief/style guide hiện có, không bắt thêm form | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:290 |
| A414 | Vai trò reference: style (nét, hình, chất liệu → style/references/), layout (quan hệ không gian/hình học theo phạm vi duyệt → `reference` của layout), function (control phải có → style/function_reference/) | Tư duy thiết kế | Chung | Có: kiểm vị trí lưu theo role | Không | game-ui-kit/SKILL.md:292-296 |
| A415 | Đề xuất tone từ gameplay, brief, reference rồi qua bước duyệt visual | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:298 |
| A416 | Resume dùng lại hướng đã ghi | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:298 |
| A417 | Quyền tự quyết chỉ áp dụng art direction chưa được chỉ định | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:300 |
| A418 | Mockup cung cấp làm target hoặc concept đã duyệt là chuẩn bố cục; không diễn giải lại chỉ để hợp asset dùng chung | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:300 |
| A419 | Cân nhắc game: thể loại, khán giả, mood, màu cảnh; UI đọc được trên cảnh và cùng thế giới | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:304 |
| A420 | Cân nhắc reference: màu và surface treatment UI có sẵn và độ hợp game | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:305 |
| A421 | Art kit dùng lại: art mới phải đứng cạnh nó thành một bộ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:306 |
| A422 | Chọn nguồn palette: thế giới game, một reference, hoặc ghép nhiều nguồn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:308 |
| A423 | Quyết định surface treatment (đặc, trong mờ, outline) vì palette không đủ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:308 |
| A424 | Ghi nguồn và lý do vào style/style_guide.md; nói user 1–2 dòng | Quy trình | Chung | Có: style_guide có mục source/reason | Không | game-ui-kit/SKILL.md:308 |
| A425 | Ghi palette bằng `uikit.py palette` (lấy mẫu ảnh có `--region` hoặc `--hex`) | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:310-317 |
| A426 | Xem preview/palette.png; thu hẹp region nếu lấy nhầm màu | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:319 |
| A427 | Chỉ dùng màu palette trong prompt sheet, nền layout và chữ | Quy tắc cứng | Chung | Có: kiểm hex trong layout ∈ palette | Có | game-ui-kit/SKILL.md:319 |
| A428 | Khi đã có sprite, chỉ đổi palette khi đổi tone có chủ ý (sprite cũ phải gen lại) | Quy tắc cứng | Chung | Có: cảnh báo khi palette.json đổi sau khi có elements | Không | game-ui-kit/SKILL.md:319 |
| A429 | Tạo số demo đã duyệt cho một màn đại diện | Quy trình | Chung | Có | Có | game-ui-kit/SKILL.md:332 |
| A430 | Dùng wireframe đã duyệt nếu có; screenshot prototype chỉ xác lập chức năng và state | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:332 |
| A431 | Prompt concept theo references/prompts.md lập style mới hoặc gen lại từ nguồn đã chốt | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/SKILL.md:332 |
| A432 | Chọn chữ tiếng Anh theo quy tắc mockup-copy và nguồn background đã chọn | Ngôn ngữ | Chung | Không | Không | game-ui-kit/SKILL.md:332 |
| A433 | Lưu concept vào style/concepts/ tên riêng như `home__concept_1.png` và hiện | Công cụ-kỹ thuật | Chung | Có: regex tên | Không | game-ui-kit/SKILL.md:334 |
| A434 | Nhiều concept: hỏi chọn bản nào; một concept: dùng làm draft; ghi đường dẫn draft vào step | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:334 |
| A435 | Review draft: hiện ảnh, đưa **Sửa demo** và **Chốt demo** (chấp nhận nhãn cũ Sửa/Chốt concept) | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:335 |
| A436 | Sửa demo: `revise --kind concepts --screens <draft_stem> --out briefs/mockup/concept_revisions/<draft_stem>.json` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:335 |
| A437 | Áp edit lên draft nhưng giữ layout wireframe đã xác nhận | Quy tắc cứng | Chung | Không | Có | game-ui-kit/SKILL.md:335 |
| A438 | Lưu bản sửa tên mới, ghi path, hiện, lặp review | Quy tắc cứng | Chung | Có: không ghi đè file cũ | Không | game-ui-kit/SKILL.md:335 |
| A439 | Chốt: `workflow.py approve` ảnh chính xác, chạy/kiểm Figma update và chuẩn bị reference | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:336 |
| A440 | Style guide đầu gồm palette, chất liệu, góc, viền, ánh sáng, icon, typography, ràng buộc resize | Quy tắc cứng | Chung | Có: kiểm các heading trong style_guide.md | Không | game-ui-kit/SKILL.md:336 |
| A441 | Approval sau giữ anchor đầu và lịch sử nguồn; chỉ thay đổi thiết kế đã duyệt mới cập nhật chuẩn | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:336 |
| A442 | Draft chưa chốt rõ thì vẫn ở review | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:336 |
| A443 | Screen demo: chỉ gen màn được chọn; anchor đầu cho ngôn ngữ hình ảnh, nguồn gốc đã chốt cho nhận diện component lặp | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/SKILL.md:338 |
| A444 | Mỗi màn có layout chức năng riêng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:338 |
| A445 | Ưu tiên edit cục bộ cho bố cục tốt; thao tác trực tiếp cho backdrop popup | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/SKILL.md:338 |
| A446 | Lưu bản theo version `style/concepts/<screen>__concept_<n>.png` | Công cụ-kỹ thuật | Chung | Có: regex | Không | game-ui-kit/SKILL.md:338 |
| A447 | So với nguồn cố định ở cùng kích thước hiển thị và zoom chi tiết | Quy trình | Chung | Có: script tạo board so sánh | Không | game-ui-kit/SKILL.md:338 |
| A448 | Assembly production so với demo đã chốt và xử lý `DETAIL_GAP` trước khi giao | Quy tắc cứng | Chung | Có: qa report | Không | game-ui-kit/SKILL.md:338 |
| A449 | Kit có sẵn cung cấp style, ảnh reference, sprite dùng được; gen demo không bị buộc cut-and-paste | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:340 |
| A450 | Mỗi màn hoàn chỉnh cần approval riêng trước production/giao ngoài | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:340 |
| A451 | Cut-and-paste mọi sprite có sẵn là tùy chọn khi gen demo | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:10 |
| A452 | Gen demo/revision mới từ ảnh nguồn đã chốt cố định và kiểm nhận diện/chi tiết | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/SKILL.md:10 |

## 14. Role A / Role B

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A453 | Form mockup quyết định role: A khi có UI kit, B khi không | Quy tắc cứng | Chung | Có: mockup.kit | Không | game-ui-kit/SKILL.md:222 |
| A454 | A: khi design demo dùng nguồn thật và hướng visual của kit làm reference | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:226 |
| A455 | A: được dùng trực tiếp sprite sạch khớp, nhưng cho phép gen lại theo reference; giữ bản gốc và kiểm nhận diện | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/SKILL.md:226 |
| A456 | A: chỉ dẫn rõ của user giữ một asset vẫn có hiệu lực | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:226 |
| A457 | A: dùng kit trước, tối đa; mỗi slot chọn element kit hợp vai trò nhất | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:228 |
| A458 | A: chỉ tạo element mới khi không có element kit hợp, không phải vì vẽ được khớp hơn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:228 |
| A459 | A: linh hoạt, ép element không hợp tệ hơn tạo mới | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:228 |
| A460 | A: liệt kê element mới với slot và lý do; thống nhất danh sách và số ảnh trước khi gen | Quy trình | Chung | Có: plan file được approve trước gen | Có | game-ui-kit/SKILL.md:228 |
| A461 | A: import sprite kit giữ tên file gốc | Quy tắc cứng | Chung | Có: manifest có original_name | Không | game-ui-kit/SKILL.md:229 |
| A462 | A: không đặt `name` trong layout cho sprite kit | Quy tắc cứng | Chung | Có: lint layout | Không | game-ui-kit/SKILL.md:229 |
| A463 | A: PSD và Unity đặt tên layer theo tên file của user, cùng tên mọi chỗ dùng, để không lặp resource | Quy tắc cứng | Chung | Có: kiểm tên layer == original_name | Không | game-ui-kit/SKILL.md:229 |
| A464 | A: mỗi màn kiểm theo mức tối thiểu trong prompts.md; kit thiếu phần riêng thì tạo, không lấp bằng panel/nút generic | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:230 |
| A465 | A: element mới dùng 2–4 sprite cùng family làm style reference | Quy tắc cứng | Chung | Có: đếm ref trong lời gọi gen | Có | game-ui-kit/SKILL.md:231 |
| A466 | A: element mới vào folder family tương ứng (vd nút mới vào buttons/) và đặt tên theo quy tắc | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:231 |
| A467 | A: chỉ element mới được tên mới | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:231 |
| A468 | A: mô tả kit trong form cho biết mục đích và cách dùng kit | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:232 |
| A469 | B: dùng mọi file reference; ghi chú quyết định là layout hay art style; mặc định art style | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:237 |
| A470 | B: mô tả dùng màu, theme, UI style + mô tả catalog, ghi chú; đưa vào style guide và mọi prompt | Quy tắc cứng | Chung | Có: grep prompt có palette/style | Có | game-ui-kit/SKILL.md:238 |
| A471 | B: style tự nhập dùng `ui_style_description` thay catalog | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:238 |
| A472 | B: có reference thì câu style tùy chọn; trống lấy từ reference; đã trả lời thì ghi đè reference | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:239 |
| A473 | B: nói một dòng lấy gì từ reference, gì từ câu trả lời | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:239 |
| A474 | B: demo đầu chốt làm style anchor; màn sau kế thừa, lưu demo đã chốt của màn làm `reference` production ở chế độ `keep` | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:240 |
| A475 | B: kiểm nhận diện và chi tiết độc lập với độ sắc nét output | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:241 |
| A476 | B: mỗi màn cần approval riêng trước production/giao | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:241 |
| A477 | B: sau yêu cầu sprite rõ: dựng bộ base trước đúng theo ui_kit_standard.md | Quy tắc cứng | Chung | Có: so danh sách base | Không | game-ui-kit/SKILL.md:242 |
| A478 | Bộ base: nút 6 màu + nút đặc biệt, popup, font, title frame 6 màu, background + pattern, icon chung, coin & gem 5 tier, shape chung, palette, reward frame, loading bar | Quy tắc cứng | Chung | Có: checklist base | Không | game-ui-kit/SKILL.md:242 |
| A479 | Shape vẽ bằng `shapes` không dùng image_gen | Quy tắc cứng | Chung | Có: nguồn sprite shape từ script | Có | game-ui-kit/SKILL.md:242 |
| A480 | Dùng và tái dùng base trên mọi màn; sau đó dựng phần riêng mỗi màn từ demo đã chốt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:242 |
| A481 | Không giới hạn màn khác theo những gì demo đầu có | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:242 |
| A482 | Base nhỏ, tránh gần-trùng; không bao giờ bỏ phần riêng của màn để tiết kiệm | Tư duy thiết kế | Chung | Có: dedupe ảnh gần giống (một phần) | Không | game-ui-kit/SKILL.md:242 |
| A483 | Báo số ảnh theo màn | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:242 |
| A484 | Không kit: dựng component nền theo ui_kit_standard.md + phần riêng mỗi màn để màn nào cũng có chi tiết riêng | Tư duy thiết kế | Chung | Không | Không | README.md:96 |
| A485 | Có kit: element kit giữ tên file gốc làm tên group trong PSD | Quy tắc cứng | Chung | Có | Không | README.md:94 |

## 15. Lập kế hoạch production (plan element)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A486 | Sau yêu cầu sprite rõ: ghi yêu cầu và phạm vi màn vào demo register | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:198 |
| A487 | Chỉ dùng demo đã chốt cho các màn đó; màn chưa chốt thì xong review demo trước | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:198 |
| A488 | Lên kế hoạch asset dùng chung và riêng từ demo đã chốt; nêu danh sách và số ảnh gen | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:198 |
| A489 | Dùng lại sprite kit có sẵn khi khớp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:198 |
| A490 | Approval sản xuất cho một số màn không tự bao gồm màn tương lai hay version demo đã sửa | Ranh giới quyền | Chung | Có | Không | game-ui-kit/SKILL.md:198 |
| A491 | Lập danh sách element từ mọi demo đã chốt trong phạm vi theo prompts.md | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:323 |
| A492 | Đặt tên element mới theo ui_kit_standard.md | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:323 |
| A493 | Chia thành sheet, báo plan và số ảnh | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:323 |
| A494 | Hai lớp: Base (font, nút chính, panel, bar, frame, nhỏ, tái dùng) và Screen-specific | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:325-326 |
| A495 | Không màn nào chỉ là panel base + một nút + chữ | Tư duy thiết kế | Chung | Có: đếm element riêng (PLAIN_SCREEN) | Không | game-ui-kit/SKILL.md:326 |
| A496 | Tiết kiệm tài nguyên chỉ áp dụng lớp base và gần-trùng, không lớp riêng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:328 |
| A497 | Dùng lại phần riêng sang màn khác chỉ khi cùng chức năng (vd một nút close cho mọi popup) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:328 |

## 16. Sprite — sheet, slice, 9-slice, compare

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A498 | Demo đã chốt tự cấp reference nội bộ và sprite tái dùng tùy chọn; không cần sheet sau mỗi approval | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:344 |
| A499 | Kit production ngoài chỉ dựng cho phạm vi yêu cầu, dùng sprite nguồn dùng được hoặc tái dựng trung thực theo demo | Ranh giới quyền | Chung | Không | Không | game-ui-kit/SKILL.md:344 |
| A500 | Tôn trọng số ảnh đã thống nhất; tránh gen lại asset production còn dùng được | Quy tắc cứng | Chung | Có: đếm lời gọi gen ≤ số đã thống nhất | Có | game-ui-kit/SKILL.md:344 |
| A501 | Một lời gọi image_gen mỗi sheet, theo template prompts.md, luôn đính style anchor | Quy tắc cứng | Chung | Có: log gen có anchor | Có | game-ui-kit/SKILL.md:346 |
| A502 | Lưu mỗi sheet `sheets/<sheet>.png` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:346 |
| A503 | Lên kế hoạch base trước phần riêng màn | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:348 |
| A504 | Một icon canonical thẳng đứng cho mọi biến thể lật/xoay; liệt kê base một lần, dùng transform trong game | Quy tắc cứng | Chung | Có: DUPLICATE_ICON | Không | game-ui-kit/SKILL.md:348 |
| A505 | Nghĩa/state khác nhau thì art riêng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:348 |
| A506 | Fill và track của loading bar trên cùng sheet để slice căn canvas | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:348 |
| A507 | `sheets/<sheet>.txt`: một tên mỗi dòng, trái→phải, trên→dưới | Quy tắc cứng | Chung | Có: số dòng == số element | Không | game-ui-kit/SKILL.md:350 |
| A508 | Xem sheet bằng mắt trước slice; gen lại nếu chồng nhau, chữ ngoài ý muốn, lệch anchor, thiếu | Quy trình | Chung | Không | Có | game-ui-kit/SKILL.md:352 |
| A509 | Lettering tiếng Anh theo kế hoạch là có chủ ý, không xoá/thay bằng chữ generic | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:352 |
| A510 | Slice: `uikit.py slice ... --canonical-icons` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:359 |
| A511 | Slice đọc alpha thật nếu có, không thì key nền phẳng | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:362 |
| A512 | Trim sát vùng nhìn thấy, chỉ thêm padding trong suốt để rộng/cao chia hết cho 4 | Quy tắc cứng | Chung | Có: w%4==0, h%4==0 | Không | game-ui-kit/SKILL.md:362 |
| A513 | Giữ kích thước chuẩn reward frame; loading bar cùng sheet có canvas chung | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:362 |
| A514 | `--canonical-icons` cho sheet mới gen; bỏ khi import art kit có sẵn | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:362 |
| A515 | `BACKGROUND_NOT_FLAT`: nền vẽ/checkerboard giả → gen lại trên nền key phẳng | Quy trình | Chung | Có | Có | game-ui-kit/SKILL.md:366 |
| A516 | `COUNT_MISMATCH`: mở sheet có nhãn trong preview/, sửa `--gap`, sửa .txt hoặc gen lại | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:367 |
| A517 | `DUPLICATE_ICON`: giữ icon canonical, dùng lại cho hướng tương đương | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:368 |
| A518 | Unity proportions và 9-slice theo reuse.md: scale (1,1,1), đồng tỷ lệ khi cần, rồi slice trục cho phép | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:370 |
| A519 | Giữ góc/độ dày viền theo scale đã chọn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:370 |
| A520 | Tách label/icon khỏi thân co giãn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:370 |
| A521 | Kiểm kích thước min/max thực tế | Quy trình | Chung | Có: render min/max | Không | game-ui-kit/SKILL.md:370 |
| A522 | Đặt border cho element slice-safe bằng `uikit.py nineslice --match` (popups, buttons; bars `--axis horizontal`) | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:372-377 |
| A523 | Tạo sprite disabled bằng `uikit.py states --match "buttons/btn_*"` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:379 |
| A524 | Dùng sprite nút thường cho phản hồi nhấn trong game | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:382 |
| A525 | Chỉ gen state riêng khi cần art khác (vd nút khoá có ổ khoá) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:382 |
| A526 | Tên nút gốc không có hậu tố state (vd `btn_yellow`) để state hoạt động | Quy tắc cứng | Chung | Có: regex tên | Không | game-ui-kit/SKILL.md:278 |
| A527 | Chạy `uikit.py compare` khi có art production mới, kể cả sau sheet đầu và TRƯỚC khi gen phần còn lại | Quy tắc cứng | Chung | Có: compare_report tồn tại trước lần gen sheet 2 | Có | game-ui-kit/SKILL.md:386 |
| A528 | compare so với palette.json, hoặc style_anchor/references/sprite import; về palette, độ sáng, bão hoà; ghi compare_report.json và preview/compare.png | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:392 |
| A529 | State dẫn xuất và element disabled bị bỏ qua khi compare; `--ref`, `--match` để mở rộng/thu hẹp | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:392 |
| A530 | Số liệu compare chỉ là sàng lọc; không đánh giá hình, viền, chất liệu, ánh sáng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:394 |
| A531 | Luôn xem preview/compare.png và tự đánh giá | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:394 |
| A532 | Flag có thể đúng (vd nút đỏ nguy hiểm); giải thích thay vì gen lại | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:394 |
| A533 | Kết quả sạch không chứng minh style khớp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:394 |
| A534 | Mỗi sprite canvas trong suốt cắt sát, rộng/cao chia hết 4, kiểm 9-slice nếu co giãn | Quy tắc cứng | Chung | Có | Không | README.md:126 |

## 17. Existing kit (import)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A535 | Artwork kit nằm trong inputs/ sau form, ZIP đã giải nén | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:275 |
| A536 | Sheet kit: copy vào sheets/, viết .txt bằng cách xem, rồi slice | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:277 |
| A537 | Sheet có nền vẽ hoặc element dính nhau bị script từ chối: báo, KHÔNG gen lại (sẽ thay art của user) | Quy tắc cứng | Chung | Có: không có lời gọi gen sau lỗi import | Có | game-ui-kit/SKILL.md:277 |
| A538 | Sprite rời: xem trước tên vì tên file thành tên element; tên gốc vẫn được ghi | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:278 |
| A539 | Đổi tên lúc import không đổi tên file của user | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:278 |
| A540 | `uikit.py import ... --prefix <family>`; mỗi family một prefix hoặc `--map` dạng `relative/file.png = buttons/btn_yellow` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:281-284 |
| A541 | File được copy không đổi | Quy tắc cứng | Chung | Có: hash | Không | game-ui-kit/SKILL.md:284 |
| A542 | PSD, JPG, định dạng khác bị bỏ qua và đếm; xin PNG nếu cần | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:284 |
| A543 | Xem kit, liệt kê element còn thiếu cho các màn, thống nhất danh sách và số ảnh | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:286 |
| A544 | Copy 2–4 sprite/màn đại diện vào style/references/, viết style_guide.md, dùng làm style anchor | Quy trình | Chung | Có: đếm file | Không | game-ui-kit/SKILL.md:286 |

## 18. Background / art / popup

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A545 | Khi review demo: kiểm bố cục cảnh/UI/foreground, giữ reference full-res và close-up | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:246 |
| A546 | Popup parent đã chốt giữ nguyên; chỉ bỏ chi tiết thừa ở vùng bị ảnh hưởng | Quy tắc cứng | Chung | Có: diff pixel ngoài vùng | Không | game-ui-kit/SKILL.md:246 |
| A547 | Production/export theo backgrounds.md: bỏ UI dính, tái dựng cảnh bị che, lên kế hoạch tỷ lệ, kiểm board sạch và overlay | Quy trình | Chung | Có: background.py check | Không | game-ui-kit/SKILL.md:246 |
| A548 | Crop có cảnh dính không phải sprite trong suốt | Quy tắc cứng | Chung | Có: kiểm alpha | Không | game-ui-kit/SKILL.md:246 |
| A549 | Dùng lại là ưu tiên, không phải giới hạn cố định số asset | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:248 |
| A550 | Đánh giá background/nhân vật dùng lại theo mockup/concept; khớp theme hay nhận diện nhân vật là chưa đủ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:248 |
| A551 | Framing, pose, crop, che khuất không khớp: lên biến thể hoặc gen lại trong phạm vi và số ảnh được phép | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/SKILL.md:248 |
| A552 | Theo "scene composition and asset fit" trước khi chọn asset và trước khi giao | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:248 |
| A553 | Trình bày mỗi mockup ở trạng thái tốt nhất với cảnh, chủ thể và UI mạch lạc | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:248 |
| A554 | Background provided: dùng file user, mỗi màn một file nếu có chỉ định; mockup đầy đủ phải tách và tái dựng trước; clean plate đi thẳng multisize | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:252 |
| A555 | extract_demo: dùng demo/reference đã gửi hoặc file đính kèm; xác định màn từ ảnh+ghi chú; chỉ hỏi khi nhiều nguồn mơ hồ; giữ nhận diện cảnh khi làm sạch/mở rộng | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:253 |
| A556 | from_kit: dùng background/pattern kit khi bố cục khớp; nếu không thì lên biến thể/nền mới và nêu số ảnh trước khi gen | Quy trình | Chung | Không | Có | game-ui-kit/SKILL.md:254 |
| A557 | generate: tạo nền mới theo art style | Quy trình | Chung | Không | Có | game-ui-kit/SKILL.md:255 |
| A558 | Ghi chú background của form áp dụng cho mọi nguồn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:257 |
| A559 | Multisize: dùng `background_targets` hoặc yêu cầu thiết bị đã có; không thì nêu phạm vi `background.default_targets(setup_size)`: base, 16:9, 20:9, 4:3 theo hướng setup | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:259 |
| A560 | Phạm vi mặc định là dải test được nêu, không phải hỗ trợ mọi thiết bị | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:259 |
| A561 | Tạo profile trong briefs/backgrounds/, liên kết `background_profile` trong layout, chạy `background.py check` có và không có UI overlay | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:259 |
| A562 | Hiện nhận diện background, ảnh sạch mở rộng và board multisize | Quy trình | Chung | Có: file tồn tại | Không | game-ui-kit/SKILL.md:259 |
| A563 | Uniform cover giữ tỷ lệ ảnh; xuất master đầy đủ, kích thước thật và hướng dẫn crop/căn cho Unity | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:259 |
| A564 | Chủ thể được bảo vệ hỏng hoặc bị UI che: chỉnh mở rộng/căn, tách chủ thể, hoặc đề xuất biến thể theo dải tỷ lệ | Quy trình | Chung | Có: check báo lỗi vùng bảo vệ | Không | game-ui-kit/SKILL.md:259 |
| A565 | Kiểm lại sau khi đổi background hoặc UI | Quy tắc cứng | Chung | Có: QA stale theo hash | Không | game-ui-kit/SKILL.md:259 |
| A566 | Mọi màn có background, không bao giờ màu phẳng placeholder | Quy tắc cứng | Chung | Có: kiểm layout có background ảnh | Không | game-ui-kit/SKILL.md:260 |
| A567 | Home: cảnh rõ có cảnh vật/đạo cụ hợp game, nền kit hợp, hoặc backdrop đồ họa trừu tượng; vùng sau control yên tĩnh hơn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:261 |
| A568 | HUD: gen ảnh cảnh gameplay theo art style đặt dưới HUD | Quy tắc cứng | Chung | Không | Có | game-ui-kit/SKILL.md:262 |
| A569 | Popup: giữ đúng parent đã chốt ở trạng thái trước popup và dim trực tiếp; blur tùy chọn chỉ khi thiết kế cần | Quy tắc cứng | Chung | Có: so pixel | Không | game-ui-kit/SKILL.md:263 |
| A570 | Popup: chỉ gen lớp popup trong suốt | Quy tắc cứng | Chung | Có: output gen có alpha | Có | game-ui-kit/SKILL.md:263 |
| A571 | Không bao giờ gen lại parent để thêm popup | Quy tắc cứng | Chung | Có: hash parent | Có | game-ui-kit/SKILL.md:263 |
| A572 | Không cộng dồn dim/blur từ bản dẫn xuất trước (áp một lần từ gốc) | Quy tắc cứng | Chung | Có: backdrop phải dẫn xuất từ ảnh approved gốc | Không | game-ui-kit/SKILL.md:263 |
| A573 | `uikit.py backdrop <parent> --dim 0.8 --blur 0` ghi `elements/backgrounds/bg_blur_<parent>.png` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:266-269 |
| A574 | Đặt làm `background` của overlay layout; chỉnh dim theo thiết kế; rebuild `--force` khi parent đổi | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:269 |
| A575 | Chỉ blur khác 0 khi bắt buộc | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:269 |
| A576 | Demo vẽ: xử lý trực tiếp PNG đã chốt, không thay bằng render production gần đúng | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:269 |
| A577 | Màn độc lập giữ độ sáng/nét bình thường | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:269 |
| A578 | Popup phủ đen 80% theo mặc định làm việc user yêu cầu; yêu cầu riêng được ưu tiên; áp hiệu ứng một lần | Quy tắc cứng | Chung | Có | Không | README.md:98 |
| A579 | Nhân vật/item: dùng art kit khi pose, phối cảnh, scale, phần thân, che khuất khớp; không thì biến thể/element mới giữ art style và nhận diện | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:270 |
| A580 | Không để vết cắt thân trơ ra trong cảnh mở | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:270 |
| A581 | Item hiển thị bằng art, không bằng chữ/mô tả dài | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:270 |
| A582 | Background/cảnh/nhân vật/item production là element, gen bằng image_gen sau yêu cầu production, nêu số ảnh trước | Quy trình | Chung | Không | Có | game-ui-kit/SKILL.md:271 |
| A583 | Đánh dấu `"role": "art"` trong layout | Quy tắc cứng | Chung | Có: lint | Không | game-ui-kit/SKILL.md:271 |
| A584 | Ảnh vẽ hoàn chỉnh được phép cho demo; mockup production cuối ghép từ sprite thật | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:271 |
| A585 | Nhận demo mockup: nhận diện nền/UI/vật thể cần tách, làm sạch nền, bổ sung phần bị che | Quy trình | Chung | Không | Không | README.md:100 |
| A586 | Trường hợp cần tách lớp hoặc nhiều biến thể phải báo cụ thể | Quy trình | Chung | Không | Không | README.md:100 |

## 19. Mockup assembly (production) và QA

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A587 | Dùng demo đã chốt làm `reference` chế độ `keep`; giữ bố cục, tỷ lệ, phân cấp, typography, chi tiết | Quy tắc cứng | Chung | Có: layout reference set + DETAIL_GAP | Không | game-ui-kit/SKILL.md:199 |
| A588 | Giữ layout wireframe gốc để tra | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:199 |
| A589 | Ghép sprite thật vào `mockups/<screen>__v*.json`, render `preview/mockups/<screen>__v*.png`, so demo, QA | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:199 |
| A590 | Demo vẽ là đích thiết kế; mockup ghép sprite là kết quả production; hiện cả hai | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:199 |
| A591 | **Sửa chữa tiếp** mở `revise --kind mockups`; sửa production theo demo đã chốt | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:199 |
| A592 | Yêu cầu đổi thiết kế đưa màn về review demo trước khi dựng lại sprite | Quy tắc cứng | Chung | Có: state chuyển về review | Không | game-ui-kit/SKILL.md:199 |
| A593 | Hỏi "Export không?" dạng lựa chọn | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:200 |
| A594 | Không export: hỏi "Sửa tiếp không?"; Có → revise `--kind mockups`, hiện, hỏi lại Export; Không → done | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:202 |
| A595 | Export từ mockup: cùng form/format/đóng gói như `$export`; `state.py done` mockup rồi `state.py begin export` cùng kit | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:203 |
| A596 | Không ép Unity, PNG hay component PSD khi không được chọn | Quy tắc cứng | Chung | Có: output ⊆ format | Không | game-ui-kit/SKILL.md:203 |
| A597 | Kết thúc export state khi output đã chọn được giao | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:203 |
| A598 | Mockup ghép từ sprite thật để user đánh giá bộ kit; chạy 9-slice trước | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:398 |
| A599 | Phân biệt screenshot chức năng với target layout đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:400 |
| A600 | Screenshot prototype không áp `keep`: nghĩ lại phân cấp, nhóm, bố cục theo style đã duyệt | Tư duy thiết kế | Chung | Có: layout từ screenshot không có mode keep | Không | game-ui-kit/SKILL.md:400 |
| A601 | Wireframe/concept duyệt rõ áp `keep` trong phạm vi đã duyệt | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:400 |
| A602 | Giữ chức năng bắt buộc; thay đổi gameplay đánh dấu riêng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:400 |
| A603 | Layout production dùng sprite thật, scale đồng tỷ lệ, 9-slice trục cho phép, không méo | Quy tắc cứng | Chung | Có: lint | Không | game-ui-kit/SKILL.md:400 |
| A604 | Số option trong form = số layout mỗi màn; báo tổng trước khi render bằng `uikit.py mockup --plan` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:402-405 |
| A605 | Có reference: xem, đo vị trí theo pixel của nó, đặt `reference` | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:411 |
| A606 | Reference khác kích thước: `resize-layout` scale không méo, báo lề trống cho user | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:411 |
| A607 | Chữ: áp mockup copy rules và typography cho concept và màn ghép | Ngôn ngữ | Chung | Không | Không | game-ui-kit/SKILL.md:413 |
| A608 | Chữ tiếng Anh thường để editable khi hỗ trợ; tiêu đề/biển/emblem trang trí ưu tiên PNG artwork | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:413 |
| A609 | Không áp live text lên lettering cách điệu; không render nhãn trùng lên PNG của nó | Quy tắc cứng | Chung | Có: lint text chồng lên sprite lettering | Không | game-ui-kit/SKILL.md:413 |
| A610 | Khớp FX chữ, đặt glyph trong mặt chính đo được, trừ bóng và đỉnh trang trí | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:413 |
| A611 | Font bắt buộc được nêu rõ thì tôn trọng | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:415 |
| A612 | Không thì so ứng viên kit/local/nguồn theo từng vai trò với demo | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:415 |
| A613 | Dùng font kit khi hợp, không vì nó có sẵn hay xếp đầu | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:415 |
| A614 | Bind đúng file/weight chọn; báo thay thế gần đúng trung thực; kiểm trên màn render | Quy tắc cứng | Chung | Có: binding trỏ file tồn tại | Không | game-ui-kit/SKILL.md:415 |
| A615 | Không mặc định mọi vai trò là Lilita One | Quy tắc cứng | Chung | Có: cảnh báo khi mọi role = Lilita One | Không | game-ui-kit/SKILL.md:415 |
| A616 | Cảnh báo thiếu font phải được giải quyết hoặc báo | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:415 |
| A617 | Kiểm glyph thành công không chứng minh khớp hình ảnh | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:415 |
| A618 | `PLAIN_SCREEN` đếm element/chữ riêng màn so với art; `DETAIL_GAP` so chi tiết với concept | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:417 |
| A619 | Điều tra tín hiệu: khôi phục chi tiết có nghĩa; không thêm ribbon/icon/trang trí chỉ để đạt điểm | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:417 |
| A620 | Màn đơn giản có chủ ý/popup chung có thể đúng; ghi lý do trong review | Quy trình | Chung | Có: review record có rationale | Không | game-ui-kit/SKILL.md:417 |
| A621 | Mất fidelity ở production vẫn phải sửa | Quy tắc cứng | Chung | Có: DETAIL_GAP | Không | game-ui-kit/SKILL.md:417 |
| A622 | Metric không xác lập phân cấp, ý nghĩa, chất lượng thiết kế | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:417 |
| A623 | Xem mỗi ảnh preview/mockups/ và `<screen>_variants.png`, `<screen>_vs_reference.png` | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:419 |
| A624 | Áp scene composition cho toàn ảnh ghép, không chỉ từng sprite | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:419 |
| A625 | Sửa chật, chồng, sai kích thước, warning bằng sửa layout (không tốn quota) rồi render lại | Quy trình | Chung | Có: warning list rỗng | Không | game-ui-kit/SKILL.md:419 |
| A626 | Sprite không hợp vai trò mà không méo: thay hoặc gen lại trong phạm vi/số đã duyệt; chỉ xin duyệt khi vượt | Ranh giới quyền | Chung | Có: đếm gen vs quota | Có | game-ui-kit/SKILL.md:419 |
| A627 | Kiểm sprite co giãn kỹ, nhất là kích thước nhỏ; xấu thì chỉnh `border_scale`/size, bar vẽ bằng `fill`, báo phần không sửa được | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:419 |
| A628 | image_gen lập demo đầu và gen demo/revision sau từ reference đã chốt | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/SKILL.md:421 |
| A629 | Revision cục bộ giữ layer không liên quan khi có | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:421 |
| A630 | Không bao giờ thay ảnh vẽ cả màn cho assembly production được yêu cầu | Quy tắc cứng | Chung | Có: mockup production phải có layout JSON + sprite | Không | game-ui-kit/SKILL.md:421 |
| A631 | Mỗi background cảnh: chạy profile check, xem board sạch và UI-overlay | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:425 |
| A632 | PASS hình học không chứng minh tái dựng sạch, bố cục, độ nhìn thấy sau UI | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/SKILL.md:425 |
| A633 | QA export phải khớp ảnh/profile/layout hiện tại; export theo profile dừng khi check cũ hoặc fail | Quy tắc cứng | Chung | Có: hash-based staleness | Không | game-ui-kit/SKILL.md:425 |
| A634 | Trước khi hiện: review toàn ảnh ghép; cắt thân lộ, đạo cụ lơ lửng, quan hệ cảnh/UI lệch là lỗi kể cả khi script pass | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:427 |
| A635 | Sửa trong giới hạn gen hiện có hoặc báo lỗi chưa xử lý, không trình bày như đã xong | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:427 |
| A636 | Chạy `uikit.py qa` trước khi hiện mockup ghép sprite | Quy tắc cứng | Chung | Có: qa_report mới hơn render | Không | game-ui-kit/SKILL.md:430-433 |
| A637 | Review demo-only dùng kiểm bằng mắt, không cần sprite hay QA production | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:433 |
| A638 | Xem contact_sheet.png, compare.png, preview/mockups/, preview/nineslice/ | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:433 |
| A639 | Kiểm canvas sprite, xử lý icon hướng trùng trước khi giao | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:433 |
| A640 | Gen lại một sheet tối đa 2 lần; sau đó dừng và báo, không tốn thêm quota | Quy tắc cứng | Chung | Có: đếm số lần gen mỗi sheet | Có | game-ui-kit/SKILL.md:433 |
| A641 | 9-slice `needs_review` = không có dải co giãn; gen lại với tâm trơn hơn hoặc báo cần làm border tay; không báo là sẵn sàng | Quy tắc cứng | Chung | Có: chặn giao khi needs_review | Có | game-ui-kit/SKILL.md:435 |
| A642 | Cảnh báo border lớn: chỉ đẹp gần kích thước gốc; giữ size đó hoặc gen lại góc nhỏ hơn | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:435 |

## 20. $export (độc lập và từ mockup)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A643 | `$export` là lệnh độc lập, không cần `$setup`, wireframe, mockup và không chạy chúng làm điều kiện | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:211 |
| A644 | Không bao giờ yêu cầu `$setup`, `$wireframe`, `$mockup` cho `$export` | Quy tắc cứng | Chung | Có | Có | commands/export/SKILL.md:6 |
| A645 | Coi file user gửi là mockup nguồn và giữ nguyên | Quy tắc cứng | Chung | Có: hash | Không | commands/export/SKILL.md:6 |
| A646 | Resolve/tạo session rồi `state.py begin export`; tôn trọng START/RESUME/CONTINUE, lưu step | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:213 |
| A647 | Ảnh đã gửi trong chat: `delivery.py add-source ... [--screen]` copy vào inputs/ không đổi bản gốc; không bắt gửi lại | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:214 |
| A648 | Export màn có sẵn: dùng trực tiếp | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:214 |
| A649 | Ghi step chờ form export và mở form export MỖI LẦN; chờ tới SUBMITTED | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:215 |
| A650 | Không có màn trong kit: form tự dùng ảnh cung cấp và ẩn câu nguồn; có cả hai thì cho chọn | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:215 |
| A651 | Hỗ trợ chọn nhiều output cùng lúc | Form-UX | Chung | Có | Không | game-ui-kit/SKILL.md:215 |
| A652 | PSD bắt buộc chọn rõ bản Photoshop local; form kiểm/cấu hình chạy script ngay, hiện sẵn sàng hoặc cần restart một lần trước khi submit | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:215 |
| A653 | PNG/UI kit hoặc Unity-only không cần cấu hình Photoshop | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:215 |
| A654 | Ảnh cung cấp: xem từng ảnh, đoán tên màn khi trống, cập nhật source entry | Quy trình | Chung | Có: mọi source có screen | Không | game-ui-kit/SKILL.md:216 |
| A655 | `delivery.py prepare` đọc kích thước từng ảnh và cấp tên layout | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:216 |
| A656 | `NEEDS_RECONSTRUCTION` là bước công việc: tiến hành tách và tái dựng theo export.md | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:216 |
| A657 | Export độc lập: không tạo setup, không diễn giải nguồn như concept chưa duyệt, không giao screenshot như component đã tách | Quy tắc cứng | Chung | Có: component giao không phải crop nguyên màn | Không | game-ui-kit/SKILL.md:216 |
| A658 | Theo export.md: tái dựng, background multisize, PSD/Unity đã chọn, tổ chức Base động, dedupe tài nguyên toàn cục, đóng gói | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:217 |
| A659 | Export từ kit có sẵn vào ở bước validate/reuse, tránh gen lại không cần thiết | Quy tắc cứng | Chung | Có | Có | game-ui-kit/SKILL.md:217 |
| A660 | Chạy check cho output đã chọn, build delivery, `state.py done` | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:218 |
| A661 | Trả lời cuối: file thật, hạn chế còn lại, số ảnh đã gen, gợi ý `$export` | Quy tắc cứng | Chung | Có: template báo cáo | Không | game-ui-kit/SKILL.md:218 |
| A662 | Export ghép màn từ sprite thật, dùng lại nguyên master đã chốt còn dùng được; quy tắc gen Mockup không thay quy trình này | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:10 |
| A663 | Quy tắc gen demo từ reference chỉ áp dụng `$mockup`; `$export` chỉ tái dựng phần thiếu/lỗi trong phạm vi xuất | Quy tắc cứng | Chung | Không | Không | README.md:44 |
| A664 | Chỉ export những gì form chung đã chọn | Quy tắc cứng | Chung | Có: output ⊆ format | Không | game-ui-kit/SKILL.md:439 |
| A665 | Áp quy tắc Photoshop cho cả yêu cầu PSD element UI/component độc lập, dùng reference đã duyệt | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:439 |
| A666 | `ui_kit` là một lựa chọn gộp; `delivery.py build` ghi sprite/font + PNG demo vừa ghép vào export/delivery/UI/ | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:443 |
| A667 | Tài nguyên chung vào `Base/<family thật>/`; riêng màn vào folder màn; ảnh hoàn chỉnh trong `demo/` | Quy tắc cứng | Chung | Có: kiểm cây delivery | Không | game-ui-kit/SKILL.md:443 |
| A668 | Không tạo folder rỗng hay bộ khung cố định | Quy tắc cứng | Chung | Có: không có thư mục rỗng | Không | game-ui-kit/SKILL.md:443 |
| A669 | Mỗi tài nguyên giống nhau xuất đúng một lần; màn dùng chung tham chiếu về đó | Quy tắc cứng | Chung | Có: hash dedupe trong delivery | Không | game-ui-kit/SKILL.md:443 |
| A670 | `uikit.py export --png-only` chỉ là helper render, không phải lựa chọn form | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/SKILL.md:443 |
| A671 | Unity (chỉ khi chọn): `uikit.py unity` ghi `export/unity/<layout>.json` gồm hierarchy, anchor suy luận, vị trí tương đối parent, size, sprite, border 9-slice, text, font, link | Công cụ-kỹ thuật | Chung | Có: JSON schema | Không | game-ui-kit/SKILL.md:444 |
| A672 | Chỉ ra anchor cần chỉnh; JSON là hướng dẫn ghép cho Unity | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:444 |
| A673 | ZIP thêm archive + báo cáo user chỉ chứa file đã chọn và phụ thuộc cần thiết; phải đi cùng output khác | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:445 |
| A674 | Báo cáo QA nội bộ là dữ liệu làm việc, không ngầm yêu cầu mọi format | Quy tắc cứng | Chung | Không | Không | game-ui-kit/SKILL.md:445 |
| A675 | Delivery: kiểm PSD đã lưu và render Photoshop thật; dùng `export/psd_report.json`; tính cả edit native sau đó | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:446 |
| A676 | Liệt kê file giao, fidelity đã kiểm, cảnh báo còn lại (font thiếu, effect lỗi), số ảnh đã gen | Quy tắc cứng | Chung | Có: template | Không | game-ui-kit/SKILL.md:446 |
| A677 | Gói UI kit: `UI/Base/<nhóm>/...` và `UI/<tên màn>/demo/...`, nhóm Base theo tài nguyên thật của game | Quy tắc cứng | Chung | Có | Không | README.md:92 |
| A678 | Form nhận ảnh, đọc kích thước riêng từng ảnh, nhận diện và dựng lại component, chữ, artwork, background | Quy trình | Chung | Không | Không | README.md:76 |
| A679 | Photoshop đang chạy với cấu hình cũ: form yêu cầu mở lại một lần rồi bấm Kiểm tra lại; chưa chạy script khi chưa sẵn sàng | Quy tắc cứng | Chung | Có | Không | README.md:78 |
| A680 | Mỗi lần export phải chọn lại Photoshop, kể cả chỉ có một bản | Quy tắc cứng | Chung | Có | Không | README.md:90 |
| A681 | Có thể nhập đường dẫn Photoshop bộ dò không tìm thấy | Form-UX | Chung | Có | Không | README.md:90 |
| A682 | Dùng đúng bản đã chọn; không chạy được thì báo lỗi | Quy tắc cứng | Chung | Có | Không | README.md:90 |
| A683 | Background ảnh dùng scale đồng tỷ lệ, crop phần dư; file Unity kèm kích thước master, cách căn, dữ liệu kiểm tra | Quy tắc cứng | Chung | Có | Không | README.md:100 |

## 21. PSD / Photoshop

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A684 | Theo photoshop.md trước khi dựng PSD | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:441 |
| A685 | Liệt kê bản cài bằng `scripts/photoshop.py`, bắt user chọn trước khi dựng; lưu object `photoshop` vào briefs/export.json | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:441 |
| A686 | Dùng bản đó cho PSD màn, component master, edit, kiểm | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:441 |
| A687 | `uikit.py psd` đọc lựa chọn và dừng khi thiếu/không hợp lệ; mở lại form để chọn | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:441 |
| A688 | Không fallback sang `Photoshop.Application` chung hay bản khác | Quy tắc cứng | Chung | Có: grep COM ProgID | Không | game-ui-kit/SKILL.md:441 |
| A689 | UI tái dùng dựng bằng shape layer native và layer effect | Quy tắc cứng | Chung | Có: kiểm loại layer trong PSD | Không | game-ui-kit/SKILL.md:441 |
| A690 | PSD khớp demo đã duyệt ít nhất 95% | Quy tắc cứng | Chung | Có: cần định nghĩa metric (SSIM/diff) trên render Photoshop | Không | game-ui-kit/SKILL.md:441 |
| A691 | Icon, decor, minh hoạ, VFX phức tạp: Smart Object nhúng sạch full-res | Quy tắc cứng | Chung | Có: kiểm loại layer | Không | game-ui-kit/SKILL.md:441 |
| A692 | Chữ giao diện thường để live khi hỗ trợ; lettering trang trí giữ artwork/Smart Object và xuất PNG ghép | Quy tắc cứng | Chung | Có: kiểm text layer | Không | game-ui-kit/SKILL.md:441 |
| A693 | Dùng recipes.md cho dựng native được hỗ trợ; phần còn lại hoàn thiện trong Photoshop | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/SKILL.md:441 |
| A694 | Component master chỉ khi chọn `components_psd`: `export/psd/components.psd`, mỗi component ở size sprite tối ưu | Quy tắc cứng | Chung | Có | Không | game-ui-kit/SKILL.md:442 |
| A695 | Kiểm 9-slice ở kích thước sẽ dùng | Quy trình | Chung | Có | Không | game-ui-kit/SKILL.md:442 |
| A696 | PSD màn độc lập ở `export/psd/<layout>.psd` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/SKILL.md:442 |
| A697 | Button/popup/panel/frame dùng Shape Layer + Layer Effect sửa được; Codex kiểm bằng render từ Photoshop | Quy tắc cứng | Chung | Có | Không | README.md:124 |
| A698 | Icon silhouette một màu/hình đơn giản dùng shape+effect | Quy tắc cứng | Chung | Không | Không | README.md:125 |
| A699 | Ảnh trong khung giữ ảnh vuông/chữ nhật, clip vào shape riêng | Quy tắc cứng | Chung | Có: kiểm clipping mask | Không | README.md:125 |
| A700 | Smart Object giữ nguồn chất lượng cao trước khi thu nhỏ | Quy tắc cứng | Chung | Có: kích thước nguồn SO ≥ hiển thị | Không | README.md:125 |
| A701 | Chữ UI là text layer | Quy tắc cứng | Chung | Có | Không | README.md:125 |
| A702 | PSD màn tách riêng nhóm UI, chữ, artwork | Quy tắc cứng | Chung | Có: kiểm group | Không | game-ui-kit/forms/export.json:83 |

## 22. Figma / folder demo

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A703 | Đồng bộ một file Figma đã cấu hình | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:3 |
| A704 | Section Figma khớp nền canvas sáng/tối hiện tại | Quy tắc cứng | Chung | Có: đọc màu nền canvas qua API | Không | game-ui-kit/SKILL.md:16 |
| A705 | Chốt demo tự chạy/kiểm Figma update (on-demo-approval trong prototype.md) | Quy trình | Chung | Có: trạng thái remote sync | Không | game-ui-kit/SKILL.md:336 |
| A706 | Khi chốt/Export, ảnh lưu vào folder tương ứng và xếp trong section riêng trên cùng Figma | Quy trình | Chung | Có | Không | README.md:42 |
| A707 | Không dùng nhầm folder chốt trong phiên với folder demo xuất | Quy tắc cứng | Chung | Có: hai path khác nhau | Không | game-ui-kit/forms/setup.json:36 |
| A708 | Section Figma theo nền làm việc sáng/tối hiện tại | Quy tắc cứng | Chung | Có | Không | README.md:40 |

## 23. Mô tả skill / README tổng quan (định vị sản phẩm)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|
| A709 | Skill thiết kế UI game từ ý tưởng, wireframe hoặc prototype chơi được | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:3 |
| A710 | Khảo sát UI prototype, liệt kê màn thật, gen demo nhất quán từ reference đã chốt | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:3 |
| A711 | Giữ form hiện có và sáu lệnh | Quy tắc cứng | Chung | Có: đúng 6 thư mục commands | Có | game-ui-kit/SKILL.md:12 |
| A712 | Đọc prototype.md cho prototype, inventory, cấu hình Figma/folder, tiếp tục qua chat | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:12 |
| A713 | Đọc reuse.md cho demo/revision sau, backdrop popup, input fidelity, resize Unity | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:12 |
| A714 | Đọc design-decisions.md khi bắt đầu `$wireframe` hoặc `$mockup` | Quy trình | Chung | Không | Không | game-ui-kit/SKILL.md:108 |
| A715 | Mọi câu hỏi lớn đều hỏi bằng form trình duyệt | Form-UX | Chung | Không | Không | README.md:3 |
| A716 | Skill tạo artwork UI (nút + state, panel, thanh, khung, icon) thành PNG trong suốt tên rõ + dữ liệu 9-slice | Công cụ-kỹ thuật | Chung | Có | Không | README.md:3 |
| A717 | Gõ `$setup` để thiết kế, hoặc `$export` nếu đã có ảnh mockup | Quy trình | Chung | Không | Có | README.md:25 |
| A718 | Prototype: Codex khảo sát/chụp UI, dùng danh sách màn thật trong form, có thể cải thiện bố cục khi mockup | Quy trình | Chung | Không | Không | README.md:42 |
| A719 | Demo mới/sửa gen từ ảnh chuẩn đã chốt và ảnh cận thành phần, đối chiếu nhận diện + chi tiết | Tư duy thiết kế | Chung | Không | Có | README.md:42 |
| A720 | Mockup form: có kit (add kit) / không (reference hoặc tự sáng tạo), màu, theme, UI style, background, số option | Form-UX | Chung | Có | Không | README.md:69 |
| A721 | Một ô số option demo (1–5) cho cả màn đầu và màn sau | Form-UX | Chung | Có | Không | README.md:70 |
| A722 | Sprite dùng chung và riêng chỉ tạo khi yêu cầu Tạo UI kit sprite, cho màn đã duyệt; ghép bám bố cục demo | Ranh giới quyền | Chung | Có | Không | README.md:71 |
| A723 | Sau kiểm ghép sprite hỏi Export; nếu có chỉ xuất loại đã chọn | Quy trình | Chung | Có | Không | README.md:72 |
| A724 | Dừng tại demo lưu tiến độ và ảnh đã duyệt để làm tiếp | Quy trình | Chung | Có | Không | README.md:72 |
| A725 | Có thể điền phạm vi màn hình trong form mockup; trống thì skill nêu phạm vi mặc định theo hướng | Form-UX | Chung | Có | Không | README.md:100 |
| A726 | Bộ base và quy tắc đặt tên (`btn_yellow`, `btn_sp_green`, `title_red`, `set_coin_1`, `loading_bar_yellow_a`) ở ui_kit_standard.md | Quy tắc cứng | Chung | Có: regex tên | Không | README.md:108 |

## Mâu thuẫn / trùng lặp / mơ hồ

### Mâu thuẫn

1. **Form mockup bắt buộc wireframe nhưng prototype mode nói không cần.** `mockup.json` đặt `wireframe` `required: true` không có điều kiện, trong khi SKILL nói ở prototype mode user chọn scope "without having to supply a separate wireframe" và screenshot là tùy chọn. Nguồn: game-ui-kit/forms/mockup.json:11; game-ui-kit/SKILL.md:187.
2. **Nghĩa của `options` trong form mockup bị dùng hai kiểu.** Form và bước 1–2 nói `options` = số demo mỗi màn (gen ảnh); mục "Mockup › Count" nói "The form's options count is the number of layouts per screen" (layout ghép sprite production). Một con số đang điều khiển hai việc khác nhau. Nguồn: game-ui-kit/forms/mockup.json:114-115; game-ui-kit/SKILL.md:186, 192, 402.
3. **Sản xuất sprite thuộc `$mockup` hay `$export`?** SKILL:57 và mockup bước 5–6 cho `$mockup` tạo và ghép sprite khi yêu cầu; SKILL:10 và README:44 nói `$export` mới ghép màn từ sprite thật; intro form mockup nói "Khi bạn yêu cầu Export, màn được ghép từ sprite chuẩn"; còn README:71-72 nói ghép trong mockup rồi mới hỏi Export. Hai luồng production song song và chồng nhau. Nguồn: game-ui-kit/SKILL.md:10, 57, 198-203; game-ui-kit/forms/mockup.json:4; README.md:44, 71-72.
4. **Ghi câu hỏi tương tác: `workflow.py question` hay `state.py step`?** Quy tắc chung bắt ghi pending question bằng `workflow.py question` rồi `workflow.py answer`; câu hỏi sửa wireframe lại chỉ ghi bằng `state.py step "waiting for wireframe revision choice"`. Hai cơ chế state cho cùng một loại sự kiện. Nguồn: game-ui-kit/SKILL.md:141, 161.
5. **"Không hỏi câu của form trong chat" vs câu hỏi chat.** SKILL:112 cấm gõ câu hỏi trong chat; nhưng "Export không?", "Sửa tiếp không?", chọn concept, menu demo đều là câu hỏi ngoài form (qua Question tool hoặc fallback đánh số trong chat). Ranh giới form vs Question chưa định nghĩa. Nguồn: game-ui-kit/SKILL.md:112, 141, 193, 200-202, 334.
6. **Thống nhất số ảnh: "agree" vs "state".** Role A và Existing kit bắt *thống nhất* danh sách + số ảnh với user trước khi gen; background from_kit và production art chỉ bắt *nêu* số ảnh; SKILL:419 cho gen lại trong phạm vi đã duyệt mà không hỏi. Không rõ khi nào phải chờ đồng ý. Nguồn: game-ui-kit/SKILL.md:228, 254, 271, 286, 323, 419.
7. **Thứ tự hỏi sau mockup ghép khác wireframe.** Wireframe hỏi "Bạn có muốn chỉnh sửa tiếp không?" trước; mockup bước 6 cho nút "Sửa chữa tiếp" rồi bước 7 hỏi "Export không?" trước, chỉ khi Không mới hỏi "Sửa tiếp không?". Hai pattern review khác nhau cho cùng loại vòng lặp. Nguồn: game-ui-kit/SKILL.md:161, 199-202.
8. **README mô tả bản cũ.** README:3 nói skill "ghép mockup từ chính các sprite" như luồng chính, mâu thuẫn với luồng demo-gen-trước, sprite chỉ khi yêu cầu (README:70-71, SKILL:184). Nguồn: README.md:3.
9. **Ẩn câu `source` khi không có màn trong kit** (SKILL:215) không được thể hiện trong `export.json` (`source` required, không có show_if); hành vi này nằm ngầm trong code form. Nguồn: game-ui-kit/SKILL.md:215; game-ui-kit/forms/export.json:7-23.

### Trùng lặp (cùng quy tắc ở nhiều nơi, có nguy cơ lệch nhau)

1. Bảo vệ project nguồn: SKILL:8, SKILL:30, README:9, README:116, và câu "resolve ... source-project boundaries" lặp trong 5 wrapper commands.
2. Popup dim/blur: SKILL:10, 246, 263-269, 421; README:42, 98 (README thêm "80% mặc định theo yêu cầu user", SKILL chỉ có `--dim 0.8` trong ví dụ lệnh).
3. Quy tắc chuyển lệnh: SKILL:72-75 và README:48-52.
4. Ngôn ngữ tiếng Việt/tiếng Anh: SKILL:14-18, README:38, README:40.
5. Approval per screen / pattern không chia sẻ approval: SKILL:197, 241, 338, 340.
6. Câu hỏi scope wireframe: bước 0 và 3b nói cùng một việc; README:56 và README:62 cũng lặp.
7. "Dùng kit trước" và giữ tên file gốc: SKILL:228-229, README:94.
8. Scale (1,1,1)/đồng tỷ lệ/9-slice trục: SKILL:12, 370, 400; README:42.
9. Chốt demo không phải sprite/production: SKILL:184, 196, 207; README:70; form mockup hint.
10. AS39 không phải mặc định: SKILL:108 và README:120.
11. Photoshop phải chọn mỗi lần: SKILL:215, 441; README:78, 90; form export.
12. Cấu trúc delivery Base/screen/demo + dedupe: SKILL:443; README:92.

### Mơ hồ

1. "Match the approved demo at least 95%" — không định nghĩa metric (SSIM? pixel diff? perceptual?), độ phân giải, hay vùng so sánh. Nguồn: game-ui-kit/SKILL.md:441; README.md:124.
2. `--dim 0.8` vs "phủ đen 80%": không rõ 0.8 là độ mờ lớp đen (80% đen) hay độ sáng còn lại (80% sáng). Nguồn: game-ui-kit/SKILL.md:266; README.md:98.
3. `ui_margin` (36/40) và MREC/Banner được thu thập nhưng SKILL chỉ nói "verify layout guides and ad placement" — không định nghĩa vùng an toàn, kích thước MREC/Banner, hay cách áp lề. Nguồn: game-ui-kit/forms/setup.json:85-104; game-ui-kit/SKILL.md:108.
4. input_mode "Đã có wireframe" không có hành vi riêng nào trong SKILL. Nguồn: game-ui-kit/forms/setup.json:14.
5. Figma khi KHÔNG ở prototype mode: `figma_url` chỉ required_if prototype, nhưng chốt demo "automatically starts its configured archive/Figma sync" — không nói gì khi không cấu hình. Nguồn: game-ui-kit/forms/setup.json:27; game-ui-kit/SKILL.md:184.
6. `export.background_targets` có tiêu đề "Yêu cầu thêm" và nội dung chung (font, tên, nhóm) — id sai nghĩa, dễ đọc nhầm. Nguồn: game-ui-kit/forms/export.json:143-148.
7. "regenerating a given sheet at most twice" chỉ áp cho sheet; không có giới hạn tương đương cho demo, background, revision. Nguồn: game-ui-kit/SKILL.md:433.
8. "Representative screen" — không có tiêu chí chọn. Nguồn: game-ui-kit/SKILL.md:187, 191, 192, 332.
9. "Inspect identity/detail fidelity" — không có tiêu chí đạt/không đạt cho demo (chỉ production có DETAIL_GAP). Nguồn: game-ui-kit/SKILL.md:10, 192, 241.
10. `$reset` trong `$mockup` sau khi đã chốt demo/sync Figma/copy vào folder ngoài: có xoá file ở approved_demo_folder hay section Figma không? Không nói. Nguồn: game-ui-kit/SKILL.md:79, 207.
11. "Files no saved answer refers to are deleted" — không rõ phạm vi (chỉ inputs/ của form đó hay toàn kit). Nguồn: game-ui-kit/SKILL.md:137.
12. Câu "Keep the one/multiple-screen choice and wait for its answer" trong mockup bước 4 — không nói câu hỏi đó có nhãn gì (wireframe có nhãn cố định, mockup thì không). Nguồn: game-ui-kit/SKILL.md:197.
13. "Gen demo... use existing layers directly where appropriate" — "appropriate" không định nghĩa. Nguồn: game-ui-kit/SKILL.md:197.
14. Thứ tự resolve kit: SKILL:62 (`workflow.py resolve`) vs SKILL:90 (registry/handoff rồi `.active`, rồi registry+briefs) — không có thuật toán một nơi. Nguồn: game-ui-kit/SKILL.md:62, 90.
