# Rà soát độc lập các gate — lần 1 (HEAD 6ba6450)

Người rà chỉ đọc, chạy lệnh và xem ảnh để xác minh. Script khảo sát và ảnh nằm ở `C:\Users\lanhl\AppData\Local\Temp\claude\s\486906692761\scratchpad\review\` (`psd_survey.py`/`psd_survey.txt`, `sprite_survey.py`, `backdrop.py`, `album_rug.png`, `ocr_fp.png`, `prefight.png`, `settings_regions.png`).

Ngưỡng N1–N8 và N10–N13 khớp `5-quyet-dinh.md`. Lỗi thật: gate lấy kết luận từ params, tin số tự ghi, tự cho qua khi thiếu params, và hai gate cùng quy tắc cho kết quả ngược nhau.

## CHẶN

**C1. `sprite.composite_parts` kết luận từ params, không đo ảnh** (`sprite.py:258-262`). Chỉ cần `len(expected_parts) > max_roles_per_sprite` là báo COMPOSITE_SPRITE.
- Ba sprite sạch (`weapon_07`, `btn_close`, `toggle_on`, mỗi cái 1 họ màu) thêm `expected_parts=[track,fill,thumb]` đều FAIL.
- Bốn sprite ghép thật của SPR-018..021 bỏ `expected_parts` đều PASS.

Sửa: `expected_parts` chỉ là danh sách cần dò. COMPOSITE_SPRITE chỉ khi ĐO được ≥ 2 phần tách rời (≥ 2 họ màu, ≥ 2 thành phần liên thông lớn, hoặc OCR thấy chữ trên role không phải chữ). Áp cho mọi role.

**C2. Gate delivery tin số tự ghi** (`_psd_delivery.py:145-194`, `_psd_evidence.py:56-77, 140-161`). Kit giả gồm `guns__v2.psd` thật + `psd_report` chỉ có `fidelity.components={"anything":0.99}` và trial `{"component":"x","property":"fill_color","delta_e":42}`, không có `psd_sha256` hay render. Kết quả: `qa_evidence` và `quality_gate` đều True.
- Thiếu `psd_sha256` thì `hash_match=None` và không báo lỗi (dòng 189-190).
- Tên component không đối chiếu với group trong PSD; không đo lại SSIM.
- ΔE chỉ đo lại khi trial tự khai before/after/bbox.
- Docstring nói EDIT_TRIAL_MISMATCH bắt khi "differs from the report", nhưng code (`delivery.py:356-358`) chỉ so với `min_de`.
- Ca pass DLV-004/006/010 là JSON giả lập ghi sẵn số, nên hợp thức hóa lỗ hổng (trái K2).

Sửa:
- Bắt buộc `psd_sha256` khớp file giao (thiếu: QA_STALE/UNBOUND).
- Bắt buộc render + target có sha; gate tự tính lại SSIM theo bbox các group cấp gốc của PSD.
- Mỗi trial bắt buộc có ảnh before/after và luôn đo lại; lệch so với số report là lỗi.
- JSON không có kit: không bao giờ pass, chỉ trả UNVERIFIED.

**C3. `data.export_quality_report` coi SSIM cả vùng UI là QA theo component; cho qua khi export chưa "done" dù đã giao** (`data.py:92-111, 175-176`).
- `_numeric_scores` nhận mọi khóa chứa "ssim" không chứa "full", nên `ui_region_ssim` (hình chữ nhật bao cả popup) được tính.
- Đổi `runs.export.status`="done" trên fixture AS94 thì gate vẫn PASS.
- Trên corpus AS39 và AS94, `data.export_quality_report` PASS nhưng `delivery.qa_evidence` FAIL QA_EVIDENCE_MISSING.
- DAT-005 pass nhờ status=active dù step ghi "Đã tạo và bàn giao 4 PSD".

Sửa:
- Gộp về một định nghĩa "số theo component" (`_psd_evidence.component_scores`); bỏ nhận `*_ssim`/`regions`.
- Có file trong `export/delivery` = đã giao, không phụ thuộc status.
- Đổi DAT-005 về fail (EXPORT_QA_MISSING); xét lại DAT-007.

## NÊN SỬA

**S1. Fail-open khi thiếu params.** Đã chạy với `params={}`/kit giả:
- `psd.truncated_by_mask` trên album AS94 (PSD-018) PASS vì thiếu `instance_groups`.
- `sprite.optimal_size` trên `btn_mint` PASS vì thiếu `max_placement`.
- `sprite.opaque_background` trên `Coin_original` PASS ("role None").
- `sprite.composite_parts` trên `toggle_haptics_on` PASS.
- Kit `formats=["unity","zip"]`: `qa_evidence`, `quality_gate`, `background_scope` đều PASS; format unity (SX-137) không được xử lý.
- `background_scope` PASS khi thiếu brief.
- `layout.ads_reserved` cho qua khi thiếu `actual_render.uniform_scale` (`layout.py:375-379`; chỉ đọc code).

Sửa: thiếu dữ kiện quyết định thì trả `*_UNVERIFIED`/`PARAMS_MISSING` với ok=False, hoặc tự lấy role/chỗ đặt từ manifest và mockups của kit. Format lạ thì fail-closed.

**S2. `psd.material_over_shape` báo nhầm trên file đúng của đồng nghiệp.** `D:\HONGLANH\AS94\Album-screen.psd` báo RASTER_OVER_SHAPE trên "Rug/Artwork window" (0.505) và "Jacket/Artwork window" (0.503). Đây là minh họa trong khung ảnh, đúng thiết kế. Không được miễn vì shape window có effect (`window_requires_no_fx=True`).

Sửa: chỉ tính là material khi raster phủ viền ngoài của shape hoặc IoU bbox ≥ 0.9; bỏ điều kiện khung không effect. Thêm Album-screen thành ca pass.

**S3. `material_over_shape` chỉ lấy lớp che lớn nhất** (`_psd_checks.py:128`). Trong AS39 main_menu, 5 shape có tổng diện tích bị che ≥ 0.5 nhưng lớp lớn nhất < 0.5 (ví dụ `badges__hot/white_rim`: lớn nhất 0.487, tổng 0.965). `union_coverage` đã tính sẵn nhưng không dùng.

**S4. `psd.effects_baked` (tỉ lệ 0.3, ngưỡng tự đặt) báo lỗi 4/10 PSD giao AS98:** defeat 0.185, no_ads_offers 0.121, pre_fight_upgrades 0.105, shop 0.247. Đó là HUD pixel-art có icon dựng bằng nhiều shape phẳng (`gear_icon`, `stat_icon`), tức kiểu vector native mà K9 muốn. Đề xuất chỉ tính shape là bề mặt (diện tích lớn, role button/panel), hoặc hỏi người dùng.

**S5. `sprite.baked_text` OCR báo nhầm.** 102 sprite không thuộc ca bị đánh dấu 34:
- Đúng: 28 crop `guns_*` có chữ thật, `toggle_haptics_on` có "ON".
- Nhầm: 6 icon thuần — `icon_close_no_ads_available` "X", `icon_sound_settings` "0", `btn_restore_purchases` "D" (cả TEXT_EXPORTED_AS_SPRITE), `mode_survival` "C", `shop` "m", `mode_obby` "D","C".

Sửa: ≥ 2 ký tự chữ/số, hoặc confidence ≥ 0.85 cho một ký tự, và phải thấy trên cả hai nền.

**S6. `sprite.truncated_by_mask` so kích thước mọi sprite trong set** (`sprite.py:342-346`).
- `[card_rug, btn_close, icon_music]` báo nhầm btn_close và icon_music.
- Dò "cắt thẳng" trên 200 sprite đánh dấu 11: đúng 2 card `_partial`; nhầm `settings_native/leaf_023` (icon loa có cạnh phẳng); mơ hồ `illustrations/mode_*`, `panels_profile`.

Sửa: nhóm instance theo tên/manifest.

**S7. `sprite.optimal_size` dùng `max` của tỉ lệ** (`sprite.py:586`). `icon_music` 112×112 với chỗ đặt [90,200] PASS dù trục y phóng 1.79 lần. Sửa: `min(ratios) < 1/upscale_max_ratio`.

**S8. `sprite.alpha_specks` không tự biết role.** 223 PNG ngoài ca bị đánh dấu 36, trong đó ít nhất 14 là `labels/`, `titles/`, `lettering/`; nhóm này được miễn theo N2 nhưng gate chỉ miễn khi caller truyền role (ví dụ `title_like_new_shop` FAIL khi không có role). `icon_vibrate` có rác thật; `weapon_01..05`, `weapon_09` có đốm alpha 1–4 (đúng luật). Sửa: đọc role từ manifest khi có kit.

**S9. `composite.region_fidelity` chặn vùng gần như giống hệt.** AS94 settings (ngoài ca) báo REGION_CONTENT_MISSING với `icon_close_settings` 0.797, `label_music` 0.756, `label_sound` 0.749; nội dung đủ, chỉ lệch vài px. Sửa: căn chỉnh ±N px (lấy SSIM tốt nhất) trước khi so ngưỡng; nếu edge ratio đạt thì dùng code "lệch vị trí", không gọi là missing.

**S10. DAT-006 chuyển sang corpus nên skip khi thiếu corpus.** Nên bổ sung fixture `export/` + `.gui` tối thiểu cho AS98.

## NHỎ

1. `data.approval_record` thiếu `params.screen` ném KeyError (đã chạy). `psd.truncated_by_mask` thiếu `regex` ném KeyError (đọc code). Gate composite nhận `Path` đơn thay vì list ném TypeError (đọc code).
2. Chẩn đoán `composite.popup_backdrop`: pass/fail đúng 56/56 biến thể. Nhưng parent khác bị báo DIM_MISMATCH 6/7 lần thay vì PARENT_MISMATCH, và JPEG q90/nhiễu ±2 bị báo PARENT_MISMATCH. Hằng số 0.3/0.6/1.0 (`composite.py:90-95`) được canh theo CMP-001..003. Gate không tự loại vùng popup.
3. `D.load` cache theo sha không giới hạn (suy đoán).
4. `raster_over_shape` coi SO PSB nhúng native là raster, và `topil()` bỏ qua layer mask (suy đoán).
5. `hidden_editable_text` báo HIDDEN_TYPE_LAYER ở AS98 `no_ads_offers` vì có placeholder "BANNER AD" ẩn; có thể thêm `allow_hidden_type_regex` mặc định.
6. `sprite.unrequested_states` mặc định coi `_pressed` là lỗi, trong khi K3 chỉ cấm disabled. Gate còn quét cả `inputs/`, `captures/`.
7. OCR khoảng 1,5 s/sprite; 500 sprite mất khoảng 12 phút.

## Thay đổi ca (63553ed → HEAD)
- Hợp lệ: PSD-022/023/024 floor 0.85→0.80 (N6); CMP-006/007/008 0.70→0.80; DLV-001 bỏ require flags; thêm DAT-026/027 (N12).
- Có vấn đề: DAT-005 fail→pass và DAT-007 pass (xem C3). DLV-006 là JSON giả lập (xem C2).
- Không id ca/tên file mẫu nào bị hard-code trong gate.
