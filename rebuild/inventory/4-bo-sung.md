# Bổ sung: các mục thô chưa vào bảng gộp

Phép kiểm độ phủ tìm thấy 47 trên 2.197 mục thô chưa được ba file gộp (1–3) trích dẫn. Phần lớn đã có ý tương đương ở bảng gộp. Chúng được giữ ở đây để không mất ý nào; khi viết skill mới thì gộp vào chủ đề tương ứng.

## Thiết kế

| ID thô | Nội dung | Ghi chú |
|---|---|---|
| A397, A719, B381, B733 | Demo mới và bản sửa được gen từ ảnh chuẩn đã chốt cố định (kèm ảnh cận thành phần), giữ nhận diện và chi tiết, giữ tỷ lệ an toàn cho Unity; áp cả cho demo cũ khi resume. | Trùng ý với nhóm "reference & nguồn chuẩn" trong 1-thiet-ke. |
| A475 | Kiểm nhận diện và chi tiết riêng, không lẫn với độ sắc nét của ảnh output. | |
| B734 | Trong Mockup, cắt-dán sprite chính xác là tùy chọn. | Bản cuối theo E077. |
| B766 | Chỉnh sửa lặp lại làm trôi hoặc mất chi tiết: quay về nguồn đã duyệt và gộp các thay đổi đã yêu cầu, không tiếp tục chuỗi xuống cấp. | |
| B549 | Composition: full screen, chính diện, theo phạm vi đã duyệt của layout; chỉ giữ hình học chính xác ở phần bị khóa. | |
| A415 | Đề xuất tone từ gameplay, brief và reference, rồi qua bước duyệt visual. | |
| A468 | Ở role A, mô tả kit trong form cho biết mục đích và cách dùng kit. | |
| B093 | Quyết định màn (design decisions) áp dụng cho cả wireframe lẫn mockup. | |
| A342 | Wireframe được dùng element chưa tồn tại. | |
| B281, B326 | Quy tắc font áp cho chọn font, chữ tiếng Anh, lettering trang trí, text FX và đặt chữ ở concept/sprite/mockup/export. So bản tiếng Anh với demo đã duyệt cùng kích thước: font, weight, FX, xuống dòng, căn quang học; zoom vào contour và nhãn nhỏ. | |
| B408 | Quy tắc copy áp cho demo, bản sửa và mockup ghép; giữ layout và tính năng bắt buộc từ wireframe. | |
| E060 | AS39: Shop lệch art style vì quá 2D phẳng, không ăn nhập với màn đã chốt. | Hồ sơ AS39. |

## Sản xuất

| ID thô | Nội dung | Ghi chú |
|---|---|---|
| A063 | Tên element: chữ thường, số, gạch dưới, `/` cho folder. Mã kiểm: regex `^[a-z0-9_/]+$`. | Quy tắc cứng. |
| A448 | Bản ghép production phải so với demo đã chốt trước khi giao. | Bỏ phần `DETAIL_GAP` (khuyến khích thêm decor, trái TK). |
| B707, B708 | Làm sạch mép/alpha của material cho cả PNG lẫn PSD; dựng lại và render ở độ phân giải giao hàng. Tách hình học đặc khỏi shadow/glow. | |
| B171 | Dùng lại guide layout trong Photoshop. | |
| D056 | Vùng bị UI cũ che là tái tạo từ art gốc, không gọi là khôi phục đúng pixel; kiểm riêng đường nối. | |
| C169 | Độ phân giải gốc và review ở kích thước đích đã có hướng dẫn; lỗi nằm ở chỗ không thực hiện. | Cần cổng QA. |

## Quy trình và công cụ

| ID thô | Nội dung | Ghi chú |
|---|---|---|
| A339 | Layout viết ở kích thước setup. | |
| B186, B187, B188 | Dự án mới chạy `layout_guides.py` trước khi hiện wireframe hoặc demo. Measurement JSON gồm `size`, `safe_area`, `ads` (+ `mrec_size`/`banner_size`), `ui_boxes`, `equal_spacing`. Hai bước: tính `ui_bounds` để lập layout, rồi đo UI thật và sửa vi phạm. | Mã cũ không gọi script này (theo F). |
| B404, B407 | Wireframe: không có `wf` thì loại element đoán theo tên; icon lấy từ Lucide với alias ngắn trong `assets/wire_icons.json`. | |
| A424, A426, A544, B113, B745 | Ghi nguồn, vai trò, đặc tính bất biến và lý do vào `style/style_guide.md` và notes của màn. Copy 2–4 sprite đại diện làm style anchor. Style board tách khỏi PNG màn đã duyệt. Xem `preview/palette.png` và thu hẹp vùng nếu lấy nhầm màu. | |
| A425 | Ghi palette bằng `uikit.py palette` (`--region` hoặc `--hex`). | |
| A431, A433, A446, B541, B545, B556 | Prompt concept theo template: Use case, Asset type, Input images và vai trò từng ảnh (thuộc tính mượn, mức fidelity, nguồn có thẩm quyền, thứ tự ưu tiên), Primary request, Must include, UI copy, Style, Preserve, Allowed changes, Component resizing, Composition, Scene relationships… Bản sửa nêu vùng cần đổi. Lưu `style/concepts/<screen>__concept_<n>.png`. | |
| A453 | Form mockup quyết định role: A khi có UI kit, B khi không. | |
| A628, B031 | `image_gen` tạo demo đầu và các bản sau từ reference đã chốt; đọc skill `imagegen`, dùng ảnh nguồn làm đích chỉnh sửa. | Phụ thuộc Codex. |
| C110 | Chỉ truyền đúng vùng reference cần thiết; crop khi có ích, không bắt buộc crop mọi reference. | |
| B767 | Được gen full screen cho màn hoặc thiết kế mới, trừ backdrop popup được bảo vệ; tôn trọng phạm vi, số ảnh và giới hạn retry. | Ranh giới quyền. |
| D148 | Không báo đã sync Figma chỉ từ ý định hoặc từ việc duyệt; phân biệt pending và verified. | |
