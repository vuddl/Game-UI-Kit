# Rà soát độc lập các gate — lần 2 (HEAD 6f1b6ca)

Script tấn công và khảo sát nằm ở `C:\Users\lanhl\AppData\Local\Temp\claude\s\486906692761\scratchpad\review2\`:
- `attack.py`, `attack2.py`, `attack3.py`, `attack_sprite.py`: tấn công gate delivery.
- `repro.py`: tái hiện phép thử lần 1.
- `fuzz.py`: gọi gate với input/params hỏng.
- `psd_survey2.txt`, `sprite_survey2.txt`, `sprite_flagged2.json`: khảo sát dữ liệu ngoài ca.
- `dumpA.json`, `dumpB.json`: kết quả mọi ca chạy hai lần; 158/158 ca giống hệt.

Ký hiệu: [XM] đã chạy và xác minh, [ĐỌC] đọc code.

Đã sửa thật: C1, S2, S3, S4, S6, S7, S8, S9, S10, Nhỏ 2–5. Sửa một phần: C2, C3, S1, S5, Nhỏ 1, Nhỏ 6. Chưa sửa: Nhỏ 7 (OCR khoảng 1,1 s/sprite/gate).

## CHẶN — gate delivery vẫn lọt bằng chứng giả

**B1. Target không bị ràng với demo đã duyệt; target trùng render vẫn đạt** [XM]. `_psd_delivery.py:228` có tính `target_identical_to_render` nhưng không dùng. A0: fixture `synthetic_kit` có target và render cùng sha, PASS. A1: lưu lại render với sha khác làm target, PASS (mọi component SSIM 1.0).
- Sửa: sha của target phải bằng sha ảnh chốt trong bản ghi duyệt của màn (dữ liệu mà `data.approval_record` đọc). Target trùng hoặc gần trùng render là lỗi.

**B2. Ảnh after của trial vẽ tay được; bbox chọn vùng không liên quan được** [XM].
- A2: hộp đỏ, hộp đen có chữ "FAKE" vẽ bằng PIL; trial valid (ΔE 50 và 42, OCR "FAKE"), PASS.
- A3: `component="background"` (shape phủ cả canvas), bbox là góc trống, PASS với overlap 1.0.
- Nguyên nhân [ĐỌC]: `_component_bbox` (`_psd_delivery.py:274`) nhận bất kỳ layer nào và gộp bbox của các layer trùng tên. Không kiểm phần ngoài bbox của after có giữ nguyên; không kiểm after có phải render từ PSD.
- Fixture pass cũng dựng after bằng PIL (`make_synthetic_kit.py`).
- Sửa:
  - Trial phải kèm PSD sau khi sửa (có sha). Dùng psd-tools so cây layer: chỉ layer được nêu là đổi thuộc tính.
  - After phải khớp composite lưu trong PSD sau sửa.
  - Ngoài bbox component, after phải trùng before.
  - Component phải là shape/type layer có bbox riêng, nhỏ hơn khoảng 0.5 canvas.

**B3. Render chỉ so với composite trong PSD ở mức toàn màn (SSIM ≥ 0.98), che được một component sai** [XM].
- A10: thay nửa dưới Card_09 bằng nửa dưới Card_01. Toàn màn 0.9887 nên lọt, trong khi Card_09 thật chỉ 0.732 (< 0.80). PASS.
- A8: thay cả card cho 0.9768, bị bắt nhưng sát ngưỡng.
- PSD không lưu composite (`has_preview()` False) thì bỏ qua phép kiểm [ĐỌC, dòng 238].
- Sửa: đo fidelity trực tiếp trên composite lưu trong PSD (đã ràng hash). Nếu vẫn giữ render ngoài thì so từng component với ngưỡng cao. PSD không có preview thì fail-closed.

**B4. Giao `ui_kit` chấp nhận cờ tự khai `visual_reviewed: true`** [XM, `attack_sprite.py`]. Một PNG lỗi (chưa cắt sát, 77×101, có đốm alpha) kèm report chỉ ghi `pixel_sha256` và `visual_reviewed: true`: `qa_evidence`/`quality_gate` PASS, trong khi gọi trực tiếp `trim_margin`/`canvas_multiple_of_4`/`alpha_specks` đều FAIL. `visual_reviewed` không nằm trong `SELF_DECLARED` (`_psd_evidence.py:19`).
- Sửa: gate delivery tự chạy các gate sprite trên từng PNG giao. Duyệt bằng mắt phải có bằng chứng ràng (sha ảnh xem trước, thời điểm), không phải một boolean.

**B5. Giao "không có gì" thì đạt** [XM].
- A7: `formats=["screen_psd"]`, `psd_report={"_source":{}}`, không có file giao → cả hai gate PASS.
- A6: `formats=["ui_kit"]`, PSD vẫn gắn trong `export/delivery`, `sprite_quality_report={"elements":{}}` → PASS, PSD không được kiểm.
- A5: `delivery_report.files` chỉ liệt kê guns__v2 trong khi `shop__v1.psd` cũng nằm trong `export/delivery` → PASS, shop không được kiểm (bỏ `delivery_report` thì shop bị bắt).
- Sửa:
  - Format PSD mà 0 layout là lỗi.
  - File thực trong `export/delivery` là nguồn sự thật; file không có trong danh sách là lỗi.
  - Có PSD/PNG giao mà format không khai là lỗi.

## NÊN SỬA

**N1. Hai gate khác vẫn tin số tự ghi.**
- `psd.fidelity_component` chế độ JSON: `{"album":{"fidelity":{"components":{"anything":0.99}}}}` → PASS [XM].
- `data.export_quality_report` trên kit giả của lần 1 (component "anything" 0.99) → PASS, trong khi delivery FAIL [XM].
- Ca đạt DAT-028 lấy chính các số "regions" của AS39 (mà DAT-007 coi là không phải QA), đổi tên khối thành `components`, và đạt.
- Sửa: JSON đơn lẻ không bao giờ PASS. `data.export_quality_report` hoặc gọi `assess_psd`, hoặc đổi tên và mô tả rõ là chỉ kiểm sổ sách.

**N2. OCR vẫn báo nhầm** [XM, đã xem ảnh]: `weapon_07` "111" (khe tản nhiệt), `Special/magnet.png` "77", `bg_main_menu` AS39 "9" ×4 (con sâu trong pattern).
- Áp `require_all_backgrounds=True` cho kết quả nhiều ký tự (`sprite.py:598`) thì "111"/"77" biến mất; chưa kiểm ca dương tính thật.
- "9" lọt vì một chữ số ≥0.85 trên hai nền; có thể nâng ngưỡng hoặc bỏ chữ số đơn ở role background/decor.
- `LETTERING_WITHOUT_LABEL` đọc `params.label` cho cả bộ; nên đọc label từng sprite từ manifest. Hiện mọi `lettering/` AS39 bị báo.

**N3. Fail-open và exception khi input thiếu** [XM, `fuzz.py`].
- `path=None` PASS: trim_margin, alpha_specks, canvas_multiple_of_4, opaque_background, baked_text, truncated_by_mask.
- Thư mục kit không tồn tại PASS: unrequested_states, data.export_quality_report.
- `data.approval_record` với screen không có PASS; `layout.ads_reserved` với ad không tồn tại PASS.
- Toàn bộ gate sprite/data/layout/flow/composite ném exception khi spec rỗng hoặc params sai kiểu; chỉ psd/delivery có `_safe`.

**N4. K3:** `sprite.unrequested_states` mặc định cấm cả `pressed` (`sprite.py:91`) — cần người dùng xác nhận.

**N5.** `Ctx.formats` lấy `params.formats` trước brief (`_psd_delivery.py:91`); params ghi đè được dữ kiện kit. Nên lấy hợp hai nguồn hoặc báo lệch.

**N6.** Fidelity chỉ đo group cấp gốc; layer cấp gốc ngoài group (ví dụ `background`, `header_face` của guns__v2) không được đo. Metric SSIM RGB không căn chỉnh, khác đề xuất QĐ-01 (SSIM luma + ΔE00 sau căn chỉnh).

**N7.** `window_requires_no_fx` False ở `_psd_checks.py` nhưng True ở `psd.py:180`. Với False, mọi shape có tên chứa "mask"/"window" được miễn N7 dù có effect, tức là đặt tên là thoát được.

## NHỎ
- `_MEASURE_CACHE` (`_psd_delivery.py:184`) không giới hạn.
- `sprite.optimal_size` báo UPSCALED cho `Weapons_All_4px/01_Guns_UI/*` (pixel art phóng 4× có chủ đích).
- `popup_blue` bị NOT_COMPACT_STRETCH với dải đồng màu 17 px (ngưỡng tự đặt 16).
- Trường hợp mơ hồ còn lại ở truncated_by_mask: `illustrations/mode_obby`, `mode_survival`, `materials/panels_profile`, `guns_native/group_02`, `group_12`.
- Hiệu năng: 475 test 71–73 s. OCR khoảng 1,1 s/sprite/gate; trên 253 PNG thì baked_text 281 s, composite_parts 225 s.

## Ca
- Không hard-code id ca, tên file hay tên layer mẫu. Không ca fail nào bị bỏ expect_codes.
- Có vấn đề:
  - DLV-004/006/010 dùng `synthetic_kit`, trong đó target trùng render và after vẽ bằng PIL, nên chính các ca đạt này hợp thức hóa B1/B2.
  - DAT-028 (xem N1).
  - Các ngưỡng tự đặt `min_part_fraction` 0.1 và `max_uniform_stretch_run_px` 16.
  - PSD-028/029 phụ thuộc `surface_min_canvas_ratio` 0.005.

## Ngưỡng tự đặt chưa được người dùng chốt
- **PSD:**
  - `_psd_checks.py:21-27,39-44`: material_min_bbox_iou 0.9, material_min_rim_coverage 0.2, rim_width_ratio 0.04, native_so_raster_ratio 0.5.
  - `psd.py:142`: surface_min_canvas_ratio 0.005.
  - `psd.py:151-154`: min_effective_fx_shape_ratio 0.3, max_hidden_fx_shape_ratio 0.1.
  - Delivery: render_min_ssim 0.98, min_region_delta_e 10, before_max_delta_e 2, trial_min_component_overlap 0.5, background_min_canvas_ratio 0.9.
- **Sprite:**
  - OCR một ký tự phải là chữ số và ≥0.85; min_chars 2; text_coverage_max 0.8.
  - Họ màu S≥90 V≥80 bin 15°; min_part_fraction 0.1.
  - outlined_edge_min_fraction 0.8, outline_color_tolerance 48.
  - max_uniform_stretch_run_px 16.
- **Composite/layout:** max_shift_px 6, min_alignment_gain 0.02, min_uniform_scale 0.98.
