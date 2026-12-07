# Kế hoạch: test và sửa xuất PSD (v2) — 06/12/2026

## Hiện trạng

- **Bản v1** (`game-ui-kit/`) có dựng PSD trong Photoshop. Các loại layer đã được dạy trong `references/photoshop.md`:
  - shape layer + layer effect cho UI khung (nút, popup, panel, khung, thanh);
  - Smart Object nhúng cho icon, art, chữ trang trí, nền cảnh;
  - live text cho chữ thường;
  - ảnh clip vào shape cho khung avatar.
- **Mã dựng của v1** nằm ở các chỗ sau:
  - `uikit.py` 2542–2997: `psd_ops` và `PSD_JSX` khoảng 375 dòng ExtendScript. Hàm `drawShape`, `drawPath` vẽ shape/vector, `setEffects` gắn effect, `drawSmart` đặt Smart Object, `drawText` tạo chữ, `layer.grouped` để clip.
  - `photoshop.py`: tìm bản Photoshop và chạy script.
  - `psd_recipe.py`: recipe shape, `render_recipe`, `to_photoshop`.
- **Bản v2** đã chuyển 6 cổng `psd.*` và 3 cổng `delivery.*` sang, có test hồi quy (`tests/regression/cases/psd.json`, khoảng 100 ca). **Chưa có bộ dựng**: `psd_build / psd_qa / psd_review` đang bị bỏ qua (`export/flow.py:575`). Form chọn PSD thì dừng ngay từ đầu.
- **Máy có Photoshop** 2021, 2025, 2026, 2027; psd-tools 1.27 đã có trong venv.

## Lỗi PSD đã ghi nhận ở v1 (phải sửa khi chuyển sang)

| Mã | Lỗi | Nguồn |
|---|---|---|
| SX-118 | Không có recipe thì mặc định **vector trace** sprite (ra hàng trăm path dải màu) | `inventory/2-san-xuat.md:199` |
| SX-121 | Font không có thì **lặng lẽ dùng Arial**; font thiếu chỉ được ghi lại | `:202`, `:287` |
| SX-117 | Lớp ảnh đục nằm **đè lên shape**: đổi màu fill không thấy gì | `:198`, D139/D141 |
| SX-119 / SX-079 | Smart Object **bị phóng to** từ crop nhỏ; không kiểm cỡ so với master | `:200`, `:140` |
| SX-120 | **Ảnh clip vào shape** chưa làm | `:201` |
| SX-131 | Fidelity đo **cả màn** (0,966) thay vì vùng UI (0,879) | `:217` |
| SX-126/127/143 | Tin cờ tự khai (`fidelity_verified`, `verified`); `--no-run` vẫn báo đạt; report bị ghi đè cả file | `:207`, `:208`, `:234` |
| Review cổng 1 | `material_over_shape` báo sai trên file đúng (S2); `effects_baked` trượt 4/10 file AS98 (S4); `truncated_by_mask` đạt khi thiếu `instance_groups` | `reviews/2026-12-04-gates-review-1.md:42,52,58` |
| Review cổng 2 | Target không gắn với demo đã duyệt (B1); kiểm render cả màn, thiếu composite thì bỏ qua (B3); `window_requires_no_fx` khai hai nơi khác nhau (N7) | `reviews/2026-12-04-gates-review-2.md:16,30,73` |

## Các bước (mỗi bước kết thúc bằng test chạy được)

**P0. Đo nền (S, không sửa gì)**
- Chạy test hồi quy `psd.*` / `delivery.*` trên các PSD thật ngoài repo (AS98 `guns__v2.psd`, `guns_trial`) để biết ca nào đang bị bỏ qua vì thiếu file.
- Chạy thử `PSD_JSX` của v1 trên Photoshop 2027 với một màn nhỏ, xác nhận script còn chạy được.
- Kết quả: danh sách ca đạt / trượt / bỏ qua. Thêm marker pytest `photoshop`: tự bỏ qua khi máy không có Photoshop.

**P1. Ops không cần Photoshop (M)**
- `psd/ops.py`: đọc layout + plan + manifest + recipe + brief, xuất `ops.json`. Mỗi component đi đúng một đường:
  - `construction: shape` có recipe → shape + effect, 9-slice dùng `nine_mapper`;
  - icon / art / chữ trang trí / nền → Smart Object nhúng **bản gốc độ phân giải cao** (`components/masters/`, cắt mép thừa và làm sạch như sprite). Bị phóng to thì chỉ ghi lại, không chặn (N5);
  - không có recipe → Smart Object kèm ghi "chưa native" (K9). **Không bao giờ vector trace** (SX-118);
  - chữ thường → live text. Font lấy từ `fonts/` của kit. Kit không có font thì **script tự chọn font gần nhất trong máy, không hỏi bạn** (bạn quyết 06/12):
    - so từng chữ cái trên demo với font vẽ thử, theo diện tích, viền và tỉ lệ;
    - một font chung cho cả màn; dòng nào khớp hơn hẳn với font khác mới dùng font riêng;
    - font bản Trial/Demo bị trừ điểm;
    - lựa chọn được ghi vào `font_substituted` trong báo cáo; không bao giờ rơi mù về Arial (SX-121).

    Thử trên AS94 Pause: cả màn dùng Barlow Black, riêng HAPTICS dùng Panton Narrow Black. Bản cũ chấm theo diện tích cả từ đã chọn Arial Black, sai dáng chữ.
  - chữ trang trí có hiệu ứng khó dựng bằng layer effect → vai `lettering` trong plan → Smart Object ảnh;
  - ảnh trong khung → Smart Object clip vào shape (SX-120);
  - mới: `front` → bản sao đặt trên lớp `over` kèm layer mask theo polygon;
  - vùng giữ chỗ quảng cáo → không dựng.
- Test đơn vị cho từng đường, chạy không cần Photoshop.

**P2. Recipe shape (M)**
- Chuyển `psd_recipe.py` gần như nguyên vẹn.
- Thêm lệnh `psd recipe draft | check | add`. `check` dựng xấp xỉ bằng numpy rồi đo M1 so với sprite (rẻ, không cần Photoshop). Chỉ recipe qua `check` mới được `add`.
- Đo **độ phủ recipe** trên AS94 Pause: bao nhiêu component UI khung dựng được bằng shape mà vẫn đạt.

**P3. Dựng và render trong Photoshop (L, cần Photoshop)**
- Chuyển `photoshop.py`. Chỉ sửa `PSUserConfig.txt` khi có bản ghi đồng ý cho đúng bản Photoshop đó (S6, Đ5).
- `jsx/build.jsx` lấy từ `PSD_JSX`, bỏ nhánh vector, đặt tên nhóm theo id component, lưu với Maximize Compatibility.
- `jsx/render.jsx`: mở chỉ để đọc, xuất PNG, kiểm sha của PSD không đổi.
- Đọc `tree.json` bằng psd-tools, chạy 5 cổng tĩnh, rồi viết cổng mới `psd.render_matches_layers` (sửa B3: thiếu composite thì chặn, không bỏ qua).
- Sửa lỗi cổng S2, S4, `truncated_by_mask`, N7 bằng chính file thật của P0.

**P4. Thử sửa, bằng chứng, QA (L, cần Photoshop)**
- `jsx/trial.jsx` lấy từ `make_trial_kit.jsx` (đã chạy thật trên Photoshop 2027), thêm `gradient_fill`.
- Sổ `evidence.jsonl` có chữ ký. Cổng mới `delivery.evidence_provenance`: chặn PSD bị sửa sau khi dựng.
- `psd_report.json` ghi theo từng layout, không ghi đè cả file, không có cờ tự khai (SX-126/127).
- Fidelity đo **từng component** trên render của Photoshop (SX-131). Ngưỡng M1: chặn khi < 0,80, đưa bạn xem khi < 0,95.
- Mỗi PSD có ít nhất 1 lần thử đổi fill và 1 lần thử đổi chữ (M6). PSD không có chữ thì miễn và ghi rõ (Đ3).

**P5. Nối vào luồng `$export2` và đóng gói (M)**
- Thay `_skip_psd` bằng các bước thật.
- Form: chọn Photoshop, ô đồng ý tắt cảnh báo script, nền `image` / `redraw`.
- Trang duyệt PSD: cặp demo và render cho các component cần người xem.
- Đóng gói vào `delivery/PSD/<layout>.psd`; `components.psd` một artboard cho mỗi sprite.
- Test đầu-cuối có Photoshop trên kit mẫu nhỏ.

**P6. Chạy thật (Codex)**
- `$export2` cho AS94 Pause với `screen_psd`. Bạn duyệt trang PSD.
- Mở file trong Photoshop: shape sửa được, effect còn sống, chữ sửa được, Smart Object đủ độ phân giải, mask của khăn đúng.

## Kết quả P0 (06/12)

**Test hồi quy:** 667/667 ca đạt, 0 ca bỏ qua. Mọi PSD thật bên ngoài repo đều có trên máy: 20 file do v1 xuất, các file thử sửa, các file thử tấn công, và `D:/HONGLANH/AS94/Pause-screen.psd` do người dựng.

**Chạy thử `PSD_JSX` của v1 trên Photoshop 2027:** chạy được (`ok: true`). Thao tác viết tay gồm:
- popup là shape bo góc có stroke, bevel và đổ bóng;
- title là shape gradient có chữ;
- khăn là Smart Object;
- icon Home là Smart Object clip vào một shape tròn.

Script, PSD và ảnh render nằm ở thư mục tạm `p0_out/`. Đọc lại bằng psd-tools:

| Cần có | Kết quả |
|---|---|
| shape native + layer effect | đạt (3 live shape; `DropShadow`, `Stroke`, `BevelEmboss` đều bật) |
| shape có gradient fill | đạt |
| Smart Object giữ ảnh gốc | đạt (`art_cloth.png` nhúng nguyên file) |
| chữ là type layer | đạt, nhưng **font thiếu thì thành `ArialMT`**, chỉ ghi vào `missing_fonts` (SX-121 còn nguyên) |
| ảnh clip vào shape | **không đạt**: `icon_home` có `clip=False`, vì `drawSmart` không đọc `op.clip` (SX-120 còn nguyên) |

**5 cổng tĩnh `psd.*`:**

| File | hidden_text | material_over_shape | effects_baked | smart_object_crop_only | truncated_by_mask |
|---|---|---|---|---|---|
| Chạy thử v1 (trên) | đạt | đạt | đạt | đạt | đạt |
| Pause-screen (người dựng) | đạt | đạt | đạt | đạt | đạt |
| `pause__production_v1.psd` (v1 xuất cho AS94) | đạt | **trượt** `RASTER_OVER_SHAPE` | **trượt** `EFFECTS_HIDDEN_BY_RASTER`, `EFFECTS_RATIO_LOW` | **trượt** `SO_OPAQUE_RECT_CROP` | đạt |

**`Pause-screen.psd` chỉ là mẫu về cấu trúc layer, không phải mẫu về art** (bạn chỉ ra 06/12; hình trong `rebuild/reviews/2026-12-06-psd-p0/`):
- Đúng và nên làm theo:
  - khung, thanh, toggle là shape + effect native;
  - bề mặt nút là PSB có shape bên trong;
  - chữ là type layer;
  - tấm title có **layer mask** khoét chỗ để mép khăn nằm trước. Đây đúng là cách bạn yêu cầu cho khăn.
- Chưa đúng, không được bắt chước:
  1. **Bốn món art** (bình xịt, bọt biển, bàn chải, khăn) bị gộp thành **một** Smart Object, lại đặt tên là `Microfiber_cloth`. Đúng ra mỗi món là một Smart Object riêng, như plan đã tách `art_spray`, `art_sponge`, `art_brush`, `art_cloth`.
  2. **Art bị cắt thẳng theo mép trên của title**, ở y ≈ 1031–1038: đáy bình xịt và bọt biển bị xén. Dưới vết cắt còn dính **một dải màu kem của title** (`pause-screen-art-bi-cat-thang.png`). Tức là art được cắt ra từ demo chứ không dựng lại nguyên vật. Đây là lỗi "vật bị che phải nguyên vẹn" và "cắt không sạch", là lỗi chặn.
  3. Còn sót layer rác: group `Cleaning props` rỗng và ẩn, `Layer 1` là pixel rỗng clip vào title.
- **5 cổng tĩnh hiện tại không bắt được lỗi nào trong ba lỗi trên.** Cần thêm cổng `psd.art_not_whole`: chạy các phép đo cắt sạch của sprite (mép cắt thẳng, dải màu của lớp che, vật nguyên vẹn) trên nội dung của từng Smart Object art, và đối chiếu với plan để bắt việc một Smart Object chứa nhiều component. Ca test hồi quy cho file này sẽ thêm `expect: fail` với cổng mới; các ca cũ về cấu trúc vẫn để `pass`.

**Kết luận:**
- Các cổng phân biệt đúng file người dựng với file v1 cũ.
- Hai lỗi Arial và clip **lọt qua mọi cổng**. Cần thêm hai cổng: `psd.font_fallback` (type layer dùng font không có trong kit hoặc ArialMT khi kit có font) và `psd.window_not_clipped` (Smart Object nằm trong shape khung mà không clip). Việc này đưa vào P1/P3.
- Đã thêm marker pytest `photoshop`: chỉ chạy khi đặt `GUIKIT_PHOTOSHOP`.

## Kết quả P2 (06/12)

- `gui/psd/recipe.py`: `psd_recipe.py` của v1 chuyển sang gần như nguyên vẹn (định dạng recipe, bộ vẽ xấp xỉ, `auto_recipe`, `to_photoshop`). Thêm phần của v2:
  - recipe nằm ở `recipes/<component>.json`;
  - `nine_mapper` ánh xạ 9-slice giống `sprite/nineslice.render`;
  - `check` đo recipe so với sprite bằng đúng `scores` / `judge` của M1, trên nền sáng và nền tối;
  - recipe gắn sha của sprite: sprite đổi thì recipe mất hiệu lực.
- Lệnh `gui.py psd recipe draft | check | add`:
  - `check` ghi ảnh `drafts/recipes/<c>.check.png` (sprite | recipe | chỗ khác) để model nhìn;
  - `add` từ chối recipe bị `block` (`RECIPE_BLOCKED`);
  - icon và art không có recipe (`RECIPE_NOT_FOR_ROLE`).
- `ops` dựng component có recipe bằng shape + effect, theo đúng ô và 9-slice của từng chỗ đặt.
- **Độ phủ của bản nháp tự động trên AS94 Pause:** 5/9 đạt mức review (panel_title, slider_track, slider_fill, toggle_track, btn_home; SSIM 0,86–0,92). 4/9 bị block:
  - btn_resume, btn_close: thiếu bevel và gờ đáy;
  - panel_popup: thiếu lớp kem và chỗ lõm;
  - divider: quá mảnh.

  Hình có nhãn: `rebuild/reviews/2026-12-06-psd-p2/ban-nhap-recipe-tu-dong.png`. Bản nháp chỉ là điểm bắt đầu; Codex viết thêm lớp rồi `check` lại. Cái gì sau vài lần vẫn không đạt thì để là Smart Object "chưa native" (K9).

## Kết quả P3 phần 1: dựng thật trong Photoshop (06/12)

- `gui/psd/photoshop.py`: chuyển từ v1. Cảnh báo script chỉ được **đọc**; muốn sửa `PSUserConfig.txt` thì phải có đồng ý cho đúng bản Photoshop đó (S6). Chưa đồng ý thì dừng với `PHOTOSHOP_SCRIPT_CONSENT_NEEDED` và không ghi gì.
- `gui/psd/jsx/build.jsx`: `PSD_JSX` của v1, có ba sửa:
  - font thiếu thì **dừng với `FONT_NOT_INSTALLED`**, không còn ArialMT (SX-121);
  - Smart Object **clip vào shape** (SX-120);
  - **layer mask theo đa giác** cho `front`.
- `gui/psd/jsx/fonts.jsx`: hỏi Photoshop danh sách font nó thật sự có. Phát hiện quan trọng: bản Photoshop đang mở chỉ thấy **365 font**, không có Barlow hay Panton dù máy có. Bộ chọn font giờ chỉ chọn trong danh sách của Photoshop.
- `gui/psd/build.py`:
  - chạy theo thứ tự: ops → ghi ảnh nhúng → Photoshop lưu `.partial.psd` → chỉ đổi tên khi script báo ok;
  - đọc lại cây layer bằng psd-tools rồi chạy 5 cổng tĩnh;
  - cung cấp `instance_groups` cho `psd.truncated_by_mask` (mỗi component một họ).
- **AS94 Pause dựng thật trong 41 giây:**
  - đạt cả 5 cổng tĩnh;
  - 4 chữ là live text (Tahoma Bold, font gần nhất trong số Photoshop có);
  - lớp "art_cloth | phần trước panel_title" có layer mask đúng;
  - render gần như trùng demo (`rebuild/reviews/2026-12-06-psd-p3/psd-vs-demo.png`).
- **Chưa làm** (P3 phần 2):
  - cổng `psd.render_matches_layers`;
  - các cổng mới `psd.art_not_whole`, `psd.font_fallback`, `psd.window_not_clipped`;
  - sửa các cổng báo sai S2, S4 và N7.

## Kết quả P3 phần 2: cổng trên PSD thật (06/12)

- Ba cổng mới trong `gates/psd_facts.py`. Bộ dựng cung cấp dữ liệu (`fact`), thiếu dữ liệu thì chặn, không có ngưỡng số mới:
  - `psd.art_source`: mỗi Smart Object art/icon phải đúng là ảnh gốc đã duyệt của **một** component, so theo pixel. Art bị gộp, bị cắt hay bị thay sau khi dựng đều không khớp.
    - Đã thử đoán vết cắt từ hình của chính Smart Object (đoạn viền thẳng; viền trùng lớp phía trên). Cả hai đều không tách được vết cắt của file Pause-screen khỏi vật vẽ nguyên, và báo nhầm icon có nét thẳng. Vì vậy cổng dựa vào nguồn gốc ảnh.
    - Việc cắt sai vẫn bị chặn sớm hơn, ở sprite (`OCCLUDER_BAKED_IN`, `sprite.layer_whole`).
  - `psd.font_fallback`: chữ phải dùng đúng font đã chọn, đọc theo style run của từng ký tự; ArialMT không ai chọn sẽ bị chặn.
  - `psd.window_not_clipped`: ảnh trong khung phải clip vào shape.
- Ca test hồi quy `cases/psd_facts.json` (9 ca), dùng PSD Pause dựng thật lưu ở `fixtures-v2/as94_pause_v2_build`:
  - mỗi cổng có ca đạt và ca bị chặn;
  - ca PSDF-004: Smart Object `Microfiber_cloth` của file đồng nghiệp (4 món gộp, cắt phẳng) bị chặn khi so với khăn đã duyệt.
- AS94 Pause dựng lại: **đạt cả 8 cổng**.
- S2, S4, N7: đã được sửa ở các lát trước, kiểm lại 06/12 trên đúng các file của review:
  - Album-screen đạt `material_over_shape`;
  - 6 file AS98 đạt `effects_baked` (tỉ lệ 0,40–0,77);
  - `window_requires_no_fx` là True ở mọi chỗ.
- Cổng `psd.render_matches_layers` chuyển sang P4, vì nó cần Photoshop render lại file đã lưu (`render.jsx`).

## Kết quả P4: render, thử sửa, bằng chứng, QA (06/12)

- **Bạn quyết 06/12:** PSD được đo so với **màn ghép đã duyệt ở trang sprite**, không phải demo gốc. Cổng nhận đúng bản ghi duyệt cả màn (`sprite_review`, subject là layout), không nhận ảnh cắt từng component.
- `gui/psd/jsx/trial.jsx` (lấy từ `make_trial_kit.jsx`) và `gui/psd/qa.py`:
  - Photoshop mở **bản sao** để render và để thử đổi fill / đổi chữ;
  - đối tượng thử chọn từ chính file;
  - `psd_report.json` ghi theo layout;
  - `delivery.quality_gate` đo lại mọi thứ, với PSD được gắn vào chỗ giao.
- `gui/runner/evidence.py`: sổ `export/evidence.jsonl`, mỗi lần chạy Photoshop (dựng, render, thử) là một dòng có chữ ký, nối chuỗi, có head chống cắt bớt.
- **Đ3** cài vào cổng: loại thử nào PSD không có đối tượng thì được miễn. Cổng tự đọc điều này từ file (`waived_trial_kinds`).
- **Sửa cổng, theo luật đã có của bước ghép sprite và quyết định font 06/12:**
  - nét thẳng của chữ live không bị coi là vết cắt (`CE.outside_live_text`);
  - component được đo trên vùng trừ khung các type layer (`live_text_masks`);
  - component chủ yếu là chữ chỉ bị chặn khi OCR đọc sai nội dung; pixel khác do font chỉ đưa lên "cần xem".
  - Báo cáo mẫu `synthetic_kit` đổi một số đo cho khớp cách đo mới ("Weapon Preview" 0,9628 → 0,9914); kỳ vọng các ca giữ nguyên.
- `psd.render_matches_layers`: đã có sẵn trong `delivery.quality_gate` (B3, `RENDER_NOT_OF_PSD`), không cần cổng riêng.
- **AS94 Pause** (có 5 recipe shape): dựng 43 giây, QA 38 giây, **đạt**:
  - 2 lần thử hợp lệ (fill `toggle_track/surface/fill_pill`, chữ `btn_resume.label`);
  - 16 component đạt, 11 cần xem, 0 bị chặn.
- Ghi nhận ở kit test nhỏ: sprite nhiễu cỡ rất nhỏ phóng theo tỉ lệ lẻ thì render lại lệch composite lưu trong file (SSIM 0,974 < 0,98). PSD thật không bị. Theo dõi tiếp khi chạy thật ở P6.

## Kết quả P5: PSD trong luồng `$export2` (06/12)

- **Form:** bật lựa chọn "PSD từng màn" (`screen_psd`). Bỏ nó khỏi `NOT_YET` trong `ask/forms.py`; PSD component và ZIP vẫn ẩn. Form đã có sẵn ô chọn Photoshop, ô đồng ý tắt cảnh báo script và lựa chọn nền.
- `export/psd_stages.py` thay `_skip_psd`. Form không có `screen_psd` thì cả ba bước vẫn bỏ qua như cũ.
  - **`psd_build`:** action `run` (`export psd-build`) kèm `recipes_missing` và các lệnh `psd recipe`. Viết recipe không bắt buộc; tối đa 3 lần `check`, không đạt thì để Smart Object "chưa native".
  - **`psd_qa`:** `export psd-qa` ghi `export/psd_qa.json` (do script ghi). Có component bị chặn thì `fix`: sửa hoặc bỏ recipe, rồi `rebuild`.
  - **`psd_review`:** trang "Duyệt PSD" (màn ghép đã duyệt | PSD render, cộng từng component cần xem). Không có gì cần xem thì bỏ qua và ghi lý do. Người dùng từ chối thì `fix` theo ghi chú.
- **Đóng gói:** PSD đã QA vào `delivery/PSD/<layout>.psd` (loại `psd`). Cổng giao hàng nhận `instance_groups` của PSD; bản ghi `psd_review` là một bước duyệt mà bản giao cần có.
- **Tài liệu:** `references/psd.md` dạy Codex cách chọn loại layer, cách viết recipe và bảng mã lỗi; SKILL.md có liên kết tới nó.
- **Lỗi thật tìm ra khi chạy đầu-cuối:**
  - đồng ý Photoshop (per install, Đ5) bị coi là "thuộc lượt khác" (`flow.state_consistent`);
  - form lưu phiên bản Photoshop dạng năm, nên giờ đọc lại thông tin từ chính `Photoshop.exe`;
  - màn nền phẳng cho PSD có canvas trong suốt, ảnh render hiện màu rác ở pixel trong suốt và trông như "vết cắt vuông". Đây chính là lỗi "render lệch" ở P4. Giờ PSD có layer nền màu đặc;
  - Đ3: layer nền không được tính là đối tượng thử fill; khi miễn hết mọi loại thì không đòi số lần thử tối thiểu;
  - target là màn ghép đã duyệt được phép trùng gần như tuyệt đối với PSD;
  - lựa chọn nền đọc được từ `brief.psd.background`.
- **Test đầu-cuối có Photoshop:** form → sprite → ghép → duyệt sprite → dựng PSD → QA → trang duyệt PSD → đóng gói. Bản giao có PSD và qua mọi cổng.

## Chạy thật màn Shop: bar_category dừng K8 vì lỗi skill (07/12)

Ảnh minh họa: `rebuild/reviews/2026-12-07-bar-category/` (`bar-category-vi-sao-dung-k8.png`, `panel-popup-truoc-sau.png`).

- **Resize gây vệt màu giả ở viền mờ:** LANCZOS "rung" ở mép trong suốt, nên một viền nhạt trên nền cyan hóa thành (188,255,230) ở alpha 41. Cổng `KEY_SPILL` chặn 232 pixel trong khi ảnh sạch. Sửa: màu của pixel trong suốt một phần lấy từ BILINEAR (nhân không âm), trọng số theo độ trong suốt. Sau sửa: 0 pixel.
  - **Bạn quyết 07/12:** test hồi quy AS94 Pause đổi `panel_popup` từ "sprite cố định" sang "9-slice theo `y`", vì thân phẳng giờ co hết.
- **Chọn màu key:** `KEY_SPILL` không còn cấm hẳn màu key; chỉ bỏ nó khi có key khác xa màu art ít nhất bằng nó. `KEY_CONFLICT` vẫn cấm hẳn. Thanh tím trước đó bị đổi từ cyan sang magenta.
- **`COMPOSITE_SPRITE` (bạn quyết 07/12):** họ màu có trên demo của chính component (đã xóa các lớp nằm trên) là màu của nó. Builder đo (`export/sprites.own_hues`) và đưa cho cổng (`reference_hue_bins`). Rủi ro đã nói: một món nằm trên cùng màu, nếu bị vẽ dính vào, thì cổng màu không bắt; bạn vẫn thấy ở trang duyệt sprite.
- **Bạn cho mở lại `bar_category`** (K8, 3 lượt do lỗi skill), lời của bạn: "Cho mở lại".
- **Cổng 9-slice** chỉ đọc mockup của các layout trong lượt đang chạy (mockup `pause__v1` cũ trong cùng kit làm chặn nhầm `NINESLICE_USED_UNAPPROVED`).

## Chạy thật màn Shop: bước ghép chặn 5 component vì lỗi skill (07/12)

Ảnh: `rebuild/reviews/2026-12-07-bar-category/shop-ghep-bi-chan.png`. Bạn chọn sửa cả ba lỗi:

- **Khai vùng mask cho clip:** plan có mục `masks` [{layout, name, box}]. Placement có `clip` phải gọi tên một mask của layout đó (`CLIP_MASK_UNDECLARED`); box vượt mép màn thì mép màn là mask. Màn ghép, nhãn chữ của item và PSD (mask trên group) chỉ giữ phần trong mask. Cổng so demo chỉ đo phần nhìn thấy. Plan đã duyệt mà thiếu mask thì bước ghép dừng với yêu cầu sửa plan (không tốn ảnh hay lượt thử), và bạn duyệt lại kế hoạch.
- **Font gần demo khi ghép:** chữ không có font trong kit được vẽ bằng font cài sẵn giống demo nhất, cùng bộ chọn với PSD (`psd/fonts.choose`), thay cho Arial thường. Màn Shop mất khoảng 35 giây vì máy có 527 font.
- **Hình vẽ lại → đưa bạn xem:** một cạnh thẳng (`CUT_EDGE`) chỉ chặn khi có một sprite, như đã vẽ lên màn, có cạnh vuông bị cắt (đục, đủ hai góc) nằm trên đó. Nếu không có, đó là nét vẽ (bậc pixel art); vùng nào mà mọi sprite bên dưới đều được gen lại thì đưa bạn xem (`CUT_EDGE_UNCONFIRMED`). Đo lại trên màn Shop: không còn cạnh nào bị chặn, và mảnh cắt vuông thật vẫn chặn (có test).
- **Bạn cho mở lại** `card_product` (dừng K8) và miễn các lượt hỏng ở bước ghép của `background_world`, `header_catalog`, `tab_category`, `button_purchase`, với lời của bạn: "Cho mở lại". Các component này được ghép lại bằng master đang có, không gen ảnh mới (`export regen --evidence` giờ nhận cả component bị chặn ở bước ghép).

## Cần bạn quyết trước khi làm

1. **Phạm vi đợt đầu**: chỉ `screen_psd`, hay làm luôn `components_psd` (mỗi sprite một artboard)?
2. **Bản Photoshop dùng để test**: 2027 (bản duy nhất từng chạy thật), hay test thêm 2025/2026?
3. **Ngưỡng của cổng PSD** đang tự đặt, chưa chốt: `effects_baked` 0,3 / 0,1, `surface_min_canvas_ratio` 0,005 (`reviews-2:91-94`). Tôi sẽ đưa ví dụ thật có nhãn ở P0/P3 để bạn chốt.

## Vai trò

Như rebuild: Claude dựng và sửa skill; Codex chạy skill ở P6. Lỗi test hay agent gặp trong lúc làm thì tự sửa rồi báo.
