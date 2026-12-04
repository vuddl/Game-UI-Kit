# B — Kiểm kê references của skill game-ui-kit

Nguồn: tất cả file .md trong `game-ui-kit/references/`, `references/styles/casual-playful-bold-as39.md` và `form_suggestions.json` (chỉ tóm tắt). Dòng trong cột Nguồn là số dòng thực của file (tính cả dòng trống). Chỉ kiểm kê, không sửa file nguồn.

Chú giải: "Máy kiểm tra được?" = có thể kiểm bằng script/schema/hash; "Không" = cần mắt người/phán đoán. "Phụ thuộc Codex?" = dựa vào tool/hạ tầng riêng của Codex (built-in `image_gen`, skill `imagegen`, `$CODEX_HOME`, hành vi question tool của host).

## Thống kê

| File | Số dòng |
|---|---|
| backgrounds.md | 66 |
| catalog.md | 26 |
| design-decisions.md | 98 |
| export.md | 90 |
| fonts.md | 49 |
| mockup-execution.md | 47 |
| mockup.md | 81 |
| photoshop.md | 71 |
| prompts.md | 57 |
| prototype.md | 121 |
| recipes.md | 26 |
| reuse.md | 83 |
| sprite-quality.md | 67 |
| ui_kit_standard.md | 26 |
| styles/casual-playful-bold-as39.md | 22 |
| form_suggestions.json (tóm tắt nội dung) | 11 |
| **Tổng** | **941** |

| Loại | Số dòng |
|---|---|
| Tư duy thiết kế | 291 |
| Quy tắc cứng | 287 |
| Quy trình | 117 |
| Công cụ-kỹ thuật | 111 |
| Ranh giới quyền | 77 |
| Form-UX | 47 |
| Ngôn ngữ | 11 |

## backgrounds.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B001 | Quy trình tách nền áp cho demo mockup do user cung cấp hoặc đã duyệt ở concept review, và cho nền sạch cần hỗ trợ nhiều tỉ lệ màn hình | Quy trình | Chung | Không | Không | game-ui-kit/references/backgrounds.md:3 |
| B002 | Luôn giữ nguyên file gốc của user; không sửa file gốc | Quy tắc cứng | Chung | Có: so hash file gốc trước/sau | Không | game-ui-kit/references/backgrounds.md:3 |
| B003 | Nhận diện, tách, inpaint, outpaint artwork bằng quan sát trực quan + built-in `image_gen`; `scripts/background.py` chỉ tính hình học và render QA, không nhận diện hay vẽ | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/references/backgrounds.md:3 |
| B004 | Xem ảnh gốc ở full resolution trước khi phân loại nền | Quy trình | Chung | Không | Không | game-ui-kit/references/backgrounds.md:7 |
| B005 | Báo user bằng tiếng Việt phần nào sẽ thành background (trời, địa hình, nhà xa, ánh sáng cảnh) | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/backgrounds.md:7 |
| B006 | Phân loại "baked UI cần xóa": button, bar, panel, counter, chữ giao diện và shadow/glow chỉ thuộc UI | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:9 |
| B007 | Phân loại "scene subject cần bảo vệ": hero, landmark, đường chân trời, artwork trọng tâm | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:10 |
| B008 | Nhân vật đứng trên nền cảnh có thể là scene subject; portrait nằm trong UI card là asset riêng; phán đoán theo demo và brief | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:10 |
| B009 | Foreground cần định vị/scale độc lập (nhân vật, prop lớn, tán lá đóng khung, effect) tách thành asset trong suốt full-res khi một plate không giữ được bố cục qua các tỉ lệ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:11 |
| B010 | Vùng nền bị UI che phải tái tạo và mô tả là "inferred scenery"; ảnh demo phẳng không thể lộ đúng pixel bị che | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:12 |
| B011 | Xóa nhiễm UI và halo nhưng không xóa chi tiết cảnh có chủ ý | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:12 |
| B012 | Ghi ảnh nguồn và bảng phân loại vào `briefs/backgrounds/<screen>_analysis.md` | Quy trình | Chung | Có: kiểm file tồn tại | Không | game-ui-kit/references/backgrounds.md:14 |
| B013 | Làm theo chỉ dẫn giữ/xóa cụ thể của user; chỉ hỏi khi phân loại cảnh-hay-UI mơ hồ làm thay đổi kết quả | Form-UX | Chung | Không | Không | game-ui-kit/references/backgrounds.md:14 |
| B014 | Popup trên parent bị blur: chuẩn bị clean scene của parent trước; UI cố ý hiện trong screenshot blur là backdrop composite riêng, không phải clean scenery master | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:14 |
| B015 | Trước khi chốt master dùng chung, áp "scene composition and asset fit" cho từng màn đích | Quy trình | Chung | Không | Không | game-ui-kit/references/backgrounds.md:16 |
| B016 | 1-2 background dùng chung là điểm khởi đầu, không phải giới hạn; tạo variant khi màn cần framing, bề mặt đỡ hoặc vị trí subject mà plate chung không có | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:16 |
| B017 | Giữ occlusion có chủ ý của counter/panel khi tách nhân vật bị cắt; nếu layout sau làm lộ vết cắt thì lên kế hoạch đủ phần thân, không để nhân vật lơ lửng hay bóp méo UI để che | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:16 |
| B018 | Đưa quyết định variant/occlusion vào file analysis và vào generation scope đã thông báo | Quy trình | Chung | Không | Không | game-ui-kit/references/backgrounds.md:16 |
| B019 | Kích thước/tỉ lệ thiết bị lấy từ brief, chat hoặc câu trả lời form `background_targets`; yêu cầu chỉ có tỉ lệ phải đổi ra độ phân giải test cụ thể và nói rõ | Quy trình | Chung | Không | Không | game-ui-kit/references/backgrounds.md:20 |
| B020 | Target mặc định: base size thực + portrait 1080x1920, 1080x2400, 1536x2048 (đảo chiều cho landscape); nêu rõ working range | Quy tắc cứng | Chung | Có: kiểm `targets` trong profile | Không | game-ui-kit/references/backgrounds.md:20 |
| B021 | Orientation mới hoặc tỉ lệ nằm ngoài range đã khai báo cần kiểm tra lại | Quy tắc cứng | Chung | Có: so tỉ lệ với range | Không | game-ui-kit/references/backgrounds.md:20 |
| B022 | Kế hoạch master phải bảo vệ toàn khung gốc: `master_width >= max(W, H*r_max)`, `master_height >= max(H, W/r_min)` | Công cụ-kỹ thuật | Chung | Có: tính công thức | Không | game-ui-kit/references/backgrounds.md:22 |
| B023 | Helper cộng 2px an toàn, làm tròn canvas lên bội số của 4, báo mức mở rộng từng cạnh và vị trí khung gốc | Công cụ-kỹ thuật | Chung | Có: kiểm output plan | Không | game-ui-kit/references/backgrounds.md:29 |
| B024 | Kế hoạch bảo thủ có thể làm cảnh trông nhỏ ở base ratio; phải xem composite rồi tinh chỉnh vùng bảo vệ, tách lớp hoặc variant theo tỉ lệ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:29 |
| B025 | Không crop nội dung quan trọng để che một kế hoạch thất bại | Quy tắc cứng | Chung | Có: max_crop của vùng protected | Không | game-ui-kit/references/backgrounds.md:29 |
| B026 | Dùng canvas + original frame tính được trong prompt edit; giữ scale, horizon, perspective, ánh sáng và identity cảnh | Quy trình | Chung | Không | Không | game-ui-kit/references/backgrounds.md:35 |
| B027 | Chỉ mở rộng đúng phần bố cục cần (thêm trời, đất, cảnh) ở các cạnh đã tính; tái tạo vùng dưới UI cùng lúc khi được | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:35 |
| B028 | Cấm lấp lề bằng cạnh mirror, dải lặp, padding mờ, dải màu phẳng hoặc bản phóng to của chính cảnh | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:35 |
| B029 | Cảnh full-screen là clean plate opaque; trong suốt chỉ dành cho layer foreground riêng | Quy tắc cứng | Chung | Có: checker fail plate có lỗ trong suốt | Không | game-ui-kit/references/backgrounds.md:35 |
| B030 | Đếm các lần gọi cleanup/outpaint và tách foreground vào generation scope đã thông báo; tái dùng phê duyệt đã có | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/backgrounds.md:37 |
| B031 | Đọc skill `imagegen`, xem source local trước khi edit, dùng built-in tool với source làm edit target | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/references/backgrounds.md:37 |
| B032 | Workflow này chỉ edit artwork nền; production mockup được yêu cầu vẫn lắp từ sprite thật; demo generation theo reference cố định (reuse.md) | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:37 |
| B033 | Popup trên màn đã duyệt: dùng thẳng màn đó với dim/blur tùy chọn deterministic; không tái tạo/regenerate nền chỉ để thêm popup | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:37 |
| B034 | Xóa một chi tiết chỉ trong layer/vùng bị ảnh hưởng | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:37 |
| B035 | Template prompt edit nền gồm: Asset, Edit target, Remove UI, Retain as scenery, Separate foreground, Reconstruct, Canvas plan, Extend (px từng cạnh), Composition (vùng bảo vệ, khoảng yên sau UI), Avoid, Output (plate opaque full-res) | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/backgrounds.md:41 |
| B036 | Prompt nền phải liệt kê Avoid: tàn dư UI, đổi subject chính, seam, dải mirror/lặp, padding mờ, cảnh bị kéo giãn, watermark mới | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:53 |
| B037 | Đo kích thước, rect subject và alignment thực của ảnh sinh ra; tool có thể trả size/vị trí khác plan; không copy tọa độ dự kiến | Quy tắc cứng | Chung | Có: đọc kích thước ảnh thực | Không | game-ui-kit/references/backgrounds.md:60 |
| B038 | Không tuyên bố có thêm chi tiết nhờ upscale; thiếu res cho target lớn nhất thì regenerate trong khả năng tool hoặc báo giới hạn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:60 |
| B039 | Giữ trọn master mở rộng; export từng màn chỉ là crop view của master | Quy tắc cứng | Chung | Có: so kích thước master | Không | game-ui-kit/references/backgrounds.md:60 |
| B040 | Import master qua `uikit.py import` với map, giữ kích thước; ảnh đã nằm trong kit phải dùng `--map` tường minh (scan tự động bỏ qua file trong kit) | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/backgrounds.md:62 |
| B041 | Không chạy background cảnh qua trim sprite, xóa key-color hay 9-slice | Quy tắc cứng | Chung | Có: manifest không có border/trim cho backgrounds | Không | game-ui-kit/references/backgrounds.md:62 |
| B042 | Viết profile `briefs/backgrounds/<screen>.json` (image, source_demo, targets, alignment, protected) từ số đo thực | Quy trình | Chung | Có: validate schema | Không | game-ui-kit/references/backgrounds.md:64 |
| B043 | `rect` = [x,y,w,h] theo pixel master, gốc trên-trái; mỗi object quan trọng một rect, bao cả effect có chủ ý | Công cụ-kỹ thuật | Chung | Có: validate trong biên ảnh | Không | game-ui-kit/references/backgrounds.md:78 |
| B044 | `max_crop` = tỉ lệ diện tích tối đa được rời viewport, mặc định 0; subject chính phải hiện đủ trừ khi user duyệt crop cụ thể | Quy tắc cứng | Chung | Có: checker đo visibility | Không | game-ui-kit/references/backgrounds.md:78 |
| B045 | `protected: []` chỉ khi nền trừu tượng/không có subject quan trọng, và phải ghi lại phán đoán đó | Quy tắc cứng | Chung | Có: protected rỗng thì cần ghi chú | Không | game-ui-kit/references/backgrounds.md:78 |
| B046 | `alignment` là tỉ lệ phần overflow tính từ trái/trên, không phải vị trí chuẩn hóa của subject | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/backgrounds.md:78 |
| B047 | Mỗi layout đặt `background` + `background_profile`; mỗi màn/composition đánh giá riêng; chỉ dùng chung master khi bố cục và target range thật sự áp dụng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:80 |
| B048 | Chạy `background.py check` cho clean plate và cho `--layout`; board lưu `preview/backgrounds/<profile>__clean.png` và `__<layout>.png`; target phải gồm base resolution thực | Công cụ-kỹ thuật | Chung | Có: chạy check | Không | game-ui-kit/references/backgrounds.md:84 |
| B049 | Công thức uniform cover: `s = max(Vw/Mw, Vh/Mh)`, top_left theo alignment; một scale cho cả hai trục; crop phần thừa ở viewport | Công cụ-kỹ thuật | Chung | Có: tính toán | Không | game-ui-kit/references/backgrounds.md:91 |
| B050 | Checker đo độ hiện vùng bảo vệ, fail plate opaque có lỗ, ghi `export/backgrounds/<profile>.json` (kích thước, hash, crop, vị trí, visibility mỗi target) | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/backgrounds.md:100 |
| B051 | Export PNG/PSD/Unity dựa profile từ chối check thiếu/stale/fail và đòi overlay check hiện hành cho layout; overlay proof stale khi layout đổi | Quy tắc cứng | Chung | Có: so hash layout/profile | Không | game-ui-kit/references/backgrounds.md:100 |
| B052 | PASS hình học vẫn cần review trực quan full-size: tái tạo sạch, seam, tỉ lệ, scale cảnh, bố cục mạch lạc | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/backgrounds.md:102 |
| B053 | Board UI: kiểm subject bị che, ảnh rối sau label, vị trí horizon, negative space hữu ích; bbox không biết UI có che mặt hay không | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:102 |
| B054 | Kiểm cả các tỉ lệ trung gian chứ không chỉ hai đầu range; subject trọng yếu crop 0 | Quy tắc cứng | Chung | Có: thêm target trung gian | Không | game-ui-kit/references/backgrounds.md:102 |
| B055 | Miss không chấp nhận được: mở rộng/recompose, chỉnh alignment, tách foreground hoặc đề xuất variant cho range hẹp hơn, rồi đo và check lại | Quy trình | Chung | Không | Không | game-ui-kit/references/backgrounds.md:102 |
| B056 | Ghi phát hiện và giới hạn còn lại vào `briefs/backgrounds/<screen>_review.md`; không báo art đã verified chỉ từ số | Quy tắc cứng | Chung | Có: file review tồn tại | Không | game-ui-kit/references/backgrounds.md:102 |
| B057 | Giao: PNG nền sạch mở rộng đầy đủ, PNG foreground tách riêng, profile, board multisize, report, assembly JSON | Quy trình | Chung | Có: kiểm danh sách file | Không | game-ui-kit/references/backgrounds.md:106 |
| B058 | Giữ full master trong Smart Object của PSD; crop viewport PSD khớp PNG; phần cảnh ngoài canvas vẫn còn cho size khác | Quy tắc cứng | Chung | Có: so kích thước SO | Không | game-ui-kit/references/backgrounds.md:106 |
| B059 | Unity `backgroundRendering`: Simple Image, sprite Full Rect, dưới parent full-viewport, độc lập với safe-area panel của UI | Công cụ-kỹ thuật | Chung | Có: kiểm JSON | Không | game-ui-kit/references/backgrounds.md:108 |
| B060 | Nền cảnh dùng uniform cover + alignment; cấm stretch không đều, sliced image hay letterbox fit-inside | Quy tắc cứng | Chung | Có: kiểm JSON | Không | game-ui-kit/references/backgrounds.md:108 |
| B061 | Crop giữa: Aspect Ratio Fitter chế độ Envelope Parent; alignment tùy chỉnh: áp công thức trong local coords của parent, đổi chiều trục Y Unity; `Image.preserveAspect` không phải cover | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/backgrounds.md:108 |
| B062 | Scale nền và Canvas Scaler là hai quyết định riêng; mô phỏng theo chiều cao chỉ là preview, không chứng minh anchor/cutout từng thiết bị | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:108 |
| B063 | Giữ subject thiết yếu ngoài vùng cutout/UI che, dùng safe-area insets và Unity device preview khi có | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/backgrounds.md:110 |
| B064 | Không bao giờ thu nền full-screen vào trong UI safe area | Quy tắc cứng | Chung | Có: kiểm rect nền = viewport | Không | game-ui-kit/references/backgrounds.md:110 |
| B065 | Báo các size đã test, anchor suy luận cần chỉnh, giới hạn upscale, thiết bị/tỉ lệ chưa test | Quy trình | Chung | Không | Không | game-ui-kit/references/backgrounds.md:110 |
| B066 | Skill giao art + hướng dẫn lắp; không tự tạo scene hay prefab Unity | Ranh giới quyền | Chung | Có: không có file .unity/.prefab mới | Không | game-ui-kit/references/backgrounds.md:110 |

## catalog.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B067 | Catalog là danh sách lựa chọn cho câu hỏi wireframe và câu hỏi art style "Role B" | Form-UX | Chung | Không | Không | game-ui-kit/references/catalog.md:3 |
| B068 | Luôn thêm lựa chọn "Other (type it)" vào mỗi danh sách | Form-UX | Chung | Có: kiểm option trong form | Không | game-ui-kit/references/catalog.md:3 |
| B069 | Dùng mô tả tiếng Anh của mục được chọn trong prompt và `style/style_guide.md`; cột "Mô tả trên form" chỉ để hiển thị cho user | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/catalog.md:3 |
| B070 | Tên nhóm màn hình viết tiếng Việt vì chỉ form hiển thị chúng | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/catalog.md:3 |
| B071 | 17 game type: Puzzle, Hypercasual/Hybrid casual, Cozy/Collection, Dressup, Racing/Sport, Pixel, Sandbox, Action RPG, Tycoon, Runner, Merge/Decor, Farm/Building, Survival, Idle, Card, Anime, Technology (mỗi mục có mô tả EN, game tham khảo, mô tả VN) | Tư duy thiết kế | Chung | Có: so danh sách với form_suggestions | Không | game-ui-kit/references/catalog.md:7 |
| B072 | Hybrid casual = hypercasual + nâng cấp, sưu tầm, nhiệm vụ hoặc phát triển nhân vật cho chơi lâu dài | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:10 |
| B073 | Pixel và Anime là phong cách hình ảnh, Technology là chủ đề; cả ba phủ lên mọi thể loại, không phải thể loại | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:14 |
| B074 | Một tên category art style có thể có nhiều cách thể hiện | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:29 |
| B075 | AS39/SR01 là một ví dụ đã duyệt cho Casual/Playful/Bold Cartoon; cân nhắc khi phù hợp, không thay thế category và không là mặc định cho mọi brief khớp | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/catalog.md:29 |
| B076 | Style Pixel: cạnh pixel sắc, góc vuông/bậc thang, icon dạng sprite, ít màu, font bitmap, viền tương phản cao, bóng theo từng pixel (Stardew Valley, Soul Knight) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:33 |
| B077 | Style Voxel/Blocky/Utility: khối vuông, panel chữ nhật, túi đồ dạng lưới, icon trực tiếp; chức năng trước, module, ít trang trí (Minecraft, Roblox) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:34 |
| B078 | Style 3D Soft Clean: mềm, bo tròn, hơi nổi như đồ chơi nhựa; gradient nhẹ, highlight + bóng mềm, ít texture, màu tươi (Mob Control) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:35 |
| B079 | Style 3D Low-poly/Minimal Flat (Simple Casual/Flat UI): hình khối cơ bản, màu phẳng, icon đơn giản, ít hiệu ứng bề mặt, nút/thẻ rõ dùng nhanh (Pizza Ready) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:36 |
| B080 | Style Casual/Playful/Bold Cartoon: hình khối cường điệu, nút to, màu tươi, font đậm, icon có cá tính, viền rõ, bóng cứng/vừa; Playful mềm hơn, Bold khối màu mạnh tương phản cao (Subway Surfers, Brawl Stars) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:37 |
| B081 | Style Outmeta Dark Theme: UI tối kiểu mobile đời trước, gradient mạnh, nút nổi, viền kim loại, bóng đậm, texture bề mặt, chữ đậm, bảng chỉ số, nhiều khung | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:38 |
| B082 | Style Chunky Fantasy: viền rất dày mọi chi tiết màu nâu đậm/navy thay vì đen; hầu như không góc nhọn (viên thuốc, quả trứng); nút dày, drop shadow dưới, vát sáng trên (Clash of Clans/Royale) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:39 |
| B083 | Style Soft Casual: panel bo tròn, nút mềm, màu thân thiện, font tròn, icon vật phẩm dễ nhìn, gradient/highlight/bóng vừa phải, popup thưởng vui (Merge Mansion, Royal Match) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:40 |
| B084 | Style 2D Hand-painted/Cozy/Pastel: icon và khung vẽ tay nét mềm hơi không đều, màu nhạt, tương phản nhẹ, ít bóng đậm, trang trí sổ tay/sticker (Cats & Soup, Neko Atsume) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:41 |
| B085 | Style Robot/Technology: panel module, khung góc vuông/vát, font gọn, icon kỹ thuật, nền xanh đậm/xám + accent sáng, thanh chỉ số, thẻ trang bị (Mech Arena) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:42 |
| B086 | Style Minimalism/Clean: chỉ giữ thứ cần, tổ chức bằng khoảng trống và căn lề, icon hình học, font dễ đọc, ít accent/viền/hiệu ứng; chủ yếu hypercasual | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:43 |
| B087 | Style Rustic Casual: nông trại/đời thường qua gỗ cách điệu, biển hiệu, giấy, giỏ, dụng cụ; màu ấm, hình mềm, icon nông sản rõ (Hay Day, Township) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:44 |
| B088 | Style Anime: UI làm khung cho nhân vật, panel gọn, icon tinh xảo, khung khá mảnh, thẻ nhân vật nổi bật; màu/hoa văn/font theo thế giới game (Honkai: Star Rail, Genshin) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:45 |
| B089 | Style Modern Minimal: bố cục lưới, panel phẳng/trong mờ, chữ mạnh, icon tối giản; phân cấp bằng cỡ chữ, khoảng cách, khối màu thay vì khung (Forza Horizon 5, Asphalt) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:46 |
| B090 | Style Fantasy: khung/icon từ kim loại, đá quý, phép thuật, huy hiệu; nền tối làm nổi viền vàng, ánh sáng, icon kỹ năng; màu độ hiếm cho item; trang trí thay đổi theo màn (LoL, Arena of Valor) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/catalog.md:47 |
| B091 | Danh sách màn trong câu hỏi wireframe phải chia nhóm cho dễ đọc | Form-UX | Chung | Không | Không | game-ui-kit/references/catalog.md:51 |
| B092 | Nhóm màn: Chính (Home, Loading, Ingame, Paused, Stage/Chapter, Tutorial); Kết quả (Victory/Defeat, Level Up, Receive Rewards, Congratulation); Tiến trình (Mission, Daily Login, Battle Pass, Ranking, Stats); Bộ sưu tập (Inventory, Equipment, Character List, Profile); Cửa hàng và ưu đãi (Shop, Spin, Pack IAP Popup, No Ads Popup); Xã hội (Clan, PvP, Chat); Hệ thống (Settings, Language, Rate Us) | Form-UX | Chung | Có: so với form_suggestions.screens | Không | game-ui-kit/references/catalog.md:53 |

## design-decisions.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B093 | Áp trong cả wireframe và mockup | Quy trình | Chung | Không | Không | game-ui-kit/references/design-decisions.md:3 |
| B094 | Chức năng, dữ liệu, state, chuyển cảnh quan sát được là bằng chứng; đề xuất thiết kế giữ tách riêng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:3 |
| B095 | Artwork của prototype không trở thành chuẩn visual khi redesign | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:3 |
| B096 | Quyết định thiết kế không cho phép implement trong source game project | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/design-decisions.md:3 |
| B097 | Phê duyệt tường minh chỉ chi phối đúng màn/revision/thuộc tính đã nêu, tới khi user thay đổi | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/design-decisions.md:3 |
| B098 | Bước 1 hướng visual: review gameplay, theme, đối tượng người chơi, phạm vi thiết kế/giao hàng | Quy trình | Chung | Không | Không | game-ui-kit/references/design-decisions.md:7 |
| B099 | Tham khảo ART STYLE catalog của team (Google Sheet) khi chọn hướng | Quy trình | Chung | Không | Không | game-ui-kit/references/design-decisions.md:7 |
| B100 | Một category có nhiều diễn giải; với Casual/Playful/Bold Cartoon xét AS39/SR01 là một ứng viên khi hợp brief, không mặc định | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/design-decisions.md:7 |
| B101 | Dùng mô tả catalog để ra hướng khả dĩ, dùng Game Ref làm hạt giống tìm kiếm | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:7 |
| B102 | Tìm màn hình thực trên Game UI Database, Ingame Interface, GameUI.net, Behance, Pinterest hoặc nguồn tương đương | Quy trình | Chung | Không | Không | game-ui-kit/references/design-decisions.md:7 |
| B103 | Lưu reference được chọn kèm provenance (nguồn gốc) | Quy tắc cứng | Chung | Có: kiểm metadata nguồn | Không | game-ui-kit/references/design-decisions.md:7 |
| B104 | Đưa team 2-3 hướng visual khác biệt rõ, đề xuất một hướng và giải thích vì sao hợp gameplay | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:8 |
| B105 | Với mỗi ảnh reference nói rõ mượn gì và ở đâu: style (palette, shape, material, typography, icon), layout (phân cấp, nhóm, tương tác) hay function | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:8 |
| B106 | Reference layout có thể khác style (mượn chéo được) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:8 |
| B107 | Thiết kế visual nguyên bản cho dự án, không sao chép reference | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:8 |
| B108 | Giải thích các phụ thuộc kỹ thuật của hướng, ví dụ background blur | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:8 |
| B109 | Dự án nhanh/nhỏ: mặc định popup surface opaque dễ đọc trên nền dim, không blur | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:8 |
| B110 | Popup trong mờ nhiều nội dung + blur chỉ khi hữu ích và khả thi | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:8 |
| B111 | HUD frame mảnh trong mờ là lựa chọn riêng; phải kiểm contrast trên cảnh thật | Tư duy thiết kế | Chung | Có: đo contrast trên ảnh composite | Không | game-ui-kit/references/design-decisions.md:8 |
| B112 | Phải có team duyệt hướng trước khi làm demo visual đầu tiên, hoặc tái dùng hướng đã duyệt | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/design-decisions.md:9 |
| B113 | Ghi hướng + lý do vào `style/style_guide.md`; style board tách biệt với PNG màn đã duyệt chính xác | Quy trình | Chung | Có: kiểm file | Không | game-ui-kit/references/design-decisions.md:9 |
| B114 | Chọn màn đại diện làm sớm theo rủi ro mà chúng bao phủ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:9 |
| B115 | Shop IAP dùng để test offer hấp dẫn, item rõ, giá và nút mua | Tư duy thiết kế | BlockWar | Không | Không | game-ui-kit/references/design-decisions.md:9 |
| B116 | In-game dùng để test tầm nhìn thế giới, HUD tương tác thường xuyên, dễ điều khiển | Tư duy thiết kế | BlockWar | Không | Không | game-ui-kit/references/design-decisions.md:9 |
| B117 | Shop hoặc mode picker đã duyệt chỉ chốt những quyết định mà demo đó thể hiện | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/design-decisions.md:9 |
| B118 | Mỗi màn được chọn phải xác định: mục tiêu hiện tại của người chơi, dữ liệu bắt buộc đọc, hành động kế tiếp, control phải luôn thấy, mức hiện cảnh, nhấn cảm xúc | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:13 |
| B119 | Quyết định cả kiểu trình bày lẫn layout bên trong: so popup, fullscreen, HUD hay overlay trên gameplay dim | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:13 |
| B120 | Giải thích ngắn các điểm lệch đáng kể khi trình demo | Quy trình | Chung | Không | Không | game-ui-kit/references/design-decisions.md:13 |
| B121 | Thay đổi gameplay/tính năng vẫn phải qua prototype review | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/design-decisions.md:13 |
| B122 | HUD: để playfield hiện, control trong tầm với; nhóm thông tin thường trực gọn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:15 |
| B123 | HUD: tích hợp progression quanh avatar, giữ tên + level, cân nhắc thu gọn nav phụ nhưng vẫn truy cập rõ | Tư duy thiết kế | BlockWar | Không | Không | game-ui-kit/references/design-decisions.md:15 |
| B124 | Màn lối vào liên quan: nhận diện các màn cùng nhiệm vụ kể cả khác mode; định nghĩa vị trí, section, master chung + field/artwork thay được để Unity lắp một cấu trúc reusable | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:16 |
| B125 | Entry Duel/Chaos/Defense dùng chung cấu trúc full-screen: title, stage, luật ngắn, rank/điểm, điều kiện vào thật, nút Enter Match | Tư duy thiết kế | BlockWar | Không | Không | game-ui-kit/references/design-decisions.md:16 |
| B126 | Minh họa entry lấy từ map và hành động chính: Duel 2 fighter; Chaos 3 người gợi đám đông + ghi số người chính xác bằng chữ; Defense nhấn bảo vệ Core | Tư duy thiết kế | BlockWar | Không | Không | game-ui-kit/references/design-decisions.md:16 |
| B127 | Màn nhiều thông tin (Inventory, Character, Missions, shop): ưu tiên điều hướng, đọc và so sánh | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:17 |
| B128 | Giữ phân cấp tab chính/phụ dễ đọc | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:17 |
| B129 | Bố trí nội dung thật trước rồi mới định kích thước popup | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:17 |
| B130 | Mở rộng popup bằng body stretch-safe theo ngang hoặc dọc, giữ góc, viền và scale chi tiết | Tư duy thiết kế | Chung | Có: QA 9-slice | Không | game-ui-kit/references/design-decisions.md:17 |
| B131 | Settings/Profile dùng layout gọn khi nội dung cho phép | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:17 |
| B132 | Giữ vị trí tab/header/close ổn định trong cùng một popup | Tư duy thiết kế | Chung | Có: so tọa độ giữa các state | Không | game-ui-kit/references/design-decisions.md:17 |
| B133 | Khoảnh khắc cảm xúc (thắng/thua, kết quả trận, champion, thưởng, level up) nhận diện theo mục đích và nhấn mạnh đúng mức xứng đáng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:18 |
| B134 | Công cụ nhấn cảm xúc: pose, typography, emblem, VFX, ghi chú animation cho Unity | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:18 |
| B135 | Khoảnh khắc cảm xúc có thể bố cục trực tiếp trên gameplay dim thay vì popup | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:18 |
| B136 | Bracket: chỉ rõ người chơi, vòng hiện tại, đối thủ, kết quả, hành động kế; nhấn mạnh tăng dần tới Final và Champion | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:18 |
| B137 | Chọn asset chỉ sau khi bố cục và phân cấp đã rõ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:19 |
| B138 | Sinh demo nhất quán bằng image reference cố định + bất biến identity/detail tường minh, thay vì ép ghép component lệch nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:19 |
| B139 | Giữ file gốc, giữ màn parent của popup nguyên vẹn, thiết kế resize = uniform scale + trục 9-slice được phép | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/design-decisions.md:19 |
| B140 | Được tạo component mới hoặc treatment nhẹ hơn khi cần, nhưng trong ngôn ngữ visual đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:19 |
| B141 | Dùng Pixel/Voxel có chọn lọc (font bitmap, chi tiết bậc thang, checker, tia lửa) kết hợp bề mặt nội dung mềm, đơn giản hơn | Tư duy thiết kế | BlockWar | Không | Không | game-ui-kit/references/design-decisions.md:19 |
| B142 | Cấu trúc chung phục vụ một tác vụ UX lặp lại, dù minh họa và dữ liệu khác nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:19 |
| B143 | Xác lập tác vụ người chơi, thứ tự đọc và nội dung có thể co giãn trước khi thêm trang trí | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:23 |
| B144 | Nhóm hành động theo vai trò và thời điểm sử dụng; khoảng cách/căn lề tự tạo nhóm mà không cần panel chung | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:23 |
| B145 | Lối vào Shop có thể thuộc nhóm navigation dù đích là kiếm tiền | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:23 |
| B146 | Phân bổ kích thước, contrast, diện tích màu và chi tiết theo phân cấp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:24 |
| B147 | Palette gắn kết có accent và màu trạng thái; chỉ khớp vài hue là chưa đủ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:24 |
| B148 | Ẩn dụ sáng tạo phải phục vụ sự rõ ràng, so sánh và ngôn ngữ visual đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:24 |
| B149 | Bỏ trang trí không thêm identity, ý nghĩa hay giá trị thị giác | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:24 |
| B150 | Diễn tả chiều sâu bằng màu face/edge liên quan nhau, hình contour và ánh sáng có chủ ý | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:25 |
| B151 | Tái dùng cấu trúc của một component family, chỉ đổi symbol/màu trạng thái cho vai trò mới | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:25 |
| B152 | Phân biệt lettering title với chữ navigation/body; viền đen hay một text effect duy nhất không phải quy tắc style phổ quát | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:25 |
| B153 | Đánh giá ở kích thước hiển thị đích | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:26 |
| B154 | Không thu nhỏ cả collection cho vừa một viewport nếu hại việc đọc/so sánh; cân nhắc scroll + gợi ý còn nội dung | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:26 |
| B155 | Kiểm vị trí cuối (scroll end) và các tỉ lệ khung liên quan để không mất nội dung quan trọng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:26 |
| B156 | Chỉ bỏ hướng dẫn thừa khi affordance còn lại đủ rõ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:26 |
| B157 | Preview tĩnh không chứng minh hành vi touch/scroll | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:26 |
| B158 | Liệt kê state thật trước khi đếm số ảnh demo cần làm | Quy trình | Chung | Không | Không | game-ui-kit/references/design-decisions.md:30 |
| B159 | Gộp state tương thích vào một màn khi được (Shop owned + available + loading; Missions claimable/claimed/chưa đủ điều kiện) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:30 |
| B160 | State loại trừ nhau: dùng so sánh tập trung khi phần còn lại của màn giống nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:30 |
| B161 | Làm demo full riêng khi layout, overlay hoặc tương tác tổng thể thay đổi | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:30 |
| B162 | Kiểm độc lập ba trục: selection, availability, action priority | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:32 |
| B163 | Phân biệt selected/unselected tab và slot, toggle on/off, enabled/disabled, locked | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:32 |
| B164 | Dùng màu, stroke, icon hoặc treatment để selection và lock nhận ra được | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:32 |
| B165 | Workshop: xanh lá = selected + Place chính hợp lệ; xanh dương = slot thay thế đã mở / Edit phụ; xám + khóa = slot khóa; Build xám = disabled; nút x2 thưởng tùy chọn màu vàng bên phải | Tư duy thiết kế | BlockWar | Không | Không | game-ui-kit/references/design-decisions.md:32 |
| B166 | Chọn màu và vị trí theo hệ visual, thiết bị và hành động thực tế, không bê nguyên ví dụ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:32 |
| B167 | Setup chọn margin dự án 36 hoặc 40 px và lưới 4 px trên canvas thiết kế | Quy tắc cứng | Chung | Có: layout_guides.py | Không | game-ui-kit/references/design-decisions.md:36 |
| B168 | Áp margin/lưới khi lập wireframe và layout demo; xét thêm safe area thiết bị | Quy tắc cứng | Chung | Có: layout_guides.py | Không | game-ui-kit/references/design-decisions.md:36 |
| B169 | Kích thước, padding, hàng/cột tương tự và khoảng cách lặp đều theo lưới 4 px | Quy tắc cứng | Chung | Có: kiểm bội số 4 và equal_spacing | Không | game-ui-kit/references/design-decisions.md:36 |
| B170 | Bleed trang trí và ảnh backdrop được vượt guide nội dung | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:36 |
| B171 | Tái dùng guide trong Photoshop | Quy trình | Chung | Không | Không | game-ui-kit/references/design-decisions.md:36 |
| B172 | Setup bật MREC và Banner độc lập | Form-UX | Chung | Có: kiểm setup.json | Không | game-ui-kit/references/design-decisions.md:38 |
| B173 | Mỗi màn chỉ chọn trong loại ads đã bật, hoặc None | Quy tắc cứng | Chung | Có: validate brief màn | Không | game-ui-kit/references/design-decisions.md:38 |
| B174 | Mockup kế thừa mô tả màn, lựa chọn ads (kể cả None) và cạnh Banner từ wireframe | Quy trình | Chung | Có: so brief | Không | game-ui-kit/references/design-decisions.md:38 |
| B175 | Màn chưa có lựa chọn ads thì hỏi khi thu brief mockup | Form-UX | Chung | Không | Không | game-ui-kit/references/design-decisions.md:38 |
| B176 | Setup cũ không có field ads = không cấu hình ads, trừ khi team cập nhật setting | Quy tắc cứng | Chung | Có: thiếu field thì coi None | Không | game-ui-kit/references/design-decisions.md:38 |
| B177 | Chi tiết theo màn trong form thu gọn tới khi chọn; chỉ hiện chọn cạnh Banner khi cần | Form-UX | Chung | Không | Không | game-ui-kit/references/design-decisions.md:38 |
| B178 | Màn có ads: dành chỗ ads trước khi định kích thước UI | Tư duy thiết kế | Chung | Có: layout_guides ui_bounds | Không | game-ui-kit/references/design-decisions.md:40 |
| B179 | Landscape: MREC bên trái, UI bên phải; Portrait: MREC phía trên, UI bên dưới | Quy tắc cứng | Chung | Có: layout_guides | Không | game-ui-kit/references/design-decisions.md:40 |
| B180 | Banner mặc định ở đáy; đặt trên khi PO chọn | Quy tắc cứng | Chung | Có: brief banner_edge | Không | game-ui-kit/references/design-decisions.md:40 |
| B181 | Banner hiển thị bằng placeholder trắng mảnh | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/design-decisions.md:40 |
| B182 | Kích thước ads theo config ads dự án + quy đổi canvas, theo guidance của ad network; AdMob fixed: MREC 300x250 dp, Banner 320x50 dp; adaptive Banner có thể cao khác | Công cụ-kỹ thuật | Chung | Có: tính quy đổi | Không | game-ui-kit/references/design-decisions.md:40 |
| B183 | Vùng ads riêng biệt, cách control đủ xa theo policy Banner/MREC (chống click nhầm) | Quy tắc cứng | Chung | Có: layout_guides kiểm khoảng cách | Không | game-ui-kit/references/design-decisions.md:40 |
| B184 | Có cả MREC và Banner: dành chỗ cùng lúc và kiểm trực quan khoảng cách tới nút và vùng scroll | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/design-decisions.md:40 |
| B185 | Ảnh sinh ra: đo composite thực và chỉnh trước khi đưa review | Quy tắc cứng | Chung | Có: đo ui_boxes | Không | game-ui-kit/references/design-decisions.md:40 |
| B186 | Dự án mới chạy `scripts/layout_guides.py <kit>/briefs/setup.json <measurement.json>` trước khi show wireframe hay demo | Quy trình | Chung | Có: chạy script | Không | game-ui-kit/references/design-decisions.md:42 |
| B187 | Measurement JSON: `size` khớp Setup, `safe_area` (insets px), `ads` từ brief màn + `mrec_size`/`banner_size` px canvas, `ui_boxes` tên→[x,y,w,h], `equal_spacing` (axis + items thứ tự) | Công cụ-kỹ thuật | Chung | Có: validate schema | Không | game-ui-kit/references/design-decisions.md:42 |
| B188 | Hai bước: tính `ui_bounds` không box để lập layout; rồi đo UI thật và sửa vi phạm | Quy trình | Chung | Có | Không | game-ui-kit/references/design-decisions.md:42 |
| B189 | `--image/--output` vẽ placeholder ads lên một preview review riêng; giữ preview cho review | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/design-decisions.md:42 |
| B190 | Placeholder ads thuộc layout check, không phải sprite game tái dùng | Quy tắc cứng | Chung | Có: không có trong manifest | Không | game-ui-kit/references/design-decisions.md:42 |

## export.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B191 | `$export` nhận ảnh mockup có sẵn hoặc kit layout có sẵn; không cần setup, wireframe hay mockup được sinh trước | Quy trình | Chung | Không | Không | game-ui-kit/references/export.md:3 |
| B192 | Màn được cung cấp là design target; không bắt sinh concept mới hay chạy `$mockup` trước | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:3 |
| B193 | Resolve/tạo kit bên ngoài và `.active`; mọi đường dẫn làm việc/giao nằm ngoài source game project trừ khi có yêu cầu trực tiếp | Ranh giới quyền | Chung | Có: kiểm path ngoài project | Không | game-ui-kit/references/export.md:7 |
| B194 | Unity JSON là file giao, không phải quyền import resource, sửa Unity hay commit/push | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:7 |
| B195 | Chạy `state.py <kit> begin export`, ghi tiến độ để `$info`, chuyển lệnh, resume, `$reset` hoạt động cho phiên chỉ-export | Quy trình | Chung | Có: kiểm state file | Không | game-ui-kit/references/export.md:7 |
| B196 | Giữ file đính kèm chat và prefill form bằng `delivery.py add-source <kit> "<file>" [--screen]`, lặp cho nhiều file | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/export.md:8 |
| B197 | ZIP/RAR giải nén vào `inputs/`; form nhận cả folder kèm con và giữ grouping | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/export.md:8 |
| B198 | Không sửa file gốc của user | Quy tắc cứng | Chung | Có: hash | Không | game-ui-kit/references/export.md:8 |
| B199 | Lệnh add-source chỉ draft form; không phải submit và không phải phép dùng lại lựa chọn output cũ | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:8 |
| B200 | Mở `ask.py export <kit> --out briefs/export.json` mỗi lần và chờ tới SUBMITTED | Form-UX | Chung | Có: kiểm trạng thái form | Không | game-ui-kit/references/export.md:9 |
| B201 | Layout có sẵn chọn trực tiếp; còn lại dùng file ảnh, mỗi ảnh có tên màn và note tùy chọn | Form-UX | Chung | Không | Không | game-ui-kit/references/export.md:9 |
| B202 | Form export không hỏi genre/gameplay; tái dùng note và font đã cung cấp | Form-UX | Chung | Không | Không | game-ui-kit/references/export.md:9 |
| B203 | Form có 5 lựa chọn multi-select độc lập: `ui_kit` (Bộ UI kit và ảnh demo), `components_psd` (Bộ UI kit PSD), `screen_psd` (PSD từng màn), `unity` (Dữ liệu ghép Unity JSON), `zip` (Gói ZIP và báo cáo) | Form-UX | Chung | Có: schema export.json | Không | game-ui-kit/references/export.md:12 |
| B204 | `ui_kit` là một lựa chọn gộp: sprite chung, element riêng màn và PNG demo dựng lại từ các component đó | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/export.md:14 |
| B205 | `components_psd` = master `components.psd` editable, component tách riêng ở đúng kích thước sprite | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/export.md:15 |
| B206 | `screen_psd` = PSD mỗi màn/version, nhóm UI, live text, artwork tách | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/export.md:16 |
| B207 | `unity` = dữ liệu lắp, anchor suy luận, dependency resource; không dựng scene engine | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:17 |
| B208 | `zip` cần ít nhất một lựa chọn khác | Quy tắc cứng | Chung | Có: validate form | Không | game-ui-kit/references/export.md:18 |
| B209 | Không tự bật mọi format, ép Unity JSON hay tách demo thành lựa chọn riêng | Form-UX | Chung | Không | Không | game-ui-kit/references/export.md:20 |
| B210 | File render/QA nội bộ là working data, không phải deliverable thêm | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:20 |
| B211 | Hai lựa chọn PSD hiện picker phiên bản Photoshop; bắt chọn tường minh kể cả chỉ có 1 bản; dùng bản đó suốt tạo + verify; không fallback về default hay bản khác | Quy tắc cứng | Chung | Có: kiểm path exe trong brief | Không | game-ui-kit/references/export.md:20 |
| B212 | Form hỏi cách xử lý background trong PSD | Form-UX | Chung | Không | Không | game-ui-kit/references/export.md:20 |
| B213 | Xem từng ảnh nguồn; tên màn trống thì suy từ nội dung, báo user và cập nhật `sources[].screen` trước khi prepare | Quy trình | Chung | Không | Không | game-ui-kit/references/export.md:24 |
| B214 | Cùng tên màn = các version của cùng một màn; màn khác phải dùng tên khác | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:24 |
| B215 | Giữ chữ UI tiếng Anh của ảnh nguồn hoặc dịch copy giữ lại sang tiếng Anh theo SKILL.md | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/export.md:24 |
| B216 | `delivery.py prepare` đọc kích thước ảnh thực, ghi path/hash/size/orientation/stem layout vào `briefs/export_sources.json`; không tạo `setup.json`; các màn được khác kích thước | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/export.md:30 |
| B217 | `NEEDS_RECONSTRUCTION` nghĩa là tiếp tục làm phần tái tạo, không dừng hay đòi lệnh khác | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:30 |
| B218 | Prepare resume được; nguồn không đổi giữ nguyên tên layout đã cấp | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/export.md:30 |
| B219 | Nhận diện trực quan trước; tên theo file chỉ là fallback | Quy trình | Chung | Không | Không | game-ui-kit/references/export.md:32 |
| B220 | Ảnh vượt giới hạn layout: thống nhất độ phân giải làm việc đồng đều, giữ gốc, không lặng lẽ stretch | Quy tắc cứng | Chung | Có: so tỉ lệ | Không | game-ui-kit/references/export.md:32 |
| B221 | Nguồn PSD cần composite preview đọc được hoặc mở trong Photoshop; không suy chi tiết thiết kế từ tên file | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:32 |
| B222 | Export giữ reuse sprite chính xác: master duyệt dùng được là asset thật trên mọi màn, giữ artwork, cùng resource qua các màn | Quy tắc cứng | Chung | Có: dedupe hash | Không | game-ui-kit/references/export.md:36 |
| B223 | PNG demo, PSD, Unity đều lắp từ các resource đó | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:36 |
| B224 | Sinh full-screen theo reference là workflow `$mockup`, không thay thế lắp ráp khi export | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:36 |
| B225 | Chỉ tái tạo asset thiếu/bị che/lỗi trong scope; không regenerate master sạch đã duyệt chỉ để compose | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:36 |
| B226 | Theo sprite-quality: restore native-size, giữ contour antialias, feather thêm = 0, màu material mượt, alpha lõi đặc | Quy tắc cứng | Chung | Có: sprite_quality.py | Không | game-ui-kit/references/export.md:38 |
| B227 | Khớp độ tối/sáng, mềm và lan của shadow/FX với demo | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/export.md:38 |
| B228 | Xử lý effect riêng nội bộ, mặc định giao 1 PNG đã gộp mỗi asset | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:38 |
| B229 | Sửa chữa được phép tái dùng lựa chọn đã submit; chỉ mở lại form khi có lệnh export mới hoặc lựa chọn đổi/thiếu | Form-UX | Chung | Không | Không | game-ui-kit/references/export.md:38 |
| B230 | Sửa mẫu giới hạn ở asset được yêu cầu; chờ user review trước khi thay diện rộng khi được yêu cầu | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:38 |
| B231 | Với demo cung cấp: xác định surface, control, icon, art, background, font dùng chung và phần riêng màn trên mọi màn đã chọn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/export.md:40 |
| B232 | Ghi nguồn và kế hoạch tái tạo vào `briefs/export_reconstruction.md` | Quy trình | Chung | Có: file tồn tại | Không | game-ui-kit/references/export.md:40 |
| B233 | Tái dùng asset nguồn có sẵn; giữ variant visual/state thật; dedupe cùng artwork qua các màn | Tư duy thiết kế | Chung | Có: dedupe pixel | Không | game-ui-kit/references/export.md:40 |
| B234 | Screenshot nguồn là reference, không phải UI kit đã tách hay PSD editable | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/export.md:40 |
| B235 | Tái tạo từ demo phẳng theo photoshop.md: shape/effect native tái dùng, Smart Object full-res sạch, live text; tái tạo phần UI bị che, alpha sạch; báo suy luận và giới hạn | Quy trình | Chung | Không | Không | game-ui-kit/references/export.md:42 |
| B236 | Mọi cảnh cần thì theo backgrounds.md; target lấy từ note export hoặc base size thực + tỉ lệ test mặc định theo orientation; không cần Setup | Quy trình | Chung | Không | Không | game-ui-kit/references/export.md:43 |
| B237 | Component PNG và artwork phức tạp: dùng built-in `image_gen` khi cần isolate/reconstruct/outpaint; đọc `imagegen` trước, xem edit target local | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/references/export.md:44 |
| B238 | Báo trước số lần edit ảnh dự kiến trong scope tái tạo; tôn trọng giới hạn đã thỏa thuận; chỉ hỏi khi vượt scope/số lượng | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:44 |
| B239 | Design target đã cung cấp thì không cần vòng concept review mới | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:44 |
| B240 | Sheet sinh ra xử lý bằng `uikit.py slice`; file cô lập sạch dùng `uikit.py import --map`; không sửa tay manifest; giữ tên nguồn với asset từ kit cũ | Quy tắc cứng | Chung | Có: manifest hash | Không | game-ui-kit/references/export.md:45 |
| B241 | Font khi export: khớp trực quan theo vai trò, giữ file/weight thật, báo thay thế trung thực; screenshot không cho ra file font | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:45 |
| B242 | Lettering tiếng Anh trang trí có chủ ý export thành PNG resource có tên kèm FX, không thay bằng live text chung | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:45 |
| B243 | Dựng `mockups/<layout>.json` theo kích thước nguồn, nguồn làm `reference`, element thật, text thường khi hợp và lettering import khi cần | Quy trình | Chung | Có: validate layout | Không | game-ui-kit/references/export.md:46 |
| B244 | Đo box text-only từ mặt dùng được, loại padding shadow, icon và đỉnh trang trí | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/export.md:46 |
| B245 | Lắp lại màn từ resource; không dùng cả screenshot demo làm background có UI baked | Quy tắc cứng | Chung | Có: background không phải ảnh nguồn | Không | game-ui-kit/references/export.md:46 |
| B246 | Khi tái tạo demo cung cấp, không thêm tính năng từ "screen minimum" chung | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:46 |
| B247 | Render và so ở kích thước nguồn, chạy QA sprite/9-slice, kiểm cả component và demo lắp lại | Quy trình | Chung | Có: render + diff | Không | game-ui-kit/references/export.md:47 |
| B248 | Theo Unity proportions: scale transform 1 mặc định, uniform khi cần, extend slice-safe trên trục cho phép; kiểm góc/viền và tỉ lệ label/icon ở placement min/max | Quy tắc cứng | Chung | Có: QA 9-slice | Không | game-ui-kit/references/export.md:47 |
| B249 | Dùng check clean + overlay theo layout của background profile; layout có sẵn vào thẳng bước validate/reuse, không sinh lại art | Quy trình | Chung | Có | Không | game-ui-kit/references/export.md:47 |
| B250 | Cấu trúc output là pattern: `UI/Base/<family thật>/...`, `UI/<screen>/demo/<screen>__v1.png` + asset riêng màn; không phải danh mục cố định | Tư duy thiết kế | Chung | Có: kiểm cây thư mục | Không | game-ui-kit/references/export.md:51 |
| B251 | `Base` chứa component dùng chung hoặc dự định lặp; folder family đặt theo asset thật của game; chỉ tạo folder có nội dung | Tư duy thiết kế | Chung | Có: không folder rỗng | Không | game-ui-kit/references/export.md:62 |
| B252 | Không tạo sẵn skeleton Button/Popup/BG/Font cố định từ kit mẫu | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/export.md:62 |
| B253 | Folder màn dùng tên màn thật, mỗi folder có `demo/` chứa các version PNG lắp hoàn chỉnh đã chọn | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/export.md:62 |
| B254 | Mỗi asset chỉ ở một nơi: resource chung đẩy lên Base, màn khác tham chiếu, không copy vào từng màn | Quy tắc cứng | Chung | Có: kiểm trùng hash | Không | game-ui-kit/references/export.md:62 |
| B255 | Giữ khác biệt thật, không gộp các thiết kế giống nhưng khác nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/export.md:62 |
| B256 | `delivery.py build` phát hiện dùng chung qua tên màn và dedupe pixel RGBA + kích thước giống nhau dù tên/metadata khác; giữ alias mapping | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/export.md:64 |
| B257 | `briefs/export_folders.json` tùy chọn để phân loại ngữ nghĩa (screens, families, assets, screen_groups, base) | Công cụ-kỹ thuật | Chung | Có: schema | Không | game-ui-kit/references/export.md:64 |
| B258 | Tên trong export_folders là tùy chọn riêng cho game, không phải mặc định cho mọi game | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/export.md:76 |
| B259 | `base` có thể promote component dù hiện chỉ xuất hiện ở 1 màn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/export.md:76 |
| B260 | Không dùng "Base" làm tên màn; không tạo folder rỗng | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/export.md:76 |
| B261 | Font native giữ định dạng gốc; background cảnh giữ ảnh full, không thành sprite 9-slice trong suốt | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/export.md:76 |
| B262 | `ui_kit`: copy asset/font đã dedupe, render mới mọi version vào `demo/`; không thay demo lắp lại bằng screenshot cung cấp; mapping + 9-slice ghi trong report nội bộ | Quy tắc cứng | Chung | Có: hash demo khác ảnh nguồn | Không | game-ui-kit/references/export.md:80 |
| B263 | `screen_psd`: chạy `uikit.py psd <kit> --layout --background --art image` mỗi layout với Photoshop đã chọn; hoàn tất/verify trong cùng Photoshop | Quy trình | Chung | Không | Không | game-ui-kit/references/export.md:81 |
| B264 | Proof PSD (`export/psd_report.json`) phải giữ `photoshop`, `layout_sha256`, `psd_sha256` hiện hành, bằng chứng fidelity, warnings; JSX đang chờ không phải PSD đã verify | Quy tắc cứng | Chung | Có: so hash | Không | game-ui-kit/references/export.md:81 |
| B265 | `components_psd`: dựng `export/psd/components.psd` trong Photoshop đã chọn: component là shape/effect native, label live riêng, art trong Smart Object full-res; không tạo PSD màn không liên quan để ra master | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:82 |
| B266 | Components master: mở lại, kiểm layer native, export artboard đúng size trong suốt, verify 9-slice, render so với nguồn duyệt; `components_report.json` `verified: true` chỉ sau các kiểm đó | Quy tắc cứng | Chung | Có: report + hash | Không | game-ui-kit/references/export.md:82 |
| B267 | `unity`: `uikit.py unity <kit> --layout` mỗi layout, ghi hash layout; delivery remap ref về 1 vị trí resource; chỉ kèm dependency cần thiết dưới `Unity/Assets`; báo anchor suy luận/font thiếu binding | Quy tắc cứng | Chung | Có: hash layout | Không | game-ui-kit/references/export.md:83 |
| B268 | `zip`: chỉ file đã chọn + dependency + report cho user; không gồm export cũ, upload đầu vào, dữ liệu làm việc ẩn | Quy tắc cứng | Chung | Có: liệt kê nội dung zip | Không | game-ui-kit/references/export.md:84 |
| B269 | `resources` trong components proof = {element_id: pixel_hash} qua `delivery.pixel_hash`; tập chọn lấy bằng `delivery.collect` để master cũ thiếu resource không lọt | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/export.md:86 |
| B270 | Sau sửa Photoshop thủ công cập nhật hash PSD và ghi đã kiểm gì; không bịa điểm verify | Quy tắc cứng | Chung | Có: hash | Không | game-ui-kit/references/export.md:86 |
| B271 | `--force` chỉ khi được yêu cầu thay delivery cũ; build trong staging rồi mới thay `export/delivery/` | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:92 |
| B272 | Thiếu layout, background check stale/fail, thiếu PSD verify, Unity data stale → dừng đóng gói | Quy tắc cứng | Chung | Có: delivery.py build | Không | game-ui-kit/references/export.md:92 |
| B273 | Manifest giao lưu ở `export/delivery_report.json`; `$info` đọc được kể cả không có setup; render/script/QA nội bộ ở folder làm việc | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/export.md:92 |
| B274 | Kiểm file cuối + demo; báo bằng tiếng Việt: path thực, fidelity so screenshot, giới hạn suy luận/font/9-slice, tổng số ảnh đã sinh | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/export.md:94 |
| B275 | Không tuyên bố art đã verify chỉ từ tồn tại file hay hình học | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:94 |
| B276 | Đánh dấu export xong chỉ sau khi giao đủ output yêu cầu; không bắt user chạy lệnh tiên quyết khác để tiếp tục | Quy trình | Chung | Có: state done sau report | Không | game-ui-kit/references/export.md:94 |
| B277 | Dự án có cấu hình: build copy demo PNG đã chọn vào "Folder chứa demo chốt được xuất khi xuất file", giữ path screen/demo/version; kiểm `project_demo_sync` | Quy trình | Chung | Có: report | Không | game-ui-kit/references/export.md:96 |
| B278 | Cập nhật section final-export riêng trên file Figma duy nhất, verify qua connector rồi mới đánh hash synced | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:96 |
| B279 | Copy/remote còn pending phải báo trung thực và resume mà không build lại output đã thành công | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/export.md:96 |
| B280 | Sprite làm việc nội bộ không tự thêm format chưa chọn | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/export.md:96 |

## fonts.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B281 | Áp cho chọn font, localize tiếng Anh, lettering trang trí, text FX và đặt chữ trong concept, sprite, mockup, export | Quy trình | Chung | Không | Không | game-ui-kit/references/fonts.md:3 |
| B282 | Giữ typography của thiết kế duyệt cẩn thận như các artwork khác | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:3 |
| B283 | Chọn font và chọn giao lettering dạng ảnh là hai quyết định riêng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:3 |
| B284 | Label thường, mô tả, giá trị thay đổi, copy localize: dùng font khớp, text editable/native khi target hỗ trợ đúng appearance | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:9 |
| B285 | Display lettering (title, biển, logo, emblem có relief, highlight hình, extrusion, warp, baseline cong): ưu tiên artwork tiếng Anh trung thành, PNG trong suốt kèm FX; không giản lược thành live text chỉ vì có chữ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:10 |
| B286 | Giữ source native khi có/được yêu cầu, nhưng ưu tiên live text không được đè appearance trang trí đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:12 |
| B287 | Trong PSD: lettering trang trí embed Smart Object full-res; copy thường vẫn là live text | Quy tắc cứng | Chung | Có: kiểm loại layer | Không | game-ui-kit/references/fonts.md:12 |
| B288 | Một PNG lettering có thể chứa nhiều layer text/effect trong source làm việc | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/fonts.md:12 |
| B289 | Tái dùng surface button/title độc lập; đặt PNG lettering là `element` có `label` tiếng Anh; không render thêm `text` trùng lên | Quy tắc cứng | Chung | Có: item có element lettering không kèm text | Không | game-ui-kit/references/fonts.md:14 |
| B290 | Đánh dấu lettering `role: "art"` để PSD route đúng; detail native khớp placement lớn nhất; giữ AA và effect đầy đủ | Quy tắc cứng | Chung | Có: kiểm role, so size | Không | game-ui-kit/references/fonts.md:14 |
| B291 | Tôn trọng font user bắt buộc; nếu user chỉ đưa bộ font thì đánh giá file nào hợp vai trò, không lấy file đầu tiên | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:18 |
| B292 | Phân tích lettering demo: family/style, cấu tạo glyph, width, weight, x-height, case, độ tròn, terminal, slant, spacing, nhịp dòng; phân biệt branding/title/button/nav/body/số khi khác nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:19 |
| B293 | So font ứng viên bằng từ/glyph mẫu từ demo ở cùng kích thước hiển thị, ban đầu không FX; tìm font local/cung cấp trước rồi nguồn uy tín | Quy trình | Chung | Không | Không | game-ui-kit/references/fonts.md:20 |
| B294 | Category theo genre chỉ là gợi ý tìm kiếm, không phải bằng chứng khớp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:20 |
| B295 | Không mặc định Lilita One và không lặp một font cho các vai trò không liên quan | Quy tắc cứng | Chung | Có: cảnh báo nếu chọn Lilita One mặc định | Không | game-ui-kit/references/fonts.md:20 |
| B296 | Chọn match gần nhất + weight/style thực; ghi family, file, weight, variable axes, vai trò, lý do thay thế vào style guide/notes | Quy trình | Chung | Có: kiểm notes có trường | Không | game-ui-kit/references/fonts.md:21 |
| B297 | Font thay thế gần giống không phải là xác định được font gốc | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:21 |
| B298 | Render bằng file font đã chọn và xem trong ngữ cảnh; tên font trong prompt image-gen không chứng minh generator dùng font đó; lettering sinh ra báo là "recreation" | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/fonts.md:22 |
| B299 | Dùng bộ font gọn theo vai trò, nhưng không ép trần 1-2 font nếu hại fidelity | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:24 |
| B300 | Bộ Lobster Two / Baloo 2 / Nunito chỉ là ví dụ cho một reference bakery, không phải mặc định | Tư duy thiết kế | Bakery (dự án tiệm bánh) | Không | Không | game-ui-kit/references/fonts.md:24 |
| B301 | Lưu file .ttf/.otf đã chọn dưới `ui_art/<kit>/fonts/` kèm thông tin license; tìm cả trong folder asset khác của kit | Quy tắc cứng | Chung | Có: kiểm file + license | Không | game-ui-kit/references/fonts.md:26 |
| B302 | Font không có trong catalog download: lấy từ nguồn chính thức hoặc file user; catalog không giới hạn font được dùng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:26 |
| B303 | Kiểm glyph coverage và weight thật được render; variable font: tên file không chọn Bold/ExtraBold, dùng axes hoặc instance cố định | Quy tắc cứng | Chung | Có: uikit.py fonts | Không | game-ui-kit/references/fonts.md:26 |
| B304 | Bind font tường minh, không dựa thứ tự alphabet trong `fonts/` | Quy tắc cứng | Chung | Có: layout có key font | Không | game-ui-kit/references/fonts.md:28 |
| B305 | Renderer cơ bản chỉ hỗ trợ một `font` cấp layout; không có font cấp item hay key text-FX tùy ý | Công cụ-kỹ thuật | Chung | Có: schema | Không | game-ui-kit/references/fonts.md:28 |
| B306 | Vai trò tĩnh khác hoặc FX không hỗ trợ: render/import PNG lettering, hoặc hoàn tất text/effect native trong Photoshop đã chọn | Quy trình | Chung | Không | Không | game-ui-kit/references/fonts.md:28 |
| B307 | Copy động giữ ở target hỗ trợ binding font thật; báo giới hạn preview/export thay vì lặng lẽ đổi font | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/fonts.md:28 |
| B308 | `uikit.py fonts --add "<family>"` tải font catalog + license; `uikit.py fonts` chỉ kiểm glyph coverage, không chứng nhận giống/style/căn quang học | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/fonts.md:30 |
| B309 | Đóng gói font thật mà deliverable cần (khi license cho phép) và kiểm gói cuối có chứa; không tuyên bố đã cung cấp font không đóng gói | Quy tắc cứng | Chung | Có: kiểm zip/delivery | Không | game-ui-kit/references/fonts.md:30 |
| B310 | Đọc reference để phân biệt cast/drop shadow, stroke, bevel, extrusion, inner lighting, gloss, glow; shadow không phải outline | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:34 |
| B311 | Khớp màu, hướng, offset, độ đậm/sáng, mềm, spread, depth ở scale hiển thị cuối; giữ highlight có hình và relief contour, không giả mọi thứ bằng outline | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:34 |
| B312 | Không bật `text_stroke` như fix độ đọc phổ quát hoặc để giả shadow của reference; stroke renderer dùng màu contrast tự động, chỉ dùng khi thật sự khớp | Quy tắc cứng | Chung | Có: cảnh báo text_stroke | Không | game-ui-kit/references/fonts.md:36 |
| B313 | Shadow/relief/chữ cong không hỗ trợ phải render trung thành bằng artwork hoặc effect native, không thay bằng toggle gần nhất | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/fonts.md:36 |
| B314 | Localize copy giữ lại sang tiếng Anh, giữ nghĩa, phân cấp, tính chất thị giác; chỉnh cỡ chữ, spacing, xuống dòng theo độ dài bản dịch | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/fonts.md:38 |
| B315 | Không kéo giãn glyph ngang, không chọn font lệch chỉ để lấp hộp, không thêm chữ/tính năng không có trong thiết kế | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/fonts.md:38 |
| B316 | Kiểm chính tả chính xác và xóa bóng chữ cũ sau khi thay | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/fonts.md:38 |
| B317 | Xác định vùng nội dung dùng được trên button/title/panel: loại padding trong suốt, shadow/glow ngoài, extrusion ngoài face, đỉnh trang trí, mũ đầu bếp, icon, ornament | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:42 |
| B318 | Title có emblem nhô trên dùng dải dưới cho label; caption nav dùng dải dưới icon; trang trí không tự động thuộc vùng căn giữa | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:42 |
| B319 | Biến đổi vùng nội dung theo cùng placement, fit/letterbox offset và stretch của surface; không căn giữa mù trong PNG nguồn hay cả box item | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/fonts.md:44 |
| B320 | Text đơn giản: tạo item text riêng có x/y/w/h = vùng đo; gộp element+text một box chỉ khi vùng hợp lệ trùng nhau; không thêm key `content_rect` mới | Công cụ-kỹ thuật | Chung | Có: schema từ chối key lạ | Không | game-ui-kit/references/fonts.md:44 |
| B321 | Đo glyph ink thực bằng font đã chọn, không dùng line box, advance width hay cả canvas PNG; fit cả rộng và cao | Quy tắc cứng | Chung | Có: đo bbox glyph | Không | game-ui-kit/references/fonts.md:46 |
| B322 | Căn glyph trong vùng nội dung, loại extent shadow/glow khỏi tính căn; để đủ padding export cho effect sau | Quy tắc cứng | Chung | Có: tính toán | Không | game-ui-kit/references/fonts.md:46 |
| B323 | PNG lettering đã crop phải giữ offset crop/ink để lề trong suốt không làm lệch label khi lắp | Quy tắc cứng | Chung | Có: kiểm metadata offset | Không | game-ui-kit/references/fonts.md:46 |
| B324 | Chỉnh quang học sau khi đặt hình học: cân hoa/thường, ascender, descender, baseline, line spacing, italic overhang, độ dài dịch, trang trí gần | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:48 |
| B325 | Baseline cong của nguồn: giữ đường cong trong dải chính, supersample để không răng cưa; không uốn cong label thường chỉ vì ảnh chứa nó cong | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:48 |
| B326 | So kết quả tiếng Anh với demo duyệt cùng kích thước: font, weight, loại/độ mạnh FX, xuống dòng, đặt quang học; zoom contour và label nhỏ | Quy trình | Chung | Không | Không | game-ui-kit/references/fonts.md:52 |
| B327 | Kiểm glyph coverage hay căn số học không chứng nhận giống hay đẹp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/fonts.md:52 |
| B328 | Ghi font chọn, trạng thái gốc/thay thế, quyết định text vs PNG, vùng nội dung/offset quang học, FX quan trọng vào notes tái tạo/style | Quy trình | Chung | Có: kiểm notes | Không | game-ui-kit/references/fonts.md:54 |
| B329 | Export PNG lettering như resource có tên, tái dùng, verify cùng màn hoàn chỉnh; tôn trọng scope review mẫu trước khi thay rộng | Quy trình | Chung | Không | Không | game-ui-kit/references/fonts.md:54 |

## mockup-execution.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B330 | Áp cho demo mới, màn tiếp theo và revision; giữ form, lựa chọn review, số option đã cấu hình và quy tắc reference cố định | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:3 |
| B331 | Một màn có thể có nhiều option; nêu số option kế thừa trước khi sinh; không lặng lẽ giảm để nhanh | Quy tắc cứng | Chung | Có: so số ảnh với brief | Không | game-ui-kit/references/mockup-execution.md:3 |
| B332 | Poll lệnh form đang chạy bằng chờ có giới hạn tối đa 30 giây; không sleep giữa các lần poll | Quy tắc cứng | Chung | Có: log timing | Không | game-ui-kit/references/mockup-execution.md:7 |
| B333 | Khi SUBMITTED: đọc record và ảnh liên quan rồi chuẩn bị kết quả ngay | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:7 |
| B334 | Sau submit không hỏi lại câu scope đã trả lời, không mở lại form, không đọc lại phần skill không liên quan, không survey lại toàn dự án | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:7 |
| B335 | Chỉ kiểm asset còn thiếu cho màn được chọn; thời gian user suy nghĩ tách khỏi độ trễ từ submit đến thu kết quả | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:7 |
| B336 | Cảnh/nhân vật phải giữ y nguyên: dùng screenshot/layer và clean plate có sẵn; chỉ khôi phục vùng UI cũ che và kiểm seam | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:9 |
| B337 | Không săn asset toàn dự án khi đã có source đăng ký cho màn đó; không bịa pixel bị che là y hệt gốc | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:9 |
| B338 | Kiểm tool image built-in và lưu đầy đủ argument ảnh local thành JSON trong kit ngoài, vd `briefs/mockup/<screen>__generation_request.json` (prompt, referenced_image_paths, transparent_background) | Quy trình | Chung | Có: file tồn tại | Có | game-ui-kit/references/mockup-execution.md:13 |
| B339 | Prompt phải nêu vai trò và thứ tự ưu tiên của từng ImageN đính kèm | Quy tắc cứng | Chung | Có: kiểm text prompt nhắc ImageN | Không | game-ui-kit/references/mockup-execution.md:17 |
| B340 | Chạy `generation_preflight.py <request.json>` trước mỗi request mới/đổi | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/mockup-execution.md:25 |
| B341 | Preflight kiểm prompt, argument ảnh local hỗ trợ, ảnh đọc được, giới hạn reference (hiện là 5); path tương đối tính theo vị trí JSON; không gọi API | Công cụ-kỹ thuật | Chung | Có | Có | game-ui-kit/references/mockup-execution.md:29 |
| B342 | `--max-references` chỉ dùng khi tool thực tế xác nhận giới hạn khác; cơ chế khác (ảnh hội thoại gần đây) validate theo cơ chế đó | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/references/mockup-execution.md:29 |
| B343 | Đọc `READY.arguments` và truyền cho built-in `image_gen` ngay ở work call kế tiếp; không chỉ thông báo "đang bắt đầu sinh" | Quy tắc cứng | Chung | Không | Có | game-ui-kit/references/mockup-execution.md:31 |
| B344 | Request đã lưu là nguồn bền vững, không chỉ dựa giá trị `store/load` tạm | Quy tắc cứng | Chung | Có: file tồn tại | Không | game-ui-kit/references/mockup-execution.md:31 |
| B345 | Thừa reference: giữ layout/edit target chính, nguồn style/component cố định, chi tiết user bắt buộc; chọn theo vai trò hoặc gộp reference phụ thành board có nhãn đủ res | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:33 |
| B346 | Sau khi gộp board: xem board, cập nhật vai trò mọi ImageN trong prompt, validate lại | Quy trình | Chung | Có: preflight | Không | game-ui-kit/references/mockup-execution.md:33 |
| B347 | Không cắt mù `slice(0, 5)` hay lặng lẽ bỏ nguồn bắt buộc; ảnh mới không reference thì bỏ argument reference | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:33 |
| B348 | Tool từ chối argument trước khi sinh: sửa request, preflight lại, gọi sinh ngay sau READY trong cùng lượt và quyền hiện có | Quy trình | Chung | Không | Có | game-ui-kit/references/mockup-execution.md:35 |
| B349 | Tối đa 1 lần tự nộp lại cho lỗi từ chối; từ chối lần hai thì báo chính xác blocker | Quy tắc cứng | Chung | Có: đếm retry | Không | game-ui-kit/references/mockup-execution.md:35 |
| B350 | Timeout/mất kết nối không chắc chắn: kiểm status và output trước; không lặp mù lần sinh có thể đã xong/đã tính phí | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:35 |
| B351 | Success, quota, availability và chất lượng output là các điều kiện tách biệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:35 |
| B352 | Brief cố định card bằng nhau, gap, biên viewport hoặc hàng bị che một phần: dựng 1 rect component chuẩn + layout/mask deterministic trước khi xin artwork cuối | Tư duy thiết kế | Chung | Có: đo rect | Không | game-ui-kit/references/mockup-execution.md:39 |
| B353 | Hàng dưới bị clip vẫn giữ component cùng kích thước; không bóp hàng để hiện đủ mọi card | Tư duy thiết kế | Chung | Có: so kích thước card | Không | game-ui-kit/references/mockup-execution.md:39 |
| B354 | Dùng guide đã đo làm reference sinh thật sự | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:41 |
| B355 | Sửa sinh lại vẫn đổi hình học bắt buộc: chuyển sang sinh artwork riêng rồi compose vào layout cố định bằng component native hoặc surface 9-slice | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:41 |
| B356 | Đây là sửa demo có mục tiêu, không phải yêu cầu sản xuất sprite đầy đủ tự động | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:41 |
| B357 | Khi compose giữ material, lettering, shadow, identity state, popup backdrop; kiểm seam và composite đầy đủ | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:41 |
| B358 | Không bắt generator giải lặp đi lặp lại cùng một ràng buộc pixel | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:41 |
| B359 | Cho phép 1 lần sửa tập trung cho cùng một lỗi lớn, sau đó đổi phương pháp | Quy tắc cứng | Chung | Có: đếm lần sửa theo lỗi | Không | game-ui-kit/references/mockup-execution.md:43 |
| B360 | Giữ nguồn duyệt gốc và gộp các sửa đã yêu cầu; không bao giờ promote bản trung gian lỗi thành master | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:43 |
| B361 | Giới hạn ảnh/retry hiện có vẫn áp dụng | Ranh giới quyền | Chung | Có: đếm | Không | game-ui-kit/references/mockup-execution.md:43 |
| B362 | Phương án thay thế cũng hỏng: checkpoint và show draft hiện tại kèm lỗi chưa giải; không tiêu quota vô hạn, không tuyên bố xong | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:43 |
| B363 | Không xin quyền lại cho sửa đã trong scope; chỉ hỏi khi cần thêm scope/quota | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:43 |
| B364 | Gộp các thao tác local nhanh phụ thuộc nhau vào một work call (giữ source sinh ra, compose, lưu draft/register, ghi tiến độ) | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:47 |
| B365 | Không gộp bước qua câu trả lời bắt buộc của user hay verify bên ngoài | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:47 |
| B366 | Chỉ đọc output/vùng thay đổi + composite đầy đủ; review demo không cần extract sprite production hay QA production đầy đủ | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:47 |
| B367 | Sau duyệt: lưu đúng ảnh và lấy sync plan cùng lúc; dùng mapping node Figma có sẵn, batch đọc/sửa node trong call connector được hỗ trợ | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:49 |
| B368 | Bỏ qua hash đã verify không đổi; verify ảnh/layout thực trước `mark-synced`; không rebuild section không liên quan | Quy tắc cứng | Chung | Có: so hash | Không | game-ui-kit/references/mockup-execution.md:49 |
| B369 | Không chặn menu next-action vì việc extract mọi component tùy chọn; giữ trạng thái lỗi/pending và quy tắc retry giới hạn cho ghi bên ngoài | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:49 |
| B370 | Ở mỗi lần tool trả về, so với thời điểm tiến độ cụ thể gần nhất (thu form, bắt đầu/xong sinh, lưu draft, verify sync) | Quy trình | Chung | Có: log timestamp | Không | game-ui-kit/references/mockup-execution.md:53 |
| B371 | ~2 phút không tiến độ: kiểm cái đang chờ thật (input user, shell đang chạy, image job, request bị từ chối, kết quả chờ thu) trước khi lập kế hoạch thêm; báo lý do quan sát được | Quy trình | Chung | Có: so timestamp | Không | game-ui-kit/references/mockup-execution.md:53 |
| B372 | Không bao giờ gọi request chưa gửi/bị từ chối là "đang sinh" | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:53 |
| B373 | Lưu hành động cụ thể kế tiếp vào `state.py step` để phục hồi | Quy trình | Chung | Có: kiểm state | Không | game-ui-kit/references/mockup-execution.md:53 |
| B374 | Dùng timing tool và timestamp `submitted` để tách chờ user, thu kết quả, thực thi tool và khoảng trống giữa call | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup-execution.md:55 |
| B375 | Đây là thủ tục phục hồi tại ranh giới tool, không phải watchdog nền; skill không ngắt được model đang nghĩ, không đánh thức chat đã kết thúc | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/references/mockup-execution.md:55 |
| B376 | Không đổi setting model/reasoning của user và không hứa thời gian hoàn thành cố định | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/mockup-execution.md:55 |

## mockup.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B377 | Với prototype chơi được, screenshot là tham chiếu chức năng, không buộc chế độ `keep` | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:3 |
| B378 | Cải thiện layout ngay trong mockup, trừ khi user yêu cầu review wireframe trước | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup.md:3 |
| B379 | Wireframe đã duyệt khóa đúng quan hệ/vùng hoặc hình học chính xác đã duyệt; placeholder không tự quyết định artwork cuối | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/mockup.md:3 |
| B380 | Demo đã duyệt là mục tiêu bố cục cho production | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup.md:3 |
| B381 | Sinh demo/revision từ ảnh duyệt cố định (reuse.md), giữ identity và detail | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup.md:3 |
| B382 | Giữ nguyên backdrop popup đã duyệt, chỉ sinh popup foreground | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup.md:3 |
| B383 | Layout production được yêu cầu là lắp sprite thật trong kit ngoài, không phải sửa project nguồn | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/mockup.md:3 |
| B384 | Một file mỗi màn `ui_art/<kit>/mockups/<screen>.json` hoặc `<screen>__v1.json`, `__v2.json` cho variant | Công cụ-kỹ thuật | Chung | Có: kiểm tên file | Không | game-ui-kit/references/mockup.md:5 |
| B385 | Item vẽ theo thứ tự danh sách, item sau nằm trên | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:5 |
| B386 | Layout key `size` bắt buộc; dùng size của reference nếu có để đo vị trí trực tiếp | Quy tắc cứng | Chung | Có: schema | Không | game-ui-kit/references/mockup.md:25 |
| B387 | Layout key `items` bắt buộc; `title` là tên màn trong flow/demo | Công cụ-kỹ thuật | Chung | Có: schema | Không | game-ui-kit/references/mockup.md:26 |
| B388 | `background`: hex, tên element hoặc path ảnh; ảnh dùng uniform cover và crop phần thừa, giữ tỉ lệ | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:28 |
| B389 | `background_profile`: path JSON trong kit khai báo master, target, subject bảo vệ, alignment | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:29 |
| B390 | `reference`: ảnh trong kit; renderer xuất thêm `<screen>_vs_reference.png` để so | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:30 |
| B391 | `font`: file font thật đã chọn, bind tường minh sau khi khớp trực quan; fallback font đầu/hệ thống chỉ là fallback kỹ thuật, không phải lựa chọn style | Quy tắc cứng | Chung | Có: key font tồn tại | Không | game-ui-kit/references/mockup.md:31 |
| B392 | Item cần `element`, `text` hoặc cả hai; `element` là tên trong manifest | Công cụ-kỹ thuật | Chung | Có: schema | Không | game-ui-kit/references/mockup.md:37 |
| B393 | `text` là copy mẫu, căn giữa theo glyph bounds trong content box và co cho vừa rộng/cao; surface có mặt dùng được khác box ảnh thì dùng item text riêng; lettering trang trí có thể là PNG element | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:38 |
| B394 | `x`,`y` bắt buộc = vị trí điểm anchor; `w`,`h`: cả hai = box, một = giữ tỉ lệ sprite, không có = size native | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:39 |
| B395 | `anchor` mặc định `top_left`; các giá trị top, top_right, left, center, right, bottom_left, bottom, bottom_right | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:41 |
| B396 | `mode` mặc định `auto` (9-slice nếu có border, nếu không fit không méo); `nine` chỉ trên trục resize cho phép; không dùng `stretch` để bóp méo artwork | Quy tắc cứng | Chung | Có: cảnh báo stretch | Không | game-ui-kit/references/mockup.md:42 |
| B397 | `border_scale`: mặc định góc co theo sprite và không bao giờ phóng to; chỉ đặt để override (vd 2 khi màn lớn hơn sprite nhiều) | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/mockup.md:43 |
| B398 | `fill` 0-1 cho progress bar: `w` là chiều rộng đầy, bar co từ phải, giữ đầu tròn | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:44 |
| B399 | `opacity` 0-1 cho overlay và backdrop dim | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:45 |
| B400 | `text_stroke` không phải shadow, không bật trừ khi khớp reference; renderer cơ bản không có schema text-FX tùy ý | Quy tắc cứng | Chung | Có: cảnh báo | Không | game-ui-kit/references/mockup.md:46 |
| B401 | `goto`: màn item mở trong flow/demo hoặc `back`; dùng tên màn không có `__v1` | Công cụ-kỹ thuật | Chung | Có: màn đích tồn tại | Không | game-ui-kit/references/mockup.md:47 |
| B402 | `group` = folder PSD; item cùng group phải liền kề trong danh sách | Quy tắc cứng | Chung | Có: kiểm liền kề | Không | game-ui-kit/references/mockup.md:49 |
| B403 | Key chỉ cho wireframe: `wf`, `icon`, `sub`, `badge` (true, chữ ngắn như "3"/"HOT", "+" cho pill), `selected` (tab hiện tại), `align`; item chỉ có `wf` không vẽ gì trong mockup | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:50 |
| B404 | Không có `wf` thì kind đoán từ tên element (`buttons/`→button, `icons/`→icon_button); đặt `wf` khi đoán sai | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/mockup.md:59 |
| B405 | Wireframe kind `button_primary` = nút lớn sáng cho MỘT hành động chính của màn; `button` = hành động thường | Tư duy thiết kế | Chung | Có: đếm button_primary mỗi màn | Không | game-ui-kit/references/mockup.md:65 |
| B406 | Wireframe kinds: panel (bề mặt bo tròn trong mờ), card (icon+text, card rộng icon bên trái), icon_button (tính năng phụ: daily, spin, mail), pill (tiền tệ, năng lượng, "+" thêm), progress, title/text/label, image (placeholder sọc), avatar, tab, bar, badge/slot/divider | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:63 |
| B407 | Icon wireframe lấy từ Lucide + alias ngắn (coin, energy, close, back, shop...) trong `assets/wire_icons.json` | Công cụ-kỹ thuật | Chung | Có: icon tồn tại | Không | game-ui-kit/references/mockup.md:77 |
| B408 | Quy tắc copy áp cho concept demo, revision và mockup lắp; giữ layout và tính năng bắt buộc từ wireframe; chọn copy cuối riêng | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup.md:81 |
| B409 | Title có bướu trang trí trên hoặc shadow ngoài: định nghĩa box label ở face chính phía dưới thay vì căn giữa cả sprite | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:83 |
| B410 | Giữ label tiếng Anh chính xác của lettering trong notes/`label`, không thêm item `text` vẽ trùng | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/mockup.md:83 |
| B411 | Ưu tiên minh họa, icon và con số khi chúng truyền đạt được tính năng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:85 |
| B412 | Tiền tệ hiển thị bằng icon + số dư; tiến độ hiển thị bằng bar + giá trị | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:85 |
| B413 | Bỏ caption trùng, câu giải thích và mô tả mà người chơi tự suy ra từ UI | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:85 |
| B414 | Giữ label tiếng Anh ngắn trên nút hành động chính như `Play`, `Building`, kể cả khi nút có icon | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup.md:86 |
| B415 | Giữ tên tiếng Anh ngắn cho navigation (Shop, Home, Ranking), offer (Starter Pack), feature (Daily, Spin, Missions) | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup.md:87 |
| B416 | Nhóm và vị trí của nav/offer/feature theo tác vụ và phân cấp màn; KHÔNG ngầm định bố cục IAP bên trái / feature bên phải | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:87 |
| B417 | Giữ chữ khác khi người chơi cần để nhận diện item hoặc hiểu hành động | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:88 |
| B418 | Trước khi share concept/mockup kiểm mỗi tính năng bắt buộc còn nhận ra được và mỗi label bắt buộc đọc được | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup.md:88 |
| B419 | Scene composition áp cho concept, chọn asset và mockup lắp, kể cả layout `keep` | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup.md:92 |
| B420 | Mockup được chỉ định làm demo/layout target hoặc concept đã duyệt là chuẩn bố cục; reference chỉ-style không đè layout đã chọn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup.md:92 |
| B421 | Định kích thước component: scale 1 mặc định, uniform khi cần, rồi extend slice-safe trên trục cho phép; giữ góc/viền theo scale đã chọn | Quy tắc cứng | Chung | Có: QA 9-slice | Không | game-ui-kit/references/mockup.md:94 |
| B422 | Label/icon/ornament nằm ngoài vùng stretch; validate placement nhỏ nhất/lớn nhất; báo thiếu res thay vì tuyên bố có detail do upscale | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/mockup.md:94 |
| B423 | So cảnh thực: pose, góc nhìn, biểu cảm, scale, vị trí, crop, thứ tự che của nhân vật; framing nền, prop và quan hệ không gian | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:96 |
| B424 | Dùng lại 1-2 nền/nhân vật chung khi hợp, nhưng con số đó không phải trần; không chấp nhận match chỉ dựa theme hay identity nhân vật | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:96 |
| B425 | Tạo variant riêng màn hoặc sinh lại art khi reuse làm hỏng demo, giữ identity và art direction, trong scope/số lượng đã cho phép | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:96 |
| B426 | Nhân vật bust/half-body cần khung portrait có chủ ý, crop ở mép viewport, hoặc vật che foreground (counter/panel) thật sự che vết cắt trong composite cuối | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:97 |
| B427 | Layout lộ thêm thân thì dùng/sinh artwork đủ giải phẫu; thân kết thúc lơ lửng giữa cảnh với khoảng trống vô lý là lỗi; không bắt full body khi reference là portrait có khung/che | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:97 |
| B428 | Sửa lỗi ưu tiên asset phù hợp, kéo dài thân, thứ tự layer đúng, thay vì ép sprite không hợp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:98 |
| B429 | Không thêm UI/prop tùy tiện hay dời/phóng panel chính chỉ để che vết cắt nếu lệch demo; sửa layout chỉ khi giữ ý đồ hoặc user cho phép; báo thay đổi đáng kể | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/mockup.md:98 |
| B430 | Prop thuộc cảnh cần điểm tựa, perspective, scale, ánh sáng, tiếp xúc/bóng hợp art style (máy trộn phải đứng trên quầy, không lơ lửng) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:99 |
| B431 | Minh họa UI, portrait có khung và vật thể phép thuật bay có chủ ý theo treatment riêng; không ép tiếp đất vật lý cho mọi icon | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:99 |
| B432 | Chọn variant nền và nhân vật hợp nhau trên màn này (best intended state) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:100 |
| B433 | Tránh khoảng trống vô lý, tiếp tuyến vụng, giao cắt tình cờ, che chi tiết trọng tâm, và các asset đẹp riêng lẻ nhưng tổng thể rời rạc | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:100 |
| B434 | Giữ negative space có chủ ý và occlusion của reference, không lấp mọi khoảng trống | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:100 |
| B435 | Trước khi giao: xem màn lắp cạnh target cùng kích thước hiển thị, rồi kiểm mối nối và mép crop ở full-res | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup.md:102 |
| B436 | Checklist composition: còn vết cắt thân lộ? prop cảnh có điểm tựa? mỗi chồng lấp hợp lý? toàn cục khớp demo? Lặp lại trên preview size/variant sau khi sửa | Quy trình | Chung | Không | Không | game-ui-kit/references/mockup.md:102 |
| B437 | Script PASS và QA cấp asset không trả lời được các câu hỏi composition | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:102 |
| B438 | Sửa lỗi trong scope và giới hạn retry; nếu không được thì báo phần chưa giải thay vì gọi màn là xong; ghi phát hiện composition (và lý do cần variant) vào review notes | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/mockup.md:102 |
| B439 | Layout guide dùng để tự đánh giá; điều chỉnh theo genre và reference của user | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:106 |
| B440 | Mỗi màn có MỘT hành động chính rõ ràng, lớn nhất và màu mạnh nhất | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:108 |
| B441 | Đặt item liên quan gần nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:109 |
| B442 | Căn theo lưới chung với vài khoảng cách nhất quán; item cùng cấp cùng kích thước | Tư duy thiết kế | Chung | Có: equal_spacing, so kích thước | Không | game-ui-kit/references/mockup.md:109 |
| B443 | Điện thoại: hành động thường xuyên trong tầm ngón cái ở góc dưới; status ở trên; menu ít dùng xa ngón cái | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:110 |
| B444 | Không che vùng trung tâm của gameplay view | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:110 |
| B445 | Vùng chạm tối thiểu khoảng 7% cạnh ngắn màn hình, tránh mép và notch | Quy tắc cứng | Chung | Có: mockup command cảnh báo | Không | game-ui-kit/references/mockup.md:111 |
| B446 | Chừa khoảng thở thay vì lấp đầy; màn đông thì chuyển hành động phụ vào menu | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:112 |
| B447 | Chữ ngắn, dễ đọc | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:113 |
| B448 | Thiết kế được cung cấp: giữ treatment đọc gốc, không thay shadow bằng outline chung; thiết kế mới: chọn treatment hợp art direction đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:113 |
| B449 | Màu lấy từ palette của kit; nhóm theo tone | Tư duy thiết kế | Chung | Có: so màu với palette.json | Không | game-ui-kit/references/mockup.md:114 |
| B450 | Cùng surface treatment cho mọi control cùng cấp để màn đọc như một bộ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:114 |
| B451 | Dành accent mạnh nhất cho hành động chính | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:114 |
| B452 | Theo trọng lượng thị giác của tone đã chọn: control sáng/trong mờ và panel tối nặng là hai quyết định khác; trộn lẫn trông sai dù mọi màu đều trong palette | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:115 |
| B453 | Lệnh `mockup` cảnh báo tap target nhỏ, item gần mép/ngoài màn, cạnh gần thẳng hàng; không đánh giá được đẹp, luôn phải xem kết quả | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:117 |
| B454 | Progress bar: track là một item, fill đặt trên với `fill`, kích thước hơi nhỏ hơn track | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/mockup.md:121 |
| B455 | Dùng sprite nút trần (vd `btn_yellow`) cho cả normal và press feedback; `_pressed` chỉ khi tái tạo layout cũ có chỉ định; `_disabled` cho nút disabled | Quy tắc cứng | Chung | Có: kiểm tên sprite | Không | game-ui-kit/references/mockup.md:122 |
| B456 | Element thiếu vẽ hộp đỏ `MISSING` và exit status 2 | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:123 |
| B457 | Key không biết bị từ chối để lỗi gõ không lặng lẽ đổi layout | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/mockup.md:124 |

## photoshop.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B458 | Áp cho PSD màn, master component tái dùng và PSD element đứng riêng; bắt đầu từ thiết kế duyệt của từng element | Quy trình | Chung | Không | Không | game-ui-kit/references/photoshop.md:3 |
| B459 | Chọn hình học, màu, effect theo thiết kế đã duyệt và mục đích sử dụng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/photoshop.md:3 |
| B460 | Áp sprite-quality cho artwork native lẫn embed; giữ hình học volume và phản chiếu; khớp độ đậm, contact density, mềm, extent của shadow/FX với demo | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:5 |
| B461 | Default layer style không chứng minh fidelity | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/photoshop.md:5 |
| B462 | Tách editable nằm trong PSD được yêu cầu; sprite PNG thường chứa body + effect đã gộp trừ khi yêu cầu file riêng | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:5 |
| B463 | Mỗi lần export PSD cho user chọn bản Photoshop trước tiên | Form-UX | Chung | Có: brief có photoshop | Không | game-ui-kit/references/photoshop.md:9 |
| B464 | Form dò bản Photoshop trên Windows từ registry, process đang chạy, folder cài đặt phổ biến, shortcut Start Menu/Desktop; liệt kê version + path exe | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/photoshop.md:9 |
| B465 | Bắt chọn tường minh kể cả khi chỉ có 1 bản; cho nhập tay path `Photoshop.exe` nếu dò sót | Form-UX | Chung | Có | Không | game-ui-kit/references/photoshop.md:9 |
| B466 | Export chỉ PNG không cần chọn Photoshop | Form-UX | Chung | Không | Không | game-ui-kit/references/photoshop.md:9 |
| B467 | `briefs/export.json` chứa `photoshop: {path, label, version}`; `uikit.py psd` validate exe trước khi tạo asset và launch trực tiếp; kiểm runtime đường dẫn app chặn chạy ở bản khác | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/photoshop.md:11 |
| B468 | Lựa chọn thiếu/sai → mở lại form export; launch fail → báo lỗi, không tự chuyển sang bản khác; `--no-run` chỉ chuẩn bị JSX | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:11 |
| B469 | Dùng cùng một bản Photoshop cho master component, script tiếp theo, mở lại và render | Quy tắc cứng | Chung | Có: so path trong report | Không | game-ui-kit/references/photoshop.md:13 |
| B470 | PSD ngoài form export: chạy `photoshop.py`, cho user chọn version/path, lưu vào `photoshop` trong brief; không tìm thấy → giải thích cần path hợp lệ hoặc cài đặt | Quy trình | Chung | Không | Không | game-ui-kit/references/photoshop.md:13 |
| B471 | `/photoshop-config` verify exe và đặt `WarnRunningScripts 0` trong `PSUserConfig.txt` của chính bản đó | Công cụ-kỹ thuật | Chung | Có: đọc file config | Không | game-ui-kit/references/photoshop.md:17 |
| B472 | Khi sửa PSUserConfig: giữ setting khác và encoding, backup `.game-ui-kit.bak`, không ghi lại file đã đúng | Quy tắc cứng | Chung | Có: kiểm backup | Không | game-ui-kit/references/photoshop.md:17 |
| B473 | Setting này tắt cảnh báo script ngoài cho TOÀN BỘ bản Photoshop đã chọn, không chỉ script của skill | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/photoshop.md:17 |
| B474 | Form hiện kết quả check + nút "Kiểm tra lại"; submit chờ check thành công | Form-UX | Chung | Có | Không | game-ui-kit/references/photoshop.md:19 |
| B475 | Photoshop đang chạy trước khi ghi config → `PHOTOSHOP_RESTART_REQUIRED`: user tự lưu, đóng, mở lại một lần rồi bấm Kiểm tra lại | Form-UX | Chung | Có: so thời điểm start process | Không | game-ui-kit/references/photoshop.md:19 |
| B476 | Không tự đóng Photoshop, bỏ document, click qua dialog cảnh báo script hay launch JSX lặp lại | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/photoshop.md:19 |
| B477 | Runner kiểm preference + thời điểm start process trước mỗi lệnh `-r`; lỗi restart/config thì trả về trước khi gửi script | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/photoshop.md:19 |
| B478 | Bản có vị trí Settings không xác định: sửa metadata/path, không sửa preference của bản khác | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/photoshop.md:19 |
| B479 | Nền lấy từ demo theo backgrounds.md; giữ master sạch mở rộng đầy đủ đúng pixel trong Smart Object; PSD hiện crop uniform cover; không bỏ dữ liệu ngoài canvas hay stretch X/Y riêng | Quy tắc cứng | Chung | Có: kích thước SO | Không | game-ui-kit/references/photoshop.md:23 |
| B480 | Foreground subject và UI tách riêng khỏi nền; giao kèm PNG nền sạch + QA multisize/hướng dẫn Unity với PSD màn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:23 |
| B481 | Lựa chọn redraw nền phải giữ cùng bố cục và hành vi crop | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:23 |
| B482 | UI cấu trúc tái dùng (button, popup, panel, frame, title frame, bar): Shape Layer + Layer Effect native editable; content/icon/label tách khỏi surface | Quy tắc cứng | Chung | Có: kiểm loại layer | Không | game-ui-kit/references/photoshop.md:27 |
| B483 | Icon/decor (nav icon, lá trang trí, badge...): giữ artwork duyệt dạng Smart Object embed; shape native chỉ cho silhouette phẳng một màu hoặc hình học đơn giản tái tạo được bằng gradient/shadow/stroke | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/photoshop.md:28 |
| B484 | Không trace artwork chi tiết thành dải màu hay nhiều shape | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:28 |
| B485 | Minh họa, prop, VFX đứng riêng: isolate thành RGBA PNG sạch full-res, embed Smart Object trước khi scale trong layout | Quy tắc cứng | Chung | Có: kích thước SO ≥ placement | Không | game-ui-kit/references/photoshop.md:29 |
| B486 | Avatar/ảnh trong cửa sổ hình: ảnh vuông/chữ nhật đầy đủ dạng Smart Object đặt trên shape editable riêng và clip vào shape, để cửa sổ, scale, vị trí ảnh sửa độc lập; áp cả cửa sổ hình bất thường | Tư duy thiết kế | Chung | Có: kiểm clipping | Không | game-ui-kit/references/photoshop.md:30 |
| B487 | Copy giao diện thường: live text với font thật và effect khi hỗ trợ | Quy tắc cứng | Chung | Có: kiểm text layer | Không | game-ui-kit/references/photoshop.md:31 |
| B488 | Lettering title/biển/logo/emblem trang trí: artwork tiếng Anh PNG kèm FX, embed Smart Object full-res; giữ source editable khi có/được yêu cầu | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:32 |
| B489 | Giữ kích thước pixel gốc trong mỗi Smart Object ảnh; isolate ở res nguồn; crop màn nhỏ hoặc sprite upscale không làm nguồn res cao | Quy tắc cứng | Chung | Có: so kích thước | Không | game-ui-kit/references/photoshop.md:34 |
| B490 | Cụm minh họa và VFX: kiểm alpha trên nền sáng và tối; giữ cạnh sạch và độ trong có chủ ý; không vá nền cũ hay viền màu | Quy tắc cứng | Chung | Có: render trên 2 nền | Không | game-ui-kit/references/photoshop.md:34 |
| B491 | Isolation sạch tách biệt với shape clip dùng để đóng khung ảnh; nền full-screen theo lựa chọn riêng của form | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/photoshop.md:34 |
| B492 | Typography trong PSD: font theo vai trò, phân biệt shadow với stroke, căn glyph theo mặt chính loại lề FX/đỉnh trang trí; kiểm font/effect trong render Photoshop thực, không chỉ sự có mặt live layer | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:36 |
| B493 | Xem reference ở size native và size đặt cuối; xác định silhouette, bề mặt, viền, hướng sáng, edge roll-off, contact shadow, gloss | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/photoshop.md:40 |
| B494 | Dùng rounded rectangle/ellipse live khi hợp; silhouette bất thường dùng Bézier mượt ít anchor; unite/subtract path khi một silhouette editable rõ hơn | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/photoshop.md:40 |
| B495 | Bevel & Emboss trên shape chính tạo độ dày/độ tròn mượt; chỉnh size, depth, soften, contour, light theo reference | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/photoshop.md:41 |
| B496 | Thêm shape riêng cho material chỉnh độc lập hoặc mép (lip) riêng chỉ khi thiết kế thật sự có | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/photoshop.md:41 |
| B497 | Viền phẳng: Stroke trên shape chính (kèm bevel chính nếu face cần) | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/photoshop.md:42 |
| B498 | Viền có relief: nhân bản outline thành shape chỉ-stroke, đặt group riêng, áp Bevel & Emboss lên group; face giữ độc lập | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/photoshop.md:42 |
| B499 | Viền liên tục quanh nhiều shape nối nhau: Stroke trên group bao; group lồng khi nhiều rim/glow cần effect độc lập | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/photoshop.md:42 |
| B500 | Material và ánh sáng bằng gradient + layer style native; clip gloss/bóng hướng vào bề mặt nhận; shape riêng chỉ cho feature cần sửa riêng | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/photoshop.md:43 |
| B501 | Compound path giữ lettering gọn, face và lip tách chỉ khi cả hai thấy được; Smart Object art phức tạp có thể chứa shape native bên trong | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/photoshop.md:43 |
| B502 | VFX đứng riêng theo quy tắc ảnh; effect thuộc về shape có thể native | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/photoshop.md:43 |
| B503 | Group theo phân cấp thị giác: popup chứa panel và control; control chứa surface, icon, text | Tư duy thiết kế | Chung | Có: kiểm cây layer | Không | game-ui-kit/references/photoshop.md:44 |
| B504 | Tên group element theo UI kit standard; tên element import giữ ổn định qua các màn; layer nội bộ đặt theo mục đích (`face`, `rim`, `stroke`, `highlight_top`) | Quy tắc cứng | Chung | Có: regex tên | Không | game-ui-kit/references/photoshop.md:44 |
| B505 | Giao component tái dùng thì tạo `export/psd/components.psd` riêng: một artboard có tên cho mỗi thiết kế sprite ở size export tối ưu, tách khỏi placement riêng màn | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/photoshop.md:48 |
| B506 | Artboard trong suốt, shape stack ở đúng pixel thật; cùng thiết kế dùng lại qua các màn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:48 |
| B507 | Trim canvas sprite sát mọi phần thấy được, giữ đủ stroke, shadow, effect; chỉ thêm padding trong suốt đủ để rộng và cao là bội số của 4 | Quy tắc cứng | Chung | Có: kiểm kích thước %4 và bbox alpha | Không | game-ui-kit/references/photoshop.md:49 |
| B508 | Giữ kích thước cố định theo UI kit standard (shape, pattern, reward, loading fill/track khớp); nội dung Smart Object full-res dù canvas ngoài nhỏ | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/photoshop.md:49 |
| B509 | Export sprite PNG từ master: mỗi artboard đúng size, trong suốt; đồng bộ tên, kích thước, 9-slice data với export cuối | Quy tắc cứng | Chung | Có: so manifest | Không | game-ui-kit/references/photoshop.md:50 |
| B510 | 9-slice Unity: giữ góc và rim không giãn, để tâm/trục giãn được; border trái/phải/trên/dưới tính bằng pixel sprite trên canvas cuối, ghi vào 9-slice data của kit | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/photoshop.md:51 |
| B511 | Tính lại/kiểm lại border mỗi khi canvas sprite hoặc viền thị giác đổi | Quy tắc cứng | Chung | Có: hash | Không | game-ui-kit/references/photoshop.md:51 |
| B512 | Dùng `uikit.py nineslice` + preview QA ở size nhỏ và giãn đại diện; tìm góc méo, chi tiết bị giãn, seam, effect bị cắt; sửa hoặc báo component cần slice tay | Quy trình | Chung | Có | Không | game-ui-kit/references/photoshop.md:51 |
| B513 | Giữ một icon upright chuẩn khi flip ngang/dọc hay xoay cho ra cùng artwork; giữ variant khi artwork khác | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:52 |
| B514 | Dùng sprite nút normal cho press feedback, không export sprite Press mới | Quy tắc cứng | Chung | Có: không có _pressed mới | Không | game-ui-kit/references/photoshop.md:52 |
| B515 | Dùng shape recipes cho dựng editable được hỗ trợ; `uikit.py recipe --auto` và board preview chỉ là trợ giúp nháp | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/photoshop.md:56 |
| B516 | Export màn: đánh `"role": "art"` cho artwork cần giữ và chạy `psd --art image`; dùng `"role": "ui"` khi tên sẽ route nhầm UI native sang art | Công cụ-kỹ thuật | Chung | Có: kiểm role | Không | game-ui-kit/references/photoshop.md:56 |
| B517 | Tôn trọng chỉ định riêng của user muốn vẽ lại một artwork | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/photoshop.md:56 |
| B518 | Kiểm output tìm trace tự động hoặc UI cấu trúc bị flatten và thay bằng layer đúng trước khi giao | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:56 |
| B519 | `uikit.py psd` dựng PSD màn trong bản Photoshop đã chọn; master component cũng dựng ở đó; phần ngoài recipe (compound curve mượt, clip Smart Object vào shape) hoàn tất bằng Photoshop/script nhắm mục tiêu | Quy trình | Chung | Không | Không | game-ui-kit/references/photoshop.md:57 |
| B520 | Chỉ mở và lưu các document export | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/photoshop.md:57 |
| B521 | Photoshop đã chọn không chạy được `.jsx`: báo lỗi, PSD và render ở trạng thái chờ verify; hỏi user chọn lại trước khi dùng bản khác | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:57 |
| B522 | Render PSD đã lưu trong Photoshop và so từng component dựng lại với demo duyệt ở cùng kích thước hiển thị, cùng nền: silhouette, hue, depth, stroke, highlight, shadow, cả size thường và zoom | Quy trình | Chung | Không | Không | game-ui-kit/references/photoshop.md:58 |
| B523 | Yêu cầu fidelity thị giác ít nhất 95%; ghi phép so sánh lặp lại được (vd SSIM trên vùng artwork + cạnh đã căn), loại nền không liên quan và padding thừa | Quy tắc cứng | Chung | Có: SSIM | Không | game-ui-kit/references/photoshop.md:58 |
| B524 | Vẫn review trực quan material, cạnh, ánh sáng; reference không cho điểm tin cậy thì ghi điều kiểm được và lý do thiếu điểm | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:58 |
| B525 | Lặp lại với match yếu; cạnh mượt hơn và effect bóng bẩy hơn được chào đón nếu giữ đúng form và look đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/photoshop.md:58 |
| B526 | Mở lại PSD đã lưu kiểm: Shape Layer, live effect, cây group, live text, nguồn embed full-res, quan hệ clipping | Quy trình | Chung | Có: script đọc PSD | Không | game-ui-kit/references/photoshop.md:59 |
| B527 | Xem ảnh check `export/psd/assets/<layout>_check.png` và render lại sau mọi sửa Photoshop; kiểm font, effect thiếu, upscale ngoài ý muốn | Quy trình | Chung | Có | Không | game-ui-kit/references/photoshop.md:59 |
| B528 | Báo fidelity chưa verify, mismatch chưa giải hoặc workaround kèm element bị ảnh hưởng và path file | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/photoshop.md:59 |

## prompts.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B529 | Chỉ gồm màn được yêu cầu và component có ý nghĩa theo chức năng, brief và concept duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:5 |
| B530 | Base parts là phần dùng chung; ví dụ trong catalog là ứng viên lập kế hoạch, không phải trang trí bắt buộc hay quota asset | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:5 |
| B531 | Giữ chi tiết có ý nghĩa của concept; màn đơn giản có thể hoàn chỉnh mà không cần ribbon, divider hay icon thêm | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:5 |
| B532 | Main menu: base = nút chính/phụ, panel; riêng màn = title/logo, lối vào settings/profile cần thiết, hình gameplay/navigation có ý nghĩa | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:9 |
| B533 | Popup: base = popup panel, nút; riêng = title khi có thông tin, close, nội dung/minh họa cần cho thông điệp; divider chỉ khi làm rõ nhóm | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:10 |
| B534 | Shop: base = panel, nút mua, icon tiền tệ; riêng = tab liên quan, card/art item, số lượng/giá, hành động mua; badge sale/rarity hoặc số dư/nút thêm chỉ khi áp dụng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:11 |
| B535 | Inventory: base = panel, nút; riêng = slot trống và đang chọn, khung rarity, tab, scrollbar, art item | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:12 |
| B536 | HUD: base = bar, icon button; riêng = khung avatar, plate counter, nút pause, nút hành động, quick slot | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:13 |
| B537 | Settings: base = panel, nút, slider track + fill; riêng = icon hàng khi hữu ích, knob slider, state toggle, close; tab section khi nội dung cần nhóm | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:14 |
| B538 | Results: base = panel, nút; riêng = sao rỗng/đầy, ribbon kết quả, slot thưởng, art item | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:15 |
| B539 | Dùng icon/art khi giúp nhận diện và so sánh; hàng mua được phải giữ art item, số lượng và giá rõ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:17 |
| B540 | Không thêm icon cho mọi hàng hay badge cho mọi item chỉ để đủ catalog | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:17 |
| B541 | Template concept dùng cho demo đầu và cả các lần sinh/edit theo reference sau | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/prompts.md:21 |
| B542 | Ghi nguồn có thẩm quyền theo thuộc tính: anchor duyệt chi phối ngôn ngữ visual nó được chỉ định; screenshot prototype định nghĩa chức năng, không artwork hay bố cục khóa; wireframe chỉ khóa quan hệ/hình học đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:21 |
| B543 | Truyền ảnh gốc liên quan trong MỌI call, không chỉ draft gần nhất; kiểm identity/detail sau khi sinh | Quy tắc cứng | Chung | Có: preflight kiểm reference | Không | game-ui-kit/references/prompts.md:21 |
| B544 | Popup: chỉ sinh foreground trong suốt và dim parent gốc trực tiếp | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:21 |
| B545 | Template concept gồm: Use case, Asset type, Input images and roles (thuộc tính mượn/loại, mức fidelity, nguồn có thẩm quyền, thứ tự ưu tiên xung đột), Primary request, Must include, UI copy, Style/medium, Preserve, Allowed changes, Component resizing, Composition/framing, Scene relationships, Background, Avoid | Công cụ-kỹ thuật | Chung | Có: kiểm đủ field | Không | game-ui-kit/references/prompts.md:24 |
| B546 | UI copy trong prompt: "Render only these exact English strings"; dùng minh họa/icon/số khi rõ; phân biệt copy demo với dữ liệu động đã xác minh | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/prompts.md:29 |
| B547 | Preserve trong prompt: mặt/tóc/áo, silhouette/tỉ lệ, palette, độ dày viền, material, lettering bất biến từ mỗi nguồn duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:31 |
| B548 | Component resizing trong prompt: scale 1, uniform khi cần, slice chỉ vùng an toàn trên trục cho phép, giữ hình góc và độ dày viền; icon/label/ornament tách khỏi surface giãn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:33 |
| B549 | Composition: full screen, chính diện, theo phạm vi đã duyệt của layout; giữ hình học chính xác chỉ ở phần bị khóa | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:34 |
| B550 | Scene relationships: pose, scale, phần thân thấy được của nhân vật; occlusion khung/quầy/panel có chủ ý; bề mặt đỡ prop; không lộ vết cắt thân hay vật cảnh lơ lửng ngoài ý muốn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:35 |
| B551 | Background Home: cảnh game sắc nét có prop phù hợp, nền UI-kit, hoặc backdrop đồ họa trừu tượng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:36 |
| B552 | Blur và dim chỉ dùng cho màn parent phía sau popup hoặc panel overlay | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:36 |
| B553 | Avoid trong prompt concept: label trùng, chú thích kiểu wireframe, một panel trơn chỉ chứa chữ và nút, watermark | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:37 |
| B554 | Sinh popup-only: đổi asset type thành popup foreground, nền trong suốt bằng control tool hỗ trợ, parent chỉ là reference style/vị trí; loại trừ cảnh parent, HUD, lớp dim khỏi asset | Quy tắc cứng | Chung | Có: kiểm alpha output | Không | game-ui-kit/references/prompts.md:40 |
| B555 | Composite popup lên parent duyệt với dim/blur tùy chọn deterministic, luôn bắt đầu từ nguồn chưa dim | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:40 |
| B556 | Revision: nêu vùng cần đổi, giữ layer không liên quan khi được hỗ trợ | Quy trình | Chung | Không | Không | game-ui-kit/references/prompts.md:40 |
| B557 | Setting fidelity thuộc argument tool được hỗ trợ, không bịa field prompt/API | Quy tắc cứng | Chung | Có: preflight | Có | game-ui-kit/references/prompts.md:40 |
| B558 | Tách/mở rộng cảnh từ demo dùng prompt riêng + canvas plan đo được trong backgrounds.md, chỉ ra plate nền và foreground đã lên kế hoạch | Quy trình | Chung | Không | Không | game-ui-kit/references/prompts.md:44 |
| B559 | Production mockup lắp từ sprite thật; demo concept có thể sinh theo reference; không chạy tái tạo nền chỉ để dim màn duyệt cho popup | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:44 |
| B560 | Kích thước sinh thực thay đổi: lên mật độ sheet bảo thủ, đo mỗi asset theo placement lớn nhất; res yêu cầu không chứng minh detail native; giảm item/sheet hoặc render hero asset riêng | Quy tắc cứng | Chung | Có: đo kích thước asset | Không | game-ui-kit/references/prompts.md:46 |
| B561 | Mật độ sheet: panel/popup lớn 1-2; button/plate/card 4-6; bar/slider 4-6 vẽ dài ngang; icon tối đa 9, icon hero 4 | Quy tắc cứng | Chung | Có: đếm item trong request | Không | game-ui-kit/references/prompts.md:48 |
| B562 | Mỗi sheet một family, vì ánh sáng và scale chung là phòng thủ chính chống trôi style | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:53 |
| B563 | Template sheet dành cho sản xuất component mới; tách/restore demo duyệt dùng edit prompt khóa shape, tỉ lệ, volume, material, rim, bevel, palette, ánh sáng, hình phản chiếu | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:57 |
| B564 | Edit nhân vật giữ identity, biểu cảm, tóc, áo, pose, crop từ demo đích (không khóa sprite reuse không hợp); đủ phần thân cho layout + occlusion; mở rộng giải phẫu ẩn mà không đổi phần đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:57 |
| B565 | Loại trừ rõ loang màu/opacity ngẫu nhiên trên surface đồng nhất, giữ texture có chủ ý; prompt xin "smooth" không phải kiểm chất lượng | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:57 |
| B566 | Lên kế hoạch size native, trục slice được phép và viền bảo vệ TRƯỚC khi sinh | Quy trình | Chung | Không | Không | game-ui-kit/references/prompts.md:59 |
| B567 | Xin body stretch-safe rõ ràng, không baked label/icon/ornament đặc trưng ở vùng giãn; các chi tiết đó ở layer riêng | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:59 |
| B568 | Giữ tỉ lệ khi scale đều; không có vùng slice hợp lệ thì dùng variant theo size | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:59 |
| B569 | Validate border thật và preview đã resize sau extract; prompt không chứng minh sẵn sàng 9-slice Unity | Quy tắc cứng | Chung | Có: QA nineslice | Không | game-ui-kit/references/prompts.md:59 |
| B570 | Lettering title/sign/logo có chủ ý: copy tiếng Anh chính xác, giữ letterform, xuống dòng, material, shadow/relief, highlight có hình; ra PNG lettering composed đủ res | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:61 |
| B571 | Quy tắc "no text" chỉ áp cho sheet body tái dùng, không áp cho asset lettering đã duyệt | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:61 |
| B572 | Template sheet: grid rows x cols theo thứ tự đọc chính xác; chính diện orthographic; mọi element nằm trọn khung; khoảng trống giữa element ít nhất 8% chiều rộng ảnh; không chạm nhau hay chạm mép | Quy tắc cứng | Chung | Có: đo gap sau sinh | Không | game-ui-kit/references/prompts.md:67 |
| B573 | Template sheet: nền trong suốt; không chữ/số; không scene/mockup; không drop shadow vượt element; scale nhất quán; tránh checkerboard vẽ, gradient nền, bóng sàn, watermark, chồng lấp | Quy tắc cứng | Chung | Có: kiểm alpha nền | Không | game-ui-kit/references/prompts.md:70 |
| B574 | Input image của sheet: reference style, khớp material, palette, viền, ánh sáng, không copy layout | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:66 |
| B575 | Ràng buộc không shadow ngoài chỉ cho ảnh body làm việc sẽ dựng lại effect; không phải phép bỏ effect của reference; phải tái tạo đúng độ mạnh, mềm, extent rồi gộp vào PNG cuối trừ khi yêu cầu file effect riêng | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:75 |
| B576 | Output không có trong suốt thật: dùng nền phẳng `#FF00FF` đồng nhất, không gradient/texture/bóng; chọn key color không có trong art (magenta; green cho art hồng/tím); không dùng màu gần key trong element | Công cụ-kỹ thuật | Chung | Có: kiểm độ phẳng nền + khoảng cách màu | Không | game-ui-kit/references/prompts.md:77 |
| B577 | Panel/button/plate giãn được: đặt chi tiết stretch-safe ở viền khi thiết kế cho phép; giữ gradient chiều sâu và phản chiếu | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:86 |
| B578 | Chọn trục giãn an toàn, tỉ lệ cố định hoặc cách render khác khi cần; không làm phẳng face hay bỏ gloss của reference chỉ để 9-slice dễ hơn | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:86 |
| B579 | Button: chỉ vẽ state normal; script sinh sprite disabled; dùng normal cho press feedback trong game | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prompts.md:87 |
| B580 | Bar: vẽ track và fill riêng trên cùng sheet, cùng chiều cao, đoạn giữa nằm ngang trơn | Quy tắc cứng | Chung | Có: so chiều cao | Không | game-ui-kit/references/prompts.md:88 |
| B581 | Icon: trọng lượng thị giác, outline, ánh sáng nhất quán; vẽ một pose thẳng mỗi icon, biến thể hướng lấy bằng flip/xoay | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prompts.md:89 |
| B582 | Lỗi: phần của một element bị cắt rời → tăng `--gap` hoặc xin hình đơn khít hơn | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/prompts.md:95 |
| B583 | Lỗi: element lân cận dính nhau → sinh lại với gap rộng hơn, ít item hơn | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/prompts.md:96 |
| B584 | Lỗi: style trôi giữa các sheet → gắn lại anchor, nhắc lại style guide, giảm item/sheet | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/prompts.md:97 |
| B585 | Lỗi: viền màu ở cạnh → sinh lại với key color xa màu art hơn | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/prompts.md:98 |

## prototype.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B586 | Nhánh prototype dùng khi game đã chạy được hoặc dự án có inventory màn thật | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:3 |
| B587 | Giữ các form Setup, wireframe, full, mockup, revise, Export; không thay bằng dashboard riêng | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:3 |
| B588 | Sáu lệnh user giữ nguyên; các helper là thao tác nội bộ | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:3 |
| B589 | Source game project là read-only trong lúc làm thiết kế | Ranh giới quyền | Chung | Có: git status project nguồn sạch | Không | game-ui-kit/references/prototype.md:9 |
| B590 | Tạo artwork, đổi wireframe/flow đề xuất, duyệt demo hay export Unity đều KHÔNG cho phép đổi cấu trúc, logic, runtime flow, scene/prefab hoặc thêm/import resource vào game | Ranh giới quyền | Chung | Có: git diff project nguồn | Không | game-ui-kit/references/prototype.md:9 |
| B591 | Chỉ yêu cầu trực tiếp sửa project nguồn mới cho phép đúng phần sửa đó; commit/push cần scope tường minh riêng, lệnh thiết kế không bao giờ ngầm cho phép | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:9 |
| B592 | Resolve workspace thiết kế bên ngoài trước khi gọi helper ghi file hoặc mở form | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:11 |
| B593 | Kit, `.active`, dữ liệu survey/capture, file tạm, export, handoff đều nằm ngoài source project | Ranh giới quyền | Chung | Có: kiểm path không nằm trong project | Không | game-ui-kit/references/prototype.md:11 |
| B594 | Registry dự án ở `$CODEX_HOME/game-ui-kit/` trỏ tới kit ngoài; ví dụ `ui_art/<kit>` là workspace ngoài này | Công cụ-kỹ thuật | Chung | Có: đọc registry | Có | game-ui-kit/references/prototype.md:11 |
| B595 | Kiểm input helper và destination đã cấu hình trước khi ghi; không dùng đích trong repo nguồn chỉ vì là cwd hay default cũ | Ranh giới quyền | Chung | Có | Không | game-ui-kit/references/prototype.md:11 |
| B596 | Kit đăng ký nằm trong repo game: đọc để liên tục nhưng làm trên bản sao ngoài, giữ nguyên gốc; không move/delete dữ liệu nguồn để ép quy tắc | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:11 |
| B597 | Flow quan sát (`current_transitions`) và flow thiết kế đề xuất (`proposed_transitions`) tách riêng; sửa đề xuất không tự động đổi current, source code hay Unity navigation | Ranh giới quyền | Chung | Có: so hai trường | Không | game-ui-kit/references/prototype.md:13 |
| B598 | Sửa trực tiếp được yêu cầu thì chỉ làm đúng phần đó, không suy ra quyền với resource khác hay thao tác Git | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:13 |
| B599 | Đọc instruction dự án; trước khi tạo kit mới/bắt Setup tìm `ui_art/.active`, setup/briefs có sẵn, `.gui/handoff.json`; chạy `workflow.py resolve <project-path>` | Quy trình | Chung | Có | Không | game-ui-kit/references/prototype.md:15 |
| B600 | Registry map project path → kit thật, được ghi khi Setup submit; tái dùng kit qua các chat | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/prototype.md:21 |
| B601 | Thiếu state ở cwd mới không chứng minh dự án chưa setup | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:21 |
| B602 | Nhiều kit khả dĩ thì hỏi user chọn; không lặng lẽ bắt đầu lại | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:21 |
| B603 | Không lưu path hay Figma ID riêng dự án trong skill global | Quy tắc cứng | Chung | Có: grep skill tìm path/ID | Không | game-ui-kit/references/prototype.md:21 |
| B604 | Form Setup hỏi input mode: idea / wireframe / playable prototype | Form-UX | Chung | Có | Không | game-ui-kit/references/prototype.md:25 |
| B605 | Prefill size, genre, gameplay quan sát được và lựa chọn đã có trong chat; giữ chỉnh sửa của user | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:25 |
| B606 | Trước Setup với prototype: kiểm config/gameplay và lưu `briefs/prototype_facts.json` (project_path, size, game_type, game_type_description, gameplay, evidence) | Quy trình | Chung | Có: schema | Không | game-ui-kit/references/prototype.md:27 |
| B607 | Dùng sự thật quan sát, không đoán genre từ tên dự án | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prototype.md:27 |
| B608 | Form tự đọc facts hoặc setup đã lưu khi chọn prototype mode và refresh khi đổi project path; Unity PlayerSettings là fallback size | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:27 |
| B609 | Giữ chỉnh tay và draft; hiện rõ field chưa giải thay vì bịa giá trị; engine khác ghi cùng facts từ setting/runtime | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:27 |
| B610 | `project_path`: project chơi được thật; tìm hiểu cách chạy, không đoán engine | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prototype.md:29 |
| B611 | `figma_url`: MỘT file Figma cho cả dự án, quyền edit; chứa screenshot, gameplay/flow, demo duyệt trong phiên, demo export cuối ở các section riêng; không bao giờ xin URL thứ hai chỉ vì đổi giai đoạn | Quy tắc cứng | Chung | Có: một URL trong setup | Không | game-ui-kit/references/prototype.md:30 |
| B612 | `approved_demo_folder` ("Folder lưu demo chốt trong phiên"): khi user duyệt, lưu đúng PNG được chọn ở đây và sync entry màn có sẵn trên Figma | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:31 |
| B613 | `exported_demo_folder` ("Folder chứa demo chốt được xuất khi xuất file"): demo cuối khi Export; vừa là đích export vừa là nguồn cho section final; gồm thư mục con; không nhầm với duyệt phiên | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:32 |
| B614 | `layout_workflow`: cải thiện layout trong mockup hoặc review flow/wireframe trước; yêu cầu đi thẳng mockup = chọn cái đầu, không hỏi lại, không áp cổng wireframe | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:33 |
| B615 | Yêu cầu rõ các destination prototype còn thiếu, giải thích từng field và tái dùng về sau | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:35 |
| B616 | Folder là đường dẫn thư mục local, không phải URL web; hai folder phải khác nhau | Quy tắc cứng | Chung | Có: validate path | Không | game-ui-kit/references/prototype.md:35 |
| B617 | Setup cấp quyền lưu/sync đã cấu hình khi ảnh được duyệt/export, không cấp quyền thay đổi khác | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:35 |
| B618 | Dự án cũ: kiểm setting và mapping đã có, prefill field thiếu, chỉ hỏi phần chưa giải | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:35 |
| B619 | Export độc lập vẫn dùng được không cần Setup hay Figma | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:35 |
| B620 | Tìm engine MCP, build chơi được hoặc công cụ computer-use sẵn có; dùng skill phù hợp engine/tool thật; không phụ thuộc cứng Unity MCP | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/prototype.md:39 |
| B621 | Chơi đúng scope yêu cầu và đọc source để tìm state dễ sót; không tuyên bố đã chơi/capture chỉ từ đọc source | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prototype.md:39 |
| B622 | Survey toàn game bắt đầu từ startup/Loading; slice chọn lọc chỉ phủ scope đã khai báo | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:39 |
| B623 | Lưu PNG gốc ở `captures/<screen>/<case>.png` nhóm theo màn; ghi case, bước, điều kiện tiên quyết, ảnh, đạt bằng chơi hay runtime trigger | Quy trình | Chung | Có: kiểm file + record | Không | game-ui-kit/references/prototype.md:41 |
| B624 | Case source-only, blocked, unchecked giữ tường minh; không bịa ảnh hay tuyên bố phủ đủ từ số lượng file | Quy tắc cứng | Chung | Có: status hợp lệ | Không | game-ui-kit/references/prototype.md:41 |
| B625 | Không lặng lẽ đổi logic game, tiến độ người chơi đã lưu hay thêm tính năng thiếu chỉ để chụp màn; ưu tiên profile test riêng; giải thích blocker cụ thể nếu cần sửa project | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:41 |
| B626 | So inventory tính năng/mode với case đã capture trước khi khám phá visual | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:43 |
| B627 | Capture trạng thái khóa thấy được và phản hồi khi thử tương tác (tooltip, dialog, điều hướng) hoặc ghi "không phản hồi" | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:43 |
| B628 | Dùng debug control dev cung cấp, build/save đã mở khóa hoặc test setting Unity Editor để vào mode bị khóa thay vì chơi lại toàn bộ tiến trình | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:43 |
| B629 | Ưu tiên ảnh thể hiện nhiều state thật cùng tồn tại; thêm capture cho phản hồi khác nhau hoặc state thiếu; báo khoảng trống còn lại | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:43 |
| B630 | Duy trì `briefs/project_screens.json` (scope, screens[screen,label,group,function,cases,layout_decision], current_transitions, proposed_transitions); merge phát hiện mới, không bỏ case cũ | Quy trình | Chung | Có: schema | Không | game-ui-kit/references/prototype.md:45 |
| B631 | Ví dụ schema không phải nội dung game quan sát được | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:66 |
| B632 | Status case: `captured`, `source-only`, `blocked`, `not-checked`; thêm lý do khi không captured | Quy tắc cứng | Chung | Có: enum + reason | Không | game-ui-kit/references/prototype.md:66 |
| B633 | Danh sách màn riêng của dự án chuẩn hóa bằng `workflow.py catalog <kit> --file`; giữ tên, nhóm, ID màn khác nhau | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/prototype.md:66 |
| B634 | Form gộp inventory dự án, brief và demo duyệt; mục thật thay gợi ý chung; giữ checkbox, mô tả, đính kèm từng màn, mục thêm tay | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:66 |
| B635 | Mỗi màn hiển thị trạng thái: chưa làm / đang sửa / đã chốt | Form-UX | Chung | Có | Không | game-ui-kit/references/prototype.md:66 |
| B636 | Phát hiện danh sách màn trước khi mở form chọn màn | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:66 |
| B637 | Figma: dùng file đã cấu hình, kiểm section/mapping có sẵn, đọc skill Figma liên quan trước khi gọi tool; tái dùng page dự án phù hợp | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:70 |
| B638 | Đầu trang Figma có mô tả ngắn genre/gameplay/core loop/progression dựa trên sự thật quan sát; đánh dấu phần suy luận | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:70 |
| B639 | Nhóm screenshot gốc theo mode/flow thật, caption editable, mũi tên chuyển cảnh ghi hành động/điều kiện; thêm tra cứu state và điều hướng khi quy mô lớn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:70 |
| B640 | Giữ nguyên pixel, chữ và tỉ lệ của screenshot | Quy tắc cứng | Chung | Có: hash | Không | game-ui-kit/references/prototype.md:70 |
| B641 | Không phải dự án nào cũng có các mode hay 7 nhóm như AS92 | Tư duy thiết kế | AS92 | Không | Không | game-ui-kit/references/prototype.md:70 |
| B642 | Section Figma tách riêng: "UI hiện tại", "Luồng/bố cục đề xuất" (tùy chọn), "Demo chốt trong phiên", "Demo bản cuối sau Export" | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prototype.md:72 |
| B643 | Node ID section/page/image/card lưu ở `briefs/project_sync.json`, không trong skill | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/prototype.md:72 |
| B644 | Section mới: kiểm file trước và khớp cách tổ chức có sẵn; không bao giờ ghi đè section của dự án khác | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:72 |
| B645 | Trước khi tạo/sửa section, đọc màu nền canvas thật của page (kể cả màu theme đã resolve), không suy từ screenshot hay theme game | Quy trình | Chung | Có: đọc qua connector | Không | game-ui-kit/references/prototype.md:74 |
| B646 | Dùng surface section sáng/tối tương ứng với chữ, card, mũi tên dễ đọc để tránh tương phản chói; kiểm lại khi sync sau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:74 |
| B647 | Không đổi màu nền canvas của user; không đọc được thì theo section lân cận và báo giới hạn | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:74 |
| B648 | Tên màn/title/label trong inventory, form và card Figma dùng tiếng Anh | Ngôn ngữ | Chung | Có: kiểm ký tự | Không | game-ui-kit/references/prototype.md:76 |
| B649 | Mô tả, caption, ghi chú, giải thích gameplay và hành động chuyển cảnh viết tiếng Việt | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/prototype.md:76 |
| B650 | Dịch label hiển thị cũ khi trình bày/sync nhưng giữ screen ID, node mapping và pixel/chữ của screenshot gốc | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/prototype.md:76 |
| B651 | Chú thích tiếng Việt nằm ngoài UI game; chữ hiển thị trong UI game sinh ra vẫn là tiếng Anh | Ngôn ngữ | Chung | Không | Không | game-ui-kit/references/prototype.md:76 |
| B652 | Screenshot prototype xác định chức năng, dữ liệu, state cần có, không khóa bố cục hay art style | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:80 |
| B653 | Thiết kế mới dùng palette, material, lettering, ngôn ngữ icon và master tái dùng của các màn đã duyệt | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:80 |
| B654 | Cải thiện nhóm, phân cấp và vị trí trong khi giữ chức năng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:80 |
| B655 | Thay đổi gameplay/luật mở khóa hoặc thêm/bớt tính năng thảo luận riêng | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:80 |
| B656 | Nhánh "trước mockup": chỉ trình bày thay đổi flow/layout cần thiết để review; lưu phê duyệt + wireframe duyệt; màn ổn định giữ layout | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:82 |
| B657 | Nhánh "trong mockup": làm layout mới ngay trong demo, nêu ngắn thay đổi đáng kể; user review layout và appearance cùng lúc; không đòi thêm duyệt wireframe | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:83 |
| B658 | Wireframe/demo duyệt tường minh chỉ khóa phạm vi đã duyệt; ghi rõ duyệt khóa nhóm/vùng/chuyển cảnh hay hình học chính xác | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:85 |
| B659 | Container placeholder không tự động là artwork cuối; bố cục demo duyệt chính xác vẫn chi phối lắp production | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prototype.md:85 |
| B660 | Style anchor không ép mọi màn mới dùng layout của màn đầu | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:85 |
| B661 | Paste sprite chính xác là tùy chọn trừ khi user yêu cầu cụ thể | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:85 |
| B662 | Chỉ phê duyệt tường minh của user cho đúng ảnh hiện tại mới tính là duyệt; chọn draft để tinh chỉnh không phải duyệt | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:89 |
| B663 | Khi duyệt, trong cùng task lưu và sync luôn, không hỏi lại quyền destination | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:89 |
| B664 | Ghi cái được duyệt: layout, appearance, tab/content và các state tĩnh thực sự hiện; tách khỏi validate runtime/thiết bị | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:91 |
| B665 | Trong style guide/handoff xác định nguồn có thẩm quyền hiện hành cho UI, background/pattern, layout, component kèm quyết định user và phạm vi bị thay thế | Quy trình | Chung | Có: kiểm field trong handoff | Không | game-ui-kit/references/prototype.md:91 |
| B666 | Lịch sử duyệt, anchor đầu tiên và file mới nhất không thay thế được nhau | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/prototype.md:91 |
| B667 | Reference do user sửa chi phối phần được sửa trước khi duyệt demo cuối; reference không bị ảnh hưởng vẫn hiệu lực | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:91 |
| B668 | Duyệt không cho phép sửa/import/Git trong source game project | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:91 |
| B669 | `workflow.py approve --screen --label --group --image --evidence [--filename]`: copy byte vào snapshot bất biến, ảnh canonical và folder phiên; cập nhật demo register/brief; queue kiểm component; đánh Figma pending | Công cụ-kỹ thuật | Chung | Có: hash snapshot = ảnh duyệt | Không | game-ui-kit/references/prototype.md:94 |
| B670 | approve không sinh artwork và không lặng lẽ đánh synced | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/prototype.md:97 |
| B671 | Tên file/mapping sẵn có của dự án thắng tên mặc định | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prototype.md:97 |
| B672 | Đối chiếu bản sửa ngoài/không quản lý trước khi thay; lỗi folder không hủy approval; sau khi sửa destination thì lặp lại cùng ảnh, không cần duyệt lại | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/prototype.md:97 |
| B673 | Chạy `workflow.py sync-plan <kit> --namespace approved` rồi cập nhật thật qua connector Figma | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:99 |
| B674 | Màn có sẵn giữ node card/image, chỉ thay image fill và giữ đúng tỉ lệ nguồn; màn mới thêm một lần vào đúng flow | Quy tắc cứng | Chung | Có: kiểm node | Không | game-ui-kit/references/prototype.md:99 |
| B675 | Mapping thiếu hoặc kết quả call trước không chắc: đối chiếu nội dung file Figma; xem ảnh/layout kết quả trước khi mark-synced | Quy trình | Chung | Không | Không | game-ui-kit/references/prototype.md:99 |
| B676 | `mark-synced` chỉ ghi bằng chứng của thao tác connector; không bao giờ gọi khi giả định thành công; giữ section/card ID trong queue | Quy tắc cứng | Chung | Có: yêu cầu node-id + url | Không | game-ui-kit/references/prototype.md:105 |
| B677 | Lỗi truy cập/copy/verify: giữ trạng thái error/pending; retry 1 lỗi tạm thời sau khi đọc state rồi báo phần chưa xong; không retry ghi không chắc hay nhân đôi card | Quy tắc cứng | Chung | Có: đếm retry | Không | game-ui-kit/references/prototype.md:105 |
| B678 | Duyệt chỉ cho phép chuẩn bị reference nội bộ và extract sprite tùy chọn; không ra lệnh PSD, Unity hay deliverable bên ngoài | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:105 |
| B679 | `delivery.py build` chỉ copy demo PNG đã chọn, mới lắp vào folder thứ hai, giữ path screen/demo/version và đúng byte; ghi lỗi copy nhưng không hủy delivery thành công | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/prototype.md:109 |
| B680 | Queue `exported` theo path tương đối đầy đủ (không phân biệt hoa thường) + SHA-256; quét bằng `sync-plan --namespace exported` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/prototype.md:109 |
| B681 | Khi Export xong hoặc user yêu cầu: đối chiếu queue với Figma, thêm ảnh mới, thay ảnh đổi trong node có sẵn, bỏ qua hash đã verify, verify rồi `mark-synced --namespace exported` | Quy trình | Chung | Có | Không | game-ui-kit/references/prototype.md:115 |
| B682 | Không thay section duyệt phiên khi sync export | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:115 |
| B683 | File nguồn mất không bao giờ cho phép xóa entry Figma; tên màn mơ hồ giữ nguyên tới khi làm rõ | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:115 |
| B684 | Không ngầm có watcher/schedule; chỉ dùng/cập nhật automation có sẵn nếu user đã yêu cầu | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:115 |
| B685 | Import folder demo duyệt phiên: dùng folder thứ nhất và ID/tên đã có; folder được xác nhận chứa ảnh duyệt = bằng chứng duyệt hàng loạt, không bắt duyệt lại từng file | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:117 |
| B686 | Folder draft trộn lẫn cần xác định tập đã duyệt; không nhầm ảnh export cuối với duyệt thiết kế mới | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:117 |
| B687 | Trước lựa chọn tương tác dùng `workflow.py question <kit> --text --options` | Form-UX | Chung | Có: question record | Không | game-ui-kit/references/prototype.md:121 |
| B688 | Question giữ pending tới khi user thật sự submit; không tự trả lời, đóng/thay, mở form downstream hay kết luận bước sớm | Ranh giới quyền | Chung | Có: trạng thái question | Không | game-ui-kit/references/prototype.md:121 |
| B689 | Tool question async trả về ngay: tiếp tục chờ có giới hạn, chỉ làm việc độc lập | Form-UX | Chung | Không | Có | game-ui-kit/references/prototype.md:121 |
| B690 | Client bắt yield: giữ question pending và resume khi có trả lời, không thay bằng form browser | Form-UX | Chung | Không | Có | game-ui-kit/references/prototype.md:121 |
| B691 | Skip, đóng panel hay thời gian trôi không chọn option | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:121 |
| B692 | Sau trả lời thật ghi `workflow.py answer --choice --evidence` rồi mở form tương ứng | Quy trình | Chung | Có | Không | game-ui-kit/references/prototype.md:123 |
| B693 | Tin nhắn hiện tại của user đã chọn rõ scope/hành động thì ghi và dùng luôn, không hỏi lại | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:123 |
| B694 | User đổi/hủy task tường minh có thể thay question qua `cancel-question --evidence`; im lặng/Skip thì không | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:123 |
| B695 | Lựa chọn visual: show ảnh liên quan ở kích thước tương đương và nói rõ quyết định nào đang mở | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:125 |
| B696 | User báo không thấy Question: khôi phục cùng lựa chọn qua kênh khác giữ ngữ cảnh; không diễn giải lại lựa chọn next-action thành lựa chọn thiết kế | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:125 |
| B697 | Sau duyệt/lưu/sync, trình menu next-action có sẵn trừ khi user đã chọn bước kế; không thêm cổng duyệt | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:125 |
| B698 | Form tái dùng instance đang chạy, không kill để mở cái khác | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/prototype.md:127 |
| B699 | Draft input và upload lưu ở `.gui/drafts/` + khôi phục local browser; draft không phải submit hay duyệt | Form-UX | Chung | Không | Không | game-ui-kit/references/prototype.md:127 |
| B700 | Chờ "Hoàn thành"/SUBMITTED trước việc phụ thuộc; submit lỗi giữ form và draft | Form-UX | Chung | Có | Không | game-ui-kit/references/prototype.md:127 |
| B701 | `ask.py ... --replace` chỉ khi user yêu cầu thay/cập nhật form, sau khi lưu draft; chỉ đóng form đó, giữ dữ liệu | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:127 |
| B702 | Không dùng replace để né Question chưa trả lời; không tuyên bố khôi phục được text Question chưa gửi mà host không lộ ra | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:127 |
| B703 | `state.py step/done` tự refresh `.gui/handoff.json` | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/prototype.md:129 |
| B704 | Trước khi gợi ý chat mới: checkpoint màn/draft hiện tại, revision/question/form pending, nguồn style/master chính xác, cấu hình, phê duyệt, mục chưa sync | Quy trình | Chung | Có: kiểm handoff | Không | game-ui-kit/references/prototype.md:129 |
| B705 | Gợi ý handoff sau nhiều vòng revision tại mốc đã lưu, không giữa lựa chọn chưa giải; không bịa ngưỡng cache hay hứa chất lượng ảnh nhờ đổi chat | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/references/prototype.md:129 |
| B706 | Không tạo chat mới khi không được yêu cầu; chat mới cùng dự án đọc registry/handoff/briefs và resume, không Setup lại hay hỏi lại cấu hình | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/prototype.md:129 |

## recipes.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B707 | Áp clean edges/material alpha cho PNG cấu trúc cũng như PSD; dựng lại và render ở độ phân giải giao hữu ích | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/recipes.md:3 |
| B708 | Tách hình học opaque khỏi shadow/glow và vùng quang học | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/recipes.md:3 |
| B709 | `scripts/native_ui.py` cho surface PNG tham số; recipe schema là workflow Photoshop editable; cả hai không biện minh cho việc đơn giản hóa artwork chi tiết thành hình học chung | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/recipes.md:3 |
| B710 | Giữ chiều sâu, rim và hình phản chiếu đã duyệt; highlight ellipse chỉ khi khớp reference | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/recipes.md:5 |
| B711 | Default effect trong recipe là default schema, không phải target style; hiệu chỉnh hue, opacity/brightness, contact density, offset, spread, blur theo demo ở cùng kích thước hiển thị | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/recipes.md:5 |
| B712 | PSD yêu cầu giữ effect editable; sprite PNG thường gộp body + effect một file | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/recipes.md:5 |
| B713 | Recipe = stack shape Photoshop editable cho 1 sprite; một file/element tại `style/recipes/<element>.json`; PSD export dùng recipe hợp lệ cho element route sang native UI | Công cụ-kỹ thuật | Chung | Có: schema | Không | game-ui-kit/references/recipes.md:7 |
| B714 | Workflow: `uikit.py recipe --auto --match` nháp hình đơn giản; `NO_SIMPLE_SHAPE` thì viết tay nếu format phù hợp | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/recipes.md:11 |
| B715 | Xem board nguồn / dựng lại / chênh lệch ở `preview/recipes/<element>.png`; chênh lệch số chỉ là chẩn đoán renderer | Quy trình | Chung | Có | Không | game-ui-kit/references/recipes.md:12 |
| B716 | Tinh chỉnh shape và effect native, layer riêng chỉ cho feature cần sửa độc lập; chạy lại `recipe --match` để review | Quy trình | Chung | Không | Không | game-ui-kit/references/recipes.md:13 |
| B717 | Feature ngoài schema (Bézier compound mượt, clip Smart Object vào shape) làm trực tiếp trong Photoshop; render và verify document đã lưu với reference | Quy trình | Chung | Không | Không | game-ui-kit/references/recipes.md:14 |
| B718 | Renderer recipe chỉ xấp xỉ Photoshop; check fidelity cuối dùng render Photoshop (`export/psd/assets/<layout>_check.png`) | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/recipes.md:16 |
| B719 | Tọa độ là pixel sprite ở size riêng; layer từ dưới lên; khi đặt lớn/nhỏ/9-slice, export dời box và scale radius/effect theo corner scale để góc giữ look | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/recipes.md:40 |
| B720 | Layer keys: name, shape (rect+radius / ellipse / path), box, radius (đơn hoặc 4 góc), points/subpaths (even-odd), fill (hex hoặc gradient), fill_opacity, opacity, blend, clip, effects | Công cụ-kỹ thuật | Chung | Có: schema | Không | game-ui-kit/references/recipes.md:44 |
| B721 | Tên layer mô tả "là gì + hình gì": `fill_rounded_rectangle`, `stroke_rectangle`, `highlight_top`, `shadow_bottom`, `icon_star` | Quy tắc cứng | Chung | Có: regex | Không | game-ui-kit/references/recipes.md:46 |
| B722 | Rect và ellipse thành live shape để size và radius còn sửa được trong Properties | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/recipes.md:47 |
| B723 | Gradient angle 90 chạy từ stop đầu ở dưới lên stop cuối ở trên; -90 từ trên xuống | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/recipes.md:51 |
| B724 | `fill_opacity` 0 ẩn fill nhưng giữ effect, cho layer chỉ-stroke/chỉ-glow; `clip: true` cho gloss phải nằm trong panel | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/recipes.md:52 |
| B725 | Group `{group, layers, effects, opacity, blend}`: effect của group áp lên mọi thứ bên trong cùng lúc (vd một bevel cho viền nhiều shape); effects cấp recipe áp lên group của element | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/recipes.md:58 |
| B726 | Đơn vị: size/distance là pixel; opacity 0-100; góc như Photoshop (90 = sáng từ trên, 120 = từ trên-trái) | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/recipes.md:62 |
| B727 | Effects và default: stroke (3, outside), bevel (inner, smooth, depth 100, size 5, angle 120, altitude 30, highlight 75, shadow 75), drop_shadow/inner_shadow (75, 120, distance 4, size 6, multiply), outer/inner_glow (75, size 10, screen), gradient_overlay, color_overlay; `"enabled": false` giữ effect nhưng tắt | Công cụ-kỹ thuật | Chung | Có: schema | Không | game-ui-kit/references/recipes.md:64 |
| B728 | Viền phẳng → `stroke` trên shape chính | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/recipes.md:78 |
| B729 | Viền có relief → shape trùng với `fill_opacity` 0 + `stroke`, rồi `bevel` lên group; stroke cấp group cho viền liên tục quanh nhiều phần | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/recipes.md:79 |
| B730 | Độ dày bo tròn → `bevel` trên shape chính; shape riêng cho mép (lip) thấy được hoặc bề mặt cần sửa riêng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/recipes.md:80 |
| B731 | Gloss/bóng cục bộ → gradient hoặc layer effect khớp material; `clip` cho phản chiếu/bóng riêng phải nằm trong bề mặt nhận | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/recipes.md:81 |
| B732 | Texture bề mặt lặp → pattern native Photoshop, hoặc giữ texture nguồn dạng ảnh clip vào shape; hoàn tất trong Photoshop khi schema không biểu diễn được | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/recipes.md:82 |

## reuse.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B733 | Quy tắc sinh theo reference áp cho demo/revision `$mockup` sau khi màn đã duyệt, kể cả demo cũ khi resume | Quy trình | Chung | Không | Không | game-ui-kit/references/reuse.md:3 |
| B734 | Trong Mockup, cắt-dán sprite chính xác là tùy chọn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:3 |
| B735 | Giữ layer không đổi khi một thao tác trực tiếp là đủ, đặc biệt là màn parent sau popup | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:3 |
| B736 | `$export` vẫn lắp màn từ sprite master thật; tái dùng master duyệt dùng được không đổi thay vì sinh lại | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:3 |
| B737 | Hướng dẫn resize cũng áp cho asset export | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:3 |
| B738 | Chuẩn bị reference nội bộ không cho phép giao sprite/PSD/Unity ra ngoài | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/reuse.md:3 |
| B739 | Review demo hoàn chỉnh với user, không review từng crop nội bộ | Form-UX | Chung | Không | Không | game-ui-kit/references/reuse.md:3 |
| B740 | Chỉ dẫn tường minh dùng trực tiếp component cung cấp đè lên lựa chọn tùy chọn sinh lại | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/reuse.md:7 |
| B741 | Dùng trực tiếp: giữ cấu trúc/chi tiết đã chỉ định, chỉ đổi nội dung/thuộc tính yêu cầu, kiểm chất lượng tại vị trí đặt | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:7 |
| B742 | Reference nhỏ có thể có thẩm quyền thiết kế nhưng thiếu detail native để giao; giải quyết hoặc báo giới hạn, không lặng lẽ redesign | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:7 |
| B743 | Làm theo reference "khoảng 80%" là ý định fidelity, không phải ngưỡng tương đồng pixel hay phép bỏ yêu cầu tường minh | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:7 |
| B744 | Giữ màn duyệt gốc full-res và close-up hữu ích của avatar, icon, button, panel, lettering; ưu tiên file/layer gốc hơn screenshot preview | Quy tắc cứng | Chung | Có: kiểm file + kích thước | Không | game-ui-kit/references/reuse.md:9 |
| B745 | Ghi path nguồn, vai trò và đặc tính bất biến (identity, silhouette, tỉ lệ, palette, material, viền, typography) vào style guide và notes màn | Quy trình | Chung | Có: kiểm notes | Không | game-ui-kit/references/reuse.md:9 |
| B746 | Draft sau không thay reference chỉ vì mới hơn; chỉ promote thay đổi thiết kế sau duyệt tường minh và giữ lịch sử | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/reuse.md:9 |
| B747 | `workflow.py approve` giữ snapshot bất biến và queue nguồn trong `style/reusable_components.json`; queue nghĩa là kiểm/chuẩn bị reference, không bắt extract và dán | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/reuse.md:11 |
| B748 | Record `internal_sprites`/component cũ vẫn tương thích | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/reuse.md:11 |
| B749 | `workflow.py component --id --source --box L T R B` cắt crop lossless đúng size native khi close-up hữu ích; tọa độ trái, trên, phải, dưới theo pixel nguồn | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/reuse.md:14 |
| B750 | Crop có cảnh nền là vùng reference, không phải sprite trong suốt; giữ source/hash/rect; không crop/resize lặp lại từ bản render sau | Quy tắc cứng | Chung | Có: hash nguồn | Không | game-ui-kit/references/reuse.md:17 |
| B751 | ID component ổn định; `--replace` chỉ cho thay đổi thiết kế đã duyệt và giữ master cũ; không tuyên bố tái tạo được pixel ẩn y hệt | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:17 |
| B752 | Truyền FILE reference thật liên quan vào mọi call sinh/edit; mô tả bằng chữ hay trí nhớ hội thoại là không đủ | Quy tắc cứng | Chung | Có: preflight referenced_image_paths | Có | game-ui-kit/references/reuse.md:21 |
| B753 | Vai trò nguồn: màn full duyệt = ngôn ngữ visual, palette, material, mức chi tiết | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:23 |
| B754 | Vai trò nguồn: close-up component gốc = identity, hình dạng, chi tiết đặc trưng | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:24 |
| B755 | Vai trò nguồn: layout duyệt/draft hiện tại = vị trí, nội dung, thay đổi được yêu cầu | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:25 |
| B756 | Mỗi nguồn ghi: thuộc tính/vùng chi phối, loại trừ, mức fidelity (inspiration / treatment / direct use), thay đổi cho phép, thứ tự ưu tiên khi xung đột | Quy trình | Chung | Có: kiểm field | Không | game-ui-kit/references/reuse.md:27 |
| B757 | Reference nền/pattern không định nghĩa lại button, icon hay lettering | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:27 |
| B758 | Reference UI không tự động đổi cách biểu diễn 3D/2D của game | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:27 |
| B759 | Nguồn có thẩm quyền hiện hành cho UI/background/layout/component tách khỏi lịch sử duyệt; draft mới hơn không tự động là master mới | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:27 |
| B760 | Chỉ dùng reference liên quan; nêu rõ xung đột | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:29 |
| B761 | Viết bất biến cụ thể và thay đổi cho phép thay vì chỉ "same style" (vd avatar giữ mặt, tóc, áo, tỉ lệ đầu; cho đổi vị trí, kích thước hiển thị) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:29 |
| B762 | Sinh bố cục mới mạch lạc thay vì ép các crop lệch nhau vào | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:29 |
| B763 | Màn mới có thể dùng layout khác trừ khi layout duyệt khóa nó | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:29 |
| B764 | Revision: ưu tiên edit cục bộ khi bố cục ổn; giữ layer không liên quan khi có | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:31 |
| B765 | Draft có thể truyền layout hiện tại nhưng không được là nguồn identity/style duy nhất | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:31 |
| B766 | Edit lặp bị trôi/mất detail: quay về nguồn duyệt + gộp các thay đổi đã yêu cầu thay vì tiếp chuỗi suy giảm | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:31 |
| B767 | Sinh full-screen được phép cho màn/thiết kế mới khi phù hợp, trừ backdrop popup được bảo vệ; tôn trọng scope, số ảnh và giới hạn retry | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/reuse.md:31 |
| B768 | Áp preflight và geometry recovery (mockup-execution.md) trước khi sinh và khi cùng lỗi lặp lại; component bằng nhau/hàng bị clip dùng guide đo hoặc compose deterministic | Quy trình | Chung | Có: preflight | Không | game-ui-kit/references/reuse.md:33 |
| B769 | Dùng built-in `image_gen` mà skill yêu cầu; kiểm schema thật và khả năng model trước khi chọn edit, multi-reference, transparency, fidelity | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/references/reuse.md:37 |
| B770 | Không lặng lẽ chuyển sang API/CLI trả phí hay đòi credential | Ranh giới quyền | Chung | Không | Có | game-ui-kit/references/reuse.md:37 |
| B771 | High input fidelity (giữ chi tiết đầu vào) khác output quality/resolution; kiểm cả hai | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:39 |
| B772 | Tool có control fidelity thì dùng mức giữ cao; tool tự xử lý high fidelity thì không thêm tham số không hỗ trợ | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/references/reuse.md:39 |
| B773 | Schema built-in hiện không có `input_fidelity` hay `quality`; cung cấp reference thật + chỉ dẫn giữ, không bao giờ tuyên bố đã bật các switch đó | Quy tắc cứng | Chung | Không | Có | game-ui-kit/references/reuse.md:39 |
| B774 | Request ghi "high fidelity" không phải bằng chứng đã đặt setting API | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:39 |
| B775 | GPT Image 2 tự xử lý input high fidelity và không nhận `input_fidelity`; cookbook high-input-fidelity đã archive, chỉ dùng nguyên tắc giữ chi tiết | Công cụ-kỹ thuật | Chung | Không | Có | game-ui-kit/references/reuse.md:41 |
| B776 | Không setting fidelity nào đảm bảo pixel identity hay bỏ được review trực quan | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:41 |
| B777 | Mặc định làm việc của user cho popup: overlay đen opacity 0.8, KHÔNG blur ngầm; override cụ thể của popup/brief thắng | Quy tắc cứng | Chung (sở thích user) | Có: kiểm tham số dim/blur | Không | game-ui-kit/references/reuse.md:45 |
| B778 | Ghi setting dim vào notes effect/style của kit và truyền tường minh (`uikit.py backdrop ... --dim 0.8 --blur 0`); không dựa default cũ của CLI | Quy tắc cứng | Chung | Có: kiểm lệnh/notes | Không | game-ui-kit/references/reuse.md:45 |
| B779 | Không trình bày 80% như quy tắc UX phổ quát; không retrofit dự án cũ khi không được yêu cầu | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/reuse.md:45 |
| B780 | Backdrop popup = đúng màn parent đã duyệt ở trạng thái trước popup; giữ cảnh, nhân vật, HUD | Quy tắc cứng | Chung | Có: so hash parent | Không | game-ui-kit/references/reuse.md:47 |
| B781 | Dim bằng overlay deterministic; blur chỉ khi thiết kế duyệt yêu cầu | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:47 |
| B782 | Chỉ sinh popup/foreground mới trên nền trong suốt rồi composite lên parent; kiểm scale, vị trí, cạnh alpha, shadow | Quy tắc cứng | Chung | Có: kiểm alpha | Không | game-ui-kit/references/reuse.md:47 |
| B783 | Không bắt generator vẽ lại parent để thêm hay sửa popup | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:47 |
| B784 | Giữ tách parent chưa dim, setting dim/blur và popup; mỗi export bắt đầu từ parent gốc và áp effect đúng một lần, không từ bản đã dim/blur | Quy tắc cứng | Chung | Có: hash input = parent gốc | Không | game-ui-kit/references/reuse.md:49 |
| B785 | Popup lồng nhau: giữ đúng state màn/popup bên dưới và phạm vi dim dự định | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:49 |
| B786 | Không mang thông báo thành công, số dư đã đổi hay state không liên quan của bước sau vào màn trước | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:49 |
| B787 | Dùng ảnh màn native, loại caption trình bày và khung card | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:49 |
| B788 | Xóa chi tiết thừa bằng ẩn/xóa layer hoặc clean plate có sẵn; ảnh phẳng chỉ khôi phục vùng bị ảnh hưởng; edit AI cục bộ chỉ khi cần | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:51 |
| B789 | Không sinh lại cả nền thay thế chỉ để xóa một chi tiết | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:51 |
| B790 | Validate trong suốt: nền baked hay checkerboard vẽ không dùng được làm layer popup | Quy tắc cứng | Chung | Có: kiểm alpha | Không | game-ui-kit/references/reuse.md:51 |
| B791 | `uikit.py backdrop` dim parent production đã render (`--blur 0` = chỉ dim), chỉ khi render đó khớp state duyệt; demo vẽ thì xử lý trực tiếp PNG duyệt, không dựng lại từ sprite xấp xỉ | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/reuse.md:53 |
| B792 | `workflow.py compose` chỉ dán component với scale đều; không làm dim/blur/9-slice; dùng thao tác ảnh/layer deterministic phù hợp và giữ nguồn | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/reuse.md:53 |
| B793 | Thiết kế component theo hành vi resize ngay từ đầu; ghi size native, trục resize cho phép (none/ngang/dọc/cả hai), góc/viền bảo vệ | Tư duy thiết kế | Chung | Có: kiểm notes | Không | game-ui-kit/references/reuse.md:57 |
| B794 | Đặt border sprite bằng `uikit.py nineslice`, không sửa tay manifest | Quy tắc cứng | Chung | Có: hash manifest | Không | game-ui-kit/references/reuse.md:57 |
| B795 | Đây là chỉ dẫn asset/export; skill không dựng màn engine | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/reuse.md:57 |
| B796 | Transform scale Unity mặc định (1,1,1); resize surface slice-safe qua RectTransform width/height với `Image.Type.Sliced` và border hợp lệ | Quy tắc cứng | Chung | Có: kiểm Unity JSON | Không | game-ui-kit/references/reuse.md:59 |
| B797 | Cần phóng/thu thì scale X và Y đều, tốt nhất một lần từ gốc đủ res; phóng đều không tạo detail native mới; giữ sampling sắc cho pixel-art | Quy tắc cứng | Chung | Có: so tỉ lệ sx = sy | Không | game-ui-kit/references/reuse.md:60 |
| B798 | Kết hợp được: chọn scale thị giác đều rồi chỉ mở trục cho phép; giữ hình góc và độ dày viền; cạnh chỉ giãn theo chiều dài, tâm an toàn lấp phần còn lại | Quy tắc cứng | Chung | Có: QA nineslice | Không | game-ui-kit/references/reuse.md:61 |
| B799 | Không thu nhỏ dưới tổng kích thước viền bảo vệ | Quy tắc cứng | Chung | Có: w ≥ left+right, h ≥ top+bottom | Không | game-ui-kit/references/reuse.md:61 |
| B800 | Icon, avatar, text, ornament đặc trưng tách khỏi body giãn; không bao giờ stretch không đều để nhét vừa box | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:62 |
| B801 | Thiết kế không có vùng giãn an toàn: tạo variant theo size bằng reference, không ép 9-slice | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:62 |
| B802 | Kiểm size native, nhỏ nhất, lớn nhất và từng trục cho phép: góc, seam, độ dày viền, pattern, label, tỉ lệ icon; một ảnh base đẹp không chứng minh slicing | Quy tắc cứng | Chung | Có: QA preview nhiều size | Không | game-ui-kit/references/reuse.md:63 |
| B803 | So kết quả với nguồn cố định ở cùng kích thước hiển thị và zoom chi tiết: identity, silhouette/tỉ lệ, palette, detail, lettering, độ dày viền, material, alpha, tích hợp full-screen | Quy trình | Chung | Không | Không | game-ui-kit/references/reuse.md:67 |
| B804 | Ảnh sắc nét nhưng sai identity = FAIL; ảnh giống nhưng mất detail cũng FAIL | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:67 |
| B805 | Màn popup: backdrop chỉ được khác nguồn ở dim/blur/xóa dự định | Quy tắc cứng | Chung | Có: diff có mask | Không | game-ui-kit/references/reuse.md:67 |
| B806 | PASS số học không chứng minh fidelity thị giác | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:67 |
| B807 | Không promote draft lỗi thành reference mới; sửa cục bộ hoặc sinh lại trong scope cho phép | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:69 |
| B808 | Cùng lỗi lớn lặp lại: đổi chọn reference, cấu trúc prompt hoặc workflow, không gọi gần-giống vô hạn; báo trung thực giới hạn tool/res | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:69 |
| B809 | Chỉ export các deliverable được yêu cầu | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/reuse.md:69 |
| B810 | So component tương đương với master duyệt cùng kích thước để lộ khác biệt tỉ lệ, nét ngoài/trong, sáng face/edge, xử lý icon, lettering theo vai trò | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:71 |
| B811 | Rồi kiểm toàn màn: nghĩa CTA, state selected, badge gắn đúng item, diện tích palette, độ đọc, vị trí scroll liên quan | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:71 |
| B812 | Kiểm số/chữ đã đổi có còn vết mực cũ hay chất lượng không đồng đều; góc/cạnh popup trên parent dim thật | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/reuse.md:71 |
| B813 | Duyệt layout tách với duyệt style; duyệt hình tĩnh không validate tương tác runtime hay dữ liệu live | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/reuse.md:71 |
| B814 | Dùng notes màn hiện có, không thêm checklist bắt buộc hay vòng sinh mới | Quy trình | Chung | Không | Không | game-ui-kit/references/reuse.md:71 |
| B815 | Khi áp dụng lần đầu: validate một chi tiết đại diện qua vài màn/revision và một popup trên parent dim, trong số ảnh user cho phép; không yêu cầu sinh asset khi chỉ cập nhật chỉ dẫn skill | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/reuse.md:73 |

## sprite-quality.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B816 | Export tái dùng master sprite đã duyệt dùng được không đổi; restore/tái tạo chỉ áp cho artwork thiếu hoặc lỗi trong scope | Quy tắc cứng | Chung | Có: hash master | Không | game-ui-kit/references/sprite-quality.md:3 |
| B817 | Chỉ trong `$mockup`, demo/revision được sinh lại component duyệt từ ảnh gốc + bất biến tường minh; dán sprite chính xác là tùy chọn | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:3 |
| B818 | Giữ nguyên file gốc/hash; so identity/detail chứ không chỉ độ sắc nét; parent popup giữ bằng dim/blur trực tiếp | Quy tắc cứng | Chung | Có: hash | Không | game-ui-kit/references/sprite-quality.md:3 |
| B819 | Áp cho sản xuất PNG, tái tạo từ demo phẳng và sửa kit có sẵn; giữ thiết kế duyệt và bản gốc | Quy trình | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:5 |
| B820 | Sửa chữa được phép tái dùng format/layout export đã submit, không mở lại form để xác nhận lại cùng việc | Form-UX | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:5 |
| B821 | Tôn trọng scope sửa: yêu cầu 1-2 mẫu review không cho phép sinh lại cả kit hay thay component đã duyệt | Ranh giới quyền | Chung | Có: đếm asset thay đổi | Không | game-ui-kit/references/sprite-quality.md:7 |
| B822 | Thảo luận hay cập nhật skill chỉ-chỉ-dẫn không tạo asset mới | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:7 |
| B823 | User muốn review tiêu chí hoặc bảo chờ tín hiệu bắt đầu: ghi tiêu chí và chờ tín hiệu trước các thay đổi phụ thuộc; không thêm cổng duyệt mới cho việc đã được phép | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:7 |
| B824 | Đo placement lớn nhất thực tế của mỗi asset; restore component nhỏ/mờ ở res native đủ, giữ appearance duyệt | Quy tắc cứng | Chung | Có: so kích thước | Không | game-ui-kit/references/sprite-quality.md:11 |
| B825 | Dùng hình học native chỉ khi tái tạo được đủ geometry, material, volume, ánh sáng của reference; default `native_ui.py` chỉ là setting nháp | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:11 |
| B826 | Icon và minh họa phức tạp giữ dạng artwork; tái tạo trung thành bằng image generation, không làm phẳng thành shape trace | Tư duy thiết kế | Chung | Không | Có | game-ui-kit/references/sprite-quality.md:11 |
| B827 | Nhân vật: khóa identity, biểu cảm, tóc, quần áo, pose, giải phẫu tay và crop | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:11 |
| B828 | Đo output thực của generator, tách sheet đông khi cần, kiểm detail ở size đặt thực | Quy tắc cứng | Chung | Có: đo kích thước | Không | game-ui-kit/references/sprite-quality.md:13 |
| B829 | Nội suy, sharpen hay prompt "4K" không chứng minh đã khôi phục detail; ghi giới hạn res native còn lại | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:13 |
| B830 | Restore phải giữ volume lồi, độ sâu bevel, độ rộng rim, hướng sáng và phản chiếu mềm có hình của reference; khớp outline thôi là chưa đủ | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:15 |
| B831 | Không thay nút vẽ có chiều sâu bằng gradient phẳng chung hay highlight ellipse cứng | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:15 |
| B832 | Material bóng đồng nhất: loại mảng đục, hạt, loang màu ngẫu nhiên, kể cả khi prompt đã xin màu mượt | Quy tắc cứng | Chung | Có: đo phương sai vùng đặc | Không | game-ui-kit/references/sprite-quality.md:15 |
| B833 | Làm mượt số học chỉ trong trường sáng của material, bảo vệ bevel, highlight, rim, contour; không blur cả component | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:15 |
| B834 | Feather mask thêm mặc định = 0 (`slice --ramp 0`); antialias chỉ ở contour sát | Quy tắc cứng | Chung | Có: kiểm tham số ramp | Không | game-ui-kit/references/sprite-quality.md:17 |
| B835 | Loại wobble pixel, hạt, matte residue, halo màu; giữ nét mảnh và lỗ cutout có nghĩa; không blur cả mask để giấu cạnh xấu | Quy tắc cứng | Chung | Có: sprite_quality.py | Không | game-ui-kit/references/sprite-quality.md:17 |
| B836 | Contour RGBA đã sạch giữ nguyên: không threshold, median hay thay bằng silhouette nhị phân nội suy chỉ để chuẩn hóa opacity bên trong | Quy tắc cứng | Chung | Có: so alpha cạnh trước/sau | Không | game-ui-kit/references/sprite-quality.md:19 |
| B837 | Repair helper mặc định `edge_policy: "preserve"` (sửa lõi đặc, giữ alpha biên); `"rebuild"` là opt-in tường minh khi cạnh thật sự cần thay, sau đó review trực quan | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/sprite-quality.md:19 |
| B838 | Material trộn cần mask vùng đặc ở chế độ preserve; source preserve dùng với effect mới phải là body-only để effect cũ và mới không chồng | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:19 |
| B839 | PNG cô lập sạch import thẳng `uikit.py import --map`, không qua segmentation sheet chỉ để đổi opacity/tên | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:21 |
| B840 | Sau khi cắt sheet thật, kiểm trực quan pixel cạnh độ phủ thấp và sợi mảnh còn sống sót qua segmentation + trim | Quy trình | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:21 |
| B841 | Phân loại mỗi resource/material trong `style/sprite_quality.json`: `opaque`, `mixed`, `translucent`, `background`; ý định chưa rõ phải kiểm | Quy tắc cứng | Chung | Có: enum, unknown bị chặn | Không | game-ui-kit/references/sprite-quality.md:25 |
| B842 | Body đặc có alpha 255 bên trong, không loang 252/253 | Quy tắc cứng | Chung | Có: kiểm alpha lõi | Không | game-ui-kit/references/sprite-quality.md:25 |
| B843 | Kính/kim loại trộn cần mask vùng đặc tường minh; giữ độ phủ có chủ ý của kính, tóc, khói, VFX, không làm phẳng toàn cục | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:25 |
| B844 | Mask vùng đặc định nghĩa từ material + silhouette dự định, không từ pixel có alpha hiện đã gần 255 (vì sẽ loại chính các lỗi cần tìm) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:27 |
| B845 | Nút kín opaque: sửa toàn bộ bên trong, giữ contour AA hẹp; kiểm trên nền đen và trắng để lộ chấm alpha thấp | Quy trình | Chung | Có: render trên đen/trắng | Không | game-ui-kit/references/sprite-quality.md:27 |
| B846 | Kiểm RGB và alpha riêng khi bề mặt trông bẩn: opacity không đều tạo nhiễu màu biểu kiến dù RGB mượt | Tư duy thiết kế | Chung | Có | Không | game-ui-kit/references/sprite-quality.md:29 |
| B847 | Chỉ sửa lỗi; giữ texture và chi tiết material có chủ ý, không làm mượt chung cho tóc, vải, minh họa | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:29 |
| B848 | Bỏ shadow/glow ngoài bị nhiễm, cô lập artwork chính, dựng lại effect độc lập | Quy trình | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:31 |
| B849 | Effect đơn sắc có hue RGB thẳng ổn định và trường alpha liên tục theo hướng, khoảng cách, spread, blur; VFX màu có chủ ý có thể nhiều layer mô tả rõ | Tư duy thiết kế | Chung | Có: kiểm phương sai hue | Không | game-ui-kit/references/sprite-quality.md:31 |
| B850 | Tách effect là bước nội bộ; mặc định giao 1 PNG gộp mỗi asset; file body/shadow/glow riêng chỉ khi được yêu cầu | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:33 |
| B851 | Shadow sạch: tính falloff từ silhouette khai báo bằng Gaussian chuẩn hóa (hoặc falloff liên tục khác) trên alpha float; RGB hằng; gộp đóng góp quang học trong alpha; kiểm fade ra ngoài và lề không bị cắt; lượng tử hóa một lần lúc export | Công cụ-kỹ thuật | Chung | Có: effect_alpha | Không | game-ui-kit/references/sprite-quality.md:33 |
| B852 | Shadow sinh ra trông loang phải dựng lại, không chấp nhận chỉ vì prompt có chữ "smooth" | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:33 |
| B853 | Effect mượt vẫn có thể sai vì quá nhạt, quá mờ hoặc quá rộng; khớp trọng lượng thị giác với demo ở cùng kích thước body và cùng/tương tự nền | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:37 |
| B854 | Chất lượng cao KHÔNG đồng nghĩa bóng yếu hơn, cạnh mềm hơn hay blur lớn hơn; không dùng lại số của nút trước cho asset không liên quan | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:37 |
| B855 | Đánh giá từng effect: hue nguồn, opacity/brightness đỉnh, contrast với nền cục bộ, contact density, hướng, offset, spread, blur, độ dài fade | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:39 |
| B856 | Spread và blur tách biệt: lớp haze rộng nhạt không thay được contact shadow đặc gọn | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:39 |
| B857 | Glow kiểm độ sáng/bão hòa đỉnh và extent kỹ như độ tối của shadow; giữ đóng góp contact + ambient, inner shadow và ánh sáng bevel khi reference có | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:39 |
| B858 | Ước lượng tham số từ reference, ghi giá trị hoặc so sánh định tính vào notes/spec của asset | Quy trình | Chung | Có: kiểm notes | Không | game-ui-kit/references/sprite-quality.md:41 |
| B859 | Chọn giá trị theo scale sprite cuối, ghi rõ đơn vị pixel hay tương đối; làm việc phóng to thì scale tham số không gian đồng nhất, opacity không phải tham số không gian | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:41 |
| B860 | Tính đến nền của reference và cách composite khi đánh giá contrast; screenshot phẳng để tint/opacity mơ hồ thì ghi là ước lượng và khớp appearance render, không tuyên bố khôi phục chính xác | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:41 |
| B861 | Default của renderer/recipe chỉ là khởi điểm; chỉnh cường độ và falloff độc lập; so effect và sprite lắp với demo trước khi tuyên bố khớp | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:43 |
| B862 | `effect_alpha` tính trường Gaussian float chuẩn hóa với opacity/blur/offset do caller cấp; không chọn hay chứng nhận fidelity | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:43 |
| B863 | Resize alpha của effect riêng rồi áp lại hue; resize RGBA premultiplied rồi unpremultiply ở alpha thấp gây loang màu; composite body/effect sau | Công cụ-kỹ thuật | Chung | Có: kiểm hue sau resize | Không | game-ui-kit/references/sprite-quality.md:45 |
| B864 | Không mã hóa falloff shadow bằng các màu RGB khác nhau lấy mẫu trên một nền | Quy tắc cứng | Chung | Có: phương sai RGB vùng shadow | Không | game-ui-kit/references/sprite-quality.md:45 |
| B865 | Compositing `C = alpha*F + (1-alpha)*B`; màu thấy C đã trộn nền, không phải màu foreground tái dùng; xác định B và ước lượng tint/opacity từ cảnh xung quanh, vùng đặc hoặc nhiều reference | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:47 |
| B866 | Biết B và alpha: `F = (C-(1-alpha)*B)/alpha`, linearize trước nếu renderer composite tuyến tính; một reference phẳng không xác định duy nhất cả F và alpha; alpha 0 không có thông tin màu; ghi ước lượng và giới hạn | Công cụ-kỹ thuật | Chung | Có: inverse compositing | Không | game-ui-kit/references/sprite-quality.md:47 |
| B867 | Trong mờ không đều ngoài ý muốn: dựng lại từ tint suy ra + mô hình alpha mượt, phản chiếu tách riêng; giữ nội dung/khung kề | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:49 |
| B868 | Highlight trung tính trên kim loại không phải bằng chứng là kính: bảo vệ hardware bằng mask material/polygon loại trừ trước khi thay pixel kính | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:49 |
| B869 | Plate cảnh có lỗ trong suốt cần tái tạo cảnh, không làm phẳng opacity | Quy tắc cứng | Chung | Có: alpha <255 trong plate | Không | game-ui-kit/references/sprite-quality.md:49 |
| B870 | `scripts/sprite_quality.py` cho audit alpha theo material khai báo, sửa vùng, inverse compositing, effect hue hằng; số học không chứng nhận silhouette hay phân loại material | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/sprite-quality.md:53 |
| B871 | Proof 1: kiểm RGB và alpha riêng; so component cuối với demo/reference duyệt và bản trước ở cùng kích thước body hiển thị; padding trống không được đổi scale biểu kiến | Quy trình | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:55 |
| B872 | Kiểm silhouette, tỉ lệ, hue, material, volume, bevel, hình highlight; bản redesign sạch hơn không phải là pass fidelity | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:55 |
| B873 | Kiểm trên nền trắng, đen, xám và màu bão hòa tương phản, ở size giao và zoom, tìm viền màu, loang/lỗ bên trong và độ trong có chủ ý | Quy trình | Chung | Có: render đa nền | Không | game-ui-kit/references/sprite-quality.md:55 |
| B874 | Proof 2: kiểm effect đứng riêng và sprite lắp: hue ổn định, opacity liên tục, hướng, falloff không bị cắt; so độ tối/contact density của shadow và độ sáng/mềm/spread/fade của glow với demo trên nền cục bộ | Quy trình | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:56 |
| B875 | Kiểm đa nền chỉ lộ lỗi, không thay được so sánh độ mạnh effect với reference | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:56 |
| B876 | Proof 3: tính lại 9-slice từ canvas cuối, kiểm dùng thật ở size nhỏ/giãn; trang trí không có dải giãn giữ tỉ lệ cố định | Quy tắc cứng | Chung | Có: nineslice QA | Không | game-ui-kit/references/sprite-quality.md:57 |
| B877 | Proof 4: lắp lại các demo bị ảnh hưởng từ asset đã sửa; đồng bộ kích thước, resource, background proof và metadata giao | Quy tắc cứng | Chung | Có: hash | Không | game-ui-kit/references/sprite-quality.md:58 |
| B878 | Proof 5: `quality_required: true` trong mọi brief export mới/sửa | Quy tắc cứng | Chung | Có: kiểm brief | Không | game-ui-kit/references/sprite-quality.md:59 |
| B879 | Lưu kết quả `check_kit` (hash pixel/mask hiện hành, material mode) + quyết định `visual_reviewed` từng asset + ghi chú so appearance/độ mạnh effect vào `export/sprite_quality_report.json` CHỈ sau khi đã xem | Quy tắc cứng | Chung | Có: report + hash | Không | game-ui-kit/references/sprite-quality.md:59 |
| B880 | Đóng gói từ chối intent unknown, solid-core fail và proof review thiếu/stale; đổi asset, phân loại material hay mask vùng đặc đòi review lại | Quy tắc cứng | Chung | Có: delivery.py | Không | game-ui-kit/references/sprite-quality.md:59 |
| B881 | Không bypass gate, không đánh dấu reviewed từ tồn tại file; số học không chứng nhận style, độ giống hay độ mạnh effect | Ranh giới quyền | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:59 |
| B882 | Giữ sprite cũ để so sánh; sửa hoặc báo rõ lỗi cạnh/material/res trước khi tuyên bố asset sẵn sàng | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/sprite-quality.md:61 |

## ui_kit_standard.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B883 | Base set và quy ước đặt tên theo cột "Yêu cầu thành phần" của tab UI KIT (Google Sheet) | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:3 |
| B884 | Tên viết thường, nối `_`, nằm trong folder family (vd `buttons/btn_yellow`) | Quy tắc cứng | Chung | Có: regex `^[a-z0-9_]+$` | Không | game-ui-kit/references/ui_kit_standard.md:3 |
| B885 | Button (`buttons/`): tối thiểu 6 màu blue, green, yellow, red, gray, dark → `btn_<color>` | Quy tắc cứng | Chung | Có: đếm file | Không | game-ui-kit/references/ui_kit_standard.md:9 |
| B886 | Nút đặc biệt cho Play/Fight/Battle/mua đặc biệt: 3 màu (yellow, green hoặc blue, gray) → `btn_sp_<color>` | Quy tắc cứng | Chung | Có: đếm file | Không | game-ui-kit/references/ui_kit_standard.md:9 |
| B887 | Panel/Popup (`popups/`): ít nhất 1 popup/panel cơ bản → `popup_<function>` hoặc `popup_<screen>` (vd popup_normal, popup_noads) | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/ui_kit_standard.md:10 |
| B888 | Font (`fonts/`): bộ gọn khớp vai trò với demo duyệt, thường 1-3 family/weight; không ép font đơn lệch hay giới hạn cứng; giữ tên file gốc | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:11 |
| B889 | Title frame (`titles/`): 6 màu blue, green, yellow, red, gray, dark → `title_<color>` | Quy tắc cứng | Chung | Có: đếm file | Không | game-ui-kit/references/ui_kit_standard.md:12 |
| B890 | Background (`backgrounds/`): một nền gradient (crop nhỏ khi được) + một pattern lặp 256x256 → `bg_<screen>`, `pattern_<theme>` | Quy tắc cứng | Chung | Có: kích thước pattern | Không | game-ui-kit/references/ui_kit_standard.md:13 |
| B891 | Currency (`currency/`): loại tài nguyên và số tier theo brief/nội dung; họ 5 tier chỉ là ví dụ → `set_coin_<n>`, `set_gem_<n>` | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:15 |
| B892 | Shapes (`shapes/`): vuông, tròn, tam giác đều trên khung 256px: trơn; viền 4px; góc 8px và 12px; góc + viền 4px; toàn trắng `#ffffff` → `shape_<rectangle/circle/poly>[_<corner>px][_outline]` | Quy tắc cứng | Chung | Có: kích thước + màu | Không | game-ui-kit/references/ui_kit_standard.md:16 |
| B893 | Palette ghi ở `style/palette.json` (không phải sprite): primary, secondary, accent, neutral light, neutral dark, text | Quy tắc cứng | Chung | Có: schema | Không | game-ui-kit/references/ui_kit_standard.md:17 |
| B894 | Reward frame (`rewards/`): ô vuông 160x160, tối thiểu `reward_normal` và `reward_special` | Quy tắc cứng | Chung | Có: kích thước | Không | game-ui-kit/references/ui_kit_standard.md:18 |
| B895 | Loading bar (`bars/`): fill và nền cùng kích thước canvas; fill ít nhất 3 màu (yellow, white, green hoặc blue) → `loading_bar_<color>_a` (fill), `_b` (nền) | Quy tắc cứng | Chung | Có: so kích thước cặp | Không | game-ui-kit/references/ui_kit_standard.md:19 |
| B896 | Common icons: icon_settings, sound_on/off, music_on/off, vibrate_on/off, noti, info, play, pause, replay, tick, lock, unlock, star, watch_ads, remove_ads, gifts, next, add, back, time, close, edit, hand_tutorial, rank_1/2/3, cup_bronze/silver/gold | Quy tắc cứng | Chung | Có: so danh sách | Không | game-ui-kit/references/ui_kit_standard.md:21 |
| B897 | Giữ một sprite upright khi các hướng chỉ khác do flip ngang/dọc hay xoay (vd dùng `icon_next` cho Back nếu cùng mũi tên); giữ `icon_back` khi Back có thiết kế khác (mũi tên móc quay về) | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:23 |
| B898 | Giữ vẽ riêng on/off, lock/unlock và icon tier khi artwork khác nhau | Quy tắc cứng | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:23 |
| B899 | Trim sprite sinh ra sát artwork và căn cả hai chiều canvas về bội số của 4 | Quy tắc cứng | Chung | Có: kích thước %4 | Không | game-ui-kit/references/ui_kit_standard.md:25 |
| B900 | Giữ canvas cố định: shape và pattern 256x256, reward 160x160, loading fill/track cùng kích thước | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/ui_kit_standard.md:25 |
| B901 | Shapes là hình học thuần: vẽ bằng `uikit.py shapes`, không dùng `image_gen` | Quy tắc cứng | Chung | Có: nguồn file | Không | game-ui-kit/references/ui_kit_standard.md:27 |
| B902 | Họ tài nguyên có thứ tự: một identity chuẩn qua các màn; định rõ số lượng/giá trị tăng được đọc ra thế nào (lượng/độ đầy, chất lượng vật chứa hoặc cue khác) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:35 |
| B903 | So cả họ tier ở cùng kích thước hiển thị trước khi tích hợp màn; đủ số variant không chứng minh các tier phân biệt được | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:35 |
| B904 | Tiến triển vật chứa và số tier theo nội dung; review họ không đòi hiển thị mọi tier trong một viewport | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:35 |
| B905 | Phần riêng màn và art theo mẫu `<function>_<description>[_<color>][_<screen>]` với prefix: btn, popup, title, bg, pattern, icon, set, shape, reward, loading_bar, frame, tab, bar, slot, badge, char, item (vd tab_yellow_shop, frame_item_rare, badge_sale, char_hero_idle, item_sword_01) | Quy tắc cứng | Chung | Có: regex prefix | Không | game-ui-kit/references/ui_kit_standard.md:37 |
| B906 | Nút normal có tên trần (`btn_yellow`), dùng cho press feedback trong game | Quy tắc cứng | Chung | Có | Không | game-ui-kit/references/ui_kit_standard.md:41 |
| B907 | Lệnh `states` sinh `btn_yellow_disabled`; sinh state riêng như `btn_yellow_locked` khi art khác | Công cụ-kỹ thuật | Chung | Có | Không | game-ui-kit/references/ui_kit_standard.md:41 |
| B908 | Kit cũ có `_normal` hoặc `_pressed` vẫn chạy (tương thích ngược) | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/ui_kit_standard.md:41 |

## styles/casual-playful-bold-as39.md

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B909 | SR01/AS39 là MỘT diễn giải được user duyệt của Casual/Playful/Bold Cartoon, không phải định nghĩa category hay mặc định tự động | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:3 |
| B910 | Cân nhắc AS39 cùng các treatment khác khi brief nêu nhóm này; khi chọn thì dùng ảnh thật | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:3 |
| B911 | Yêu cầu tường minh theo variant AS39 thì tái dùng hướng này không cần vòng chọn style mới | Form-UX | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:3 |
| B912 | User duyệt Main Menu v2 và Coin Shop Gold ở 2 vị trí scroll tĩnh, rồi yêu cầu giữ làm style reference tái dùng ngày 2026-12-01 | Ranh giới quyền | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:7 |
| B913 | PNG gốc được đóng gói trong skill để reference không phụ thuộc path dự án local hay lịch sử chat | Quy tắc cứng | AS39 | Có: file tồn tại trong skill | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:7 |
| B914 | Main Menu v2 chi phối: ngôn ngữ component, quan hệ palette, xử lý icon, typography; hình gameplay chỉ là ngữ cảnh, không bắt game sau dùng cùng cách biểu diễn thế giới | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:9 |
| B915 | Coin Shop Gold start: bố cục khác trong cùng họ visual; tab được chọn, xử lý title/close, product card | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:10 |
| B916 | Coin Shop Gold end: cùng layout ở vị trí scroll còn lại, hiện đầy đủ tier cao nhất | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:11 |
| B917 | Shape/contour: silhouette tròn, cường điệu, chắc; contour ngoài tối đậm, nét trong nhẹ hơn → chuyển giao tỉ lệ và phân cấp nét ngoài/trong, KHÔNG phải viền đen quanh mọi chi tiết | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:17 |
| B918 | Volume/light: face lớn sạch, cạnh dưới/bên có màu, highlight có hình, gradient kiểm soát → chuyển giao hình học face/edge và ánh sáng nhất quán, không phải shadow/gradient chung cho mọi thứ | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:18 |
| B919 | Palette: vai trò sáng tương phản cao; nền xanh dương, bề mặt nghỉ sáng, accent vàng/cam/tím/đỏ/xanh lá → chuyển giao diện tích, contrast và vai trò state/action; hue cụ thể đổi theo brief | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:19 |
| B920 | Icon/component: minh họa màu có khối, silhouette dễ nhận; icon navigation nhô lên trên face chung với dải label phía dưới → chuyển giao tỉ lệ icon-face-label, độ sâu, mật độ chi tiết; không bắt mọi control phải nhô | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:20 |
| B921 | Typography: chữ tròn đậm; label navy trên face sáng/vàng; outline/shadow/relief mạnh hơn cho vai trò display được chọn → chuyển giao weight, contrast, effect theo vai trò; ảnh raster không xác định được font chính xác | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:21 |
| B922 | Mood: thân thiện, vui, khối mạnh, nhận diện nhanh → cân bằng cá tính với phân cấp rõ; không cần thêm trang trí hay trình bày trẻ con | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:22 |
| B923 | Chọn thuộc tính liên quan cho brief mới và ghi phần giữ/đổi | Quy trình | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:26 |
| B924 | So một component tương đương ở cùng kích thước hiển thị rồi mới xem toàn màn | Quy trình | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:26 |
| B925 | Bố cục khác hoặc accent theo chủ đề vẫn có thể cùng họ; không đánh giá khớp chỉ theo palette hay tên style | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:26 |
| B926 | Con sâu, logo, avatar, đồng xu sao, ẩn dụ sạp trái cây, bảng màu chính xác, viewport 4 card, 5 tier tài nguyên, giá, popup dim, thứ tự mode/nút là nội dung/lựa chọn riêng của AS39, không phải bất biến cho dự án khác; không reuse trừ khi được yêu cầu | Quy tắc cứng | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:28 |
| B927 | Sở thích dim popup 0.8 của user ghi riêng ở reuse.md, không thuộc định nghĩa style này | Tư duy thiết kế | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:28 |
| B928 | Chỉ các state tĩnh này được duyệt; reference không chứng nhận nội dung Gems/VIP, giá live, độ đọc trên mobile, hành vi scroll/mua runtime | Ranh giới quyền | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:30 |
| B929 | Dùng ví dụ visual này không cần path dự án game, Figma ID hay quyền implement | Ranh giới quyền | AS39 | Không | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:30 |
| B930 | SHA-256 gốc: Main Menu v2 `316081ba...6089f91`, Coin Shop Gold start `0b477ca6...2ef0f6`, end `2e494417...fbbb048` | Công cụ-kỹ thuật | AS39 | Có: sha256sum so với bảng | Không | game-ui-kit/references/styles/casual-playful-bold-as39.md:34 |

## form_suggestions.json (tóm tắt nội dung)

| ID | Nội dung | Loại | Phạm vi | Máy kiểm tra được? | Phụ thuộc Codex? | Nguồn |
|---|---|---|---|---|---|---|

| B931 | Nguồn dữ liệu: Google Sheet ART STYLE (cùng link với catalog.md/ui_kit_standard.md) | Công cụ-kỹ thuật | Chung | Không | Không | game-ui-kit/references/form_suggestions.json:2 |
| B932 | `game_types`: 17 mục {label, text}, text tiếng Việt dài, chi tiết hơn cột "Mô tả trên form" của catalog.md (vd Cozy: "Cozy mô tả cảm xúc; collection mô tả hoạt động sưu tập") | Form-UX | Chung | Có: so label với catalog.md | Không | game-ui-kit/references/form_suggestions.json:3 |
| B933 | `art_styles`: 15 mục {label, text} tiếng Việt, cùng label với catalog.md nhưng câu chữ khác/dài hơn | Form-UX | Chung | Có: so label | Không | game-ui-kit/references/form_suggestions.json:73 |
| B934 | `screen_overviews`: 29 màn {label, text} mô tả 1 câu chức năng màn bằng tiếng Việt (vd Home: màn mở đầu, giới thiệu mode chơi, gói bán, lối vào tính năng chính) | Form-UX | Chung | Không | Không | game-ui-kit/references/form_suggestions.json:135 |
| B935 | `screens`: 29 màn, mỗi màn 4-7 `regions` {label EN, position VN, areas ⊂ top/left/right/middle/bottom, text VN liệt kê nội dung vùng} | Tư duy thiết kế | Chung | Có: schema | Không | game-ui-kit/references/form_suggestions.json:166 |
| B936 | Home gợi ý 6 vùng: Top Bar (avatar, tên, cấp/EXP, tiền/gem/năng lượng, nút thêm, Settings), Offer Rail CỘT TRÁI (Starter Pack, Limited Offer, No Ads, badge giảm giá, timer), Activity Rail CỘT PHẢI (Daily, Spin, Mission, Mail, Event, Battle Pass, chấm thông báo), Main Content, Primary Action (Play/Battle, số màn, năng lượng, chọn mode), Bottom Navigation | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/form_suggestions.json:166 |
| B937 | Mẫu vùng chung cho màn danh sách (Inventory, Mission, Shop, Ranking, Character List, Chat...): Header/Resource bar trên → Tabs/Filter dưới header → Grid/List giữa → Detail panel → Action bar dưới | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/form_suggestions.json:166 |
| B938 | Mẫu vùng chung cho popup (Daily Login, Level Up, Victory/Defeat, Receive Rewards, Congratulation, Pack IAP, No Ads, Settings, Language, Rate Us): Header đầu popup → nội dung/minh họa giữa → Action area cuối popup | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/form_suggestions.json:166 |
| B939 | Màn có lớp phủ/trạng thái đặc biệt được liệt kê như vùng: Spin Result Popup, Matchmaking Overlay (PvP), Clan Discovery Panel (khi chưa có clan), Connection Feedback (Loading), Stat Tooltip, Gameplay Feedback Layer, Modal Backdrop (Paused) | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/form_suggestions.json:166 |
| B940 | No Ads Popup gợi ý vùng Offer Clarification (giải thích quảng cáo nhận thưởng còn hay không) và Restore Purchases trong Purchase Action | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/form_suggestions.json:166 |
| B941 | Ranking có My Rank Panel cố định phía dưới; Ingame có Contextual Controls hai bên và Booster/Control Bar dưới; Tutorial có Spotlight, Instruction Callout, Gesture Hint, Step Progress | Tư duy thiết kế | Chung | Không | Không | game-ui-kit/references/form_suggestions.json:166 |

## Mâu thuẫn / trùng lặp / mơ hồ

### Mâu thuẫn

1. **Bố cục Home IAP trái / feature phải.** form_suggestions.json gợi ý cứng "Offer Rail / Monetization Panel" ở cột trái và "Activity Rail / Engagement Panel" ở cột phải. Nhưng mockup.md nói rõ không có bố cục IAP-trái/feature-phải mặc định, nhóm và vị trí theo tác vụ và phân cấp. Thêm nữa, design-decisions.md cho phép lối vào Shop nằm trong nhóm navigation. Nguồn: `game-ui-kit/references/form_suggestions.json:179`, `:187`; `game-ui-kit/references/mockup.md:87`; `game-ui-kit/references/design-decisions.md:23`.
2. **Base set cố định so với "không quota, không skeleton".** ui_kit_standard.md đặt mức tối thiểu cứng: 6 màu button, 3 nút special, 6 màu title, folder `buttons/ popups/ titles/ backgrounds/ ...`, cùng 32 icon chung. Ngược lại, export.md cấm tạo sẵn skeleton Button/Popup/BG/Font và chỉ cho tạo folder có nội dung, còn prompts.md coi catalog chỉ là ứng viên chứ không phải quota. Chưa rõ base set là bắt buộc khi sản xuất kit mới hay chỉ là tham chiếu. Nguồn: `game-ui-kit/references/ui_kit_standard.md:9-21`; `game-ui-kit/references/export.md:62`, `:76`; `game-ui-kit/references/prompts.md:5`, `:17`.
3. **Background trong UI kit và background cảnh.** ui_kit_standard.md yêu cầu "gradient background, cropped small when possible" + pattern 256. Còn backgrounds.md và export.md yêu cầu giữ trọn master mở rộng, không crop/trim/9-slice. Hai khái niệm (nền UI kit và nền cảnh) chưa được tách tên rõ. Nguồn: `game-ui-kit/references/ui_kit_standard.md:13`; `game-ui-kit/references/backgrounds.md:60`, `:62`; `game-ui-kit/references/export.md:76`.
4. **Tên folder panel.** Ví dụ trong mockup.md dùng `panels/shop_panel`, còn chuẩn đặt tên quy định folder `popups/` với tên `popup_<function>`. Nguồn: `game-ui-kit/references/mockup.md:13`; `game-ui-kit/references/ui_kit_standard.md:10`.
5. **Blur cho popup.** prompts.md viết "Use blur and dimming only on the parent screen behind a popup", nghe như mặc định có blur. Trong khi đó reuse.md đặt mặc định của user là dim đen 0.8, không blur ngầm, và design-decisions.md mặc định popup opaque trên dim. Nguồn: `game-ui-kit/references/prompts.md:36`; `game-ui-kit/references/reuse.md:45`; `game-ui-kit/references/design-decisions.md:8`.
6. **Ngưỡng fidelity bằng số.** photoshop.md yêu cầu "at least 95% visual fidelity" kèm SSIM. Nhưng reuse.md nói "khoảng 80%" chỉ là ý định, không phải ngưỡng pixel, còn reuse.md:67, sprite-quality.md:59 và backgrounds.md:102 nhấn mạnh số học không chứng nhận fidelity. Chưa rõ 95% là cổng cứng hay chỉ là chỉ báo. Nguồn: `game-ui-kit/references/photoshop.md:58`; `game-ui-kit/references/reuse.md:7`, `:67`; `game-ui-kit/references/sprite-quality.md:59`.
7. **Trần số font.** ui_kit_standard.md ghi "often 1–3 families/weights", còn fonts.md nói không áp trần 1-2 font. Hai chỗ không hẳn mâu thuẫn nhưng dễ bị hiểu thành một giới hạn. Nguồn: `game-ui-kit/references/ui_kit_standard.md:11`; `game-ui-kit/references/fonts.md:24`.
8. **Sprite `_pressed`.** photoshop.md cấm export sprite Press mới. mockup.md lại cho dùng `_pressed` có sẵn khi tái tạo layout cũ, và ui_kit_standard.md nói kit cũ có `_pressed` vẫn chạy. Ba file thống nhất về mặc định nhưng ngoại lệ chỉ nằm rải rác. Nguồn: `game-ui-kit/references/photoshop.md:52`; `game-ui-kit/references/mockup.md:122`; `game-ui-kit/references/ui_kit_standard.md:41`.

### Mơ hồ

9. **"Role B art style question"** không được định nghĩa ở đâu trong references. Không rõ "Role B" là gì. Nguồn: `game-ui-kit/references/catalog.md:3`.
10. **"Sáu lệnh user"** không được liệt kê. Các file nhắc tới `$export`, `$mockup`, `$info`, `$reset` và các form Setup/wireframe/full/mockup/revise/Export, nhưng không có danh sách 6 lệnh chính thức. Nguồn: `game-ui-kit/references/prototype.md:3`; `game-ui-kit/references/export.md:7`.
11. **Phụ thuộc SKILL.md ngoài phạm vi.** Quy tắc copy tiếng Anh và cách resolve kit tham chiếu `SKILL.md` mà không lặp lại nội dung. Nguồn: `game-ui-kit/references/export.md:7`, `:24`.
12. **Tên dự án ví dụ không khớp mã AS.** "BlockWar" (nhiều quy tắc HUD/Workshop/entry), "bakery reference" (Lobster Two/Baloo 2/Nunito) và "AS92" không được map sang mã dự án. Không rõ BlockWar là AS nào. Các mã AS94, AS98, AS89 không xuất hiện trong bất kỳ file nguồn nào. Nguồn: `game-ui-kit/references/design-decisions.md:9`, `:15`, `:16`, `:19`, `:32`; `game-ui-kit/references/fonts.md:24`; `game-ui-kit/references/prototype.md:70`.
13. **Giới hạn reference "hiện là 5".** Đây là thông số của tool Codex `image_gen`, sẽ đổi theo tool hoặc host. Nguồn: `game-ui-kit/references/mockup-execution.md:29`; `game-ui-kit/references/reuse.md:39`.
14. **Ba quy tắc retry khác nhau**, cần thống nhất khi xây lại:
    - tối đa 1 lần tự nộp lại khi bị từ chối argument;
    - 1 lần sửa tập trung cho cùng lỗi lớn rồi đổi phương pháp;
    - retry 1 lỗi tạm thời khi ghi Figma.

    Nguồn: `game-ui-kit/references/mockup-execution.md:35`, `:43`; `game-ui-kit/references/prototype.md:105`.
15. **`WarnRunningScripts 0`** tắt cảnh báo script cho toàn bộ bản Photoshop đã chọn, và việc này xảy ra tự động khi user chọn Photoshop trong form. Không có bước xin đồng ý riêng cho thay đổi cấu hình hệ thống này. Nguồn: `game-ui-kit/references/photoshop.md:17`.
16. **Ba bản mô tả style/game type lệch câu chữ:**
    - catalog.md (EN + VN rút gọn);
    - form_suggestions.json (VN dài hơn);
    - Google Sheet gốc.

    Có nguy cơ trôi nội dung, và chưa rõ bản nào có thẩm quyền. Nguồn: `game-ui-kit/references/catalog.md:3`; `game-ui-kit/references/form_suggestions.json:2`; `game-ui-kit/references/design-decisions.md:7`.
17. **Tap target "about 7 percent"** của cạnh ngắn chỉ là ước lượng ("about"), trong khi lệnh `mockup` lại cảnh báo bằng máy. Ngưỡng chính xác script dùng không được ghi. Nguồn: `game-ui-kit/references/mockup.md:111`, `:117`.
18. **Blur nền khi parent là popup bị blur.** backgrounds.md nói cần clean scene trước, nhưng reuse.md mặc định không blur. Chưa rõ khi nào backdrop blur được coi là "approved design calls for it". Nguồn: `game-ui-kit/references/backgrounds.md:14`; `game-ui-kit/references/reuse.md:47`.

### Trùng lặp (cùng một quy tắc lặp ở nhiều file; khi xây lại nên gom về một nguồn)

19. **Uniform scale + 9-slice chỉ trên trục cho phép, giữ góc/viền, icon/label ngoài vùng giãn:**
    - `game-ui-kit/references/reuse.md:57-63`
    - `game-ui-kit/references/mockup.md:94`
    - `game-ui-kit/references/prompts.md:33`, `:59`, `:86`
    - `game-ui-kit/references/export.md:47`
    - `game-ui-kit/references/photoshop.md:51`
    - `game-ui-kit/references/design-decisions.md:17`, `:19`
    - `game-ui-kit/references/sprite-quality.md:57`
20. **Popup: chỉ sinh foreground trong suốt, giữ parent duyệt, dim deterministic:**
    - `game-ui-kit/references/mockup.md:3`
    - `game-ui-kit/references/prompts.md:21`, `:40`, `:44`
    - `game-ui-kit/references/backgrounds.md:37`
    - `game-ui-kit/references/reuse.md:47-53`
    - `game-ui-kit/references/sprite-quality.md:3`
    - `game-ui-kit/references/design-decisions.md:19`
21. **Export tái dùng master sprite không đổi; chỉ `$mockup` được sinh lại theo reference:**
    - `game-ui-kit/references/export.md:36`
    - `game-ui-kit/references/reuse.md:3`
    - `game-ui-kit/references/sprite-quality.md:3`
22. **Typography (text vs PNG lettering, shadow không phải stroke, căn theo face chính):**
    - `game-ui-kit/references/fonts.md` (cả file)
    - `game-ui-kit/references/photoshop.md:32`, `:36`
    - `game-ui-kit/references/mockup.md:46`, `:83`, `:113`
    - `game-ui-kit/references/prompts.md:61`
    - `game-ui-kit/references/export.md:45`
23. **Nút normal dùng cho press, script sinh disabled:**
    - `game-ui-kit/references/mockup.md:122`
    - `game-ui-kit/references/prompts.md:87`
    - `game-ui-kit/references/photoshop.md:52`
    - `game-ui-kit/references/ui_kit_standard.md:41`
24. **Icon một hướng upright, flip/xoay cho biến thể:**
    - `game-ui-kit/references/photoshop.md:52`
    - `game-ui-kit/references/prompts.md:89`
    - `game-ui-kit/references/ui_kit_standard.md:23`
25. **Trim sát + canvas bội số 4:**
    - `game-ui-kit/references/photoshop.md:49`
    - `game-ui-kit/references/ui_kit_standard.md:25`
    - `game-ui-kit/references/backgrounds.md:29` (master)
26. **"PASS số học/hình học không đủ, phải review trực quan":**
    - `game-ui-kit/references/backgrounds.md:102`
    - `game-ui-kit/references/mockup.md:102`, `:117`
    - `game-ui-kit/references/reuse.md:67`
    - `game-ui-kit/references/sprite-quality.md:53`, `:59`
    - `game-ui-kit/references/fonts.md:52`
    - `game-ui-kit/references/export.md:94`
27. **Effect calibration (độ đậm, mềm, spread của shadow/glow khớp demo; default chỉ là khởi điểm):**
    - `game-ui-kit/references/sprite-quality.md:37-43`
    - `game-ui-kit/references/recipes.md:5`
    - `game-ui-kit/references/photoshop.md:5`
    - `game-ui-kit/references/export.md:38`
    - `game-ui-kit/references/fonts.md:34`
28. **Source game project read-only, export/duyệt không cấp quyền sửa Unity/Git:**
    - `game-ui-kit/references/prototype.md:9-13`, `:91`
    - `game-ui-kit/references/export.md:7`
    - `game-ui-kit/references/design-decisions.md:3`
    - `game-ui-kit/references/mockup.md:3`
    - `game-ui-kit/references/backgrounds.md:110`
29. **Phân vai nguồn (prototype = chức năng; anchor = visual; wireframe chỉ khóa phần đã duyệt):**
    - `game-ui-kit/references/prompts.md:21`
    - `game-ui-kit/references/prototype.md:80`, `:85`
    - `game-ui-kit/references/mockup.md:3`
    - `game-ui-kit/references/design-decisions.md:3`
    - `game-ui-kit/references/reuse.md:23-27`
30. **Danh sách game type/art style/màn** xuất hiện song song ở hai nơi:
    - `game-ui-kit/references/catalog.md`
    - `game-ui-kit/references/form_suggestions.json`
